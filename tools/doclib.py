"""
Layout helpers for the Sparsh application package: fonts, page templates, tables,
diagrams and a small Markdown-to-PDF converter. Used by tools/build_package.py.
"""
import html
import os
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.pagesizes import A4, landscape  # noqa: E402
from reportlab.lib.styles import ParagraphStyle  # noqa: E402
from reportlab.lib.units import mm  # noqa: E402
from reportlab.lib.utils import ImageReader  # noqa: E402
from reportlab.pdfbase import pdfmetrics  # noqa: E402
from reportlab.pdfbase.ttfonts import TTFont  # noqa: E402
from reportlab.platypus import (BaseDocTemplate, Frame, Image, NextPageTemplate,  # noqa: E402
                                PageBreak, PageTemplate, Paragraph, Spacer, Table,
                                TableStyle)
from reportlab.platypus.flowables import HRFlowable  # noqa: E402

BLUE = colors.HexColor("#214073")
ORANGE = colors.HexColor("#EB801F")
GREY = colors.HexColor("#5A5A5A")
LIGHT = colors.HexColor("#EEF2F8")
LINE = colors.HexColor("#C9D3E3")
CREAM = colors.HexColor("#F7F3EA")
WARN = colors.HexColor("#FFF4E5")
SLIDE = (960, 540)                      # 16:9 slide, points


def register_fonts(font_dir):
    for name, fn in (("Nunito", "Nunito-Regular.ttf"), ("Nunito-Bold", "Nunito-Bold.ttf"),
                     ("Nunito-XBold", "Nunito-ExtraBold.ttf")):
        path = os.path.join(font_dir, fn)
        pdfmetrics.registerFont(TTFont(name, path))
        font_manager.fontManager.addfont(path)
    pdfmetrics.registerFontFamily("Nunito", normal="Nunito", bold="Nunito-Bold",
                                  italic="Nunito", boldItalic="Nunito-Bold")
    plt.rcParams["font.family"] = ["Nunito", "DejaVu Sans"]


def make_styles(k=1.0):
    S = {}
    S["title"] = ParagraphStyle("title", fontName="Nunito-XBold", fontSize=24 * k,
                                leading=29 * k, textColor=BLUE, spaceAfter=8)
    S["h1"] = ParagraphStyle("h1", fontName="Nunito-XBold", fontSize=15 * k, leading=19 * k,
                             textColor=BLUE, spaceBefore=10, spaceAfter=5, keepWithNext=1)
    S["h2"] = ParagraphStyle("h2", fontName="Nunito-Bold", fontSize=11.5 * k, leading=15 * k,
                             spaceBefore=7, spaceAfter=3, keepWithNext=1)
    S["body"] = ParagraphStyle("body", fontName="Nunito", fontSize=9.7 * k, leading=13.6 * k,
                               spaceAfter=5)
    S["small"] = ParagraphStyle("small", parent=S["body"], fontSize=8.2 * k, leading=11 * k,
                                textColor=GREY)
    S["bullet"] = ParagraphStyle("bullet", parent=S["body"], leftIndent=13, bulletIndent=3,
                                 spaceAfter=2.5)
    S["bullet2"] = ParagraphStyle("bullet2", parent=S["bullet"], leftIndent=26, bulletIndent=15)
    S["cell"] = ParagraphStyle("cell", fontName="Nunito", fontSize=8.3 * k, leading=10.6 * k)
    S["cellh"] = ParagraphStyle("cellh", parent=S["cell"], fontName="Nunito-Bold",
                                textColor=colors.white)
    S["note"] = ParagraphStyle("note", parent=S["body"], fontSize=9.2 * k, leading=12.8 * k,
                               spaceAfter=0)
    S["mono"] = ParagraphStyle("mono", fontName="Courier", fontSize=6.4, leading=7.7)
    S["caption"] = ParagraphStyle("caption", parent=S["small"], spaceBefore=2, spaceAfter=8)
    return S


