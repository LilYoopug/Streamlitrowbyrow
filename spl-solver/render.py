"""Tampilan HTML: pecahan bersusun (MathML), ikon Lucide, dan kartu verifikasi. Tanpa dependensi UI."""
import re

from solver import fmt

# Path ikon dari Lucide (set ikon shadcn/ui). st.html membuang <svg> dan MathML, jadi ikon dipasang
# sebagai CSS mask pada <span class="ic">; warnanya mengikuti currentColor.
_ICONS = {
    "circle-check": "<circle cx='12' cy='12' r='10'/><path d='m9 12 2 2 4-4'/>",
    "circle-x": "<circle cx='12' cy='12' r='10'/><path d='m15 9-6 6'/><path d='m9 9 6 6'/>",
    "infinity": "<path d='M6 16c5 0 7-8 12-8a4 4 0 0 1 0 8c-5 0-7-8-12-8a4 4 0 1 0 0 8'/>",








    "sigma": "<path d='M18 7V5a1 1 0 0 0-1-1H6.5a.5.5 0 0 0-.4.8l4.5 6a2 2 0 0 1 0 2.4l-4.5 6a.5.5 0 0 0 .4.8H17a1 1 0 0 0 1-1v-2'/>",
}


def icon_css():
    rules = ""
    for name, body in _ICONS.items():
        svg = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
               f"stroke-width='2' stroke-linecap='round' stroke-linejoin='round'>{body}</svg>")
        uri = "data:image/svg+xml," + svg.replace("<", "%3C").replace(">", "%3E").replace("#", "%23")
        rules += f'.ic-{name}{{-webkit-mask-image:url("{uri}");mask-image:url("{uri}")}}'
    return rules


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


def matrix_html(m, changed=None, pivot=None):
    """Matriks dengan label baris (B1, B2, ...). pivot: satu sel (i, j) atau daftar sel."""
    pv = {pivot} if isinstance(pivot, tuple) else set(pivot or ())
    rows = ""
    for i, row in enumerate(m):
        cells = "".join(f'<td class="{"pivot" if (i, j) in pv else ""}">{math(fmt(v))}</td>'
                        for j, v in enumerate(row))
        rows += f'<tr class="{"changed" if i == changed else ""}"><th scope="row">{rowname(i + 1)}</th>{cells}</tr>'
    return f'<div class="wrap"><table class="mx" aria-label="Matriks augmented">{rows}</table></div>'


_ROW = re.compile(r"R(\d)")


def rowname(k):
    """R_k dengan R miring dan subskrip."""
    return f"<i>R</i><sub>{k}</sub>"


def ero(text):
    """'R2 → R2 − 2/3R1' -> R miring bersubskrip dan pecahan bersusun."""
    return math(_ROW.sub(lambda m: rowname(m[1]), text))


def step_html(k, s):
    """Satu kartu per OBE: nomor, keterangan, rumus operasi (notasi R_i), matriks hasil."""
    chip = f'<span class="ob-op">{ero(s["notation"])}</span>' if s["notation"] else ""
    return (f'<div class="ob"><div class="ob-h"><span class="ob-n">{k}</span>'
            f'<p class="ob-t">{math(s["text"])}</p>{chip}</div>'
            f'{matrix_html(s["matrix"], s["changed"], s["pivot"])}</div>')


def block_html(title, body, sub="", final=False):
    lead = f'<span class="ob-n ok">{icon("circle-check")}</span>' if final else ""
    sub = f'<span class="ob-sub">{sub}</span>' if sub else ""
    return (f'<div class="ob{" final" if final else ""}"><div class="ob-h">{lead}'
            f'<p class="ob-t"><b>{title}</b>{sub}</p></div>{body}</div>')


def legend_html():
    return ('<div class="legend"><span><i class="sw pv"></i>Pivot</span>'
            '<span><i class="sw ch"></i>Baris yang baru diubah</span></div>')


_KINDS = {"unique": ("circle-check", "Solusi tunggal", "ok"),
          "many": ("infinity", "Solusi banyak", "many"),
          "none": ("circle-x", "Tidak ada solusi", "bad")}


