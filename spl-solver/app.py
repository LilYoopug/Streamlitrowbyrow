from pathlib import Path

import streamlit as st
import streamlit_shadcn_ui as ui

from render import (block_html, hero_html, icon_css, legend_html, matrix_html, result_html, section_html,
                    step_html, system_html, verify_html)
from solver import equation, fmt, expr, names, parse, solve, verify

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
    4: {"Solusi tunggal": [[1, 1, 1, 1, 10], [-1, 2, -1, 1, -1], [1, 1, 2, -1, 6], [2, 3, 1, -2, 7]],
        "Solusi banyak": [[1, 1, 1, 1, 10], [0, 1, -1, 0, -1], [-1, 0, 0, 1, -1], [-1, 1, -1, 1, -2]],
        "Tidak ada solusi": [[1, 1, 1, 1, 4], [1, 1, 1, 1, 5], [0, 1, -1, 0, 0], [-1, 0, 0, 1, 0]],
        "Hasil pecahan": [[1, 2, 1, 1, 3], [0, 1, -3, 2, 1], [2, 1, 1, -1, 2], [-1, 0, 1, 1, 1]],
        "Perlu tukar baris": [[0, 1, 1, 1, 6], [1, 0, 1, 1, 9], [1, 1, 0, 1, 8], [1, 1, 1, 0, 7]],
        "Kosong": [[""] * 5] * 4},
}

CSS = "<style>" + (Path(__file__).parent / "style.css").read_text(encoding="utf-8") + icon_css() + "</style>"


st.set_page_config(page_title="SPL Solver Gauss-Jordan", page_icon=":material/calculate:")
st.html(CSS)
st.html(hero_html())

with st.container(key="panel"):
    st.html(section_html("Masukkan sistem persamaan", "P1 = persamaan pertama, P2 = kedua, dst."))
    pick = st.columns([5, 4])
    with pick[0]:
        st.html('<div class="lbl">Jumlah variabel</div>')
        n = ui.tabs([2, 3, 4], format_func=lambda k: f"{k} variabel", key="n")
    with pick[1]:
        name = ui.select("Contoh soal", list(EXAMPLES[n]), key=f"example{n}")

    raw = []
    with st.container(key="grid"):
        for i in range(n):
            cols = st.columns(n + 1)
            labels = [f"{v} (P{i+1})" for v in names(n)] + [f"hasil (P{i+1})"]
            row = []
            for j, (col, label) in enumerate(zip(cols, labels)):
                with col:
                    row.append(ui.input(label, value=str(EXAMPLES[n][name][i][j]), placeholder="0",
                                        max_length=20, key=f"c{n}-{name}-{i}-{j}"))
            raw.append(row)
    st.caption("Boleh bilangan bulat, desimal, atau pecahan (1/2). Kotak kosong dihitung 0.")

try:
    A = [[parse(v) for v in row] for row in raw]
except ValueError as e:
    ui.alert("Input belum valid", str(e), variant="destructive", key="err")
    st.stop()

st.html(system_html([equation(r) for r in A]))
res = solve(A)
kind = res["kind"]

lines = [] if kind == "none" else [f"{v} = {expr(s, res['params'])}" for v, s in zip(names(n), res["solution"])]
st.html(result_html(kind, lines, res["params"]))
if kind == "none":
    i = res["bad_row"]
    ui.alert("Sistem tidak konsisten",
             f"Baris {i+1} menjadi 0 = {fmt(res['rref'][i][n])}, dan itu mustahil.",
             variant="destructive", key="none")

view = ui.tabs(["Langkah OBE", "Verifikasi"], key="view")
if view == "Langkah OBE":
    st.html(legend_html())
    total = len(res["steps"])
    st.html(block_html("Matriks augmented awal", matrix_html(A),
                       sub=f"Dikerjakan dalam {total} langkah" if total else ""))
    if not total:
        st.write("Matriks sudah berbentuk eselon baris tereduksi, tidak perlu OBE.")
    for k, s in enumerate(res["steps"], 1):
        st.html(step_html(k, s))
    st.html(block_html("Bentuk eselon baris tereduksi", matrix_html(res["rref"], pivot=list(enumerate(res["pivots"]))),
                       sub="Hasil akhir", final=True))
elif kind == "none":
    st.write("Tidak ada solusi, jadi tidak ada nilai yang bisa disubstitusikan.")
else:
    st.html(verify_html(verify(A, res), res["params"]))
