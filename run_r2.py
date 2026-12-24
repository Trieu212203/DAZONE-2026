"""Vòng 2 (ZaloPay): dựng lại toàn bộ bảng số, báo cáo, dashboard và slide.

    python run_r2.py              # tất cả, ghi vào docs/r2/
    python run_r2.py --no-slides  # bỏ slide (không cần Node và Playwright)
"""
import argparse

from r2 import analysis, dashboard, data, pptx_export, report, slides

OUT = data.ROOT / "docs" / "r2"
BUILD = data.ROOT / "outputs" / "r2"   # file trung gian, không commit


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-slides", action="store_true")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    BUILD.mkdir(parents=True, exist_ok=True)

    r = analysis.run()
    for name, d in r["tables"].items():
        d.to_csv(OUT / f"{name}.csv")
    (OUT / "report.md").write_text(report.build(r), encoding="utf-8")
    dashboard.write(r["npu"], r["tables"]["campaigns"], r["bench"], OUT / "dashboard.html")
    if not args.no_slides:
        slides.render("shot", OUT / "dashboard.html", BUILD / "dashboard.png")
        made = slides.build(r, BUILD / "deck", "dashboard.png")
        (BUILD / "slides.html").write_text(slides.to_html(made), encoding="utf-8")
        slides.render("pdf", BUILD / "slides.html", OUT / "slides.pdf")
        slides.render("layout", BUILD / "slides.html", BUILD / "layout.json")
        pptx_export.build(BUILD / "layout.json", BUILD, OUT / "slides.pptx", slides.TITLE)
        print(f"{len(made)} slide")
    print(r["tables"]["actions"].round(3).to_string())
    print(f"Đã ghi vào {OUT}")


if __name__ == "__main__":
    main()
