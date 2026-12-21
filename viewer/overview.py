"""Plot the measured simulation contrasts in the project overview."""

from pathlib import Path
import argparse
from build import power, WAVES

TARGET = Path(__file__).with_name("response.svg")


def render():
    out = [
        """<svg xmlns="http://www.w3.org/2000/svg" width="1060" height="428" viewBox="0 0 1060 428" role="img" aria-labelledby="name desc">
<title id="name">Effect of two spacing repairs on useful light</title>
<desc id="desc">The 440 nanometer pitch repair on row 11 loses 4.66 percentage points on average. The 410 nanometer pitch repair on row 32 loses 0.58. These are wavelength samples in coupled simulations.</desc>
<rect width="1060" height="428" rx="20" fill="#102f42"/>
<g font-family="DejaVu Sans, Arial, sans-serif">
<text x="35" y="49" font-weight="700" fill="#f3f5f4" font-size="24">Change in useful light</text>
<text x="1023" y="48" text-anchor="end" fill="#b9d1db" font-size="16">SIMULATION   /   885 MODES</text>
<text x="35" y="81" font-size="16" fill="#c1d9e3">Percentage points of incident power in the +1 order</text>"""
    ]
    center = 192
    span = 14
    axis = {nm: 93 + 62 * i for i, nm in enumerate(WAVES)}
    for v in [6, 4, 2, 0, -2, -4, -6, -8, -10]:
        y = center - span * v
        color = "#9bb6c3" if v == 0 else "#305163"
        out.append(
            f'<path d="M66 {y}H737" fill="none" stroke="{color}"/><text x="50" y="{y + 6}" fill="#b9d1db" text-anchor="end" font-size="15">{v}</text>'
        )
    for x, nm in enumerate(WAVES):
        out.append(
            f'<text x="{axis[nm]}" y="360" text-anchor="middle" fill="#d2e7ec" font-size="16">{nm}</text>'
        )
    out.append(
        '<text x="400" y="400" fill="#d2e7ec" text-anchor="middle" font-size="16">Wavelength (nm)</text>'
    )
    for i, rec in enumerate(power()[1:]):
        a, b = rec["curves"]
        audit = rec["audit"]
        row = audit["row"]
        color = ["#ffb381", "#65e0d1"][i]
        assert row == [11, 32][i]
        y0 = 136 + i * 125
        delta = [(v - u) * 100 for u, v in zip(a["absolute"], b["absolute"])]
        assert abs(sum(delta) / len(delta) - audit["values"]["mean_abs"]) < 1e-8
        assert min(delta) > -10 and max(delta) < 6
        for nm, d in zip(WAVES, delta):
            x = axis[nm] + [-11, 11][i]
            y = center - span * d
            out.append(
                f'<rect x="{x - 9}" y="{min(center, y):.3f}" width="18" height="{abs(center - y):.3f}" fill="{color}"><title>{nm} nm, row {row}, {d:.3f} points</title></rect>'
            )
        out.append(
            f'<g transform="translate(787 {y0})"><circle r="6" cx="4" cy="-6" fill="{color}"/><text x="22" font-size="17" font-weight="700" fill="#ffffff">Row {row} · {audit["pitch"]} nm</text><text x="0" y="43" font-size="36" font-weight="700" fill="{color}">{audit["values"]["mean_abs"]:.2f} pt</text><text x="0" y="69" fill="#bad5dd" font-size="15">Mean over 11 samples</text></g>'
        )
    out.append("</g></svg>")
    return ("\n".join(out) + "\n").encode()


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    buf = render()
    if args.check:
        if buf != TARGET.read_bytes():
            raise ValueError("Spectral overview has changed")
    else:
        TARGET.write_bytes(buf)
    print("PASS two spectra and all 22 bars")
