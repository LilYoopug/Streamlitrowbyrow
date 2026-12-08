from pathlib import Path

import streamlit as st
import streamlit_shadcn_ui as ui

from render import (block_html, concepts_html, equations_latex, floating_top_html, guide_html, hero_html, icon_css,
                    icon, input_symbols_html, legend_html, mathv, matrix_html, result_html,
                    section_html, step_html, verify_guide_html, verify_html)
from solver import equation, expr, fmt, names, parse, solve, verify

EXAMPLES = {
    (2, 2): {
        "Solusi tunggal": [[1, 2, 5], [3, -1, 1]],
        "Solusi banyak": [[1, 1, 2], [2, 2, 4]],
        "Tidak ada solusi": [[1, 1, 1], [1, 1, 2]],
        "Hasil pecahan": [[2, 1, 1], [1, -3, 2]],
        "Perlu tukar baris": [[0, 2, 4], [3, 1, 5]],
    },
    (2, 3): {
        "Solusi banyak": [[1, 1, 1, 4], [1, -1, 2, 3]],
        "Tidak ada solusi": [[1, 1, 1, 1], [1, 1, 1, 2]],
        "Perlu tukar baris": [[0, 1, 1, 3], [1, 0, 1, 2]],
    },
    (2, 4): {
        "Solusi banyak": [[1, 1, 1, 1, 6], [0, 1, -1, 2, 3]],
        "Tidak ada solusi": [[1, -1, 1, 0, 2], [2, -2, 2, 0, 5]],
        "Perlu tukar baris": [[0, 1, 2, 1, 4], [1, 0, 1, -1, 1]],
    },
    (3, 2): {
        "Solusi tunggal": [[1, 2, 5], [3, -1, 1], [2, 1, 4]],
        "Solusi banyak": [[1, 1, 2], [2, 2, 4], [-1, -1, -2]],
        "Tidak ada solusi": [[1, 1, 2], [1, -1, 0], [2, 1, 5]],
        "Perlu tukar baris": [[0, 2, 4], [3, 1, 5], [1, 1, 3]],
    },
    (3, 3): {
        "Solusi tunggal": [[1, 1, 1, 6], [2, -1, 1, 3], [1, 2, -1, 2]],
        "Solusi banyak": [[1, 1, 1, 3], [2, 2, 2, 6], [1, -1, 0, 1]],
        "Tidak ada solusi": [[1, 1, 1, 1], [1, 1, 1, 2], [1, -1, 0, 0]],
        "Perlu tukar baris": [[0, 1, 1, 5], [1, 0, 1, 4], [1, 1, 0, 3]],
    },
    (3, 4): {
        "Solusi banyak": [[1, 1, 1, 1, 10], [0, 1, -1, 1, 2], [1, 0, 2, 0, 8]],
        "Tidak ada solusi": [[1, 1, 1, 1, 4], [1, 1, 1, 1, 5], [0, 1, -1, 0, 0]],
        "Perlu tukar baris": [[0, 1, 1, 1, 6], [1, 0, 1, 1, 7], [1, 1, 0, 1, 8]],
    },
    (4, 2): {
        "Solusi tunggal": [[1, 1, 3], [2, -1, 0], [1, 2, 5], [3, 1, 5]],
        "Solusi banyak": [[1, -2, 1], [2, -4, 2], [-1, 2, -1], [0, 0, 0]],
        "Tidak ada solusi": [[1, 1, 3], [2, -1, 0], [1, 2, 5], [1, 1, 4]],
    },
    (4, 3): {
        "Solusi tunggal": [[1, 1, 1, 6], [2, -1, 1, 3], [1, 2, -1, 2], [3, 1, 0, 5]],
        "Solusi banyak": [[1, 1, 1, 3], [2, 2, 2, 6], [1, -1, 0, 1], [0, 2, 1, 2]],
        "Tidak ada solusi": [[1, 1, 1, 6], [2, -1, 1, 3], [1, 2, -1, 2], [1, 1, 1, 7]],
    },
    (4, 4): {
        "Solusi tunggal": [[1, 1, 1, 1, 10], [-1, 2, -1, 1, -1], [1, 1, 2, -1, 6], [2, 3, 1, -2, 7]],
        "Solusi banyak": [[1, 1, 1, 1, 10], [0, 1, -1, 0, -1], [-1, 0, 0, 1, -1], [-1, 1, -1, 1, -2]],
        "Tidak ada solusi": [[1, 1, 1, 1, 4], [1, 1, 1, 1, 5], [0, 1, -1, 0, 0], [-1, 0, 0, 1, 0]],
        "Hasil pecahan": [[1, 2, 1, 1, 3], [0, 1, -3, 2, 1], [2, 1, 1, -1, 2], [-1, 0, 1, 1, 1]],
        "Perlu tukar baris": [[0, 1, 1, 1, 6], [1, 0, 1, 1, 9], [1, 1, 0, 1, 8], [1, 1, 1, 0, 7]],
    },
}
for (m_k, n_k), ex in EXAMPLES.items():
    ex["Kosong"] = [[""] * (n_k + 1) for _ in range(m_k)]

