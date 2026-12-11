"""Build the static site: src/ -> docs/ (served by GitHub Pages from main:/docs).

    python build.py                 # base path /portfolio/ for the 404 page
    python build.py --base /        # local preview at http://localhost:8000/
    python build.py --fonts PATH    # also re-subset fonts from full TTFs in PATH

Steps
  1. copy src/ to docs/
  2. render data fragments into content/index.html (<!--@cuts-->, <!--@ctr-->)
  3. replace {{BASE}} (only the 404 page uses absolute links)
  4. optional: subset fonts to the glyphs the pages use (needs fonttools, brotli)
  5. check: every local href/src resolves, no leftover markers
No third-party runtime code; the pages work without a build tool once docs/ exists.
"""
import argparse
import html
import json
import pathlib
import re
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent
SRC, OUT = ROOT / "src", ROOT / "docs"

FAN_DATES = {  # public label = edit date; names of the edited streams stay out
    "F12": "2021.12.24", "F01": "2022.01.01", "F02": "2022.01.09", "F13": "2022.01.15",
    "F03": "2022.01.17", "F11": "2022.01.18", "F04": "2022.01.21", "F09": "2022.01.24",
    "F05": "2022.01.27", "F07": "2022.01.28", "F06": "2022.02.01", "F10": "2022.06.20",
}


def mmss(sec):
    m, s = divmod(int(round(sec)), 60)
    return f"{m}분 {s}초" if m else f"{s}초"


def render_cuts(d):
    top = 100
    rows = []
    long = [f for f in d["fan"] if f["seconds"] >= 120]  # short clips inflate cuts/min
    for f in sorted(long, key=lambda f: FAN_DATES[f["id"]]):
        w = f["cutsPerMin"] / top * 100
        cls = ' class="hl"' if f["id"] == d["hero"]["id"] else ""
        rows.append(
            f'<li{cls}><span class="k"><b>{FAN_DATES[f["id"]]}</b>{mmss(f["seconds"])}</span>'
            f'<span class="bar" style="width:{w:.1f}%"></span><span class="v">{f["cutsPerMin"]:.0f}</span></li>')
    lo, hi = d["rough"]["range"]
    rows.append(f'<li class="sep" aria-hidden="true">비교: 방송 구간만 골라 둔 러프 컷 {d["rough"]["n"]}편</li>')
    rows.append(
        f'<li class="rough"><span class="k"><b>러프 컷</b>{d["rough"]["n"]}편 범위</span>'
        f'<span class="bar" style="width:{hi / top * 100:.1f}%"></span><span class="v">{lo:.0f}~{hi:.0f}</span></li>')
    return (
        '<div class="cuts-axis" aria-hidden="true"><span></span><span><span>0</span><span>50</span>'
        '<span>100</span></span><span>회/분</span></div>\n'
        '<ul class="cuts" aria-label="작품별 1분당 컷 수">' + "".join(rows) + '</ul>\n'
        '<figcaption class="figs-cap">1분당 컷 수. 노란 막대는 위 타임라인의 작품입니다. '
        '<span class="ev ev-m">측정</span></figcaption>')


def render_ctr(d):
    vals = d["ctr"]["values"]
    top = d["ctr"]["top4"]
    W, H, x0, x1, xmax = 640, 190, 22, 618, 16.0
    cy, r = 96, 4.5
    X = lambda v: x0 + (x1 - x0) * min(v, xmax) / xmax
    placed, dots = [], []
    top_ctr = [t["ctr"] for t in top]
    for v in sorted(vals):
        x = X(v)
        for k in range(0, 40):
            off = ((k + 1) // 2) * (r * 2 + 1) * (1 if k % 2 else -1)
            y = cy + off
            if all((x - px) ** 2 + (y - py) ** 2 >= (r * 2 + 0.6) ** 2 for px, py in placed):
                break
        placed.append((x, y))
        hl = v in top_ctr
        fill = "#FFD83A" if hl else "#8E9199"
        dots.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r + (1 if hl else 0)}" fill="{fill}" '
                    f'stroke="#1A1B1F" stroke-width="1.5"><title>노출 클릭률 {v}%</title></circle>')
    band = (f'<rect x="{X(2):.1f}" y="44" width="{X(10) - X(2):.1f}" height="104" fill="#2C2E34"/>'
            '')
    ticks = "".join(
        f'<line x1="{X(t):.1f}" x2="{X(t):.1f}" y1="150" y2="156" stroke="#5A5D66"/>'
        f'<text x="{X(t):.1f}" y="172" text-anchor="middle">{t}%</text>' for t in range(0, 17, 2))
    # Direct labels only for two dots (selective labelling): #1 by views and the highest CTR.
    labels = []
    best = max(top, key=lambda t: t["ctr"])
    for t, name in ((top[0], "조회 1위"), (best, "최고")):
        x = X(t["ctr"])
        y_dot = next(py for (px, py), v in zip(placed, sorted(vals)) if v == t["ctr"])
        labels.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="30" y2="{y_dot - r - 2:.1f}" stroke="#FFD83A" stroke-width="1"/>')
        # both labels end at their own leader line, so they never run into each other
        labels.append(f'<text class="lbl" x="{x + 4:.1f}" y="22" text-anchor="end">{name} {t["ctr"]}%</text>')
    svg = (f'<svg viewBox="0 -8 {W} {H + 16}" role="img" aria-labelledby="ctr-t ctr-d">'
           f'<g>{band}</g><line x1="{x0}" x2="{x1}" y1="150" y2="150" stroke="#5A5D66"/>'
           f'<g class="axis">{ticks}</g><g>{"".join(dots)}</g><g>{"".join(labels)}</g></svg>')
    t1 = top[0]
    imp = f"{t1['impressions'] / 10000:.0f}만"
    desc = (f"롱폼 {len(vals)}편의 노출 클릭률 분포. 최저 {min(vals)}%, 최고 {max(vals)}%. "
            f"조회 상위 4편은 {', '.join(str(t['ctr']) + '%' for t in top)}. "
            f"YouTube 도움말에 따르면 채널과 영상의 절반이 2~10% 범위에 속합니다.")
    return (
        '<figure class="ctr">'
        '<h3 id="ctr-t">썸네일·제목은 직접: 롱폼 노출 클릭률</h3>'
        f'<p class="k">점 하나가 영상 하나(노출 1만 회 이상 롱폼 {len(vals)}편), 노란 점은 조회 상위 4편. 회색 띠는 YouTube 도움말 기준 채널·영상 절반이 속하는 2~10%. '
        f'조회 1위 영상은 노출 {imp} 회에 클릭률 {t1["ctr"]}%였습니다. <span class="ev ev-m">측정</span></p>'
        f'<p class="sr" id="ctr-d">{html.escape(desc)}</p>{svg}</figure>')


