"""Ekspor PDF dengan notasi matematis: variabel italic, pecahan bertumpuk, matriks bracket."""
import os
import re
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Flowable, KeepTogether, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

from solver import equation, expr, fmt, names, verify

INK = colors.HexColor("#111113")
MUTED = colors.HexColor("#6b6b74")
FAINT = colors.HexColor("#a1a1aa")
RULE = colors.HexColor("#d7d7dc")
PIVOT = colors.HexColor("#fdf6c9")

MARGIN = 20 * mm
PAGE_W, PAGE_H = A4
CONTENT_W = PAGE_W - 2 * MARGIN

# ---------------------------------------------------------------- font

# font dibundel di assets/fonts supaya hasil di Streamlit Cloud sama dengan lokal
_HERE = os.path.dirname(os.path.abspath(__file__))
_FONT_DIRS = [os.path.join(_HERE, "assets", "fonts"),
              "/system/fonts", "/usr/share/fonts/truetype/noto", "/usr/share/fonts"]


def _find(name):
    for base in _FONT_DIRS:
        for root, _dirs, files in os.walk(base):
            if name in files:
                return os.path.join(root, name)
    return None


def _register_fonts():
    pairs = {"Serif": "NotoSerif-Regular.ttf", "Serif-Bold": "NotoSerif-Bold.ttf",
             "Serif-Italic": "NotoSerif-Italic.ttf", "Serif-BoldItalic": "NotoSerif-BoldItalic.ttf"}
    ok = True
    for alias, fname in pairs.items():
        path = _find(fname)
        if not path:
            ok = False
            break
        try:
            pdfmetrics.registerFont(TTFont(alias, path))
        except Exception:
            ok = False
            break
    if ok:
        from reportlab.pdfbase.pdfmetrics import registerFontFamily
        registerFontFamily("Serif", normal="Serif", bold="Serif-Bold",
                           italic="Serif-Italic", boldItalic="Serif-BoldItalic")
        return "Serif"
    return "Times-Roman"


SERIF = _register_fonts()


def _styles():
    base = ParagraphStyle("base", fontName=SERIF, fontSize=10, leading=15, textColor=INK)
    return {
        "title": ParagraphStyle("title", parent=base, fontSize=16, leading=20, spaceAfter=2),
        "subtitle": ParagraphStyle("subtitle", parent=base, fontSize=8.5, leading=12,
                                   textColor=MUTED, spaceAfter=16),
        "section": ParagraphStyle("section", parent=base, fontName=SERIF + "-Bold", fontSize=8,
                                  leading=11, textColor=MUTED, spaceBefore=14, spaceAfter=6),
        "math": ParagraphStyle("math", parent=base, fontSize=11, leading=16),
        "mathbig": ParagraphStyle("mathbig", parent=base, fontSize=13, leading=20),
        "small": ParagraphStyle("small", parent=base, fontSize=8.5, leading=12.5, textColor=MUTED),
        "step": ParagraphStyle("step", parent=base, fontSize=10, leading=14),
        "body": base,
    }


def _esc(t):
    s = str(t)
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ---------------------------------------------------------------- flowable: pecahan & matriks

_FRAC = re.compile(r"(-?)(\d+)/(\d+)")


