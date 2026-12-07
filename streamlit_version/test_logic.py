import random
from fractions import Fraction
import sympy as sp
from rowbyrow import *

def test_random(trials=400):
    rnd = random.Random(7)
    kinds = {"one": 0, "many": 0, "none": 0}
    for _ in range(trials):
        m, n = rnd.randint(1, 5), rnd.randint(1, 5)
        M = [[Fraction(rnd.randint(-4, 4)) for _ in range(n + 1)] for _ in range(m)]
        S = sp.Matrix([[sp.Rational(x.numerator, x.denominator) for x in r] for r in M])
        # 1) final matrix == sympy's RREF
        steps = generate_steps(M)
        R = steps[-1].rows
        mine = sp.Matrix([[sp.Rational(x.numerator, x.denominator) for x in r] for r in R])
        # variable columns must equal RREF of A; if consistent, the whole matrix must equal RREF of [A|b]
        assert mine[:, :n] == S[:, :n].rref()[0], M
        if sp.linsolve((S[:, :n], S[:, n])) != sp.EmptySet:
            assert mine == S.rref()[0], M
        # 2) every step replays from the previous one
        for a, b in zip(steps, steps[1:]):
            assert apply(a.rows, b.op) == b.rows
        # 3) classification + verification agree with sympy
        sol = solve(M)
        A, b = S[:, :n], S[:, n]
        sym = sp.linsolve((A, b))
        if sol.kind == "none":
            assert sym == sp.EmptySet
        else:
            assert sym != sp.EmptySet
            assert all(ok for _, ok in verify(M, sol))
            assert (sol.kind == "one") == (len(sym.free_symbols) == 0 if hasattr(sym, "free_symbols") else True)
        kinds[sol.kind] += 1
    print("ok", kinds)

def test_example():
    M = parse_matrix([["1", "2", "5"], ["3", "-1", "1"]])
    steps = generate_steps(M)
    print([s.op.label if s.op else "start" for s in steps])
    sol = solve(M); print(sol.kind, sol.values)
    assert sol.kind == "one" and sol.values == ("1", "2")

test_example(); test_random(); print("all tests passed")
