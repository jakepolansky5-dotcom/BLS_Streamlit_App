"""Bundle LA Top Jobs into one self-contained HTML file for any website.

    python top_jobs/make_single_file.py            # data, logo and fonts all built in
    python top_jobs/make_single_file.py --no-fonts # keep loading fonts from Google Fonts

Writes top_jobs/dist/la-top-jobs.html with data.js, the logo (logo.svg / logo.png) and the web fonts built in,
so the one file works on its own, even offline. Fonts are trimmed to Latin characters and compressed (WOFF2);
this needs `pip install fonttools brotli`. Rerun after build_data.py or any edit.
"""
from __future__ import annotations

import base64
import io
import re
import sys
from pathlib import Path

import requests

SITE = Path(__file__).parent
OUT = SITE / "dist" / "la-top-jobs.html"
CACHE = SITE / ".cache" / "fonts"

# The faces the page actually uses: (family, style, weight)
FACES = {("Montserrat", "normal", "800"), ("Roboto", "normal", "400"), ("Roboto", "normal", "500"),
         ("Roboto", "normal", "700"), ("Noto Serif", "italic", "400")}
LATIN = "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+2074,U+20AC,U+2122,U+2190-2199,U+2212,U+2215"


def embed_fonts(html: str) -> str:
    from fontTools import subset  # noqa: PLC0415
    from fontTools.ttLib import TTFont  # noqa: PLC0415

    m = re.search(r'<link rel="stylesheet" href="(https://fonts\.googleapis\.com/css2\?[^"]+)">', html)
    if not m:
        return html
    css = requests.get(m.group(1).replace("&amp;", "&"), timeout=60).text  # plain client: TrueType sources
    rules = []
    CACHE.mkdir(parents=True, exist_ok=True)
    for block in re.findall(r"@font-face\s*{[^}]+}", css):
        fam = re.search(r"font-family:\s*'([^']+)'", block).group(1)
        style = re.search(r"font-style:\s*(\w+)", block).group(1)
        weight = re.search(r"font-weight:\s*(\d+)", block).group(1)
        if (fam, style, weight) not in FACES:
            continue
        url = re.search(r"url\(([^)]+)\)", block).group(1)
        cached = CACHE / f"{fam.replace(' ', '')}-{style}-{weight}.woff2"
        if not cached.exists():
            font = TTFont(io.BytesIO(requests.get(url, timeout=60).content))
            opts = subset.Options()
            opts.flavor = "woff2"
            opts.layout_features = ["*"]
            sub = subset.Subsetter(opts)
            sub.populate(unicodes=subset.parse_unicodes(LATIN))
            sub.subset(font)
            buf = io.BytesIO()
            font.flavor = "woff2"
            font.save(buf)
            cached.write_bytes(buf.getvalue())
        b64 = base64.b64encode(cached.read_bytes()).decode()
        rules.append(f"@font-face{{font-family:'{fam}';font-style:{style};font-weight:{weight};font-display:swap;"
                     f"src:url(data:font/woff2;base64,{b64}) format('woff2');unicode-range:{LATIN}}}")
    html = html.replace(m.group(0), "<style>\n" + "\n".join(rules) + "\n</style>")
    html = re.sub(r'<link rel="preconnect" href="https://fonts\.(googleapis|gstatic)\.com"[^>]*>\n?', "", html)
    print(f"  built in {len(rules)} font faces")
    return html


def main() -> None:
    html = (SITE / "index.html").read_text(encoding="utf-8")
    data = (SITE / "data.js").read_text(encoding="utf-8")
    tag = '<script src="data.js"></script>'
    if tag not in html:
        raise SystemExit("index.html no longer loads data.js the expected way")
    html = html.replace(tag, "<script>\n" + data.replace("</script", "<\\/script") + "\n</script>")
    for name, mime in (("logo.svg", "image/svg+xml"), ("logo.png", "image/png")):
        f = SITE / name
        if f.exists():
            uri = f"data:{mime};base64," + base64.b64encode(f.read_bytes()).decode()
            html = html.replace('src="logo.svg"', f'src="{uri}"').replace('src="logo.png"', f'src="{uri}"')
            break
    if "--no-fonts" not in sys.argv:
        try:
            html = embed_fonts(html)
        except Exception as e:  # noqa: BLE001
            print(f"  fonts not built in ({e}); the file will load them from Google Fonts")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT} ({OUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
