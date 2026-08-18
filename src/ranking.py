"""Excel-style competition ranking, shared by the three methods.

Excel's RANK(x, range) with the default descending order: the largest value gets
rank 1, ties share the smaller rank and consume the ranks below them. All three
method sheets rank their final scores this way, so the rebuild uses one shared
helper rather than three copies.
"""

import pandas as pd


def excel_rank(scores: pd.Series) -> pd.Series:
    """Rank a score vector descending, 1 = best, Excel competition ranking."""
    v = scores.astype(float)
    rank = v.apply(lambda x: int((v > x).sum()) + 1)
    return rank.astype(int)