# --------------------------------------------------------------- documents
class Doc:
    """A4 report (or 16:9 slides) with a branded cover page."""

    def __init__(self, path, number, title, subtitle, meta, kind="report"):
        self.path, self.number, self.title, self.subtitle, self.meta = path, number, title, subtitle, meta
        self.kind = kind
        if kind == "slides":
            self.size = SLIDE
            self.margins = (52, 34, 46, 30)          # left, right, top, bottom
        elif kind == "landscape":
            self.size = landscape(A4)
            self.margins = (16 * mm, 16 * mm, 20 * mm, 16 * mm)
        else:
            self.size = A4
            self.margins = (18 * mm, 18 * mm, 21 * mm, 17 * mm)
        W, H = self.size
        left, right, top, bottom = self.margins
        self.width = W - left - right
        self.height = H - top - bottom

    # cover -------------------------------------------------------------
    def _braille(self, c, x, y, word, pat, s=5.2, r=1.45, cell=13.5, color=BLUE):
        c.setFillColor(color)
        for i, ch in enumerate(word):
            for d in pat[ch]:
                n = int(d)
                col, row = (0 if n <= 3 else 1), (n - 1) % 3
                c.circle(x + i * cell + col * s, y - row * s, r, stroke=0, fill=1)

    def _cover(self, c, d):
        W, H = self.size
        c.saveState()
        c.setFillColor(CREAM)
        c.rect(0, H * 0.42, W, H * 0.58, stroke=0, fill=1)
        c.setFillColor(ORANGE)
        c.rect(0, H * 0.42 - 4, W, 4, stroke=0, fill=1)
        big = 66 if self.kind != "slides" else 72
        x0 = self.margins[0]
        c.setFillColor(BLUE)
        c.setFont("Nunito-XBold", big)
        c.drawString(x0, H * 0.78, "Sparsh")
        self._braille(c, x0 + 4, H * 0.78 - 22, "sparsh", self.meta["pat"])
        c.setFillColor(GREY)
        c.setFont("Nunito", 12)
        c.drawString(x0, H * 0.78 - 52, "A talking Braille practice board for blind and low-vision children")
        c.setFillColor(ORANGE)
        c.setFont("Nunito-XBold", 15)
        c.drawString(x0, H * 0.42 + 40, self.number)
        c.setFillColor(BLUE)
        c.setFont("Nunito-XBold", 26 if self.kind != "slides" else 30)
        c.drawString(x0, H * 0.42 + 12, self.title)
        c.setFillColor(colors.black)
        c.setFont("Nunito", 11.5)
        y = H * 0.42 - 32
        for line in self.subtitle.split("\n"):
            c.drawString(x0, y, line)
            y -= 16
        c.setFont("Nunito", 9.5)
        c.setFillColor(GREY)
        y = self.margins[3] + 40
        for line in (f"Version {self.meta['version']}  ·  {self.meta['date']}",
                     f"Prepared by {self.meta['author']}  ·  {self.meta['email']}",
                     self.meta["repo"], self.meta["status"]):
            c.drawString(x0, y, line)
            y -= 13
        c.restoreState()

    # running pages -------------------------------------------------------
    def _page(self, c, d):
        W, H = self.size
        left, right, top, bottom = self.margins
        c.saveState()
        if self.kind == "slides":
            c.setFillColor(BLUE)
            c.rect(0, 0, 14, H, stroke=0, fill=1)
            c.setFillColor(ORANGE)
            c.rect(14, 0, 3, H, stroke=0, fill=1)
            c.setFont("Nunito-XBold", 12)
            c.setFillColor(BLUE)
            c.drawRightString(W - right, H - 26, "Sparsh")
            c.setFont("Nunito", 8.5)
            c.setFillColor(GREY)
            c.drawString(left, 14, f"Sparsh  ·  {self.meta['version']}  ·  {self.meta['date']}")
            c.drawRightString(W - right, 14, str(d.page))
        else:
            c.setFont("Nunito-XBold", 9)
            c.setFillColor(BLUE)
            c.drawString(left, H - 12 * mm, "Sparsh")
            c.setFont("Nunito", 8.5)
            c.setFillColor(GREY)
            c.drawString(left + 36, H - 12 * mm, f"·  {self.number}  {self.title}")
            c.drawRightString(W - right, H - 12 * mm, f"Version {self.meta['version']}  ·  {self.meta['date']}")
            c.setStrokeColor(LINE)
            c.setLineWidth(0.6)
            c.line(left, H - 13.8 * mm, W - right, H - 13.8 * mm)
            c.drawString(left, 9 * mm, self.meta["repo"])
            c.drawRightString(W - right, 9 * mm, f"Page {d.page}")
        c.restoreState()

    def build(self, story):
        W, H = self.size
        left, right, top, bottom = self.margins
        frame = Frame(left, bottom, self.width, self.height, id="f", leftPadding=0, rightPadding=0,
                      topPadding=0, bottomPadding=0)
        doc = BaseDocTemplate(self.path, pagesize=self.size, title=f"Sparsh - {self.title}",
                              author=self.meta["author"], subject=self.subtitle.replace("\n", " "))
        doc.addPageTemplates([PageTemplate("cover", frames=[frame], onPage=self._cover),
                              PageTemplate("body", frames=[frame], onPage=self._page)])
        doc.build([Spacer(1, 1), NextPageTemplate("body"), PageBreak()] + story)