class MathText(Flowable):
    """Teks matematis: angka tegak, variabel italic, pecahan bertumpuk."""

    def __init__(self, text, size=10.5, italic_vars="wxyzqrst", color=INK,
                 align="left", width=None, max_width=None):
        super().__init__()
        self.text = text
        self.size = size
        self.iv = set(italic_vars)
        self.color = color
        self.align = align
        self.max_width = max_width or CONTENT_W
        self._tokenize()

    # pecah teks jadi (jenis, nilai)
    def _tokenize(self):
        toks = []
        i, buf = 0, ""
        while i < len(self.text):
            ch = self.text[i]
            ch_run = _FRAC.match(self.text, i)
            if ch_run:
                if buf:
                    toks.append(("t", buf))
                    buf = ""
                toks.append(("f", (ch_run.group(1), ch_run.group(2), ch_run.group(3))))
                i = ch_run.end()
                continue
            if ch in self.iv and (not buf or not buf[-1].isalpha()):
                if buf:
                    toks.append(("t", buf))
                    buf = ""
                toks.append(("v", ch))
            elif ch in self.iv and buf and all(c in self.iv for c in buf):
                # xyz berurutan: pisahkan per variabel agar italic benar
                toks.append(("t", buf))
                buf = ""
                toks.append(("v", ch))
            else:
                buf += ch
            i += 1
        if buf:
            toks.append(("t", buf))
        self.toks = toks

    def _piece_w(self, kind, val):
        if kind == "v":
            return stringWidth(val, SERIF + "-Italic", self.size)
        if kind == "f":
            sign, num, den = val
            sw = stringWidth(sign, SERIF, self.size) if sign else 0
            nw = stringWidth(num, SERIF, self.size * 0.78)
            dw = stringWidth(den, SERIF, self.size * 0.78)
            return sw + max(nw, dw) + 1.2
        return stringWidth(val, SERIF, self.size)

    def wrap(self, aw, ah):
        self._w = self.max_width
        self._h = self.size * 2.15
        return self._w, self._h

    def draw(self):
        c = self.canv
        total = sum(self._piece_w(k, v) for k, v in self.toks)
        x = 0
        if self.align == "center":
            x = (self._w - total) / 2
        base = self.size * 0.62
        c.setFillColor(self.color)
        for kind, val in self.toks:
            if kind == "v":
                c.setFont(SERIF + "-Italic", self.size)
                c.drawString(x, base, val)
                x += stringWidth(val, SERIF + "-Italic", self.size)
            elif kind == "f":
                sign, num, den = val
                if sign:
                    c.setFont(SERIF, self.size)
                    c.drawString(x, base, sign)
                    x += stringWidth(sign, SERIF, self.size)
                fs = max(self.size * 0.68, 5.4)
                nw = stringWidth(num, SERIF, fs)
                dw = stringWidth(den, SERIF, fs)
                w = max(nw, dw)
                c.setFont(SERIF, fs)
                c.drawCentredString(x + w / 2, base + self.size * 0.40, num)
                c.drawCentredString(x + w / 2, base - self.size * 0.42, den)
                c.setLineWidth(0.5)
                c.setStrokeColor(self.color)
                c.line(x - 0.5, base + self.size * 0.28, x + w + 0.5, base + self.size * 0.28)
                x += w + 1.2
            else:
                c.setFont(SERIF, self.size)
                c.drawString(x, base, val)
                x += stringWidth(val, SERIF, self.size)


