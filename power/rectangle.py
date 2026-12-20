"""Rectangular periods for the reference SPECTRA-RCWA calculation.

This adapts optical/optics/benchmark.py. All physical periods are computed
before upsampling. Propagating incident and reflected channels use the same
two periods as the modal system.
"""

import dataclasses

import spectra_rcwa as sr
import torch
from inputs import data, np

torch.set_num_threads(1)
torch.set_num_interop_threads(1)
CIRCULAR = np.array([[1.0, 1.0], [-1j, 1j]]) / np.sqrt(2.0)


@torch.no_grad()
def simulate(
    a, h, nm, rad, precision="f32", subdivision=1, extra_y=False, control=False
):
    if sr.__version__ != "1.7.4":
        raise RuntimeError("use spectra-rcwa==1.7.4")
    assert a.shape[0] == 640 and 80 <= a.shape[1] <= 89 and 450 <= nm <= 650
    assert precision in ("f32", "f64") and subdivision in (1, 2)
    px, py = (0.005 * v for v in a.shape)
    wl = nm / 1000
    n0 = data.substrate(wl)
    medium = data.eps_tio2(wl)
    arr = np.repeat(np.repeat(a, subdivision, axis=0), subdivision, axis=1)
    cfg = dataclasses.replace(
        sr.DEFAULT,
        factorization="normal",
        fused_kernels=False,
        handwritten_backward=False,
    )
    radii = (rad * 8, round(rad * py / 0.4) if extra_y else rad)
    stack = sr.Stack(
        period_um=(px, py),
        thickness_um=h,
        density_shape=arr.shape,
        fourier_orders=radii,
        eps_design=medium,
        eps_fill=1.0,
        eps_in=n0 * n0,
        eps_out=1.0,
        truncation="circular",
    )
    ray = sr.Ray(0.0, 0.0, 1.0)
    tol = 1e-6 if precision == "f64" else 1e-3
    dtype = torch.complex128 if precision == "f64" else torch.complex64
    real = torch.float64 if precision == "f64" else torch.float32
    f = sr.RCWAForward(
        stack=stack,
        rays=(ray,),
        wavelengths_nm=(nm,),
        device="cpu",
        dtype=dtype,
        config=cfg,
    )
    x = torch.as_tensor(np.asarray(arr, dtype="f8").copy(), dtype=real, device="cpu")
    modes = stack.order_list()
    o = np.array(modes)
    assert len(set(modes)) == len(o) and (1, 0) in modes and (0, 0) in modes
    if radii[1] == rad and rad in (5, 6, 7):
        assert len(o) == {5: 615, 6: 885, 7: 1207}[rad], (radii, len(o))
    kx = o[:, 0] * wl / px
    ky = o[:, 1] * wl / py
    target = modes.index((1, 0))
    cutoffs = {}
    propagation = {}
    for name, n in (("air", 1.0), ("silica", n0)):
        disc = n * n - kx * kx - ky * ky
        near = int(np.argmin(np.abs(disc)))
        if np.any(np.abs(disc) < 1.0e-10):
            raise ArithmeticError("grazing singularity")
        cutoffs[name] = {"order": o[near].tolist(), "n2_minus_kt2": float(disc[near])}
        propagation[name] = disc > 0
        # Explicitly enumerate every propagating channel independently of the solver.
        actual = {tuple(t) for t in o[disc > 0]}
        expected = {
            (u, v)
            for u in range(-14, 15)
            for v in range(-4, 5)
            if (u * wl / px) ** 2 + (v * wl / py) ** 2 < n * n
        }
        assert actual == expected and (name != "air" or all(v == 0 for u, v in actual))

    def power(ampl, n):
        kz = np.sqrt(np.clip(n * n - kx * kx - ky * ky, 0.0, None))[:, None]
        ex, ey = np.split(ampl, 2)
        norm = kz * (np.abs(ex) ** 2 + np.abs(ey) ** 2)
        longitudinal = np.abs(kx[:, None] * ex + ky[:, None] * ey) ** 2
        norm += np.divide(
            longitudinal, kz, out=np.zeros_like(longitudinal), where=kz > 0
        )
        return norm / n0

    t, r = f.amplitudes([(x, h)])
    trans = t[0].cpu().numpy()
    ref = r[0].cpu().numpy()
    T = power(trans @ CIRCULAR, 1.0)
    R = power(ref @ CIRCULAR, n0)
    A = power(trans, 1.0)
    B = power(ref, n0)
    trace_error = float(
        max(
            np.max(np.abs(T.mean(axis=1) - A.mean(axis=1))),
            np.max(np.abs(R.mean(axis=1) - B.mean(axis=1))),
        )
    )
    balance = float(
        max(
            np.max(np.abs(T.sum(axis=0) + R.sum(axis=0) - 1.0)),
            np.max(np.abs(A.sum(axis=0) + B.sum(axis=0) - 1.0)),
        )
    )
    if max(balance, trace_error) > tol:
        raise ArithmeticError((balance, trace_error, tol))
    flux_error = None
    if control:
        u, v = f.efficiencies([(x, h)])
        flux_error = float(
            max(
                np.max(np.abs(u[0].cpu().numpy() - A)),
                np.max(np.abs(v[0].cpu().numpy() - B)),
            )
        )
        if flux_error > tol:
            raise ArithmeticError(("flux", flux_error))
    return {
        "absolute": T[target].tolist(),
        "relative": (T[target] / T.sum(axis=0)).tolist(),
        "linear_absolute": A[target].tolist(),
        "transmitted": T.sum(axis=0).tolist(),
        "reflected": R.sum(axis=0).tolist(),
        "reflected_transverse": R[(o[:, 1] != 0)].sum(axis=0).tolist(),
        "energy_error": balance,
        "basis_error": trace_error,
        "efficiency_error": flux_error,
        "propagating": {k: int(v.sum()) for k, v in propagation.items()},
        "cutoffs": cutoffs,
        "n_substrate": n0,
        "epsilon_design": medium,
        "period_um": [px, py],
        "orders": radii,
        "terms": len(o),
        "spectra": sr.__version__,
        "torch": torch.__version__,
    }