# --------------------------------------------------------------- blocks
class Blocks:
    def __init__(self, S, width):
        self.S, self.width = S, width

    def p(self, t, st="body"):
        return Paragraph(t, self.S[st])

    def h1(self, t):
        return Paragraph(t, self.S["h1"])

    def h2(self, t):
        return Paragraph(t, self.S["h2"])

    def bullets(self, items, st="bullet"):
        out = []
        for it in items:
            if isinstance(it, (list, tuple)):
                out += self.bullets(it, "bullet2")
            else:
                out.append(Paragraph(it, self.S[st], bulletText="•"))
        return out

    def numbered(self, items):
        return [Paragraph(t, self.S["bullet"], bulletText=f"{i}.") for i, t in enumerate(items, 1)]

    def table(self, rows, widths=None, header=True, k=1.0, zebra=True):
        n = len(rows[0])
        widths = widths or [self.width / n] * n
        tot = sum(widths)
        widths = [w * self.width / tot for w in widths]
        data = []
        for i, row in enumerate(rows):
            st = self.S["cellh"] if (header and i == 0) else self.S["cell"]
            data.append([Paragraph(str(c), st) if not hasattr(c, "wrap") else c for c in row])
        t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
        style = [("GRID", (0, 0), (-1, -1), 0.4, LINE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                 ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                 ("TOPPADDING", (0, 0), (-1, -1), 2.6), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.8)]
        if header:
            style.append(("BACKGROUND", (0, 0), (-1, 0), BLUE))
        if zebra:
            style.append(("ROWBACKGROUNDS", (0, 1 if header else 0), (-1, -1), [colors.white, LIGHT]))
        t.setStyle(TableStyle(style))
        return t

    def img(self, path, width=None, max_h=None):
        w, h = ImageReader(path).getSize()
        W = width or self.width
        H = W * h / w
        if max_h and H > max_h:
            H = max_h
            W = H * w / h
        return Image(path, width=W, height=H)

    def note(self, text, color=LIGHT):
        t = Table([[Paragraph(text, self.S["note"])]], colWidths=[self.width])
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), color),
                               ("BOX", (0, 0), (-1, -1), 0.6, LINE),
                               ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                               ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
        return t

    def rule(self):
        return HRFlowable(width="100%", color=LINE, thickness=0.6, spaceBefore=4, spaceAfter=6)

    def sp(self, h=6):
        return Spacer(1, h)

    def caption(self, t):
        return Paragraph(t, self.S["caption"])


# --------------------------------------------------------------- markdown
def md_inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{m.group(2)}" color="#1F5FAD">{m.group(1)}</a>', t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", t)
    t = re.sub(r"`([^`]+)`", r'<font face="Courier">\1</font>', t)
    return t


def md_story(text, B):
    S, story, para = B.S, [], []
    lines = text.split("\n")

    def flush():
        if para:
            story.append(Paragraph(md_inline(" ".join(para)), S["body"]))
            para.clear()

    i = 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
                    rows.append([md_inline(c) for c in cells])
                i += 1
            story.append(B.table(rows))
            story.append(B.sp(6))
            continue
        m = re.match(r"^(#{1,4}) (.*)", ln)
        if m:
            flush()
            level = len(m.group(1))
            story.append(Paragraph(md_inline(m.group(2)), S["title" if level == 1 else "h1" if level == 2 else "h2"]))
            i += 1
            continue
        m = re.match(r"^(\s*)([-*]|\d+\.) (.*)", ln)
        if m:
            flush()
            ind = len(m.group(1))
            text_ = m.group(3)
            j = i + 1
            while (j < len(lines) and lines[j].strip() and lines[j].startswith(" " * (ind + 2))
                   and not re.match(r"^\s*([-*]|\d+\.) ", lines[j])):
                text_ += " " + lines[j].strip()
                j += 1
            bt = "•" if m.group(2) in "-*" else m.group(2)
            story.append(Paragraph(md_inline(text_), S["bullet2" if ind else "bullet"], bulletText=bt))
            i = j
            continue
        if ln.strip() == "---":
            flush()
            story.append(B.rule())
        elif not ln.strip():
            flush()
        else:
            para.append(ln.strip())
        i += 1
    flush()
    return story


