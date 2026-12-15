"""Builds a style preview page: chart palettes with color vision checks, and web style mockups.

Use it as the template for each style request:
copy it, change PALETTES or STYLES, run it, and open the page for the user.
The first entry in each list is the recommended default. The user makes the final choice.

    python3 style-preview.py [--out PATH]

The page goes to .superpowers/style/preview.html in the current folder unless --out is set.
"""

import argparse
import itertools
import math
from pathlib import Path


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def tint(hexcode, amount):
    """Mixes a color with white. An amount of 0.35 gives a pastel tint."""
    mix = [round(c + (255 - c) * amount) for c in hex_rgb(hexcode)]
    return "#" + "".join(f"{c:02X}" for c in mix)


PALETTES = {
    "Colorado": {
        "note": "A western set: aspen gold, sunset orange, red-rock clay, sandstone, pine, alpine lake, river ice.",
        "colors": {
            "aspen": "#E8C15A", "sunset": "#E59A4E", "redrock": "#C46A48", "sandstone": "#E9CDAE",
            "pine": "#2F5640", "lake": "#5C9CC0", "ice": "#A9D2E3",
        },
    },
    "Garden": {
        "note": "A pastel nature set: sky, sage, moss, wheat, clay, lavender, bark.",
        "colors": {
            "sky": "#8CC7EA", "sage": "#A3CDBA", "moss": "#6E9E72", "wheat": "#E9CF84",
            "clay": "#EBA488", "lavender": "#B7A4D6", "bark": "#6B5544",
        },
    },
    "Okabe-Ito pastel": {
        "note": "The Okabe-Ito colors mixed 35% with white. Safest hues, softer look.",
        "colors": {
            name: tint(h, 0.35)
            for name, h in {
                "orange": "#E69F00", "sky": "#56B4E9", "green": "#009E73", "yellow": "#F0E442",
                "blue": "#0072B2", "vermillion": "#D55E00", "purple": "#CC79A7",
            }.items()
        },
    },
    "Tol Light": {
        "note": "Paul Tol's published pastel scheme, tested for color blindness.",
        "colors": {
            "sky": "#77AADD", "cyan": "#99DDFF", "mint": "#44BB99", "pear": "#BBCC33",
            "olive": "#AAAA00", "sand": "#EEDD88", "apricot": "#EE8866", "blossom": "#FFAABB",
        },
    },
}

# Each style is one card. In "css", & stands for the card, for example "& h4{...}".
STYLES = {
    "Minimal black and white": {
        "note": "Pure white and black, a grey scale for structure, one dark main action.",
        "css": "&{background:#FFF;color:#000;border:1px solid #E5E5E5} & .kicker{color:#777}"
        " & button{background:#000;color:#FFF;border:0;padding:9px 18px;font:inherit}",
    },
    "Zen": {
        "note": "Off-white paper, soft black ink, a serif, wide margins, one thin rule. No color.",
        "css": "&{background:#F6F4EF;color:#2A2A2A;border-top:1px solid #CFCAC0;font-family:Georgia,serif}"
        " & h4{font-weight:400} & button{background:none;border:1px solid #2A2A2A;padding:8px 18px;font:inherit;color:inherit}",
    },
    "Natbrutalist": {
        "note": "Thick bark-brown borders and a hard pine shadow on sandstone paper. River ice for the main action, no neon.",
        "css": "&{background:#F3EBDD;color:#2E2A24;border:3px solid #2E2A24;box-shadow:6px 6px 0 #2F5640;font-family:ui-monospace,Menlo,monospace}"
        " & h4{font-weight:800} & .kicker{color:#6B5544}"
        " & button{background:#A9D2E3;color:#2E2A24;border:3px solid #2E2A24;box-shadow:3px 3px 0 #2F5640;padding:8px 16px;font:inherit;font-weight:700}",
    },
}

# Machado et al. (2009) simulation matrices, full severity, in linear RGB.
CVD = {
    "Deuteranopia": [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]],
    "Protanopia": [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
    "Tritanopia": [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]],
}


def to_linear(c):
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def to_srgb(c):
    c = min(max(c, 0), 1)
    v = 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
    return round(v * 255)


def simulate(h, m):
    lin = [to_linear(c) for c in hex_rgb(h)]
    out = [sum(m[i][j] * lin[j] for j in range(3)) for i in range(3)]
    return "#" + "".join(f"{to_srgb(c):02X}" for c in out)


def oklab(h):
    r, g, b = (to_linear(c) for c in hex_rgb(h))
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (
        0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
        1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
        0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s,
    )


def closest_pair(colors):
    """Returns the OKLab distance x 100 and the names of the two closest colors."""
    return min(
        (math.dist(oklab(a), oklab(b)) * 100, ka, kb)
        for (ka, a), (kb, b) in itertools.combinations(colors.items(), 2)
    )


