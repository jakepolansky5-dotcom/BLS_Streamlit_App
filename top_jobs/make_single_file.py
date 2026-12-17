"""Bundle LA Top Jobs into one self-contained HTML file for any website.

    python top_jobs/make_single_file.py

Writes top_jobs/dist/la-top-jobs.html with data.js (and logo.svg / logo.png, if present) built in,
so the one file can be uploaded or emailed and opened on its own. Rerun after build_data.py.
"""
import base64
from pathlib import Path

SITE = Path(__file__).parent
OUT = SITE / "dist" / "la-top-jobs.html"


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
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT} ({OUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
