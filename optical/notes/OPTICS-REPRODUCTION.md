# Reproducing the grating study

20 December 2026 UTC. This page accompanies the source and numerical receipts. The static exhibit itself needs neither installation nor access to Colab.

## Quick checks

Open demo/Grating.html in a modern browser. It contains only simplified contours, measured powers and selected metadata. Its links lead to original public sources. It makes no requests during rendering. Node is optional for checking the interface states and energy accounting.

Open demo/Clearance.html for the second offline tool. It starts with two synthetic examples. Optionally select a compatible local file and its initial optical rotation index. The displayed moves and exported report include that starting index, so apply them directly to the original input. The program runs entirely in the browser.

    python -m optics.validate
    node exhibit/check.cjs
    node exhibit/check_clearance.cjs --synthetic
    node exhibit/check_exports.cjs --synthetic | python -m optics.check_exports --synthetic
    python demo/calibrate.py

The final command is an inspection only. With NumPy, CPU PyTorch and spectra-rcwa 1.7.4 installed, the following verifies the lowest-resolution red-field pair from the pinned 282 kB source file.

    python demo/calibrate.py --mode cpu --public-layout

The optional notebook demo/Calibration.ipynb mirrors that script. It has no recorded execution, no account connection, no upload, no automatic package installation and no default solver action. CUDA timing is intentionally gated. See GPU-DECISION.md before considering it.

## Reproduction environment

All scripts run from the study root using Python 3.12. The reference workstation uses one CPU thread per task. The numerical packages are in optics-requirements.txt. Install the CPU-only torch 2.10.0 build before the requirements to avoid downloading a GPU distribution on a CPU machine. The original workspace uses separate local package directories. A clean virtual environment with the same versions also works. A complete run includes many hours of computation and optional public downloads. No raw designs are included.

    python -m pip install torch==2.10.0 --index-url https://download.pytorch.org/whl/cpu
    python -m pip install -r notes/optics-requirements.txt
    python -m pip install --no-deps imageruler==0.3.0

The latter uses the already installed headless OpenCV implementation and avoids installing a second distribution of cv2.

Set OMP_NUM_THREADS, OPENBLAS_NUM_THREADS, MKL_NUM_THREADS, NUMBA_NUM_THREADS and NUMEXPR_NUM_THREADS to 1 before running. Allow at least 2 GB free RAM for the larger field checks. A different BLAS, compiler or machine can change floating-point results and CPU times. The wall-clock and in-process memory thresholds are resource guards for this host and can stop a replay on different hardware. Do not remove a physical validity guard to obtain a result.

For a fresh replication, preserve the archived receipts and create a separate empty working folder. Copy optics, exhibit, portable and notes, plus the markdown plans, Public-artifacts.csv, O8_split.json and *_lock.json files under runs/Optics. Keep original bytes and line endings for hash checks. Do not copy cached measurements to a fresh replication. Re-executing a command in the original receipt folder often reuses a saved numerical case. Run optics.validate against the original archived evidence. A fresh O1 report includes new timestamps, timing and memory readings, so it cannot reproduce the original receipt hash in O5_lock.json. In the new working folder, compare numerical quantities, input digests and control results directly. Keep separate folders for the original archive and the rerun.

## Assembly audit

    python -m optics.checks
    python -m optics.clearance
    python -m optics.o3 verify
    python -m optics.o3 fetch
    python -m optics.o3 audit
    python -m optics.o3b
    python -m optics.o3c
    python -m optics.o3c audit
    python -m optics.o3d
    python -m optics.targets
    python -m optics.target_dev
    python -m optics.target_audit
    node exhibit/check_clearance.cjs
    node exhibit/check_exports.cjs | python -m optics.check_exports
    python -m optics.metric_example
    python -m optics.o3f_review
    python -m optics.selector O3g
    python -m optics.o3g