def result_html(kind, lines, params):
    ic, title, tone = _KINDS[kind]
    rows = "".join(f'<div class="sol">{mathv(line)}</div>' for line in lines)
    note = ""
    if params:
        names = ", ".join(f"<i>{p}</i>" for p in params)
        note = f'<p class="res-note">Parameter {names} boleh bernilai bilangan real apa pun.</p>'
    return f'<div class="res {tone}"><div class="res-h">{icon(ic)}<b>{title}</b></div>{rows}{note}</div>'


def hero_html():
    """Judul halaman polos: judul dan deskripsi, tanpa kartu."""
    return ('<header class="hero"><h1>SPL Solver Gauss-Jordan</h1>'
            '<p>Selesaikan sistem persamaan linear 2, 3, atau 4 variabel. Isi koefisien, lalu ikuti setiap '
            'operasi baris elementer (OBE) sampai solusinya.</p></header>')


def section_html(title, hint=""):
    hint = f'<span class="sec-hint">{hint}</span>' if hint else ""
    return f'<div class="sec"><b>{title}</b>{hint}</div>'


def system_html(equations):
    body = "<br>".join(mathv(e) for e in equations)
    return (f'<div class="sysbox"><div class="sysbox-h">{icon("sigma")}Sistem persamaan yang akan diselesaikan</div>'
            f'<div class="sys">{body}</div></div>')


def _factor(coef, value):
    c = f"({coef})" if coef.startswith("−") else coef
    v = f"({value})" if (" " in value or value.startswith("−") or "/" in value) else value
    return f"{c} × {v}"


def _sum(terms):
    out = ""
    for t in terms:
        multi = " " in t
        if not out:
            out = t
        elif t.startswith("−") and not multi:
            out += f" − {t[1:]}"
        else:
            out += f" + {f'({t})' if multi else t}"
    return out or "0"


def verify_html(checks, params):
    """Ringkasan + satu kartu per persamaan: persamaan asli, substitusi, penjumlahan, ruas kiri vs kanan."""
    total, good = len(checks), sum(c["ok"] for c in checks)
    if good == total:
        scope = (f" Berlaku untuk semua nilai {', '.join(params)}." if params else "")
        head = (icon("circle-check"), "ok", f"Semua {total} persamaan terpenuhi",
                "Setelah solusi disubstitusikan ke persamaan asli, ruas kiri sama dengan ruas kanan." + scope)
    else:
        head = (icon("circle-x"), "bad", f"{total - good} dari {total} persamaan tidak terpenuhi",
                "Ruas kiri tidak sama dengan ruas kanan pada persamaan yang ditandai.")
    out = [f'<div class="vsum {head[1]}">{head[0]}<div><b>{head[2]}</b><span>{head[3]}</span></div></div>']
    for k, c in enumerate(checks, 1):
        state = "ok" if c["ok"] else "bad"
        badge = (f'{icon("circle-check")}Cocok' if c["ok"] else f'{icon("circle-x")}Tidak cocok')
        sub = " + ".join(_factor(a, v) for a, v in c["items"]) or "0"
        rows = [("Persamaan", c["eq"]), ("Substitusi", sub)]
        if len(c["terms"]) > 1:
            rows.append(("Hitung per suku", _sum(c["terms"])))
        body = "".join(f'<div class="vrow"><span class="vlabel">{lbl}</span>'
                       f'<span class="vval">{mathv(val)}</span></div>' for lbl, val in rows)
        out.append(
            f'<div class="vcard {state}"><div class="vhead"><span class="vt">Persamaan {k}</span>'
            f'<span class="vbadge {state}">{badge}</span></div>{body}'
            f'<div class="vres"><div><small>Ruas kiri</small><b>{mathv(c["lhs"])}</b></div>'
            f'<span class="vop">{"=" if c["ok"] else "≠"}</span>'
            f'<div><small>Ruas kanan</small><b>{math(c["rhs"])}</b></div></div></div>')
    return "".join(out)
