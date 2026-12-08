"""Tampilan HTML: pecahan bersusun, ikon Lucide, kartu shadcn, dan kartu verifikasi."""
import re
from fractions import Fraction

from solver import expr, fmt, names

# Path ikon dari Lucide (set ikon shadcn/ui). st.html membuang <svg> dan MathML, jadi ikon dipasang
# sebagai CSS mask pada <span class="ic">; warnanya mengikuti currentColor.
_ICONS = {
    "circle-check": "<circle cx='12' cy='12' r='10'/><path d='m9 12 2 2 4-4'/>",
    "circle-x": "<circle cx='12' cy='12' r='10'/><path d='m15 9-6 6'/><path d='m9 9 6 6'/>",
    "infinity": "<path d='M6 16c5 0 7-8 12-8a4 4 0 0 1 0 8c-5 0-7-8-12-8a4 4 0 1 0 0 8'/>",
    "sigma": "<path d='M18 7V5a1 1 0 0 0-1-1H6.5a.5.5 0 0 0-.4.8l4.5 6a2 2 0 0 1 0 2.4l-4.5 6a.5.5 0 0 0 .4.8H17a1 1 0 0 0 1-1v-2'/>",
    "grid": "<rect width='18' height='18' x='3' y='3' rx='2'/><path d='M3 9h18'/><path d='M3 15h18'/><path d='M9 3v18'/><path d='M15 3v18'/>",
    "sliders": "<line x1='4' x2='4' y1='21' y2='14'/><line x1='4' x2='4' y1='10' y2='3'/><line x1='12' x2='12' y1='21' y2='12'/><line x1='12' x2='12' y1='8' y2='3'/><line x1='20' x2='20' y1='21' y2='16'/><line x1='20' x2='20' y1='12' y2='3'/><line x1='2' x2='6' y1='14' y2='14'/><line x1='10' x2='14' y1='8' y2='8'/><line x1='18' x2='22' y1='16' y2='16'/>",
    "book-open": "<path d='M12 7v14'/><path d='M3 18a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h5a4 4 0 0 1 4 4 4 4 0 0 1 4-4h5a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1h-6a3 3 0 0 0-3 3 3 3 0 0 0-3-3z'/>",
    "arrow-up": "<path d='m5 12 7-7 7 7'/><path d='M12 19V5'/>",
    "chevron-down": "<path d='m6 9 6 6 6-6'/>",
    "help-circle": "<circle cx='12' cy='12' r='10'/><path d='M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3'/><path d='M12 17h.01'/>",
    "download": "<path d='M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4'/><path d='m7 10 5 5 5-5'/><path d='M12 15V3'/>",
}


def icon_css():
    cls, vars_ = "", ""
    for name, body in _ICONS.items():
        svg = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
               f"stroke-width='2' stroke-linecap='round' stroke-linejoin='round'>{body}</svg>")
        uri = "data:image/svg+xml," + svg.replace("<", "%3C").replace(">", "%3E").replace("#", "%23")
        cls += f'.ic-{name}{{-webkit-mask-image:url("{uri}");mask-image:url("{uri}")}}'
        # variabel agar bisa dipakai pseudo-element (mis. tombol unduh)
        vars_ += f'--ic-{name}:url("{uri}");'
    return cls + (f":root{{{vars_}}}" if vars_ else "")


def icon(name):
    return f'<span class="ic ic-{name}" aria-hidden="true"></span>'


_FRAC = re.compile(r"(\d+)/(\d+)·?")


def math(text):
    """'x = −5/7' -> teks dengan pecahan bersusun (pembilang di atas penyebut). 1/2·t -> ½t tanpa titik."""
    return _FRAC.sub(lambda m: f'<span class="frac" role="math" aria-label="{m[1]}/{m[2]}">'
                               f'<span class="n">{m[1]}</span><span class="d">{m[2]}</span></span>', text)


_VARS = re.compile(r"[xyzwqrst]")


def mathv(text):
    """Seperti math(), dan huruf variabel (x, y, z, w, q, r, s, t) dicetak miring seperti di buku."""
    return math(_VARS.sub(lambda m: f"<i>{m[0]}</i>", text))


def _row_matrix_html(row, rownum, var_names=None):
    """Satu baris augmented dengan header x, y, ..., c dan label Rn sesuai nomor aslinya."""
    cols = list(var_names or names(len(row) - 1))
    head = "".join(f'<th scope="col">{v}</th>' for v in cols) + '<th scope="col" class="rhs-h">c</th>'
    body = ("<tr>" + f'<th scope="row">{rowname(rownum)}</th>'
            + "".join(f"<td>{math(fmt(v))}</td>" for v in row) + "</tr>")
    return (f'<div class="wrap"><table class="mx mx-single" aria-label="Baris {rownum} matriks">'
            f'<thead><tr><th class="corner" aria-hidden="true"></th>{head}</tr></thead>'
            f'<tbody>{body}</tbody></table></div>')


