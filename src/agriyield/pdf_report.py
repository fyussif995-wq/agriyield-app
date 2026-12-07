"""One-page PDF advisory in English or Twi."""
import io
from datetime import date
import matplotlib
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

from . import i18n

_FONT_DIR = Path(matplotlib.get_data_path()) / "fonts" / "ttf"        # DejaVu Sans ships with matplotlib and has the letters ɛ and ɔ
_registered = False


def _fonts():
    global _registered
    if not _registered:
        pdfmetrics.registerFont(TTFont("DejaVu", str(_FONT_DIR / "DejaVuSans.ttf")))
        pdfmetrics.registerFont(TTFont("DejaVu-Bold", str(_FONT_DIR / "DejaVuSans-Bold.ttf")))
        pdfmetrics.registerFont(TTFont("DejaVu-Oblique", str(_FONT_DIR / "DejaVuSans-Oblique.ttf")))
        _registered = True


def build_pdf(payload: dict, advice: dict, lang: str = "en") -> bytes:
    _fonts()
    L = i18n.PDF[lang]
    base = getSampleStyleSheet()
    st = {"Title": ParagraphStyle("T", parent=base["Title"], fontName="DejaVu-Bold"),
          "H": ParagraphStyle("H", parent=base["Heading2"], fontName="DejaVu-Bold"),
          "N": ParagraphStyle("N", parent=base["Normal"], fontName="DejaVu", fontSize=10, leading=14),
          "I": ParagraphStyle("I", parent=base["Italic"], fontName="DejaVu-Oblique", fontSize=9)}
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=1.8 * cm, title="AgriYield advisory")
    i = payload["inputs"]

    def table(rows, widths, header=True):
        t = Table(rows, colWidths=widths)
        style = [("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("FONTNAME", (0, 0), (-1, -1), "DejaVu"), ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                 ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]
        if header:
            style += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1B5E20")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("FONTNAME", (0, 0), (-1, 0), "DejaVu-Bold")]
        t.setStyle(TableStyle(style)); return t

    crop = i18n.CROP_TW.get(i["crop"], i["crop"]).capitalize() if lang == "tw" else i["crop"]
    el = [Paragraph(L["title"], st["Title"]), Paragraph(f"{L['date']}: {date.today():%d-%m-%Y}", st["N"]), Spacer(1, 10),
          Paragraph(L["inputs"], st["H"]),
          table([L["cols"], [crop, f"{i['rainfall_mm']:.0f}", f"{i['temperature_celsius']:.1f}", L["yes"] if i["fertilizer_used"] else L["no"],
                             L["yes"] if i["irrigation_used"] else L["no"]]], [3.4 * cm] * 5),
          Spacer(1, 10), Paragraph(L["prediction"], st["H"]),
          table([[L["expected"], f"{payload['expected']} {L['unit']}"], [L["range"].format(p=payload["interval_level"]), f"{payload['low']} - {payload['high']} {L['unit']}"],
                 [L["low"].format(t=payload["low_yield_threshold"]), f"{payload['p_low_pct']}%"], [L["risk"], i18n.risk_text(lang, payload["risk"])]],
                [8 * cm, 6 * cm], header=False),
          Spacer(1, 10), Paragraph(L["drivers"], st["H"]),
          table([[L["factor"], L["effect"]]] + [[i18n.driver_label(lang, d), f"{d['shap']:+.2f}"] for d in payload["drivers"]], [8 * cm, 6 * cm]),
          Spacer(1, 10), Paragraph(L["whatif"], st["H"]),
          table([L["scen_cols"]] + [[i18n.scenario_name(lang, s["name"]), f"{s['expected']:.2f}", f"{s['delta']:+.2f}"] for s in payload["scenarios"]], [7.5 * cm, 4.5 * cm, 2.5 * cm]),
          Spacer(1, 10), Paragraph(L["advice"] + (L["ai"] if advice["source"] == "llm" else ""), st["H"])]
    for para in advice["text"].split("\n\n"):
        el.append(Paragraph(para.replace("\n", "<br/>"), st["N"])); el.append(Spacer(1, 4))
    el += [Spacer(1, 8), Paragraph(L["note"], st["I"])]
    doc.build(el)
    return buf.getvalue()
