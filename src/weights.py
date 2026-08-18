"""Criteria weights from expert rank sums.

Ten experts (E1..E10) each rank the nine criteria 1..9, where 9 = most important.
Every expert column sums to 45, so all ranks together sum to 450. The weight of a
criterion is its rank sum divided by 450 (plain rank-sum proportional weighting).

Source: sheet "Experts", columns D..M (ranks) and N, P, R (derived), documented in
Working notes/MCDM extraction (2026-08-17)/formula_map.md, Stage 0.

Stages to produce, in order, each keyed by the name in quotes in the returned dict:

    "rank_sums"       Excel Experts!N3:N11. One value per criterion.
    "consensus_rank"  Excel Experts!P3:P11. One value per criterion, integer 1..9.
    "weights"         Excel Experts!R3:R11. One value per criterion.

Return contract
---------------
run() returns a dict mapping each stage name above to its result. Vectors indexed
by criterion should be a pandas Series whose index holds the criterion names
exactly as they appear in data/expert_ranks.csv. Stages you have not written yet
may simply be left out of the dict; the validation harness reports them as missing
and carries on.

Validate with:  python3 tests/validate.py weights
"""


def run(expert_ranks):
    """Compute the rank-sum weights.

    Parameters
    ----------
    expert_ranks : pandas.DataFrame
        Rows E1..E10, one column per criterion, values 1..9.

    Returns
    -------
    dict
        Stage name -> result, per the return contract above.
    """
    # Experts!N3:N11 = SUM over the expert columns. 9 = most important, so a
    # bigger sum means a more important criterion.
    rank_sums = expert_ranks.sum(axis=0).astype(float)

    # Experts!N13 = AVERAGE(N3:N11). Every expert column sums to 45, so this is
    # always 450 / 9 = 50; computed rather than hardcoded, as in the sheet.
    mean_sum = rank_sums.mean()

    # Experts!P3:P11 = 10 - RANK(N3, N$3:N$11): rank ascending by importance,
    # 9 = most important criterion.
    n = len(rank_sums)
    descending = rank_sums.apply(lambda x: int((rank_sums > x).sum()) + 1)
    consensus_rank = (n + 1 - descending).astype(int)

    # Experts!R3:R11 = N3 / (N$13 * 9). The divisor is mean * n = 450, so the
    # weight is the criterion's share of all ranks handed out, and sums to 1.
    weights = rank_sums / (mean_sum * n)

    return {
        "rank_sums": rank_sums,
        "consensus_rank": consensus_rank,
        "weights": weights,
    }