def matrix_html(m, changed=None, pivot=None, var_names=None):
    """Matriks dengan label kolom (x, y, ..., b) dan label baris (R1, R2, ...)."""
    pv = {pivot} if isinstance(pivot, tuple) else set(pivot or ())
    nvar = (len(m[0]) - 1) if m else 0
    cols = list(var_names or names(nvar))
    head_cells = "".join(f'<th scope="col">{v}</th>' for v in cols) + '<th scope="col" class="rhs-h">c</th>'
    thead = f'<thead><tr><th class="corner" aria-hidden="true"></th>{head_cells}</tr></thead>'
    rows = ""
    for i, row in enumerate(m):
        cells = "".join(
            f'<td class="{"pivot" if (i, j) in pv else ""}"{" title=\"Elemen pivot\"" if (i, j) in pv else ""}>{math(fmt(v))}</td>'
            for j, v in enumerate(row)
        )
        rows += f'<tr class="{"changed" if i == changed else ""}"><th scope="row">{rowname(i + 1)}</th>{cells}</tr>'
    return f'<div class="wrap"><table class="mx" aria-label="Matriks augmented">{thead}<tbody>{rows}</tbody></table></div>'


_ROW = re.compile(r"R(\d)")


def rowname(k):
    """R_k dengan R miring dan subskrip."""
    return f"<i>R</i><sub>{k}</sub>"


def ero(text):
    """'R2 → R2 − 2/3R1' -> R miring bersubskrip dan pecahan bersusun."""
    return math(_ROW.sub(lambda m: rowname(m[1]), text))


def _calc_html(s):
    """Notasi vektor baris untuk satu OBE, mis. (1, 2 | 5) − 2(0, 1 | 2) = (1, 0 | 1)."""
    c = s.get("calc")
    if not c:
        return ""
    after = c.get("after") or []
    before = c["before"]
    k = c["row"]

    def v(x):
        return math(fmt(x))

    def vec(values):
        """(a, b | c), kolom terakhir dipisah, karena itu ruas kanan."""
        cells = [v(x) for x in values]
        if len(cells) > 1:
            return "(" + ", ".join(cells[:-1]) + " | " + cells[-1] + ")"
        return "(" + (cells[0] if cells else "") + ")"

    kind = c["kind"]
    if kind == "combine":
        m = c["multiplier"]
        src = c["source"]
        op = "−" if m > 0 else "+"
        mag = abs(m)
        scalar = "" if mag == 1 else v(mag)
        expr = f"{vec(before)} {op} {scalar}{vec(c['source_before'])} = {vec(after)}"
        left = f"R{k+1}"
        right = f"R{src+1}" if mag == 1 else f"{v(mag)}·R{src+1}"
        head = f"{left} ← {left} {op} {right}"
    elif kind == "scale":
        inv = 1 / c["factor"]
        expr = f"{v(inv)} · {vec(before)} = {vec(after)}"
        head = f"R{k+1} ← {v(inv)} · R{k+1}"
    else:  # swap
        expr = f"{vec(before)} ↔ {vec(c['before_other'])}"
        head = f"R{k+1} ↔ R{c['other']+1}"
    return f'<div class="ob-calc"><div class="calc-eq">{expr}</div></div>'


def step_html(k, s, total=None):
    """Satu kartu per OBE: nomor, keterangan, rumus operasi, matriks, lalu hitungan angkanya."""
    if s.get("note"):
        # Langkah tanpa operasi: bukan OBE, jadi tidak diberi nomor dan tidak diulang matriksnya.
        return (f'<p class="ob-note">{icon("help-circle")}'
                f'<span>{math(s["text"])}</span></p>')
    chip = f'<span class="ob-op">{ero(s["notation"])}</span>' if s["notation"] else ""
    return (f'<div class="ob"><div class="ob-h"><span class="ob-n">{k}</span>'
            f'<p class="ob-t">{math(s["text"])}</p>{chip}</div>'
            f'{matrix_html(s["matrix"], s["changed"], s["pivot"])}{_calc_html(s)}</div>')


def block_html(title, body, sub="", final=False):
    lead = f'<span class="ob-n ok">{icon("circle-check")}</span>' if final else ""
    sub_html = f'<span class="ob-sub">{sub}</span>' if sub else ""
    return (f'<div class="ob{" final" if final else ""}"><div class="ob-h">{lead}'
            f'<p class="ob-t"><b>{title}</b>{sub_html}</p></div>{body}</div>')


