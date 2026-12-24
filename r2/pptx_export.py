"""Dựng slides.pptx từ bố cục HTML: chữ, bảng và hình đều là đối tượng PowerPoint sửa được."""
import json
from pathlib import Path

FONT = "Arial"   # có sẵn trên mọi máy và đủ dấu tiếng Việt; hẹp hơn font gốc nên không tràn ô


def build(layout, folder, out, title):
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
    from pptx.oxml.ns import qn
    from pptx.util import Emu, Pt

    px = lambda v: Emu(round(v * 6350))             # 1920 px = 13,333 inch
    rgb = lambda h: RGBColor.from_string(h.upper())
    align = {"right": PP_ALIGN.RIGHT, "center": PP_ALIGN.CENTER}

    def fill_text(tf, t, spacing=True):
        for side in ("left", "right", "top", "bottom"):
            setattr(tf, f"margin_{side}", 0)
        para = tf.paragraphs[0]
        paras = [para]
        for r in t["runs"]:
            if r.get("br"):
                para = tf.add_paragraph()
                paras.append(para)
                continue
            run = para.add_run()
            run.text = r["text"]
            run.font.name, run.font.size, run.font.bold = FONT, Pt(t["size"] / 2), r["bold"]
            run.font.color.rgb = rgb(r["color"])
        for para in paras:
            para.alignment = align.get(t["align"], PP_ALIGN.LEFT)
            if spacing and t["lines"] > 1:
                para.line_spacing = Pt(t["size"] * t["line"] / 2)

    def shape(slide, kind, box, fill):
        s = slide.shapes.add_shape(kind, *map(px, box))
        s.fill.solid()
        s.fill.fore_color.rgb = rgb(fill)
        s.line.fill.background()
        s._element.remove(s._element.find(qn("p:style")))   # bỏ bóng đổ mặc định
        return s

    def table(slide, it):
        rows = it["rows"]
        x, y, w, h = it["box"]
        frame = slide.shapes.add_table(len(rows), len(rows[0]["cells"]), px(x), px(y), px(w), px(h))
        tb = frame.table
        style = tb._tbl.tblPr.find(qn("a:tableStyleId"))
        style.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"   # không kiểu, không lưới
        tb.first_row, tb.horz_banding = True, False
        for j, c in enumerate(rows[0]["cells"]):
            tb.columns[j].width = px(c["w"])
        for i, r in enumerate(rows):
            tb.rows[i].height = px(r["h"])
            for j, c in enumerate(r["cells"]):
                cell = tb.cell(i, j)
                fill_text(cell.text_frame, c, spacing=False)
                cell.margin_left = cell.margin_right = px(c["pad"])
                cell.margin_top = cell.margin_bottom = 0
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                pr = cell._tc.get_or_add_tcPr()
                line = pr.makeelement(qn("a:lnB"), {"w": "19050" if r["head"] else "6350"})
                solid = line.makeelement(qn("a:solidFill"), {})
                solid.append(solid.makeelement(qn("a:srgbClr"), {"val": c["rule"].upper()}))
                line.append(solid)
                pr.append(line)   # viền phải đứng trước màu nền trong tcPr
                if c["fill"]:
                    cell.fill.solid()
                    cell.fill.fore_color.rgb = rgb(c["fill"])

    prs = Presentation()
    prs.slide_width, prs.slide_height = px(1920), px(1080)
    prs.core_properties.title, prs.core_properties.author = title, "DATAISM"
    only_title = prs.slide_layouts[5]
    for page in json.loads(Path(layout).read_text(encoding="utf-8")):
        slide = prs.slides.add_slide(only_title)
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = rgb(page["bg"])
        for it in page["items"]:
            x, y, w, h = it["box"]
            if it["kind"] == "image":
                pic = slide.shapes.add_picture(str(Path(folder) / it["src"]), px(x), px(y), px(w), px(h))
                pic.line.color.rgb, pic.line.width = rgb("A8CBFF"), Pt(1)
                pic._element.nvPicPr.cNvPr.set("descr", it["alt"])
            elif it["kind"] == "table":
                table(slide, it)
            elif it["kind"] in ("rect", "dot"):
                shape(slide, MSO_SHAPE.OVAL if it["kind"] == "dot" else MSO_SHAPE.RECTANGLE, it["box"], it["fill"])
            else:
                if it["title"]:
                    s = slide.shapes.title          # tiêu đề thật, để có mục lục và trình đọc màn hình
                    s.left, s.top, s.width, s.height = map(px, it["box"])
                    slide.shapes._spTree.append(s._element)
                else:
                    s = slide.shapes.add_textbox(*map(px, it["box"]))
                s.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE if it["lines"] == 1 else MSO_ANCHOR.TOP
                s.text_frame.word_wrap = True   # tắt đi thì chữ một dòng bị canh giữa ô
                if it["lines"] == 1 and it["align"] not in align:
                    s.width = px(w * 1.03 + 12)
                fill_text(s.text_frame, it)
        slide.notes_slide.notes_text_frame.text = page["notes"]
    prs.save(out)
