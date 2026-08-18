"""TOPSIS: Technique for Order Preference by Similarity to Ideal Solution.

Ranks alternatives by how close each one sits to an ideal best point and how far
it sits from an ideal worst point, both points assembled criterion by criterion
from the weighted normalized matrix.

Source: sheet "COPRAS - TOPSIS - WASPAS", rows 36 to 69, documented in
Working notes/MCDM extraction (2026-08-17)/formula_map.md, Stages T1 to T5.

WATCH THIS ONE. The Excel separation measures are SQUARED Euclidean distances:
the sheet sums the squared gaps and never takes the square root, so they are not
the textbook separation measures. The expected values in tests/expected are the
Excel's, so reproduce the squared form to validate. On this data the final ranking
happens to be the same either way, but the closeness coefficients are not, so a
square root here will pass the "rank" stage and fail the "closeness" stage.

Stages to produce, in order, each keyed by the name in quotes in the returned dict:

    "normalized"    Excel rows 41-49. Criteria x alternatives matrix.
    "weighted"      Excel rows 55-63. Criteria x alternatives matrix.
    "ideal_best"    Excel column R, rows 55-63. One value per criterion.
    "ideal_worst"   Excel column S, rows 55-63. One value per criterion.
    "s_plus"        Excel row 65. One value per alternative. Squared, see above.
    "s_minus"       Excel row 66. One value per alternative. Squared, see above.
    "closeness"     Excel row 67. One value per alternative.
    "rank"          Excel row 68. Integer 1..11 per alternative, 1 = best.

Reporting the square-root variant alongside is worth doing for the write-up, but
keep it under a different key so it does not collide with the stages above.

Return contract
---------------
run() returns a dict mapping each stage name above to its result. Matrices should
be a pandas DataFrame indexed by criterion name with one column per alternative
(A1..A11); vectors over alternatives should be a pandas Series indexed A1..A11 and
vectors over criteria a pandas Series indexed by criterion name. Use the criterion
names exactly as they appear in data/decision_matrix.csv. Stages you have not
written yet may simply be left out of the dict; the validation harness reports them
as missing and carries on.

Validate with:  python3 tests/validate.py topsis
"""


def run(matrix, weights, flags):
    """Rank the alternatives with TOPSIS, in the workbook's squared-distance form.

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
    import numpy as np

    from src.ranking import excel_rank

    is_max = flags == "Max"

    # Stage T1, rows 41-49: D41 = D5 / SQRT(SUMSQ($D5:$N5)), vector normalization.
    normalized = matrix.div(np.sqrt((matrix ** 2).sum(axis=1)), axis=0)

    # Stage T2, rows 55-63.
    weighted = normalized.mul(weights, axis=0)

    # Stage T3, columns R and S: direction enters here, not in the normalization.
    ideal_best = weighted.max(axis=1).where(is_max, weighted.min(axis=1))
    ideal_worst = weighted.min(axis=1).where(is_max, weighted.max(axis=1))

    # Stage T4, rows 65-66: SUMSQ of the gaps, and NO square root. This is the
    # workbook's deviation from textbook TOPSIS, reproduced deliberately so the
    # comparison against the sheet is cell for cell.
    s_plus = ((weighted.sub(ideal_best, axis=0)) ** 2).sum(axis=0)
    s_minus = ((weighted.sub(ideal_worst, axis=0)) ** 2).sum(axis=0)

    # Stage T5, rows 67-68.
    closeness = s_minus / (s_plus + s_minus)

    # Textbook variant (square roots taken), reported for the write-up only.
    sp, sm = np.sqrt(s_plus), np.sqrt(s_minus)
    closeness_textbook = sm / (sp + sm)

    return {
        "normalized": normalized,
        "weighted": weighted,
        "ideal_best": ideal_best,
        "ideal_worst": ideal_worst,
        "s_plus": s_plus,
        "s_minus": s_minus,
        "closeness": closeness,
        "rank": excel_rank(closeness),
        "closeness_textbook": closeness_textbook,
    }