def input_symbols_html(var_names, m):
    """Legenda simbol di bawah grid: variabel, konstanta c, dan label baris P."""
    vs = ", ".join(f"<i>{v}</i>" for v in var_names)
    return (f'<div class="input-syms">'
            f'<span class="sym"><span class="sym-k">{vs}</span> variabel</span>'
            f'<span class="sym"><span class="sym-k"><i>c</i></span> konstanta (ruas kanan)</span>'
            f'<span class="sym"><span class="sym-k">P1–P{m}</span> nomor persamaan</span>'
            f'</div>')


def legend_html(var_names=None):
    """Legenda matriks: warna, arti kolom, dan arti label baris."""
    vs = ", ".join(f"<i>{v}</i>" for v in (var_names or list("xyz")))
    return ('<div class="legend">'
            '<span class="legend-item"><i class="sw pv"></i>Pivot (1 utama)</span>'
            '<span class="legend-item"><i class="sw ch"></i>Baris yang baru diubah</span>'
            '<span class="legend-item"><i class="sw aug"></i>Pemisah | c</span>'
            f'<span class="legend-item"><span class="leg-k">{vs}</span>kolom koefisien variabel</span>'
            '<span class="legend-item"><span class="leg-k"><i>c</i></span>kolom konstanta</span>'
            '<span class="legend-item"><span class="leg-k"><i>R</i>1–<i>R</i>n</span>nomor baris</span>'
            '</div>')


_KINDS = {
    "unique": ("circle-check", "Solusi tunggal", "ok", ""),
    "many": ("infinity", "Solusi banyak", "many", ""),
    "none": ("circle-x", "Tidak ada solusi", "bad", ""),
}


def _result_explain_html(active_kind):
    # Matriks contoh memakai format yang sama dengan panduan: header kolom dan label R.
    from fractions import Fraction
    def M(rows, pv):
        return matrix_html([[Fraction(v) if not isinstance(v, str) else v for v in r] for r in rows],
                           pivot=pv, var_names=names(len(rows[0]) - 1))
    cases = [
        ("unique", "Solusi tunggal", "ok",
         "Setiap kolom variabel memiliki 1 utama (pivot), sehingga semua variabel bernilai pasti.",
         M([[1, 0, 2], [0, 1, 3]], [(0, 0), (1, 1)])),
        ("many", "Solusi banyak", "many",
         "Ada kolom tanpa pivot (variabel bebas/parameter) dan tidak ada baris kontradiksi.",
         M([[1, 0, 1, 4], [0, 1, -1, 2], [0, 0, 0, 0]], [(0, 0), (1, 1)])),
        ("none", "Tidak ada solusi", "bad",
         "Muncul baris [0 ... 0 | c] dengan c ≠ 0 (mis. 0 = 1), artinya sistem mustahil.",
         M([[1, 1, 3], [0, 0, 1]], [(0, 0)])),
    ]
    cards = []
    for k, title, tone, desc, mx in cases:
        now = '<span class="sb-badge muted">Saat ini</span>' if k == active_kind else ""
        cards.append(
            f'<div class="ex-item {"active" if k == active_kind else ""}">'
            f'<div class="ex-head"><span class="sb-badge {tone}">{title}</span>{now}</div>'
            f'<p>{desc}</p>{mx}</div>'
        )
    return (f'<details class="res-explain">'
            f'<summary class="res-explain-sum">'
            f'<span class="res-explain-l">{icon("help-circle")}<span>Penjelasan jenis hasil &amp; contoh matriks</span></span>'
            f'{icon("chevron-down")}'
            f'</summary>'
            f'<div class="ex-list">{"".join(cards)}</div>'
            f'</details>')


