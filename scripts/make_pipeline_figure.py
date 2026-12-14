"""Draw docs/figures/fig7_pipeline_flowchart.png: the data pipeline as a cross-functional
(swim-lane) flowchart, used as Figure 5.1 of the report.

Run from the project root:  python scripts/make_pipeline_figure.py   (needs matplotlib)
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon

import config as C

OUT = C.DOCS_DIR / "figures" / "fig7_pipeline_flowchart.png"

LANES = [
    ("GitHub dataset\n(sdgedfegw)", 0),
    ("Pipeline\n(01–05)", 1),
    ("Data files", 2),
    ("Verification", 3),
    ("Dashboard\n(browser)", 4),
]
LANE_H = 1.0
WIDTH = 16.0
LABEL_W = 1.6


def lane_y(i: int) -> float:
    return (len(LANES) - 1 - i) * LANE_H + LANE_H / 2


def box(ax, x, lane, text, kind="process", w=1.7, h=0.52):
    y = lane_y(lane)
    if kind == "decision":
        pts = [(x, y + h / 2 + 0.06), (x + w / 2, y), (x, y - h / 2 - 0.06), (x - w / 2, y)]
        ax.add_patch(Polygon(pts, closed=True, fc="white", ec="black", lw=0.8))
    elif kind == "data":
        ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="square,pad=0",
                                    fc="#ececec", ec="black", lw=0.8))
    elif kind == "terminal":
        ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0,rounding_size=0.25",
                                    fc="white", ec="black", lw=0.8))
    else:
        ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="square,pad=0",
                                    fc="white", ec="black", lw=0.8))
    ax.text(x, y, text, ha="center", va="center", fontsize=6.2, family="DejaVu Sans")
    return x, y, w, h


def arrow(ax, a, b, label=None, via=None):
    (x1, y1), (x2, y2) = a, b
    pts = [(x1, y1)] + (via or []) + [(x2, y2)]
    for (p, q) in zip(pts[:-2], pts[1:-1]):
        ax.plot([p[0], q[0]], [p[1], q[1]], color="black", lw=0.7)
    ax.annotate("", xy=pts[-1], xytext=pts[-2],
                arrowprops=dict(arrowstyle="-|>", lw=0.7, color="black", shrinkA=0, shrinkB=0))
    if label:
        mx, my = pts[-2]
        ax.text(mx + 0.05, my + 0.06, label, fontsize=5.5, family="DejaVu Sans")


def main() -> None:
    fig, ax = plt.subplots(figsize=(11, 4.4), dpi=220)
    total_h = len(LANES) * LANE_H
    for name, i in LANES:
        y0 = (len(LANES) - 1 - i) * LANE_H
        ax.add_patch(plt.Rectangle((0, y0), LABEL_W, LANE_H, fc="#e7e6e6", ec="black", lw=0.8))
        ax.add_patch(plt.Rectangle((LABEL_W, y0), WIDTH - LABEL_W, LANE_H, fc="white", ec="black", lw=0.8))
        ax.text(LABEL_W / 2, y0 + LANE_H / 2, name, ha="center", va="center", fontsize=6.8,
                weight="bold", family="DejaVu Sans")

    src = box(ax, 2.6, 0, "Three CSV files\n2024, 2025, 2026\n(Git LFS, MIT)", "data")
    dl = box(ax, 2.6, 1, "01_collect_data\ndownload files")
    sha = box(ax, 4.4, 1, "SHA-256\nmatches?", "decision", w=1.2)
    raw = box(ax, 4.4, 2, "data/raw/\n(git-ignored, has SBD)", "data", w=1.7)
    insp = box(ax, 6.6, 1, "02_inspect_raw\nprofile columns")
    insp_out = box(ax, 6.6, 2, "docs/data_inspection\n_summary.md", "data", w=1.75)
    clean = box(ax, 8.9, 1, "03_clean_merge\nblank ≠ 0, 63 → 34,\naggregate", h=0.62)
    clean_out = box(ax, 8.9, 2, "data/clean/\ncleaning_log.json", "data", w=1.75)
    stats = box(ax, 11.2, 1, "04_process_stats\nrobustness,\ncorrelations", h=0.62)
    proc = box(ax, 11.2, 2, "data/processed/\nsummary, hist, choices", "data", w=1.9)
    exp = box(ax, 13.6, 1, "05_export_dashboard\ncopy compact JSON", w=1.9)
    dash = box(ax, 13.6, 2, "data/dashboard/\nabout 4 MB JSON", "data", w=1.8)
    ver = box(ax, 13.6, 3, "verify.py: sums, ranges,\n63 → 34 re-merge, privacy", w=2.3)
    ok = box(ax, 11.2, 3, "0 FAIL?", "decision", w=1.1)
    fix = box(ax, 8.9, 3, "Fix the step,\nrerun 03–05", w=1.5)
    pub = box(ax, 2.6, 4, "GitHub Actions\npublishes Pages", w=1.7)
    user = box(ax, 4.9, 4, "User opens\nthe link", "terminal", w=1.6)
    load = box(ax, 7.2, 4, "Load JSON, restore\nview from the URL", w=1.9)
    draw = box(ax, 9.5, 4, "Draw six linked views\nand key findings", w=1.9)
    act = box(ax, 11.8, 4, "Click, hover,\nbrush?", "decision", w=1.2)
    upd = box(ax, 14.1, 4, "Update shared state,\nURL and all views", w=1.9)

    y = lambda b: b[1]
    top = lambda b: (b[0], b[1] + b[3] / 2)
    bot = lambda b: (b[0], b[1] - b[3] / 2)
    right = lambda b: (b[0] + b[2] / 2, b[1])
    left = lambda b: (b[0] - b[2] / 2, b[1])

    arrow(ax, bot(src), top(dl))
    arrow(ax, right(dl), left(sha))
    arrow(ax, bot(sha), top(raw), "yes")
    ax.text(sha[0] + 0.08, sha[1] + 0.33, "no: stop, download again", fontsize=5.5, family="DejaVu Sans")
    arrow(ax, right(raw), left(insp), via=[(5.48, y(raw)), (5.48, y(insp))])
    arrow(ax, bot(insp), top(insp_out))
    arrow(ax, right(insp), left(clean))
    arrow(ax, bot(clean), top(clean_out))
    arrow(ax, right(clean), left(stats))
    arrow(ax, bot(stats), top(proc))
    arrow(ax, right(stats), left(exp))
    arrow(ax, bot(exp), top(dash))
    arrow(ax, bot(dash), top(ver))
    arrow(ax, left(ver), right(ok))
    arrow(ax, left(ok), right(fix), "no")
    line_y = y(pub) + 0.4
    arrow(ax, bot(ok), top(pub), via=[(ok[0], line_y), (pub[0], line_y)])
    ax.text(ok[0] + 0.08, y(ok) - 0.42, "yes: push to main", fontsize=5.5, family="DejaVu Sans")
    arrow(ax, right(pub), left(user))
    arrow(ax, right(user), left(load))
    arrow(ax, right(load), left(draw))
    arrow(ax, right(draw), left(act))
    arrow(ax, right(act), left(upd), "yes")
    arrow(ax, bot(upd), bot(act), via=[(upd[0], y(upd) - 0.42), (act[0], y(upd) - 0.42)])

    ax.set_xlim(0, WIDTH)
    ax.set_ylim(0, total_h)
    ax.set_aspect("auto")
    ax.axis("off")
    ax.set_title("THPT exam dashboard: data pipeline, cross-functional flowchart", fontsize=8.5,
                 weight="bold", family="DejaVu Sans")
    fig.tight_layout()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, facecolor="white")
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
