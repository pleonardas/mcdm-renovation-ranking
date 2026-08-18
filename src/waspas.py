"""WASPAS: Weighted Aggregated Sum Product Assessment.

Ranks alternatives by blending two aggregations of the same normalized matrix, an
additive one (WSM) and a multiplicative one (WPM), with a mixing parameter lambda.
The Excel hardcodes lambda at 0.5.

Source: sheet "COPRAS - TOPSIS - WASPAS", rows 88 to 134, documented in
Working notes/MCDM extraction (2026-08-17)/formula_map.md, Stages W1 to W4.

Stages to produce, in order, each keyed by the name in quotes in the returned dict:

    "normalized"  Excel rows 93-101. Criteria x alternatives matrix. One Excel
                  cell holds both the Min and the Max branch; the rebuild should
                  split them, but this stage reports the combined result.
    "wsm"         Excel row 103. One value per alternative.
    "powers"      Excel rows 126-134. Criteria x alternatives matrix, the
                  per-criterion factors that the WPM product is taken over.
    "wpm"         Excel row 104. One value per alternative.
    "q"           Excel row 105. One value per alternative.
    "rank"        Excel row 106. Integer 1..11 per alternative, 1 = best.

Note for the write-up, not for the code: the sheet's SAW block (rows 71-86) uses
the same normalization, so the SAW scores and the WSM stage coincide exactly.

Return contract
---------------
run() returns a dict mapping each stage name above to its result. Matrices should
be a pandas DataFrame indexed by criterion name with one column per alternative
(A1..A11); vectors over alternatives should be a pandas Series indexed A1..A11.
Use the criterion names exactly as they appear in data/decision_matrix.csv.
Stages you have not written yet may simply be left out of the dict; the validation
harness reports them as missing and carries on.

Validate with:  python3 tests/validate.py waspas
"""


def run(matrix, weights, flags, lam=0.5):
    """Rank the alternatives with WASPAS.

    Parameters
    ----------
    matrix : pandas.DataFrame
        Raw decision matrix, indexed by criterion, columns A1..A11.
    weights : pandas.Series
        Criterion weights, indexed by criterion, summing to 1.
    flags : pandas.Series
        "Min" or "Max" per criterion, indexed by criterion.
    lam : float
        Mixing parameter between WSM and WPM. The Excel hardcodes 0.5.

    Returns
    -------
    dict
        Stage name -> result, per the return contract above.
    """
    from src.ranking import excel_rank

    is_max = flags == "Max"

    # Stage W1, rows 93-101: D93 = IF($C93="Max", D5/MAX($D5:$N5), MIN($D5:$N5)/D5).
    benefit = matrix.div(matrix.max(axis=1), axis=0)
    cost = matrix.rdiv(matrix.min(axis=1), axis=0)
    normalized = benefit.where(is_max, cost)

    # Stage W2, row 103: the additive aggregation.
    wsm = normalized.mul(weights, axis=0).sum(axis=0)

    # Stage W3, rows 126-134 and 104: the multiplicative aggregation.
    powers = normalized.pow(weights, axis=0)
    wpm = powers.prod(axis=0)

    # Stage W4, rows 105-106.
    q = lam * wsm + (1.0 - lam) * wpm

    return {
        "normalized": normalized,
        "wsm": wsm,
        "powers": powers,
        "wpm": wpm,
        "q": q,
        "rank": excel_rank(q),
    }