class MatrixMath(Flowable):
    """Matriks augmented dengan bracket persegi, header kolom, dan label baris."""

    def __init__(self, m, vnames, pivot=(), header=True, rownum=True,
                 size=10, cellpad=6.0, align="center"):
        super().__init__()
        self.m = m
        self.vnames = list(vnames)
        self.pivot = set(pivot)
        self.header = header
        self.rownum = rownum
        self.size = size
        self.cellpad = cellpad
        self.align = align
        self._measure()

    def _cell(self, i, j):
        return fmt(self.m[i][j])

    _FR = re.compile(r"^([\-\u2212]?)(\d+)/(\d+)$")

    def _cellw(self, txt):
        mm_ = self._FR.match(txt)
        if mm_:
            sign = mm_.group(1)
            n = stringWidth(mm_.group(2), SERIF, self.size * 0.66)
            d = stringWidth(mm_.group(3), SERIF, self.size * 0.66)
            sw = stringWidth(sign, SERIF, self.size) if sign else 0
            return sw + max(n, d) + 1.5
        return stringWidth(txt, SERIF, self.size)

    def _draw_cell(self, c, txt, cx, ybase):
        """Gambar isi sel; pecahan digambar bertumpuk dengan garis."""
        mm_ = self._FR.match(txt)
        c.setFillColor(INK)
        if not mm_:
            c.setFont(SERIF, self.size)
            c.drawCentredString(cx, ybase, txt)
            return
        sign, num, den = mm_.group(1), mm_.group(2), mm_.group(3)
        fs = self.size * 0.66
        nw = stringWidth(num, SERIF, fs)
        dw = stringWidth(den, SERIF, fs)
        sw = stringWidth(sign, SERIF, self.size) if sign else 0
        total = sw + max(nw, dw) + 1.5
        x = cx - total / 2
        if sign:
            c.setFont(SERIF, self.size)
            c.drawString(x, ybase, sign)
            x += sw
        cxr = x + max(nw, dw) / 2
        c.setFont(SERIF, fs)
        c.drawCentredString(cxr, ybase + self.size * 0.30, num)
        c.drawCentredString(cxr, ybase - self.size * 0.36, den)
        c.setLineWidth(0.5)
        c.setStrokeColor(INK)
        c.line(x - 0.3, ybase + self.size * 0.22, x + max(nw, dw) + 0.3, ybase + self.size * 0.22)

    def _measure(self):
        ncol = len(self.m[0])
        self.colw = []
        for j in range(ncol):
            w = max(self._cellw(self._cell(i, j)) for i in range(len(self.m)))
            if self.header:
                w = max(w, stringWidth(self.vnames[j] if j < len(self.vnames) else "c",
                                       SERIF + "-Italic", self.size * 0.78))
            self.colw.append(w + 2 * self.cellpad)
        self.rowh = self.size * 1.75
        self.headh = self.size * 1.25 if self.header else 0
        self.labelw = 0
        if self.rownum:
            for i in range(len(self.m)):
                self.labelw = max(self.labelw, stringWidth(f"R{i+1}", SERIF, self.size * 0.74) + 6)
        self.bracew = 5.5
        self.w = self.labelw + self.bracew + sum(self.colw) + self.bracew
        self.h = self.headh + self.rowh * len(self.m)

    def wrap(self, aw, ah):
        return self.w, self.h + 2

    def draw(self):
        c = self.canv
        x0 = 0
        if self.align == "center":
            x0 = (CONTENT_W - self.w) / 2
        total_h = self.h
        ytop = total_h + 1
        ybot = 1

        # header kolom
        if self.header:
            cx = x0 + self.labelw + self.bracew
            c.setFont(SERIF + "-Italic", self.size * 0.78)
            c.setFillColor(MUTED)
            for j, w in enumerate(self.colw):
                lab = self.vnames[j] if j < len(self.vnames) else "c"
                c.drawCentredString(cx + w / 2, ytop - self.headh * 0.85, lab)
                cx += w
        # bracket kiri & kanan
        c.setStrokeColor(INK)
        c.setLineWidth(1.0)
        gy0 = ytop - self.headh
        gy1 = ybot
        lx = x0 + self.labelw
        rx = x0 + self.labelw + self.bracew + sum(self.colw)
        c.line(lx + self.bracew - 1, gy0, lx, gy0)
        c.line(lx, gy0, lx, gy1)
        c.line(lx, gy1, lx + self.bracew - 1, gy1)
        c.line(rx, gy0, rx + self.bracew - 1, gy0)
        c.line(rx + self.bracew - 1, gy0, rx + self.bracew - 1, gy1)
        c.line(rx, gy1, rx + self.bracew - 1, gy1)

        # isi
        for i in range(len(self.m)):
            rowtop = gy0 - i * self.rowh
            ytxt = rowtop - self.rowh * 0.72
            if self.rownum:
                c.setFont(SERIF, self.size * 0.74)
                c.setFillColor(FAINT)
                c.drawRightString(lx - 3, ytxt, f"R{i+1}")
            cx = lx + self.bracew
            for j, w in enumerate(self.colw):
                if j == len(self.m[0]) - 1:
                    # garis putus tepat di kiri kolom konstanta (c)
                    c.setStrokeColor(RULE)
                    c.setLineWidth(0.5)
                    c.setDash(2, 1.6)
                    c.line(cx, gy1, cx, gy0)
                    c.setDash()
                if (i, j) in self.pivot:
                    c.setFillColor(PIVOT)
                    c.rect(cx + 1, rowtop - self.rowh, w - 2, self.rowh, stroke=0, fill=1)
                self._draw_cell(c, self._cell(i, j), cx + w / 2, ytxt)
                cx += w