def subset_fonts(src_dir, pages):
    from fontTools import subset
    text = "".join(p.read_text(encoding="utf-8") for p in pages)
    text += (SRC / "assets/js/routing-demo.js").read_text(encoding="utf-8")
    text += pathlib.Path(__file__).read_text(encoding="utf-8")  # strings of generated fragments
    plain = re.sub(r"<[^>]+>", " ", text)
    chars = set(html.unescape(plain)) | set(" 0123456789%.,~+-−→✓✕?·()‘’“”'\"")
    jamak = "".join(re.findall(r'class="jamak">(.*?)</', text, re.S))
    jamak_chars = set(re.sub(r"<[^>]+>", "", jamak)) | set(" ()1")
    out = SRC / "assets/fonts"
    out.mkdir(parents=True, exist_ok=True)
    jobs = [("IBMPlexSansKR-Regular.ttf", "plex-400.woff2", chars),
            ("IBMPlexSansKR-SemiBold.ttf", "plex-600.woff2", chars),
            ("IBMPlexSansKR-Bold.ttf", "plex-700.woff2", chars),
            ("BlackHanSans-Regular.ttf", "blackhan.woff2", jamak_chars)]
    for ttf, woff, cs in jobs:
        opts = subset.Options()
        opts.flavor = "woff2"
        opts.layout_features = ["*"]
        f = subset.load_font(str(pathlib.Path(src_dir) / ttf), opts)
        s = subset.Subsetter(opts)
        s.populate(text="".join(sorted(cs)))
        s.subset(f)
        subset.save_font(f, str(out / woff), opts)
        print(f"  font {woff}: {len(cs)} glyphs, {(out / woff).stat().st_size // 1024} KB")


def check(out):
    bad = []
    for page in out.rglob("*.html"):
        s = page.read_text(encoding="utf-8")
        if "<!--@" in s or "{{" in s:
            bad.append(f"{page}: leftover build marker")
        for ref in re.findall(r'(?:href|src)="([^"#:]+)(?:#[^"]*)?"', s):
            if ref.startswith("/"):
                continue  # 404 page absolute links, checked live
            target = (page.parent / ref).resolve()
            if target.is_dir():
                target = target / "index.html"
            if not target.exists():
                bad.append(f"{page.relative_to(out)}: missing {ref}")
        for frag in re.findall(r'href="#([^"]+)"', s):
            if f'id="{frag}"' not in s:
                bad.append(f"{page.relative_to(out)}: missing anchor #{frag}")
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="/portfolio/")
    ap.add_argument("--fonts", help="folder with full TTF sources to subset")
    a = ap.parse_args()

    pages = list(SRC.rglob("*.html"))
    if a.fonts:
        subset_fonts(a.fonts, pages)

    OUT.mkdir(exist_ok=True)
    for child in OUT.iterdir():  # empty, but keep the folder (a preview server may hold it)
        shutil.rmtree(child) if child.is_dir() else child.unlink()
    shutil.copytree(SRC, OUT, ignore=shutil.ignore_patterns("data"), dirs_exist_ok=True)
    (OUT / ".nojekyll").write_text("", encoding="utf-8")

    data = json.loads((SRC / "assets/data/edits.json").read_text(encoding="utf-8"))
    c = OUT / "content/index.html"
    s = c.read_text(encoding="utf-8")
    s = s.replace("<!--@cuts-->", render_cuts(data)).replace("<!--@ctr-->", render_ctr(data))
    c.write_text(s, encoding="utf-8")

    nf = OUT / "404.html"
    nf.write_text(nf.read_text(encoding="utf-8").replace("{{BASE}}", a.base), encoding="utf-8")

    problems = check(OUT)
    for p in problems:
        print("  !!", p)
    size = sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file())
    print(f"built docs/ ({size // 1024} KB total), base={a.base}, problems={len(problems)}")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
