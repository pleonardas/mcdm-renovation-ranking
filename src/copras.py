"""COPRAS: Complex Proportional Assessment.

Ranks alternatives by a relative significance value built from two separate sums,
one over the benefit criteria and one over the cost criteria, so that the two
directions are aggregated proportionally rather than after a sign flip.

Source: sheet "COPRAS - TOPSIS - WASPAS", rows 16 to 34, documented in
Working notes/MCDM extraction (2026-08-17)/formula_map.md, Stages C1 to C4.

Stages to produce, in order, each keyed by the name in quotes in the returned dict:

    "weighted_normalized"  Excel rows 19-27. Criteria x alternatives matrix.
                           The Excel packs two textbook steps into one cell here;
                           the rebuild may split them internally, but this stage
                           reports the combined result so it can be compared.
    "s_plus"               Excel row 30. One value per alternative.
    "s_minus"              Excel row 31. One value per alternative.
    "q_components"         Optional. The three scalars that the single array
                           formula in Excel row 32 hides, keyed exactly:
                           "s_minus_min", "s_minus_sum", "s_minus_ratio_sum".
                           Report them to check the aggregation piece by piece.
    "q"                    Excel row 32. One value per alternative.
    "nj"                   Excel row 33. One value per alternative. The sheet
                           reports a fraction, it does not multiply by 100.
    "rank"                 Excel row 34. Integer 1..11 per alternative, 1 = best.

Return contract
---------------
run() returns a dict mapping each stage name above to its result. Matrices should
be a pandas DataFrame indexed by criterion name with one column per alternative
(A1..A11); vectors over alternatives should be a pandas Series indexed A1..A11.
Use the criterion names exactly as they appear in data/decision_matrix.csv.
Stages you have not written yet may simply be left out of the dict; the validation
harness reports them as missing and carries on.

Validate with:  python3 tests/validate.py copras
"""


def run(matrix, weights, flags):
    """Rank the alternatives with COPRAS.

    Parameters
    ----------
    matrix : pandas.DataFrame
        Raw decision matrix, indexed by criterion, columns A1..A11.
    weights : pandas.Series
        Criterion weights, indexed by criterion, summing to 1.
    flags : pandas.Series
        "Min" or "Max" per criterion, indexed by criterion.

    Returns
    -------
    dict
        Stage name -> result, per the return contract above.
    """
    from src.ranking import excel_rank

    is_max = flags == "Max"

    # Stage C1, rows 19-27: D19 = D5 * $P19 / SUM($D5:$N5). The cell packs the
    # sum-normalization and the weighting together; split here, reported combined.
    normalized = matrix.div(matrix.sum(axis=1), axis=0)
    weighted_normalized = normalized.mul(weights, axis=0)

    # Stage C2, rows 30-31: SUMIF over the Max rows and over the Min rows.
    s_plus = weighted_normalized[is_max].sum(axis=0)
    s_minus = weighted_normalized[~is_max].sum(axis=0)

    # Stage C3, row 32: the array formula, decomposed into its three scalars.
    s_minus_min = float(s_minus.min())
    s_minus_sum = float(s_minus.sum())
    s_minus_ratio_sum = float((s_minus_min / s_minus).sum())
    q = s_plus + (s_minus_min * s_minus_sum) / (s_minus * s_minus_ratio_sum)

    # Stage C4, rows 33-34: utility degree as a fraction of the best Q, then rank.
    nj = q / q.max()

    return {
        "weighted_normalized": weighted_normalized,
        "s_plus": s_plus,
        "s_minus": s_minus,
        "q_components": {
            "s_minus_min": s_minus_min,
            "s_minus_sum": s_minus_sum,
            "s_minus_ratio_sum": s_minus_ratio_sum,
        },
        "q": q,
        "nj": nj,
        "rank": excel_rank(nj),
    }