# Kasus uji: persamaan tetap, dipakai untuk memeriksa hasil manual vs aplikasi.
TEST_CASES = {
    (2, 2): {
        "Kasus uji 1": [[1, 2, 5], [3, -1, 1]],
        "Kasus uji wajib 2": [[2, 1, 1], [1, -3, 2]],
        "Kasus uji 3": [[1, 1, 2], [2, 2, 4]],
        "Kasus uji 4": [[1, 1, 1], [1, 1, 2]],
    },
    (2, 3): {},
    (3, 3): {
        "Kasus uji wajib 5": [[1, 1, 1, 6], [2, -1, 1, 3], [1, 2, -1, 2]],
    },
    (2, 4): {},
    (3, 2): {},
    (3, 4): {},
    (4, 2): {},
    (4, 3): {},
    (4, 4): {},
}

CSS = "<style>" + (Path(__file__).parent / "style.css").read_text(encoding="utf-8") + icon_css() + "</style>"

_ICON = Path(__file__).parent / "assets" / "favicon-256.png"
st.set_page_config(
    page_title="RowByRow",
    page_icon=str(_ICON) if _ICON.exists() else ":material/calculate:",
)
st.html(CSS)
st.html(hero_html())
st.html(guide_html())

st.session_state.setdefault("reset_nonce", 0)

# Daftar kasus uji dengan bentuk matriksnya, dipakai untuk menyesuaikan ukuran.
ALL_CASES = {}
for (cm, cn), cases in TEST_CASES.items():
    for label, rows in cases.items():
        ALL_CASES[label] = (cm, cn, rows)
CASE_LABELS = list(ALL_CASES)


def _ss_get(key, default):
    """Ambil nilai komponen shadcn dari session state (None bila belum ada)."""
    v = st.session_state.get(key)
    return default if v is None else v


def _reset_shadcn(key):
    """Hapus state internal komponen shadcn agar kembali memakai value= kita.

    ui.tabs/ui.select menyimpan pilihannya di kunci privat (sha256 dari key),
    sehingga menimpa st.session_state[key] tidak berpengaruh.
    """
    import hashlib
    from streamlit_shadcn_ui.v2._component import _PRIVATE_KEY_PREFIX
    digest = hashlib.sha256(("user\0" + key).encode("utf-8")).hexdigest()
    st.session_state.pop(_PRIVATE_KEY_PREFIX + digest, None)


with st.container(key="panel"):
    st.html(section_html("Masukkan sistem persamaan"))
    top_l, top_r = st.columns([7, 5], vertical_alignment="bottom")
    with top_l:
        with st.container(key="dims"):
            d1, d2 = st.columns(2)
            with d1:
                st.html('<div class="lbl">Jumlah persamaan</div>')
                m = ui.tabs([2, 3, 4], value=_ss_get("force_m", 2), format_func=str, key="m", label="Jumlah persamaan")
            with d2:
                st.html('<div class="lbl">Jumlah variabel</div>')
                n = ui.tabs([2, 3, 4], value=_ss_get("force_n", 2), format_func=str, key="n", label="Jumlah variabel")
    with top_r:
        # Kasus uji selalu tersedia untuk ukuran apa pun; contoh biasa mengikuti ukuran aktif.
        sel_key = "contoh_soal"
        options = list(EXAMPLES[(m, n)]) + CASE_LABELS
        prev = _ss_get("last_example", options[0])
        if prev not in options:
            prev = options[0]
        name = ui.select("Contoh soal", options, value=prev, key=sel_key)
        st.session_state["last_example"] = name

    # Memilih kasus uji ikut mengganti jumlah persamaan dan variabel.
    case_rows = None
    m_use, n_use = m, n
    if name in ALL_CASES:
        m_use, n_use, case_rows = ALL_CASES[name]
        if (m_use, n_use) != (m, n):
            st.session_state["force_m"] = m_use
            st.session_state["force_n"] = n_use
            _reset_shadcn("m")
            _reset_shadcn("n")
            st.rerun()
    preset = case_rows if case_rows else EXAMPLES[(m_use, n_use)][name]
    m, n = m_use, n_use

    nonce = st.session_state["reset_nonce"]
    raw = []
    vnames = list(names(n))
    col_weights = [0.45] + [1] * n + [1.1]
    with st.container(key="grid"):
        hcols = st.columns(col_weights)
        with hcols[0]:
            st.html('<div class="grid-col-h" aria-hidden="true"></div>')
        for hcol, hlabel in zip(hcols[1:], vnames + ["c"]):
            with hcol:
                st.html(f'<div class="grid-col-h">{hlabel}</div>')

        for i in range(m):
            cols = st.columns(col_weights)
            with cols[0]:
                st.html(f'<div class="grid-row-lbl" aria-label="Persamaan {i+1}">P{i+1}</div>')
            row = []
            for j, col in enumerate(cols[1:]):
                with col:
                    row.append(ui.input("", value=str(preset[i][j]), placeholder="0",
                                        max_length=20, key=f"c{m}-{n}-{name}-{i}-{j}-{nonce}"))
            raw.append(row)

    action_l, action_r = st.columns([1, 1], vertical_alignment="center")
    with action_l:
        if ui.button("Reset input", variant="outline", size="lg", key="reset_btn", width="stretch"):
            st.session_state["reset_nonce"] = st.session_state.get("reset_nonce", 0) + 1
            st.session_state.pop("last_result", None)
            st.rerun()
    with action_r:
        st.html('<div class="input-tips" aria-label="Format angka yang diterima">'
                '<span class="tips-group"><span class="kbd">3</span> bulat</span>'
                '<span class="tips-group"><span class="kbd">-2</span> negatif</span>'
                '<span class="tips-group"><span class="kbd">0,5</span> desimal</span>'
                '<span class="tips-group"><span class="kbd">1/2</span> pecahan</span>'
                '<span class="tips-note">Kosong = 0.</span>'
                '</div>')

    # Keterangan simbol diletakkan di bawah tombol Reset input.
    st.html(input_symbols_html(vnames, m))