def result_html(kind, lines, params, rref=None, pivots=None, vnames=None, bad_row=None, steps=None):
    """Hasil: angka solusi di atas, keterangan jenis hasil di bawahnya."""
    ic, title, tone, _tag = _KINDS[kind]
    sol_block = ""
    items = []
    if lines:
        items = []
        for line in lines:
            var, _, value = (part.strip() for part in line.partition("="))
            items.append(f'<li class="sol"><i class="sol-var">{var}</i>'
                         f'<span class="sol-eq" aria-hidden="true">=</span>'
                         f'<span class="sol-val">{mathv(value)}</span></li>')
        # Judul kartu sudah membawa jenis jawaban; angka tampil tanpa label tambahan.
        sol_block = (f'<div class="sol-block">'
                     f'<ul class="sol-list" aria-label="Hasil">{"".join(items)}</ul></div>')
    caption = ""
    if kind == "many" and params:
        pivot_set = set(pivots or ())
        free = [vnames[i] for i in range(len(vnames or [])) if i not in pivot_set]
        frees = ", ".join(f"<i>{v}</i>" for v in free) if free else ", ".join(f"<i>{p}</i>" for p in params)
        caption = (f'{frees} menjadi parameter bebas, jadi jawaban ditulis sebagai bentuk umum.')
    elif kind == "none":
        # untuk kasus ini yang ditonjolkan adalah baris penyebabnya, bukan keterangan
        if bad_row is not None and rref is not None:
            row = rref[bad_row]
            right = fmt(row[-1])
            items.append('<li class="sol sol-bad">'
                         f'{_row_matrix_html(row, bad_row + 1, vnames)}</li>')
            items.append(f'<li class="sol sol-bad"><span class="sol-val">'
                         f'0 = {right} mustahil</span></li>')
            sol_block = (f'<div class="sol-block">'
                         f'<ul class="sol-list" aria-label="Hasil">{"".join(items)}</ul></div>')
        caption = (f'Ruas kiri baris itu 0, sedangkan ruas kanannya {right}. '
                   f'Tidak ada nilai variabel yang bisa membuat 0 = {right}.')
    else:
        caption = ("Setiap kolom variabel punya pivot, jadi nilainya pasti dan hanya ada satu "
                   "jawaban.")
    note = ""
    if params and kind != "many":
        pnames = ", ".join(f"<i>{p}</i>" for p in params)
        note = f'<p class="res-note">Parameter {pnames} boleh bernilai bilangan real apa pun.</p>'
    rref_block = ""
    if rref is not None:
        pv = list(enumerate(pivots or ()))
        # jumlah langkah OBE sejajar dengan judul matriks
        n_step = sum(1 for s_ in (steps or []) if not s_.get("note"))
        step_lbl = (f'<span class="mx-steps">{n_step} langkah</span>' if steps is not None else "")
        rref_block = (f'<div class="res-mx">'
                      f'<div class="sol-lbl">Matriks (RREF){step_lbl}</div>'
                      f'{matrix_html(rref, pivot=pv)}</div>')
    cap_html = f'<p class="res-caption">{caption}</p>' if caption else ""
    # Judul kartu = jenis jawaban (paling penting); "Hasil" menjadi label kecil di atas angka.
    return (f'<div class="res {tone}">'
            f'<div class="card-head"><span class="res-title">{icon(ic)}{title}</span></div>'
            f'{sol_block}{note}{cap_html}'
            f'{rref_block}{_result_explain_html(kind)}</div>')


def hero_html():
    """Judul halaman bergaya shadcn dengan deskripsi ringkas."""
    return ('<header class="hero">'
            '<h1>RowByRow</h1>'
            '<p>Selesaikan sistem persamaan linear 2 sampai 4 persamaan dan variabel. '
            'Isi koefisien, lalu ikuti setiap langkah operasi baris elementer sampai solusinya.</p></header>')


def guide_html():
    """Dropdown cara pakai bergaya shadcn (tertutup secara default)."""
    items = [
        ("1", "Pilih ukuran & contoh", "Tentukan 2–4 persamaan dan variabel, atau pilih contoh siap pakai."),
        ("2", "Isi koefisien", "Masukkan bilangan bulat, desimal (0,5), atau pecahan (1/2)."),
        ("3", "Ikuti langkah & cek", "Baca solusi, pelajari tiap OBE, lalu cek substitusi di tab Verifikasi."),
    ]
    cells = "".join(
        f'<div class="guide-step"><span class="guide-num">{num}</span>'
        f'<div><b>{title}</b><span>{desc}</span></div></div>'
        for num, title, desc in items
    )
    return (f'<details class="guide-drop">'
            f'<summary class="guide-sum">'
            f'<span class="guide-sum-l">{icon("book-open")}<b>Cara pakai</b>'
            f'<span class="guide-sum-sub">Panduan singkat 3 langkah</span></span>'
            f'{icon("chevron-down")}'
            f'</summary>'
            f'<div class="guide-strip" aria-label="Cara pakai">{cells}</div>'
            f'</details>')


def section_html(title, hint=""):
    hint_html = f'<span class="sec-hint">{hint}</span>' if hint else ""
    return f'<div class="sec"><span class="sec-title">{icon("grid")}{title}</span>{hint_html}</div>'


_LATEX_FRAC = re.compile(r"(\d+)/(\d+)")


def equations_latex(equations):
    """['x + 2y = 5', ...] -> '\\begin{cases} x + 2y = 5 \\\\ ... \\end{cases}' untuk st.latex."""
    rows = []
    for eq in equations:
        body = _LATEX_FRAC.sub(r"\\frac{\1}{\2}", eq.replace("\u2212", "-"))
        body = body.replace("\u00b7", r"\cdot ")
        rows.append(body)
    return r"\begin{cases} " + r" \\ ".join(rows) + r" \end{cases}"


def floating_top_html():
    """Tombol mengambang untuk kembali cepat ke bagian jawaban saat halaman sudah digulir ke bawah."""
    return (f'<a href="#bagian-jawaban" class="fab-top" aria-label="Kembali ke bagian jawaban">'
            f'{icon("arrow-up")}<span>Ke jawaban</span></a>')


