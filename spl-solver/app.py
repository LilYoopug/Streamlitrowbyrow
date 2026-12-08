import streamlit as st
import streamlit_shadcn_ui as ui

from solver import VARS, equation, fmt, expr, parse, solve, verify

EXAMPLES = {
    2: {"Solusi tunggal": [[1, 2, 5], [3, -1, 1]],
        "Solusi banyak": [[1, 1, 2], [2, 2, 4]],
        "Tidak ada solusi": [[1, 1, 1], [1, 1, 2]],
        "Hasil pecahan": [[2, 1, 1], [1, -3, 2]],
        "Perlu tukar baris": [[0, 2, 4], [3, 1, 5]],
        "Kosong": [[""] * 3] * 2},
    3: {"Solusi tunggal": [[1, 1, 1, 6], [2, -1, 1, 3], [1, 2, -1, 2]],
        "Solusi banyak": [[1, 1, 1, 3], [2, 2, 2, 6], [1, -1, 0, 1]],
        "Tidak ada solusi": [[1, 1, 1, 1], [1, 1, 1, 2], [1, -1, 0, 0]],
        "Perlu tukar baris": [[0, 1, 1, 5], [1, 0, 1, 4], [1, 1, 0, 3]],
        "Kosong": [[""] * 4] * 3},
}

CSS = """<style>
.block-container{max-width:760px;padding-top:3rem}
h1{letter-spacing:-.02em;text-wrap:balance}
.st-key-grid [data-testid="stHorizontalBlock"]{flex-wrap:nowrap;gap:.5rem}
.st-key-grid [data-testid="stColumn"]{min-width:0;flex:1 1 0}
.eq{font-size:1.05rem;line-height:1.8;font-variant-numeric:tabular-nums}
.wrap{overflow-x:auto;padding:2px 0 6px}
.mx{border-collapse:collapse;border-left:2px solid #14213d;border-right:2px solid #14213d;border-radius:8px;font-variant-numeric:tabular-nums}
.mx td{border:0!important;padding:.35rem .9rem;text-align:center;min-width:3.2rem;white-space:nowrap}
.mx td:last-child{border-left:2px solid #14213d!important}
.mx tr.changed td{background:#e3eeff}
.mx td.pivot{background:#ffd166;font-weight:700}
.answer{font-size:1.6rem;font-weight:600;line-height:1.7;font-variant-numeric:tabular-nums;color:#14213d}
</style>"""


def matrix_html(m, changed=None, pivot=None):
    rows = ""
    for i, row in enumerate(m):
        cells = "".join(f'<td class="{"pivot" if pivot == (i, j) else ""}">{fmt(v)}</td>'
                        for j, v in enumerate(row))
        rows += f'<tr class="{"changed" if i == changed else ""}">{cells}</tr>'
    return f'<div class="wrap"><table class="mx" aria-label="Matriks augmented">{rows}</table></div>'


st.set_page_config(page_title="SPL Solver Gauss-Jordan", page_icon="🧮")
st.html(CSS)
st.title("SPL Solver Gauss-Jordan")
st.write("Isi koefisien, lalu ikuti setiap operasi baris elementer (OBE) sampai solusinya.")

n = ui.tabs([2, 3], format_func=lambda k: f"{k} variabel", key="n")
name = ui.select("Contoh soal", list(EXAMPLES[n]), key=f"example{n}")

raw = []
with st.container(key="grid"):
    for i in range(n):
        cols = st.columns(n + 1)
        labels = [f"{v} (P{i+1})" for v in VARS[:n]] + [f"hasil (P{i+1})"]
        row = []
        for j, (col, label) in enumerate(zip(cols, labels)):
            with col:
                row.append(ui.input(label, value=str(EXAMPLES[n][name][i][j]), placeholder="0",
                                    max_length=20, key=f"c{n}-{name}-{i}-{j}"))
        raw.append(row)
st.caption("P1 = persamaan pertama. Boleh bilangan bulat, desimal, atau pecahan (1/2). Kotak kosong dihitung 0.")

try:
    A = [[parse(v) for v in row] for row in raw]
except ValueError as e:
    ui.alert("Input belum valid", str(e), variant="destructive", key="err")
    st.stop()

st.html('<div class="eq">' + "<br>".join(equation(r) for r in A) + "</div>")
res = solve(A)
kind = res["kind"]

st.subheader({"unique": "Solusi tunggal", "many": "Solusi banyak", "none": "Tidak ada solusi"}[kind])
if kind == "none":
    i = res["bad_row"]
    ui.alert("Sistem tidak konsisten",
             f"Baris {i+1} menjadi 0 = {fmt(res['rref'][i][n])}, dan itu mustahil.",
             variant="destructive", key="none")
else:
    lines = [f"{v} = {expr(s, res['params'])}" for v, s in zip(VARS, res["solution"])]
    st.html('<div class="answer">' + "<br>".join(lines) + "</div>")
    if kind == "many":
        st.write(f"Parameter {', '.join(res['params'])} boleh bernilai bilangan real apa pun.")

view = ui.tabs(["Langkah OBE", "Verifikasi"], key="view")
if view == "Langkah OBE":
    st.markdown("**Matriks augmented awal**")
    st.html(matrix_html(A))
    if not res["steps"]:
        st.write("Matriks sudah berbentuk eselon baris tereduksi, tidak perlu OBE.")
    for k, s in enumerate(res["steps"], 1):
        st.markdown(f"**Langkah {k}.** {s['text']}")
        if s["notation"]:
            st.caption(s["notation"])
        st.html(matrix_html(s["matrix"], s["changed"], s["pivot"]))
    st.markdown("**Bentuk eselon baris tereduksi (hasil akhir)**")
    st.html(matrix_html(res["rref"]))
    st.caption("Kuning: pivot. Biru: baris yang baru diubah.")
elif kind == "none":
    st.write("Tidak ada solusi, jadi tidak ada nilai yang bisa disubstitusikan.")
else:
    for k, c in enumerate(verify(A, res), 1):
        st.markdown(f"**Persamaan {k}:** {equation(A[k-1])}")
        st.html(f'<div class="eq">{c["sub"]} = {c["lhs"]}<br>'
                f'Ruas kanan = {c["rhs"]} {"✅ cocok" if c["ok"] else "❌ tidak cocok"}</div>')