try:
    A = [[parse(v) for v in row] for row in raw]
except ValueError as e:
    ui.alert("Ada kotak yang belum terbaca", str(e), variant="destructive", key="err")
    st.html(floating_top_html())
    st.stop()

# Jawaban dihitung langsung setiap kali input berubah.
res = solve(A)
kind = res["kind"]
lines = [] if kind == "none" else [f"{v} = {expr(s, res['params'])}" for v, s in zip(names(n), res["solution"])]

with st.container(key="soal"):
    # tinggi blok KaTeX berbeda per jumlah baris (48/74/95px); nilai ini juga
    # disisipkan sebagai --soal-h lewat style pada pembungkus, jadi CSS punya satu sumber.
    _soal_h = {2: 48, 3: 74, 4: 95}.get(len(A), 24 * len(A))
    st.html(f'<style>.st-key-soal{{--soal-h:{_soal_h}px}}</style>'
            f'<div id="bagian-jawaban" class="syshead"><span class="sys-lbl">Soal</span>'
            f'<span class="sys-dim">{len(A)}×{n}</span></div>')
    st.latex(equations_latex([equation(r) for r in A]))
with st.container(key="hasil"):
    st.html(result_html(kind, lines, res["params"], rref=res["rref"], pivots=res["pivots"], vnames=names(n), bad_row=res.get("bad_row"), steps=res["steps"]))
    try:
        from export_pdf import build_pdf
        st.download_button("unduh", data=build_pdf(A, res, kind),
                           file_name="spl-gauss-jordan.pdf", mime="application/pdf",
                           key="dl_pdf", icon=":material/download:",
                           help="Unduh PDF: soal, hasil, langkah OBE, verifikasi")
    except Exception as e:
        st.caption(f"PDF gagal: {type(e).__name__}: {e}")

view = ui.tabs(["Langkah OBE", "Verifikasi"], key="view")
if view == "Langkah OBE":
    total = len(res["steps"])
    st.html(legend_html(list(names(n))))
    st.html('<div id="bagian-langkah"></div>')
    st.html(block_html("Matriks augmented awal", matrix_html(A)))
    if not total:
        ui.alert("Sudah berbentuk RREF",
                 "Matriks sudah berbentuk eselon baris tereduksi, tidak perlu OBE.",
                 key="no_obe")
    real_steps = [s for s in res["steps"] if not s.get("note")]
    k = 0
    for s in res["steps"]:
        if not s.get("note"):
            k += 1
        st.html(step_html(k, s, total=len(real_steps)))
    st.html(block_html("Bentuk eselon baris tereduksi (RREF)",
                       matrix_html(res["rref"], pivot=list(enumerate(res["pivots"]))),
                       sub="Hasil akhir", final=True))

elif kind == "none":
    ui.alert("Tidak ada solusi untuk diverifikasi",
             "Tidak ada solusi, jadi tidak ada nilai yang bisa disubstitusikan.",
             key="no_verify")
else:
    st.html(verify_html(verify(A, res), res["params"], res.get("solution"), names(n), A))
    st.html(verify_guide_html(res["params"]))

st.html(floating_top_html())

# ---------------------------------------------------------------- Sidebar
with st.sidebar:
    st.html('<div class="sb-head">'
            f'<span class="sb-ic">{icon("book-open")}</span>'
            '<span class="sb-t"><span class="sb-title">Panduan</span>'
            '<span class="sb-sub">Materi ringkas untuk membaca hasil</span></span></div>')
    st.html(concepts_html())