# ---------------------------------------------------------------- Verifikasi
_NUM = re.compile(r"−?\d+(?:/\d+)?")
_TERM = re.compile(r"−?((?:\d+(?:/\d+)?)?)·?([qrst])")


def _num(tok):
    """'−7/2' -> Fraction(-7, 2)."""
    neg = tok.startswith("−")
    num, _, den = tok.lstrip("−").partition("/")
    return Fraction(int(num), int(den) if den else 1) * (-1 if neg else 1)


def _combine(terms, params):
    """Jumlahkan semua suku: ['−1 − s', 's'] -> (-1, {s: 0, t: 0}). None bila ada suku tak dikenal."""
    const, coef = Fraction(0), {p: Fraction(0) for p in params}
    for term in terms:
        tokens = term.replace("(", " ").replace(")", " ").split()
        i = 0
        while i < len(tokens):
            tok, sign = tokens[i], 1
            if tok in ("+", "−") and i + 1 < len(tokens):
                sign, tok, i = (-1 if tok == "−" else 1), tokens[i + 1], i + 1
            m = _TERM.fullmatch(tok)
            if m:
                coef[m[2]] += sign * (-1 if m[0].startswith("−") else 1) * Fraction(m[1] or "1")
            elif _NUM.fullmatch(tok):
                const += sign * _num(tok)
            else:
                return None
            i += 1
    return const, coef


def _poly(const, coef, params):
    """(8, {s: -1, t: -2}) -> '8 − s − 2t'."""
    out = fmt(const) if const else ""
    for p in params:
        v = coef[p]
        if not v:
            continue
        body = f"<i>{p}</i>" if abs(v) == 1 else f"{math(fmt(abs(v)))}<i>{p}</i>"
        out = (out + (" − " if v < 0 else " + ") + body) if out else (("−" if v < 0 else "") + body)
    return out or "0"


def _coef_of(term, param):
    """Koefisien sebuah parameter dalam satu suku: _coef_of('3 − 2s + t', 's') -> -2."""
    total, sign, buf = Fraction(0), 1, ""

    def flush(buf, sign):
        tok = buf.strip()
        if not tok:
            return Fraction(0)
        m = _TERM.fullmatch(tok)
        if m and m[2] == param:
            return sign * (-1 if m[0].startswith("−") else 1) * Fraction(m[1] or "1")
        return Fraction(0)

    for ch in term.replace("(", " ").replace(")", " ") + " ":
        if ch in "+−-":
            total += flush(buf, sign)
            buf, sign = "", (-1 if ch != "+" else 1)
        elif ch != " ":
            buf += ch
    total += flush(buf, sign)
    return total


def _row(label, value, mod="", num=None):
    n = f'<span class="vstep-n">{num}</span>' if num else '<span class="vstep-n"></span>'
    return (f'<li class="vstep {mod}">{n}<span class="vstep-k">{label}</span>'
            f'<span class="vstep-v">{value}</span></li>')


def _substituted(items):
    """[('2','5/7'), ('1','−3/7')] -> '2 × 5/7 − 3/7'; koefisien 1 tidak ditulis."""
    if not items:
        return "0"
    out = ""
    for a, v in items:
        neg = a.startswith("−")
        mag = a.lstrip("−")
        body = f"({v})" if " " in v else v
        # nilai negatif sudah membawa tandanya: jangan tulis '− (−3/7)' ganda
        if body.startswith("−") and not body.startswith("("):
            neg = not neg
            body = body[1:]
        if mag != "1":
            body = f"{mag} × {body}"
        if not out:
            out = ("−" if neg else "") + body
        else:
            out += (" − " if neg else " + ") + body
    return out


def _sum(terms):
    """'2 − t', 't' -> '2 − t + t'."""
    out = ""
    for t in terms:
        if not out:
            out = t
        elif t.startswith("−") and " " not in t:
            out += f" − {t[1:]}"
        else:
            out += " + " + (f"({t})" if " " in t else t)
    return out or "0"


def _expand(terms):
    """['−(1/2 + 1/2·t)', '2t'] -> '−1/2 − 1/2·t + 2t' (minus dibagikan ke dalam kurung)."""
    out = []
    for term in terms:
        neg = term.startswith("−")
        body = term[1:].strip() if neg else term
        bracketed = body.startswith("(") and body.endswith(")")
        inner = body[1:-1].strip() if bracketed else body
        pairs, sign, buf = [], "+", ""
        for ch in inner:
            if ch in "+−-":
                if buf.strip():
                    pairs.append((sign, buf.strip()))
                    buf = ""
                sign = "+" if ch == "+" else "−"
            elif ch != " ":
                buf += ch
        if buf.strip():
            pairs.append((sign, buf.strip()))
        for k, (s, piece) in enumerate(pairs):
            # minus di depan kurung membalik SEMUA suku; minus di depan suku tunggal hanya suku itu
            if neg and (bracketed or k == 0):
                s = "−" if s == "+" else "+"
            out.append((s, piece))
    if not out:
        return "0"
    txt = ("−" if out[0][0] == "−" else "") + out[0][1]
    for s, piece in out[1:]:
        txt += (" − " if s == "−" else " + ") + piece
    return txt


