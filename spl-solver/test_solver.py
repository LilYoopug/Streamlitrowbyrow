import random
from fractions import Fraction as F

import pytest
from streamlit.testing.v1 import AppTest

from solver import equation, expr, gauss_jordan, parse, solve, verify


def answer(a):
    r = solve(a)
    return r["kind"], r["solution"] and [expr(v, r["params"]) for v in r["solution"]]


@pytest.mark.parametrize("a,kind,sol", [
    ([[1, 2, 5], [3, -1, 1]], "unique", ["1", "2"]),
    ([[1, 1, 2], [2, 2, 4]], "many", ["2 − t", "t"]),
    ([[1, 1, 1], [1, 1, 2]], "none", None),
    ([[2, 1, 1], [1, -3, 2]], "unique", ["5/7", "−3/7"]),
    ([[1, 1, 1, 6], [2, -1, 1, 3], [1, 2, -1, 2]], "unique", ["1", "2", "3"]),
    ([[0, 2, 4], [3, 1, 5]], "unique", ["1", "2"]),
    ([[1, 1, 1, 3], [2, 2, 2, 6], [1, -1, 0, 1]], "many", ["2 − 1/2·t", "1 − 1/2·t", "t"]),
    ([[1, 1, 1, 1], [0, 0, 0, 0], [0, 0, 0, 0]], "many", ["1 − s − t", "s", "t"]),
    ([[0, 0, 0], [0, 0, 0]], "many", ["s", "t"]),
    ([[0, 0, 0, 0]] * 3, "many", ["r", "s", "t"]),
    ([[0, 0, 1], [0, 0, 0]], "none", None),
    ([[0, 1, 3], [0, 2, 6]], "many", ["t", "3"]),
    ([[1, 1, 1, 1, 10], [2, -1, 1, -1, -1], [1, 2, -1, 1, 6], [3, 1, -2, 2, 7]], "unique", ["1", "2", "3", "4"]),
    ([[1, 1, 1, 1, 10], [1, -1, 0, 0, -1], [0, 0, 1, -1, -1], [1, -1, 1, -1, -2]], "many",
     ["5 − t", "6 − t", "−1 + t", "t"]),
    ([[0, 1, 1, 1, 9], [1, 0, 1, 1, 8], [1, 1, 0, 1, 7], [1, 1, 1, 0, 6]], "unique", ["1", "2", "3", "4"]),
    ([[1, 1, 1, 1, 4], [1, 1, 1, 1, 5], [1, -1, 0, 0, 0], [0, 0, 1, -1, 0]], "none", None),
    ([[0, 0, 0, 0, 0]] * 4, "many", ["q", "r", "s", "t"]),
])
def test_cases(a, kind, sol):
    assert answer(a) == (kind, sol)


def rank(m):
    return len(gauss_jordan([row + [0] for row in m])[1])


def test_random_against_sympy():
    """3000 SPL acak (2 sampai 4 variabel): RREF koefisien, jenis solusi, dan substitusi."""
    sympy = pytest.importorskip("sympy")
    rng, seen = random.Random(1), set()
    for _ in range(3000):
        n = rng.choice([2, 3, 4])
        a = [[F(rng.randint(-3, 3), rng.choice([1, 1, 2, 5])) for _ in range(n + 1)] for _ in range(n)]
        if rng.random() < .5:  # paksa baris bergantung
            k = rng.randint(-2, 2)
            a[-1] = [k * v for v in a[0]]
            a[-1][-1] += rng.choice([0, 0, 1])
        r = solve(a)
        M = sympy.Matrix([[sympy.Rational(v.numerator, v.denominator) for v in row] for row in a])
        ra, rab = M[:, :n].rank(), M.rank()
        expected = "none" if ra < rab else "unique" if ra == n else "many"
        assert r["kind"] == expected, a
        assert sympy.Matrix(r["rref"])[:, :n] == M[:, :n].rref()[0], a
        if expected != "none":
            assert all(c["ok"] for c in verify(a, r)), a
        seen.add((n, expected))
    assert len(seen) == 9


def test_step_text_and_input_untouched():
    a = [[1, 2, 5], [3, -1, 1]]
    assert solve(a)["steps"][0]["text"] == "Baris 2 dikurangi 3 kali baris 1"
    assert a == [[1, 2, 5], [3, -1, 1]]
    assert "tukar baris 1 dengan baris 2" in solve([[0, 1, 1], [1, 0, 1]])["steps"][0]["text"]


def test_parse():
    assert [parse(s) for s in ["", " 3 ", "−2", "1/2", "0,5", ".5", "-6/4"]] == [0, 3, -2, F(1, 2), F(1, 2), F(1, 2), F(-3, 2)]
    for bad in ["a", "1/0", "1e999999999", "2x", "1/2/3", "--1", "nan", "1" * 21]:
        with pytest.raises(ValueError):
            parse(bad)


def test_equation():
    assert equation([F(1), F(-1), F(1, 2), F(-3)]) == "x − y + 1/2·z = −3"


def test_app_boots():
    at = AppTest.from_file("app.py", default_timeout=30).run()
    assert not at.exception


def test_render_fraction_and_verify():
    from render import math, verify_html
    assert 'class="frac"' in math("x = −5/7") and "5/7" not in math("x = −5/7").replace('aria-label="5/7"', "")
    assert "½" not in math("1/2·t") and math("1/2·t").endswith("</span>t")
    a = [[F(2), F(1), F(1)], [F(1), F(-3), F(2)]]
    html = verify_html(verify(a, solve(a)), [])
    assert "Semua 2 baris matriks terpenuhi" in html and html.count("Cocok") == 2 and "<svg" not in html and "❌" not in html


def test_four_variables_equation():
    assert equation([F(1), F(0), F(-1), F(2), F(3)]) == "w − y + 2z = 3"


@pytest.mark.parametrize("a,kind,sol", [
    ([[2, 6]], "unique", ["3"]),
    ([[0, 5]], "none", None),
    ([[1, 2, 4]], "many", ["4 − 2t", "t"]),
    ([[1, 1, 1, 4], [1, -1, 2, 3]], "many", ["7/2 − 3/2·t", "1/2 + 1/2·t", "t"]),
    ([[1, 2, 5], [3, -1, 1], [2, 1, 4]], "unique", ["1", "2"]),
    ([[1, 1, 2], [1, -1, 0], [2, 1, 5]], "none", None),
])
def test_rectangular_systems(a, kind, sol):
    assert answer(a) == (kind, sol)


def test_step_text_dikali_fraction():
    steps = solve([[2, 1, 1], [1, -3, 2]])["steps"]
    assert steps[0]["text"] == "Baris 1 dikali 1/2"
    assert "dibagi" not in steps[0]["text"]