# ---------------------------------------------------------------- dokumen

def _eq_flow(rows, size=11):
    """Persamaan sebagai baris-baris MathText (bukan satu paragraf)."""
    parts = []
    for r in rows:
        parts.append(MathText(equation(r), size=size))
    return parts


def build_pdf(A, res, kind) -> bytes:
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN,
                            topMargin=18 * mm, bottomMargin=18 * mm,
                            title="RowByRow", author="RowByRow")
    st = _styles()
    nvar = len(A[0]) - 1
    vnames = list(names(nvar))
    label = {"unique": "Solusi tunggal", "many": "Solusi banyak", "none": "Tidak ada solusi"}[kind]

    story = [Paragraph("RowByRow", st["title"]),
             Paragraph("Penyelesaian sistem persamaan linear dengan eliminasi Gauss-Jordan",
                       st["subtitle"])]

    # ringkasan singkat
    n_step = sum(1 for x in res["steps"] if not x.get("note"))
    ringkas = [
        ("Sistem", f"{len(A)} persamaan, {nvar} variabel"),
        ("Hasil", label),
        ("Langkah OBE", str(n_step)),
    ]
    if kind != "none" and res.get("solution"):
        ringkas.append(("Solusi", ", ".join(
            f"{v} = {expr(s, res['params'])}" for v, s in zip(vnames, res["solution"]))))
    elif kind == "none":
        ringkas.append(("Sebab", f"baris {res.get('bad_row', 0)+1} berbentuk 0 = bukan nol"))
    data = [[Paragraph(f"<font size='8' color='#6b6b74'>{k}</font>", st["body"]),
             MathText(v, size=9.5)] for k, v in ringkas]
    t = Table(data, colWidths=[26 * mm, CONTENT_W - 26 * mm])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
    ]))
    story += [t, Spacer(1, 4), Paragraph("SOAL", st["section"])]
    story += _eq_flow(A)
    story.append(Spacer(1, 6))
    story.append(MatrixMath(A, vnames))

    # ---- hasil
    story.append(Paragraph("HASIL", st["section"]))
    story.append(Paragraph(f"<b>{_esc(label)}</b>", st["mathbig"]))
    if kind == "none":
        bad = res.get("bad_row")
        if bad is not None:
            row = [fmt(v) for v in res["rref"][bad]]
            story.append(Spacer(1, 3))
            story.append(MathText(f"Baris {bad+1}: ({', '.join(row[:-1])} | {row[-1]})", size=10))
            story.append(Spacer(1, 2))
            story.append(MathText(f"0 = {row[-1]} mustahil", size=10))
        story.pop(len(story) - 3)
    else:
        story.append(Spacer(1, 4))
        for v, s in zip(vnames, res["solution"]):
            story.append(MathText(f"{v} = {expr(s, res['params'])}", size=12))
        if res["params"]:
            story.append(Spacer(1, 4))
            story.append(Paragraph(
                f"Parameter {', '.join(res['params'])} bebas: berlaku untuk semua nilai real.",
                st["small"]))

    # ---- langkah OBE
    real = [s for s in res["steps"] if not s.get("note")]
    if real:
        story.append(Paragraph("LANGKAH OBE", st["section"]))
        story.append(MathText("Matriks augmented awal", size=9, color=MUTED))
        story.append(Spacer(1, 3))
        story.append(MatrixMath(A, vnames, size=9.5, cellpad=5))
        story.append(Spacer(1, 9))
    k = 0
    for s in res["steps"]:
        if s.get("note"):
            story.append(Spacer(1, 4))
            story.append(MathText(s["text"], size=8.5, color=MUTED))
            continue
        k += 1
        rows = [MathText(f"{k}.  {s['text']}", size=10)]
        if s.get("notation"):
            rows.append(MathText(s["notation"], size=8.5, color=FAINT))
        rows += [Spacer(1, 4),
                 MatrixMath(s["matrix"], vnames, header=False,
                            pivot=[s["pivot"]] if s.get("pivot") else [], size=9.5, cellpad=5)]
        story.append(KeepTogether(rows + [Spacer(1, 9)]))

    story += [Paragraph("BENTUK ESELON BARIS TEREDUKSI (RREF)", st["section"]),
              MatrixMath(res["rref"], vnames, pivot=list(enumerate(res["pivots"])))]

    # ---- verifikasi
    if kind != "none":
        checks = verify(A, res)
        story.append(Paragraph("VERIFIKASI", st["section"]))
        ok_all = all(c["ok"] for c in checks)
        story.append(Paragraph(
            f"<b>{'Semua persamaan terpenuhi' if ok_all else 'Ada persamaan yang tidak terpenuhi'}</b>",
            st["body"]))
        story.append(Spacer(1, 6))
        for i, c in enumerate(checks, 1):
            block = [Paragraph(f"<b>Persamaan {i}</b>{'  · Cocok' if c['ok'] else '  · Tidak cocok'}",
                               st["small"]),
                     Spacer(1, 2)]
            block.append(MathText(c["eq"], size=10))
            sub = " + ".join(f"({a})({v})" for a, v in c["items"]) or "0"
            block.append(MathText(sub, size=10, color=MUTED))
            if len(c["terms"]) > 1:
                parts = []
                for t in c["terms"]:
                    neg = t.startswith("−")
                    body = t[1:].strip() if neg else t
                    if not parts:
                        parts.append(("−" if neg else "") + body)
                    else:
                        parts.append((" − " if neg else " + ") + body)
                joined = "".join(parts)
                block.append(MathText(joined, size=10, color=MUTED))
            block.append(Spacer(1, 2))
            block.append(MathText(f"{c['lhs']} {'=' if c['ok'] else '≠'} {c['rhs']}", size=11))
            story.append(KeepTogether(block + [Spacer(1, 9)]))

    # ---- catatan cara baca
    story.append(Paragraph("CATATAN", st["section"]))
    notes = [
        "Setiap kotak pivot ditandai dengan sorotan kuning pada matriks.",
        "Operasi baris elementer tidak mengubah himpunan penyelesaian sistem.",
        "Bentuk RREF dibaca langsung sebagai nilai variabel pada kolomnya.",
    ]
    if kind == "many":
        notes.append("Kolom tanpa pivot menjadi parameter bebas; jawaban berlaku untuk semua "
                     "nilai parameter tersebut.")
    elif kind == "none":
        notes.append("Baris dengan koefisien nol tetapi konstanta bukan nol menunjukkan sistem "
                     "tidak konsisten.")
    else:
        notes.append("Karena setiap kolom variabel punya pivot, solusinya tunggal.")
    for n_ in notes:
        story.append(Paragraph(f"&bull;&nbsp; {_esc(n_)}", st["small"]))

    def _footer(canvas, _doc):
        canvas.saveState()
        canvas.setFont(SERIF, 7.5)
        canvas.setFillColor(FAINT)
        canvas.drawString(MARGIN, 11 * mm, "RowByRow")
        canvas.drawRightString(PAGE_W - MARGIN, 11 * mm, str(canvas.getPageNumber()))
        canvas.restoreState()

    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buf.getvalue()