def _check_card(idx, c, params, solution=None, var_names=None, A=None, source=""):
    """Kartu dengan langkah bernomor: dari asal parameter sampai ruas kiri = ruas kanan."""
    ok = c["ok"]
    state = "ok" if ok else "bad"
    badge = (f'{icon("circle-check")}Cocok' if ok else f'{icon("circle-x")}Tidak cocok')
    title = source or mathv(c["eq"])
    steps = []
    names_ = var_names or []

    # 1) Dari mana parameternya: variabel bebas tanpa pivot jadi parameter.
    if params:
        names = " dan ".join(f"<i>{p}</i>" for p in params)
        steps.append(_row("Parameter", f"{names} bebas, nilainya boleh apa saja", "", 1))

    # 2) Bentuk solusi hanya untuk variabel yang memang ada di persamaan ini.
    n = 2
    if solution is not None and names_:
        lhs_eq = c["eq"].split("=")[0]
        present = [v for v in names_ if re.search(rf"(?<![a-z]){re.escape(v)}(?![a-z])", lhs_eq)]
        parts = [f"<i>{v}</i> = {mathv(expr(solution[names_.index(v)], params))}" for v in present]
        if parts:
            steps.append(_row("Ganti variabel", " · ".join(parts), "", n))
            n += 1
    steps.append(_row("Masukkan ke persamaan", mathv(_substituted(c["items"])), "is-quote", n))
    n += 1

    # 3) Langkah aljabar: buka kurung, kumpulkan suku, lalu jelaskan mengapa parameter habis.
    combined = _combine(c["terms"], params) if params else None
    if combined:
        terms = c["terms"]
        expanded = _expand(terms)
        if any(" " in t for t in terms) and len(terms) > 1:
            steps.append(_row("Buka kurung", mathv(expanded), "", n))
            n += 1
        const, coef = combined
        # Untuk tiap parameter: tunjukkan koefisiennya dari tiap variabel, lalu jumlahnya.
        for p in params:
            parts = [cf for term, cf in zip(terms, [_coef_of(t, p) for t in terms]) if cf]
            if not parts:
                continue
            # tulis dengan tanda yang benar: '-2 + 1 + 1', bukan '+ -2 + 1'
            expr_txt = ""
            for v in parts:
                body = math(fmt(abs(v)))
                if not expr_txt:
                    expr_txt = ("−" if v < 0 else "") + body
                else:
                    expr_txt += (" − " if v < 0 else " + ") + body
            total = coef[p]
            if total == 0:
                body = f"{expr_txt} = 0, jadi <i>{p}</i> hilang"
                steps.append(_row(f"Kumpulkan <i>{p}</i>", body, "is-ok", n))
            else:
                steps.append(_row(f"Kumpulkan <i>{p}</i>",
                                  f"{expr_txt} = {math(fmt(total))}<i>{p}</i>", "", n))
            n += 1
        steps.append(_row("Suku tersisa", _poly(const, coef, params), "is-strong", n))
        n += 1
    elif len(c["terms"]) > 1:
        # Tanpa parameter, hasil penjumlahan suku langsung dibandingkan dengan ruas kanan.
        steps.append(_row("Hitung per suku", f'{mathv(_sum(c["terms"]))} = {math(c["lhs"])}', "is-strong", n))

    return (f'<article class="vcheck {state}">'
            f'<header class="vcheck-h"><span class="vcheck-t">{idx}. {title}</span>'
            f'<span class="vbadge {state}">{badge}</span></header>'
            f'<ol class="vsteps">{"".join(steps)}</ol>'
            f'<footer class="vcheck-f">'
            f'<span class="vf-side"><small>Ruas kiri</small><b>{mathv(c["lhs"])}</b></span>'
            f'<span class="vf-op">{"=" if ok else "≠"}</span>'
            f'<span class="vf-side"><small>Ruas kanan</small><b>{math(c["rhs"])}</b></span>'
            f'</footer></article>')