def luminance(h):
    r, g, b = (to_linear(c) for c in hex_rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def swatch_row(colors, label):
    cells = "".join(f'<div class="sw" style="background:{c}" title="{n} {c}"></div>' for n, c in colors.items())
    return f'<div class="row"><span class="lab">{label}</span>{cells}</div>'


def chart(colors):
    heights = [62, 48, 80, 35, 70, 55, 42, 66]
    bars = "".join(
        f'<rect x="{12 + i * 34}" y="{100 - heights[i % 8]}" width="24" height="{heights[i % 8]}" '
        f'fill="{c}" stroke="#2B2B2B" stroke-width="1"/>'
        for i, c in enumerate(colors)
    )
    width = 24 + len(colors) * 34
    return f'<svg viewBox="0 0 {width} 106" class="chart">{bars}<line x1="4" y1="100" x2="{width - 4}" y2="100" stroke="#2B2B2B"/></svg>'


def palette_block(i, name, spec):
    colors = spec["colors"]
    rows = [swatch_row(colors, "Normal vision")]
    d, a, b = closest_pair(colors)
    scores = [f"normal {d:.0f} ({a}, {b})"]
    for cvd, m in CVD.items():
        sim = {k: simulate(v, m) for k, v in colors.items()}
        rows.append(swatch_row(sim, cvd))
        d, a, b = closest_pair(sim)
        scores.append(f"{cvd.lower()} {d:.0f} ({a}, {b})")
    low = min(contrast(c, "#FFFFFF") for c in colors.values())
    tag = ' <span class="rec">recommended</span>' if i == 0 else ""
    return f"""
<section class="pal">
  <h3>{i + 1}. {name}{tag}</h3>
  <p class="note">{spec["note"]}<br><span class="names">{" · ".join(colors)}</span></p>
  {"".join(rows)}
  {chart(list(colors.values()))}
  <p class="score">Closest pair (OKLab distance, higher is easier to tell apart): {" · ".join(scores)}.
  Lowest contrast on white: {low:.1f}:1. Below 3:1, marks need a dark contour, as shown.</p>
</section>"""


def style_card(i, name, spec):
    scope = f"s{i}"
    css = spec["css"].replace("&", f".mock.{scope}")
    tag = ' <span class="rec">recommended</span>' if i == 0 else ""
    return f"""<style>{css}</style>
<div class="mock {scope}">
  <p class="kicker">{i + 1}. {name}{tag}</p>
  <h4>Quiet reports</h4>
  <p>{spec["note"]}</p>
  <button>Continue</button>
</div>"""


CSS = """
body{font:15px/1.5 -apple-system,system-ui,sans-serif;color:#1A1A1A;background:#FAFAF7;margin:40px auto;max-width:1040px;padding:0 24px}
h1{font-weight:600}h2{margin-top:48px;font-weight:600;border-top:1px solid #DDD;padding-top:24px}
.pal{margin:28px 0}.pal h3{margin:0 0 4px}.note{margin:0 0 10px;color:#444}.names{color:#777;font-size:13px}
.row{display:flex;align-items:center;gap:6px;margin:4px 0}.lab{width:120px;font-size:12px;color:#666}
.sw{width:64px;height:30px;border-radius:4px;border:1px solid #2B2B2B22}.chart{height:110px;margin-top:8px}
.score{font-size:12px;color:#666}.rec{font-size:11px;font-weight:600;border:1px solid currentColor;padding:1px 6px;border-radius:9px;vertical-align:middle}
.webs{display:grid;grid-template-columns:repeat(3,1fr);gap:20px}
.mock{padding:24px;min-height:220px}.mock h4{margin:4px 0 8px;font-size:22px}.kicker{margin:0;font-size:12px;text-transform:uppercase;letter-spacing:.08em}
"""


def build():
    palettes = "".join(palette_block(i, n, s) for i, (n, s) in enumerate(PALETTES.items()))
    styles = "".join(style_card(i, n, s) for i, (n, s) in enumerate(STYLES.items()))
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>Style preview</title><style>{CSS}</style></head><body>
<h1>Style preview</h1>
<p>Pick one palette and one style. The first of each is the recommended default.</p>
<h2>Chart palettes</h2>
<p>Each palette shows normal vision and three simulated color vision deficiencies (Machado 2009, full severity).</p>
{palettes}
<h2>Web styles</h2>
<p>The same card in each style. Color appears only where it has a job.</p>
<section class="webs">{styles}</section>
</body></html>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=Path(".superpowers/style/preview.html"))
    out = parser.parse_args().out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build())
    print(out.resolve())


if __name__ == "__main__":
    main()