# --------------------------------------------------------------- diagrams
def _box(ax, x, y, w, h, title, sub="", fc="#EEF2F8", ec="#214073", fs=10.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                                fc=fc, ec=ec, lw=1.4))
    ax.text(x + w / 2, y + h / 2 + (0.15 if sub else 0), title, ha="center", va="center",
            fontsize=fs, fontweight="bold", color="#1b2b45")
    if sub:
        ax.text(x + w / 2, y + h / 2 - 0.2, sub, ha="center", va="center", fontsize=8.0,
                color="#333", linespacing=1.15)


def _arrow(ax, p, q, label="", color="#214073", ls="-", lpos=0.5, loff=(0.0, 0.06), ha="center"):
    ax.annotate("", xy=q, xytext=p, arrowprops=dict(arrowstyle="-|>", color=color, lw=1.4,
                                                    linestyle=ls, shrinkA=1, shrinkB=1))
    if label:
        ax.text(p[0] + (q[0] - p[0]) * lpos + loff[0], p[1] + (q[1] - p[1]) * lpos + loff[1], label,
                fontsize=7.8, ha=ha, va="bottom", color="#444")


def block_diagram(path):
    fig, ax = plt.subplots(figsize=(12, 6.6), dpi=170)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 6.6)
    ax.axis("off")
    pw = "#FFF4E5"
    _box(ax, 0.2, 5.4, 1.7, 0.9, "USB-C", "phone charger, 5 V", fc=pw, ec="#EB801F")
    _box(ax, 2.4, 5.4, 2.5, 0.9, "TP4056 charger", "0.5 A · only at 0-45 °C (NTC)", fc=pw, ec="#EB801F")
    _box(ax, 5.4, 5.4, 2.6, 0.9, "LiPo 504060", "3.7 V · ~1400 mAh · protection", fc=pw, ec="#EB801F")
    _box(ax, 8.5, 5.4, 3.3, 0.9, "Power slider + P-MOSFET", "cuts the battery from the circuit", fc=pw, ec="#EB801F")
    _arrow(ax, (1.9, 5.85), (2.4, 5.85), color="#EB801F")
    _arrow(ax, (4.9, 5.85), (5.4, 5.85), color="#EB801F")
    _arrow(ax, (8.0, 5.85), (8.5, 5.85), color="#EB801F")
    _box(ax, 4.4, 2.6, 3.2, 1.6, "Raspberry Pi Pico", "RP2040 · 25 of 26 pins used\nsleeps at 0.8 mA", fs=12)
    _arrow(ax, (10.1, 5.4), (7.3, 4.2), "VSYS power", color="#EB801F", lpos=0.45, loff=(0.25, 0.0))
    _arrow(ax, (3.65, 5.4), (5.0, 4.2), "charging status", ls="--", lpos=0.5, loff=(-0.55, 0.0))
    _box(ax, 0.2, 3.65, 3.3, 0.95, "Key matrix 6 x 7", "36 keys + CHECK + 2 volume · 39 diodes")
    _box(ax, 0.2, 2.45, 3.3, 0.95, "Practice cell", "6 latching switches")
    _box(ax, 0.2, 1.25, 3.3, 0.95, "Mode + set sliders", "resistor ladder")
    _arrow(ax, (3.5, 4.12), (4.4, 3.85), "13 pins", lpos=0.45)
    _arrow(ax, (3.5, 2.92), (4.4, 3.2), "6 pins", lpos=0.45)
    _arrow(ax, (3.5, 1.72), (4.4, 2.75), "1 ADC pin", lpos=0.4, loff=(0.05, 0.08))
    _box(ax, 8.4, 3.55, 3.4, 0.9, "Audio power switch", "MOSFET: player + amp off in sleep")
    _box(ax, 8.4, 2.35, 3.4, 0.9, "DFPlayer Mini + microSD", "voice clips · serial 9600 baud")
    _arrow(ax, (7.6, 3.85), (8.4, 4.0), "1 pin", lpos=0.5)
    _arrow(ax, (7.6, 3.0), (8.4, 2.8), "TX, BUSY", lpos=0.5)
    _arrow(ax, (10.1, 3.55), (10.1, 3.25), color="#EB801F")
    _box(ax, 4.4, 0.25, 3.2, 1.15, "Headphone jack PJ-307", "tip contact passes sound to the amp\nring contact = plug detect")
    _box(ax, 8.4, 0.35, 1.9, 0.95, "PAM8302 amp", "2.5 W class D")
    _box(ax, 10.6, 0.35, 1.2, 0.95, "Speaker", "28 mm, 8 Ω")
    _arrow(ax, (9.0, 2.35), (7.6, 1.1), "line out (L/R)", lpos=0.55, loff=(0.3, 0.05))
    _arrow(ax, (7.6, 0.75), (8.4, 0.8), "no plug: sound", lpos=0.5, loff=(0.0, 0.07))
    _arrow(ax, (10.3, 0.82), (10.6, 0.82))
    _arrow(ax, (6.0, 1.4), (6.0, 2.6), "plug detect", ls="--", lpos=0.5, loff=(-0.12, 0.0), ha="right")
    _arrow(ax, (11.6, 3.55), (11.6, 1.3), "", color="#EB801F", ls=":")
    ax.text(11.68, 2.0, "power", fontsize=7.8, color="#444", rotation=90, va="center")
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def state_diagram(path):
    fig, ax = plt.subplots(figsize=(12, 6.2), dpi=170)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 6.2)
    ax.axis("off")
    _box(ax, 0.2, 4.9, 1.8, 0.9, "Off", "power slider left")
    _box(ax, 2.6, 4.9, 2.6, 0.9, "Start", "says \"Sparsh on\", reads sliders")
    _box(ax, 6.0, 4.9, 5.8, 0.9, "Learn mode",
         "key held 80 ms or more: say the letter · CHECK: say it again")
    _arrow(ax, (2.0, 5.35), (2.6, 5.35), "slide ON", lpos=0.5)
    _arrow(ax, (5.2, 5.45), (6.0, 5.45), "mode: Learn", lpos=0.5)
    _box(ax, 2.6, 3.1, 2.6, 1.0, "Ask", "\"Make b\" (from the set:\nmixed / letters / digits)")
    _box(ax, 6.0, 3.1, 2.6, 1.0, "Child sets dots", "press a dot: up\npress again: down")
    _box(ax, 9.2, 3.1, 2.6, 1.0, "CHECK pressed", "compare with the target")
    _arrow(ax, (3.9, 4.9), (3.9, 4.1), "mode: Practice", lpos=0.5, loff=(0.1, 0.0), ha="left")
    _arrow(ax, (5.2, 3.6), (6.0, 3.6))
    _arrow(ax, (8.6, 3.6), (9.2, 3.6))
    _box(ax, 9.2, 1.4, 2.6, 1.0, "Right", "praise, clear the cell,\nnext letter", fc="#E9F6EC", ec="#2E7D46")
    _box(ax, 5.4, 1.4, 3.2, 1.0, "Wrong", "up to 2 corrections, or a mirror\nhint (d/f, e/i, h/j, r/w)", fc="#FFF4E5", ec="#EB801F")
    _arrow(ax, (10.5, 3.1), (10.5, 2.4), "match", lpos=0.5, loff=(0.1, 0.0), ha="left")
    _arrow(ax, (9.6, 3.1), (8.0, 2.4), "no match", lpos=0.5, loff=(-0.1, 0.05), ha="right")
    _arrow(ax, (7.0, 2.4), (7.3, 3.1), "try again", lpos=0.5, loff=(0.12, 0.0), ha="left")
    _arrow(ax, (9.2, 1.75), (3.9, 3.1), "", lpos=0.5)
    ax.text(5.0, 2.55, "next", fontsize=7.8, color="#444")
    _box(ax, 0.2, 1.4, 4.4, 1.2, "Helpers", "hold CHECK 2 s: skip the question\n20 s with nothing done: say which dots\nare still up · empty cell + CHECK: repeat")
    _box(ax, 0.2, 0.1, 11.6, 0.9, "Sleep after 5 minutes without a press",
         "voice player and amplifier switched off (0.8 mA) · only CHECK wakes the board · low battery is spoken")
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def gantt(path, tasks, months):
    fig, ax = plt.subplots(figsize=(12, 0.42 * len(tasks) + 1.2), dpi=170)
    colmap = {"build": "#214073", "test": "#2E7D46", "pilot": "#EB801F", "report": "#7A7A7A"}
    for i, (name, start, end, kind) in enumerate(tasks):
        y = len(tasks) - 1 - i
        ax.barh(y, end - start, left=start - 1, height=0.55, color=colmap[kind])
        ax.text(-0.08, y, name, ha="right", va="center", fontsize=9.5)
    ax.set_xlim(0, months)
    ax.set_ylim(-0.7, len(tasks) - 0.3)
    ax.set_yticks([])
    ax.set_xticks([m + 0.5 for m in range(months)])
    ax.set_xticklabels([f"Month {m + 1}" for m in range(months)], fontsize=9)
    for m in range(months + 1):
        ax.axvline(m, color="#DDD", lw=0.8, zorder=0)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in colmap.values()]
    ax.legend(handles, ["build", "test", "pilot", "report"], ncol=4, loc="upper center",
              bbox_to_anchor=(0.5, -0.12), frameon=False, fontsize=9)
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