def verify_html(checks, params, solution=None, var_names=None, A=None):
    """Ringkasan, lalu satu kartu per persamaan dengan langkah bernomor."""
    total, good = len(checks), sum(c["ok"] for c in checks)
    ok = good == total
    if ok and params:
        title = f"Semua {total} baris matriks terpenuhi untuk setiap nilai {' dan '.join(params)}"
        sub = ("Tiap baris matriks [A | c], setelah solusi disubstitusikan, menghasilkan "
               "ruas kiri = ruas kanan. Parameter saling meniadakan.")
    elif ok:
        title = f"Semua {total} baris matriks terpenuhi"
        sub = ("Tiap baris matriks [A | c], setelah solusi disubstitusikan, menghasilkan "
               "ruas kiri = ruas kanan.")
    else:
        title = f"{total - good} dari {total} baris matriks tidak terpenuhi"
        sub = "Ruas kiri tidak sama dengan ruas kanan pada kartu yang ditandai merah."
    tone = "ok" if ok else "bad"
    summary = (f'<div class="vsum {tone}"><span class="vsum-ic">{icon("circle-check" if ok else "circle-x")}</span>'
               f'<div class="vsum-t"><b>{title}</b><span>{sub}</span></div></div>')
    names_ = var_names or []
    cards = [_check_card(i, c, params, solution, names_, A,
                         source=f'Baris {i} matriks · {mathv(c["eq"])}')
             for i, c in enumerate(checks, 1)]
    return f'{summary}<div class="vlist">{"".join(cards)}</div>'


def verify_guide_html(params):
    """Panduan singkat cara membaca tab Verifikasi."""
    extra = ("<li><b>Coba nilai parameter:</b> Isi angka di kotak uji untuk melihat satu jawaban "
             "konkret yang dicek langsung ke persamaan asli.</li>") if params else ""
    return (f'<div class="read-guide">'
            f'<div class="read-guide-h">{icon("book-open")}<b>Cara baca hasil verifikasi</b></div>'
            f'<ul>'
            f'<li><b>Substitusi:</b> Solusi menggantikan variabel di persamaan asli.</li>'
            f'<li><b>Suku digabung:</b> Suku sejenis dijumlahkan; bila hasilnya sama dengan ruas kanan, '
            f'persamaan <b>Cocok</b>.</li>'
            f'{extra}'
            f'</ul></div>')


def _concept_matrix(rows, pivot=None, caption=""):
    """Ilustrasi matriks augmented kecil untuk sidebar (bracket sama seperti aplikasi)."""
    cap = f'<span class="cp-cap">{caption}</span>' if caption else ""
    return (f'<div class="cp-mat">{cap}'
            f'{matrix_html(rows, pivot=pivot, var_names=names(len(rows[0]) - 1))}</div>')


def _concept_conversion(rows, caption=""):
    """Persamaan dalam kurawal -> panah -> matriks augmented."""
    from solver import equation
    # tampilkan tiap persamaan di barisnya sendiri, dikurung kiri
    lines = "".join(f'<span class="cv-eq">{mathv(equation(r))}</span>' for r in rows)
    cap = f'<span class="cp-cap">{caption}</span>' if caption else ""
    return (f'<div class="cp-mat">{cap}'
            f'<div class="cv">'
            f'<span class="cv-brace" aria-hidden="true">&#123;</span>'
            f'<span class="cv-eqs">{lines}</span>'
            f'<span class="cv-arrow" aria-hidden="true">&#8594;</span>'
            f'{matrix_html(rows, var_names=names(len(rows[0]) - 1))}'
            f'</div></div>')


