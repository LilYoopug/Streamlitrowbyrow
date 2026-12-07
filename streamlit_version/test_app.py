from streamlit.testing.v1 import AppTest


def run(at):
    at.run(timeout=60)
    assert not at.exception, at.exception
    return at


def btn(at, label):
    return [b for b in at.button if b.label == label][0]


def html(at):
    return "\n".join(m.value for m in at.markdown)


at = run(AppTest.from_file("app.py"))
assert 'data-k="one"' in html(at) and "x <em>= 1</em>" in html(at), "direct solution shows on load"
btn(at, "Selesaikan otomatis").click(); run(at)
assert at.session_state.cur == 3 and "solusi tunggal" in html(at) and "✓" in html(at)
assert 'class="on"' in html(at), "rulebook highlights the finished rule"
print("2x2 auto-solve + verification + rulebook highlight OK")

for name, kind in [("Tidak ada solusi", "none"), ("Solusi banyak", "many"), ("Perlu tukar baris", "one")]:
    at.selectbox(key="preset").set_value(name); run(at)
    assert f'data-k="{kind}"' in html(at), name
    btn(at, "Selesaikan otomatis").click(); run(at)
    print(name, "->", kind, "OK")

# sliders stay in sync with the grid, resizing keeps data
at.selectbox(key="preset").set_value("Perlu tukar baris"); run(at)
assert (at.slider(key="m").value, at.slider(key="n").value) == (3, 3)
at.slider(key="n").set_value(2); run(at)
assert len(at.session_state.grid[0]) == 3 and len(at.session_state.grid) == 3
print("sliders in sync OK")

# 5x5 random end to end
at.slider(key="m").set_value(5); run(at); at.slider(key="n").set_value(5); run(at)
btn(at, "Acak").click(); run(at)
btn(at, "Selesaikan otomatis").click(); run(at)
assert len(at.session_state.grid) == 5 and len(at.session_state.grid[0]) == 6 and at.session_state.cur > 0
print("5x5 OK, steps:", at.session_state.cur)

# play: steps through and lands on the last step
at.selectbox(key="preset").set_value("Tunggal (2 variabel)"); run(at)
speed = [s for s in at.slider if s.label.startswith("Putar")][0]
speed.set_value(0.3); run(at)
btn(at, "Putar").click(); run(at)
assert at.session_state.cur == 3, at.session_state.cur
print("play OK")

# reset button
btn(at, "Mulai ulang").click(); run(at)
assert at.session_state.cur == 0
print("all app tests passed")
