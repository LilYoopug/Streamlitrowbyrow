"""Eliminasi Gauss-Jordan dengan pecahan eksak. Tanpa dependensi UI."""
import re
from fractions import Fraction

VARS = "xyz"
NUMBER = re.compile(r"[+-]?(\d+/\d+|\d+(\.\d*)?|\.\d+)")


def parse(text):
    """'3', '-1/2', '0,5' -> Fraction. Kosong = 0. Selain itu ValueError."""
    s = (text or "").replace(" ", "").replace("−", "-").replace(",", ".")
    if not s:
        return Fraction(0)
    if len(s) > 20 or not NUMBER.fullmatch(s):
        raise ValueError(f"“{text}” bukan angka. Contoh yang valid: 3, -2, 1/2, 0,5")
    try:
        return Fraction(s)
    except ZeroDivisionError:
        raise ValueError(f"“{text}” tidak valid: penyebut tidak boleh nol") from None


def fmt(q):
    return str(q).replace("-", "−")


def gauss_jordan(augmented):
    """Kembalikan (rref, kolom_pivot, langkah). Input tidak diubah."""
    m = [[Fraction(v) for v in row] for row in augmented]
    rows, nvar = len(m), len(m[0]) - 1
    steps, pivots, r = [], [], 0

    def log(text, notation, changed=None, pivot=None):
        steps.append(dict(text=text, notation=notation, changed=changed, pivot=pivot,
                          matrix=[row[:] for row in m]))

    for c in range(nvar):
        if r == rows:
            break
        p = next((i for i in range(r, rows) if m[i][c]), None)
        if p is None:
            log(f"Kolom {VARS[c]} tidak punya pivot tak nol (mulai baris {r+1} ke bawah), "
                "jadi tidak bisa ditukar. Lanjut ke kolom berikutnya.", "")
            continue
        if p != r:
            m[r], m[p] = m[p], m[r]
            log(f"Pivot bernilai nol: tukar baris {r+1} dengan baris {p+1}",
                f"B{r+1} ↔ B{p+1}", r, (r, c))
        if m[r][c] != 1:
            d = m[r][c]
            m[r] = [v / d for v in m[r]]
            log(f"Baris {r+1} dibagi {fmt(d)}", f"B{r+1} → B{r+1} ÷ ({fmt(d)})", r, (r, c))
        for i in range(rows):
            k = m[i][c]
            if i == r or not k:
                continue
            m[i] = [a - k * b for a, b in zip(m[i], m[r])]
            verb, sign = ("dikurangi", "−") if k > 0 else ("ditambah", "+")
            log(f"Baris {i+1} {verb} {fmt(abs(k))} kali baris {r+1}",
                f"B{i+1} → B{i+1} {sign} {fmt(abs(k))}·B{r+1}", i, (r, c))
        pivots.append(c)
        r += 1
    return m, pivots, steps


def expr(vec, params):
    """[konstanta, koef_t1, ...] -> '2 − t'."""
    out = ""
    for coef, name in zip(vec, [""] + params):
        if not coef:
            continue
        mag = abs(coef)
        body = fmt(mag) if not name else name if mag == 1 else f"{fmt(mag)}{'·' if mag.denominator > 1 else ''}{name}"
        if out:
            out += (" − " if coef < 0 else " + ") + body
        else:
            out = ("−" if coef < 0 else "") + body
    return out or "0"


def solve(augmented):
    rref, pivots, steps = gauss_jordan(augmented)
    n = len(rref[0]) - 1
    result = dict(rref=rref, steps=steps, pivots=pivots, params=[], solution=None, bad_row=None)
    for i, row in enumerate(rref):
        if not any(row[:n]) and row[n]:
            return {**result, "kind": "none", "bad_row": i}
    free = [c for c in range(n) if c not in pivots]
    params = ["r", "s", "t"][3 - len(free):]
    sol = [[Fraction(0)] * (len(free) + 1) for _ in range(n)]
    for k, c in enumerate(free):
        sol[c][k + 1] = Fraction(1)
    for row, c in zip(rref, pivots):
        sol[c] = [row[n]] + [-row[f] for f in free]
    return {**result, "kind": "many" if free else "unique", "params": params, "solution": sol}


def verify(augmented, result):
    """Substitusi ke persamaan ASLI. Untuk solusi banyak, dicek untuk semua nilai parameter."""
    checks = []
    for row in augmented:
        *coef, rhs = [Fraction(v) for v in row]
        lhs = [sum(a * v[k] for a, v in zip(coef, result["solution"]))
               for k in range(len(result["params"]) + 1)]
        text = " + ".join(f"({fmt(a)})({expr(v, result['params'])})"
                          for a, v in zip(coef, result["solution"]))
        checks.append(dict(sub=text, lhs=expr(lhs, result["params"]), rhs=fmt(rhs),
                           ok=lhs[0] == rhs and not any(lhs[1:])))
    return checks


def equation(row):
    *coef, rhs = row
    terms = [(a, VARS[i]) for i, a in enumerate(coef) if a]
    out = ""
    for a, v in terms:
        body = v if abs(a) == 1 else f"{fmt(abs(a))}{'·' if a.denominator > 1 else ''}{v}"
        out += ((" − " if a < 0 else " + ") if out else ("−" if a < 0 else "")) + body
    return f"{out or '0'} = {fmt(rhs)}"