CONCEPTS = [
    ("Input yang diterima", "book-open", (
        "<ul class='cp-list'>"
        "<li><b>Bulat:</b> 3, -2, 10</li>"
        "<li><b>Desimal:</b> 0,5 (titik juga boleh: 0.5)</li>"
        "<li><b>Pecahan:</b> 1/2, -3/4</li>"
        "<li><b>Kosong</b> dibaca sebagai 0</li>"
        "<li><b>Ditolak:</b> huruf, 1/0, 1/2/3</li>"
        "</ul>"
    )),
    ("Matriks augmented", "grid", (
        "<p>Persamaan ditulis tanpa variabelnya, hanya angkanya, lalu konstanta ruas kanan "
        "ditempel sebagai kolom terakhir yang dipisah garis: <b>[A | c]</b>.</p>"
        + _concept_conversion([[1, 2, 5], [3, -1, 1]],
                              caption="koefisien ke matriks augmented")
        + "<p>Kolom x, y memuat koefisien; kolom c memuat konstanta. Baris diberi "
        "label R1, R2, dan seterusnya.</p>"
    )),
    ("Operasi baris elementer", "sliders", (
        "<ul class='cp-list'>"
        "<li><b>Tukar</b> dua baris: <i>R1</i> &#8596; <i>R2</i></li>"
        "<li><b>Kali</b> satu baris dengan bilangan bukan nol: <i>R2</i> &#8594; 1/2 <i>R2</i></li>"
        "<li><b>Jumlah kelipatan</b> baris lain: <i>R2</i> &#8594; <i>R2</i> - 3<i>R1</i></li>"
        "</ul><p>Ketiganya tidak mengubah himpunan penyelesaian.</p>"
    )),
    ("Eliminasi Gauss-Jordan", "sigma", (
        "<p>Langkahnya, untuk tiap kolom dari kiri ke kanan:</p>"
        "<ul class='cp-list'>"
        "<li><b>Pilih pivot</b>: angka bukan nol paling atas di kolom itu</li>"
        "<li><b>Jadikan 1</b>: bagi seluruh baris dengan nilai pivot</li>"
        "<li><b>Nolkan kolomnya</b>: kurangi kelipatan baris pivot dari baris lain, "
        "di bawah <i>dan</i> di atas pivot</li>"
        "<li><b>Ulangi</b> untuk kolom berikutnya hingga tidak ada pivot tersisa</li>"
        "</ul>"
        "<p>Hasil akhirnya matriks RREF yang langsung menunjukkan solusi.</p>"
        + _concept_matrix([[1, 0, 2], [0, 1, 3]], pivot=[(0, 0), (1, 1)],
                          caption="hasil akhir: x = 2, y = 3")
    )),
    ("RREF", "circle-check", (
        "<p><b>Reduced Row Echelon Form</b> adalah bentuk paling sederhana yang bisa dicapai "
        "dengan operasi baris elementer. Ciri-cirinya: baris tidak nol selalu diawali angka 1 "
        "dan 1 itu satu-satunya angka bukan nol di kolomnya, tiap 1 bergeser ke kanan pada baris "
        "berikutnya, dan baris nol diletakkan paling bawah.</p>"
        "<p>Karena kolom variabel sudah bersih, bentuk ini dibaca langsung sebagai solusi: "
        "kolom x dan y hanya berisi hasil akhirnya.</p>"
        + _concept_matrix([[1, 0, 2], [0, 1, 3]], pivot=[(0, 0), (1, 1)],
                          caption="dibaca: x = 2 dan y = 3")
        + "<p>Bila ada kolom tanpa angka 1 (tidak punya pivot), kolom itu menjadi parameter "
        "bebas dan jawabannya ditulis sebagai bentuk umum.</p>"
    )),
    ("Jenis solusi", "infinity", (
        "<p><b>Solusi tunggal</b> &mdash; setiap kolom variabel memiliki 1 utama (pivot), "
        "sehingga semua variabel bernilai pasti.</p>"
        + _concept_matrix([[1, 0, 2], [0, 1, 3]], pivot=[(0, 0), (1, 1)])
        + "<p><b>Solusi banyak</b> &mdash; ada kolom tanpa pivot (variabel bebas atau parameter) "
        "dan tidak ada baris kontradiksi.</p>"
        + _concept_matrix([[1, 0, 1, 4], [0, 1, -1, 2], [0, 0, 0, 0]], pivot=[(0, 0), (1, 1)])
        + "<p><b>Tidak ada solusi</b> &mdash; muncul baris dengan semua koefisien 0 tetapi "
        "konstantanya bukan 0 (misalnya 0 = 1), artinya sistem mustahil.</p>"
        + _concept_matrix([[1, 1, 3], [0, 0, 1]], pivot=[(0, 0)])
    )),
    ("Cara verifikasi", "circle-check", (
        "<p>Setelah solusi didapat, buka tab <b>Verifikasi</b>. Tiap persamaan asli dicek "
        "dengan mengganti variabelnya memakai solusi tadi.</p>"
        "<ul class='cp-list'>"
        "<li><b>Ganti variabel</b>: setiap variabel ditulis dengan nilainya atau bentuk "
        "parameter-nya</li>"
        "<li><b>Masukkan ke persamaan</b>: hasil penggantian ditulis apa adanya</li>"
        "<li><b>Jumlahkan suku sejenis</b>: konstanta dan parameter digabung terpisah</li>"
        "<li><b>Bandingkan ruas</b>: bila ruas kiri sama dengan ruas kanan, persamaan itu "
        "bertanda Cocok</li>"
        "</ul>"
        "<p>Untuk solusi banyak, suku parameter saling meniadakan hingga tersisa konstanta. "
        "Kalau muncul baris 0 = bukan nol, sistem tidak punya solusi sehingga tidak ada yang "
        "bisa diverifikasi.</p>"
    )),
]


def concepts_html():
    """Dropdown materi konsep dasar untuk sidebar, dengan ikon dan ilustrasi."""
    items = "".join(
        f'<details class="concept"><summary>{icon(ic)}<span>{title}</span></summary>'
        f'<div class="cp-body">{body}</div></details>'
        for title, ic, body in CONCEPTS
    )
    return f'<div class="concepts">{items}</div>'