The source [snapshot](https://github.com/invrs-io/leaderboard/blob/ed27c5c872940658e637ef37b6554e01785bd04c/challenges/meta_atom_library/leaderboard.txt) lists 42 records. The three development layouts are rows 0, 27 and 24, numbering from zero. The first six held layouts are nonbinary. O3 fetch stops after three consecutive unsupported layouts. Inspect the records, then repeat the same fetch command on the untouched remainder, as done in the study. A total of three invocations was needed. It never retries a recorded failure or rounds a mask. Stop if a new failure is a transport or source-integrity problem. Only the six recorded fractional masks were excluded here.

O3 periodic measurements use imageruler with both axes periodic and a direct closed-pixel calculation. O3b bounds what is possible by comparing each element to its own next orthogonal copy. O3c solves the integer placement exactly for a 30 nm guard, admitting independent x and y shifts and either a common quarter turn plus individual half-turns, or all quarter turns independently. The latter is a sensitivity test and can change the local score. O3d probes upper bounds by an independent pairwise relaxation. The initial geometric repair criterion concerns periodic imageruler values. Better direct clearances in later analyses do not change its outcome.

The target audit verifies the per-file width, spacing, guard and periodicity metadata against the original SHA-256 manifest. It omits fractional geometries from the exact layout comparison. The Node test compares both browser optima to all 36 Python results in the local cache. The initial optics.o3f call stopped when an actual centered reflection disagreed with the declared seed axis. The retained follow-up optics.o3f_review enumerates orientation classes and optional mirrors on the four higher-target designs with any remaining feasibility. O3g checks local optical selectors for three of those four. The fourth remains reserved. The nine known geometric failures cannot depend on the selected index. Check the experiment log before treating planned experiments as completed.

## Field controls

    python -m optics.o0 local
    python -m optics.o0 joined
    python -m optics.benchmark
    python -m optics.o1
    python -m optics.official
    python -m optics.official11

The independent vector solver in modal.py provides simple limits and an isolated-cell proxy. Its coarse rotation codes are not the published evaluation choices. benchmark.py uses SPECTRA-RCWA. O1 verifies the selected pair at three Fourier resolutions and checks precision and voxel quadrature. official.py intentionally preserves the unsuccessful attempt to reproduce the leaderboard using the ordinary three-color gym settings. official11.py then implements the separate evaluator's eleven wavelengths, double precision and approximately 300 modes per isolated cell using FMMAX. It records both recomputed and posted figures.

    python -m optics.o2
    python -m optics.taper
    python -m optics.o2b
    python -m optics.o2b_review

The first time-domain pulse failed the energy guard at 20 nm. That stop is expected. The exploratory follow-up adopted longer, smoothly tapered spectral windows. The initial timing forecast for the adapted 10 nm solve exceeded the 600-second resource review threshold. The reviewed entry point applies the documented 900-second per-case timing guard and the same physical acceptance limits. Never treat a partial time-domain run as independent confirmation.

    python -m optics.o5
    python -m optics.o5 stress
    python -m optics.stress_geometry
    python -m optics.symmetry
    python -m optics.o6 coarse
    python -m optics.o6 high
    python -m optics.phase
    python -m optics.o7 low
    python -m optics.o7 high

O5 adds the eight other evaluation wavelengths. Its process examples are finite perturbations with no distribution attached. O6 checks the mirror symmetry and rank of a pairwise response model against full coarse enumeration. O7 compares a single field derivative to physical translations, finite differences and a rigid-phase baseline. Follow their own protocols and stops. A listed follow-up command alone is not evidence that the earlier gates passed. See runs/log.md for the actual state.

## Further exploratory questions

    python -m optics.o9 controls
    python -m optics.selector O9
    python -m optics.o9
    python -m optics.o9a
    python -m optics.order_verify
    python -m optics.o10 grids
    python -m optics.o10 low
    python -m optics.o10 high

O9 tests all cyclic orders and their relative orientation classes for a single geometry-nominated exception. One set of complex isolated coefficients supplies the local scores. O10 independently checks whether sampling either side of opening channels finds off-grid deficits. The latter requires the completed O5 receipt before the fine-grid check. Each comparison has a separate protocol and numerical test.

## Regenerating the exhibit and calibration

    python -m optics.exhibit
    python -m optics.gap_tool
    python -m optics.portable
    node exhibit/check.cjs

The exhibit generator matches source mask hashes to every displayed physical pair. It regenerates simplified paths from the public cell contours. The reference arrays inside the optional calibration script contain numerical red-light measurements. The file exhibit/INVRS-LICENSE.txt carries the MIT notice for the derived public geometry. See SOURCES.md for model provenance, acknowledgments and limitations.

## Matched edit comparison

The full 293-mode local selector must be recomputed before applying the optical-index check. In a separate fresh output directory with precomputed geometry and all locks retained, use the following order.

    python -m optics.selector O3g
    python -m optics.o3g
    python -m optics.o11 zero
    python -m optics.o11 selected
    python -m optics.o12 screen
    python -m optics.o12b run

The released lock reproduces the field calculation against the original derived geometry receipts. Regenerating upstream files with different timestamps changes their byte digests. In that case first keep a separate record of the original digests, verify the numerical and geometry contents, and use the matching `freeze` commands in a new study directory with no prior downstream results. Each stage checks upstream input hashes. Record any new lock separately. The O12b selection and decision require both distinct pairs to pass the screen. A file named `tmp/hold-optics.flag` pauses this last calculation before a new solve. Completed checkpoints are verified on restart. The detailed stage files under `runs/Optics/O12` and any completed `O12b` run are single-wavelength results.

Use the O12b protocol for the time, memory and numerical guards. Check the stage status and the resources available on your machine before trying the expensive steps. The absence of a full score record means that the associated fine-resolution test is incomplete.

