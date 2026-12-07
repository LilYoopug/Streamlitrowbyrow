"""Row by row — pure-Python math logic (no Streamlit, no UI).

Gauss-Jordan elimination on an augmented matrix [A | b], using exact
fractions, producing one explained step per elementary row operation (OBE).
Follows the same rules as the HTML app: for each column, find a pivot,
swap it up if needed, scale it to 1, then zero every other row in that column.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

Matrix = list[list[Fraction]]


# ---------- parsing / formatting ----------
def parse(text: str | int | float | Fraction) -> Fraction:
    """'3', '-1/2', '0.25', '1,5' -> Fraction. Raises ValueError on bad input."""
    if isinstance(text, Fraction):
        return text
    s = str(text).strip().replace("−", "-").replace(",", ".")
    if not s:
        raise ValueError("kosong")
    try:
        return Fraction(s)
    except (ValueError, ZeroDivisionError) as e:
        raise ValueError(f"bukan angka: {text!r}") from e


def fmt(x: Fraction) -> str:
    sign = "−" if x < 0 else ""
    x = abs(x)
    return f"{sign}{x.numerator}" if x.denominator == 1 else f"{sign}{x.numerator}/{x.denominator}"


def par(x: Fraction) -> str:
    """Fraction wrapped in parentheses when negative: (−3)."""
    return f"({fmt(x)})" if x < 0 else fmt(x)


def var_names(n: int) -> list[str]:
    return ["x", "y", "z"][:n] if n <= 3 else [f"x{i + 1}" for i in range(n)]


# ---------- elementary row operations ----------
@dataclass(frozen=True)
class Op:
    kind: str                 # 'swap' | 'scale' | 'add'
    i: int                    # target row (0-based)
    j: int | None = None      # source row (swap / add)
    k: Fraction | None = None # factor (scale / add)
    pivot: tuple[int, int] = (0, 0)
    why: str = ""

    @property
    def label(self) -> str:
        i, j = self.i + 1, (self.j + 1 if self.j is not None else 0)
        if self.kind == "swap":
            return f"R{i} ↔ R{j}"
        if self.kind == "scale":
            return f"R{i} ← {fmt(self.k)} · R{i}"
        sign, mag = ("−", -self.k) if self.k < 0 else ("+", self.k)
        coef = "" if mag == 1 else f"{fmt(mag)}·"
        return f"R{i} ← R{i} {sign} {coef}R{j}"


def apply(M: Matrix, op: Op) -> Matrix:
    R = [row[:] for row in M]
    if op.kind == "swap":
        R[op.i], R[op.j] = R[op.j], R[op.i]
    elif op.kind == "scale":
        R[op.i] = [op.k * x for x in R[op.i]]
    else:  # add
        R[op.i] = [a + op.k * b for a, b in zip(R[op.i], R[op.j])]
    return R


@dataclass(frozen=True)
class Step:
    rows: Matrix              # matrix AFTER this step's op
    op: Op | None = None      # None for the starting matrix


def generate_ops(M: Matrix) -> tuple[list[Op], Matrix]:
    """All operations needed to reach reduced row echelon form, plus the result."""
    n = len(M[0]) - 1
    names = var_names(n)
    R = [row[:] for row in M]
    ops: list[Op] = []
    r = 0

    def push(op: Op) -> None:
        nonlocal R
        ops.append(op)
        R = apply(R, op)

    for c in range(n):
        if r >= len(R):
            break
        p = next((i for i in range(r, len(R)) if R[i][c] != 0), None)
        if p is None:
            continue  # no pivot in this column -> free variable
        if p != r:
            push(Op("swap", r, p, pivot=(r, c), why=(
                f"R{r + 1} bernilai 0 di kolom {names[c]}, jadi tidak bisa menjadi pivot. "
                f"R{p + 1} adalah baris pertama di bawahnya yang tidak nol di kolom itu "
                f"({fmt(R[p][c])}), jadi naikkan ke atas.")))
        pv = R[r][c]
        if pv != 1:
            push(Op("scale", r, k=1 / pv, pivot=(r, c), why=(
                f"Pivotnya {fmt(pv)}, padahal harus tepat 1 agar bisa menghapus baris lain "
                f"dengan bersih. Kalikan baris ini dengan {fmt(1 / pv)} (satu per pivot).")))
        for i in range(len(R)):
            if i != r and R[i][c] != 0:
                k = -R[i][c]
                push(Op("add", i, r, k, pivot=(r, c), why=(
                    f"R{i + 1} masih bernilai {fmt(R[i][c])} di kolom {names[c]}. "
                    f"R{r + 1} punya pivot 1 di sana, jadi menambahkan {par(k)} × R{r + 1} "
                    f"mengubahnya menjadi 0.")))
        r += 1
    return ops, R


def generate_steps(M: Matrix) -> list[Step]:
    steps = [Step([row[:] for row in M])]
    R = steps[0].rows
    for op in generate_ops(M)[0]:
        R = apply(R, op)
        steps.append(Step(R, op))
    return steps


# ---------- solution + verification ----------
@dataclass(frozen=True)
class Solution:
    kind: str                       # 'one' | 'none' | 'many'
    values: tuple[str, ...] = ()    # printable value per variable
    particular: tuple[Fraction, ...] = ()  # numeric solution (free vars = 0)
    free: tuple[int, ...] = ()      # indices of free variables


def solve(M: Matrix) -> Solution:
    """Classify the system and return its solution (from the RREF)."""
    n = len(M[0]) - 1
    _, R = generate_ops(M)
    pivot_row: dict[int, int] = {}
    for i, row in enumerate(R):
        c = next((c for c in range(n) if row[c] != 0), None)
        if c is None:
            if row[n] != 0:
                return Solution("none")       # 0 0 0 | c  with c != 0
        else:
            pivot_row[c] = i
    free = tuple(c for c in range(n) if c not in pivot_row)
    names = var_names(n)
    params = {c: f"t{idx + 1}" if len(free) > 1 else "t" for idx, c in enumerate(free)}
    values, particular = [], []
    for c in range(n):
        if c in params:
            values.append(params[c]); particular.append(Fraction(0))
        else:
            row = R[pivot_row[c]]
            parts = [fmt(row[n])] if row[n] != 0 or not free else []
            for f in free:
                coef = -row[f]
                if coef != 0:
                    mag = abs(coef)
                    term = (params[f] if mag == 1 else f"{fmt(mag)}{params[f]}")
                    parts.append(("− " if coef < 0 else "+ ") + term if parts else
                                 ("−" if coef < 0 else "") + term)
            values.append(" ".join(parts) or "0"); particular.append(row[n])
    return Solution("many" if free else "one", tuple(values), tuple(particular), free)


def verify(M: Matrix, sol: Solution) -> list[tuple[str, bool]]:
    """Substitute the (particular) solution back into every original equation."""
    if sol.kind == "none":
        return []
    n = len(M[0]) - 1
    out = []
    for i, row in enumerate(M):
        lhs = sum(row[c] * sol.particular[c] for c in range(n))
        terms = " + ".join(f"{par(row[c])}·{par(sol.particular[c])}" for c in range(n))
        out.append((f"Persamaan {i + 1}: {terms} = {fmt(lhs)} {'=' if lhs == row[n] else '≠'} "
                    f"{fmt(row[n])}", lhs == row[n]))
    return out


def parse_matrix(cells: list[list[str]]) -> Matrix:
    return [[parse(x) for x in row] for row in cells]
