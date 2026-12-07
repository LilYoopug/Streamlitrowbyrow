"""Row by row — Streamlit front-end (themed to match the HTML app). All math lives in rowbyrow.py."""
import json
import random
import time
from pathlib import Path

import pandas as pd
import streamlit as st

import rowbyrow as rb

HERE = Path(__file__).parent
st.set_page_config(page_title="Row by row", page_icon="🟩", layout="wide")
st.markdown(f"<style>{(HERE / 'theme.css').read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

ROW_COLORS = ["#ff4c4b", "#fec700", "#58cc04", "#4bb0f6", "#b57bff"]
RULES = json.loads((HERE / "rules.json").read_text(encoding="utf-8"))
RULE_TONE = {"st": "#4bb0f6", "sw": "#4bb0f6", "sc": "#fec700", "el": "#f886d0", "nx": "#2dd4bf", "dn": "#b8e986"}
OP_RULE = {"swap": "sw", "scale": "sc", "add": "el"}
PRESETS = {
    "Tunggal (2 variabel)": "1 2 5 | 3 -1 1",
    "Tunggal (3 variabel)": "2 1 1 6 | 1 3 2 9 | 1 1 4 8",
    "Perlu tukar baris": "0 2 1 5 | 1 1 1 6 | 2 1 -1 1",
    "Tidak ada solusi": "1 1 2 | 2 2 5",
    "Solusi banyak": "1 1 1 3 | 2 2 2 6 | 1 -1 0 0",
}
LOGO = '<div class="logo{c}"><span class="a">Row</span><span class="b">by</span><span class="c">row</span><span class="d">.</span></div>'


# ---------- HTML builders ----------
def render_matrix(M, n, op=None, mini=False) -> str:
    names = rb.var_names(n) + ["="]
    out = [f'<div class="rbr-wrap{" mini" if mini else ""}" style="--c:{n + 1}"><div class="rbr-head"><span></span>'
           + "".join(f"<span>{h}</span>" for h in names) + "</div>"]
    for i, row in enumerate(M):
        cls = ""
        if op and (i == op.i or (op.kind == "swap" and i == op.j)):
            cls = " hot"
        elif op and op.kind == "add" and i == op.j:
            cls = " src"
        cells = []
        for j, x in enumerate(row):
            c = "rbr-cell" + (" zero" if x == 0 else "") + (" rhs" if j == n else "")
            if op and op.kind != "swap" and op.pivot == (i, j):
                c += " pv"
            cells.append(f'<div class="{c}">{rb.fmt(x)}</div>')
        out.append(f'<div class="rbr-row{cls}" style="--rc:{ROW_COLORS[i % 5]}"><div class="rbr-lbl">R{i + 1}</div>{"".join(cells)}</div>')
    return "".join(out) + "</div>"


def render_viz(M, n) -> str:
    """Read-only tile preview of [A | b], like the big matrix in the HTML app."""
    names = rb.var_names(n)
    cells = [f'<i class="h" style="grid-row:1;grid-column:{j + 1}">{h}</i>' for j, h in enumerate(names)]
    cells.append(f'<i class="h" style="grid-row:1;grid-column:{n + 2}">b</i>')
    cells.append(f'<b style="grid-column:{n + 1}"></b>')
    for i, row in enumerate(M):
        for j, x in enumerate(row):
            col = j + 1 if j < n else n + 2
            cells.append(f'<i style="grid-row:{i + 2};grid-column:{col};--rc:{ROW_COLORS[i % 5]}">{rb.fmt(x)}</i>')
    return f'<div class="viz{" m5" if n >= 4 or len(M) >= 4 else ""}" style="--n:{n}">{"".join(cells)}</div>'


def render_answer(sol, n) -> str:
    if sol.kind == "none":
        body, sub = "", "Tidak ada solusi: ada baris 0 0 0 | c dengan c ≠ 0."
    else:
        chips = "".join(f'<span class="chip">{nm} <em>= {v}</em></span>' for nm, v in zip(rb.var_names(n), sol.values))
        body = f'<div class="res">{chips}</div>'
        sub = "Solusi tunggal" if sol.kind == "one" else "Solusi banyak: ada variabel bebas (parameter)."
    return f'<div class="ans" data-k="{sol.kind}"><h4>Solusi</h4>{body}<div>{sub}</div></div>'


def op_box(op) -> str:
    return f'<span class="rbr-op {op.kind}">{op.label}</span><div class="rbr-why">{op.why}</div>'


def render_trail(steps, n, upto, finished) -> str:
    cards = []
    for k in range(upto):
        nxt = steps[k + 1].op
        title = "Awal" if k == 0 else f"Setelah langkah {k}"
        tone = {"swap": "#4bb0f6", "scale": "#fec700", "add": "#f886d0"}[nxt.kind]
        cards.append(f'<div class="rbr-card" style="--tone:{tone}"><div class="t">{title}</div>'
                     f'{render_matrix(steps[k].rows, n, None if finished else nxt, mini=True)}'
                     f'<div class="box"><span class="rbr-op {nxt.kind}">{nxt.label}</span><p>{nxt.why}</p></div></div>')
    return f'<div class="trail">{"".join(cards)}</div>'


def render_rules(active) -> str:
    items = []
    for k, (key, title, label, text, fx, _anim, why) in enumerate(RULES):
        pre = "Selalu:" if key == "st" else "Jika ya:"
        items.append(f'<li class="{"on" if key == active else ""}" style="--rc:{RULE_TONE[key]}"><div class="rh"><span class="nb">{k}</span>'
                     f'<h4>{title}</h4></div><p class="act"><b>{pre} {label}.</b> {text}</p><p class="fx">{fx}</p>'
                     f'<p class="wy">{why}</p></li>')
    return f'<ol class="rl">{"".join(items)}</ol>'


def parse_preset(text):
    return [r.split() for r in text.split("|")]


# ---------- state ----------
ss = st.session_state
ss.setdefault("grid", parse_preset(PRESETS["Tunggal (2 variabel)"]))
ss.setdefault("ver", 0)
ss.setdefault("cur", 0)
ss.setdefault("m", len(ss.grid))
ss.setdefault("n", len(ss.grid[0]) - 1)
ss.setdefault("last_valid", rb.parse_matrix(ss.grid))
if "_pending_cur" in ss:                       # set by the play loop, applied before the slider exists
    ss.cur = ss.pop("_pending_cur")


def set_grid(grid):
    ss.grid, ss.cur = grid, 0
    ss.m, ss.n = len(grid), len(grid[0]) - 1   # keep sidebar sliders in sync
    ss.ver += 1


def on_preset():
    set_grid(parse_preset(PRESETS[ss.preset]))


def on_reset():
    set_grid(parse_preset(PRESETS[ss.get("preset", "Tunggal (2 variabel)")]))


def on_resize():
    m, n, old = ss.m, ss.n, ss.grid
    old_n = len(old[0]) - 1

    def cell(i, j):
        if i >= len(old):
            return "0"
        return (old[i][j] if j < min(n, old_n) else "0") if j < n else old[i][old_n]   # keep the b column
    set_grid([[cell(i, j) for j in range(n + 1)] for i in range(m)])


def on_random():
    set_grid([[str(random.randint(-4, 4)) for _ in range(ss.n + 1)] for _ in range(ss.m)])


# ---------- sidebar (left nav) ----------
with st.sidebar:
    st.markdown(LOGO.format(c=""), unsafe_allow_html=True)
    st.markdown('<div class="nav"><a href="#bentuk">Bentuk</a><a href="#solusi-langsung">Solusi langsung</a>'
                '<a href="#buku-aturan">Buku aturan</a></div><div class="nav-h">Ukuran matriks</div>', unsafe_allow_html=True)
    st.slider("Persamaan", 1, 5, key="m", on_change=on_resize)
    st.slider("Variabel", 1, 5, key="n", on_change=on_resize)
    speed = st.slider("Putar: detik per langkah", 0.3, 2.0, 0.9, 0.1)

st.markdown(LOGO.format(c=" big"), unsafe_allow_html=True)

# ---------- card 1: matrix + direct solution ----------
with st.container(key="card_viz"):
    st.markdown('<div id="bentuk"></div>', unsafe_allow_html=True)
    with st.container(key="row_top"):
        c1, c2, c3 = st.columns([3, 1, 1])
        c1.selectbox("Contoh", list(PRESETS), key="preset", on_change=on_preset, label_visibility="collapsed")
        c2.button("Acak", on_click=on_random, width="stretch")
        c3.button("Mulai ulang", on_click=on_reset, width="stretch")
    st.markdown("### Matriks augmented [A | b]")
    viz_slot = st.empty()
    with st.expander("Ubah angka (angka, pecahan 1/2, atau desimal 0.5)"):
        n_now = len(ss.grid[0]) - 1
        df = pd.DataFrame(ss.grid, columns=rb.var_names(n_now) + ["b"])
        edited = st.data_editor(df, key=f"ed{ss.ver}", hide_index=True, width="stretch", num_rows="fixed")
    say_slot = st.empty()
    ans_slot = st.empty()

grid = edited.astype(str).values.tolist()
try:
    M0 = rb.parse_matrix(grid)
    ss.last_valid = M0
    if grid != ss.grid:                        # user edited a cell -> restart the walkthrough
        ss.grid, ss.cur = grid, 0
except ValueError as e:
    M0 = ss.last_valid
    st.error(f"Input tidak valid, memakai angka terakhir yang benar: {e}")

n = len(M0[0]) - 1
steps = rb.generate_steps(M0)
sol = rb.solve(M0)
last = len(steps) - 1
ss.cur = min(ss.cur, last)
finished = last > 0 and ss.cur >= last

viz_slot.markdown(render_viz(M0, n), unsafe_allow_html=True)
tag = {"one": " · solusi tunggal", "none": " · tidak ada solusi", "many": " · solusi banyak"}[sol.kind] if finished else (
    f" · langkah {ss.cur} dari {last}" if ss.cur else "")
say_slot.markdown(f"### Sistem {len(M0)} persamaan, {n} variabel{tag}")
ans_slot.markdown(render_answer(sol, n), unsafe_allow_html=True)

# ---------- card 2: OBE steps ----------
with st.container(key="card_obe"):
    st.markdown('<div id="solusi-langsung"></div>', unsafe_allow_html=True)
    st.markdown("### Langkah OBE")
    stage, caption = st.empty(), st.empty()
    st.button("Selesaikan otomatis", type="primary", on_click=lambda: ss.update(cur=last), width="stretch",
              disabled=ss.cur >= last)
    with st.container(key="row_ctl"):
        b1, b2, b3, b4 = st.columns([1, 1.5, 1, 7], vertical_alignment="center")
        b1.button("◀", on_click=lambda: ss.update(cur=max(0, ss.cur - 1)), width="stretch", disabled=ss.cur == 0)
        play = b2.button("Putar", width="stretch", disabled=last == 0)
        b3.button("▶", on_click=lambda: ss.update(cur=min(last, ss.cur + 1)), width="stretch", disabled=ss.cur >= last)
        if last:
            b4.slider("Langkah", 0, last, key="cur", label_visibility="collapsed")


def show(k: int):
    s = steps[k]
    stage.markdown(render_matrix(s.rows, n, None if (last and k >= last) else s.op), unsafe_allow_html=True)
    if s.op is None:
        caption.markdown("Tekan **Putar** atau **Selesaikan otomatis**, atau pakai ◀ ▶ untuk melangkah satu per satu."
                         if last else "Matriks ini sudah dalam bentuk akhir.")
    else:
        caption.markdown(op_box(s.op), unsafe_allow_html=True)


if play:
    for k in range(0 if ss.cur >= last else ss.cur, last + 1):
        show(k)
        time.sleep(speed)
    ss._pending_cur = last                     # the slider owns 'cur', so apply it on the rerun
    st.rerun()
show(ss.cur)

# ---------- card 3: verification ----------
with st.container(key="card_ver"):
    st.markdown("### Verifikasi substitusi")
    if finished and sol.kind != "none":
        rows = "".join(f'<div class="{"" if ok else "bad"}">{t} {"✓" if ok else "✗"}</div>' for t, ok in rb.verify(M0, sol))
        st.markdown(f'<div class="ver">{rows}</div>', unsafe_allow_html=True)
    elif finished:
        st.caption("Tidak ada solusi, jadi tidak ada yang bisa diverifikasi.")
    else:
        st.caption("Verifikasi muncul setelah langkah OBE selesai.")

# ---------- card 4: history ----------
if ss.cur > 0:
    with st.container(key="card_trail"):
        st.markdown("### Langkah sejauh ini")
        st.markdown(render_trail(steps, n, ss.cur, finished), unsafe_allow_html=True)

# ---------- card 5: rulebook ----------
active = None if ss.cur == 0 else ("dn" if finished else OP_RULE[steps[ss.cur].op.kind])
with st.container(key="card_rules"):
    st.markdown('<div id="buku-aturan"></div>', unsafe_allow_html=True)
    st.markdown("### Buku aturan")
    st.caption("Satu kolom dalam satu waktu: angka 1 di pivot, 0 di tempat lain.")
    st.markdown(render_rules(active), unsafe_allow_html=True)
