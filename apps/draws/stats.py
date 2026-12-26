"""Statistics as pure functions: no database access, easy to test (see docs/SPEC.md).

Draws come in as plain data: one (era, numbers) pair per draw, where era is the highest
number in play (49, 50 or 52) and numbers are the numbers counted for that draw.
"""
# Python
from collections import Counter
from math import comb


# Below this expected count, a ratio is mostly noise (see docs/SPEC.md, "Frequency").
LOW_SAMPLE_EXPECTED = 30


def frequency(draws,
              picks):
    """Per-number frequency over draws given as (era, numbers) pairs.

    picks is how many numbers each draw counts: 7 (main) or 8 (main and bonus).
    Each draw adds picks / era to the expected count of every number it could draw.
    Returns one dict per number from 1 to the highest era: number, count,
    opportunities, frequency, expected, ratio and low_sample.
    """

    counts = Counter()
    draws_per_era = Counter()
    for era, numbers in draws:
        draws_per_era[era] += 1
        counts.update(numbers)

    rows = []
    for number in range(1,
                        max(draws_per_era,
                            default=0) + 1):
        possible = {era: total
                    for era, total in draws_per_era.items()
                    if (number <= era)}
        opportunities = sum(possible.values())
        expected = sum(total * picks / era for era, total in possible.items())
        rows.append({"number": number,
                     "count": counts[number],
                     "opportunities": opportunities,
                     "frequency": counts[number] / opportunities,
                     "expected": expected,
                     "ratio": counts[number] / expected,
                     "low_sample": expected < LOW_SAMPLE_EXPECTED})

    return rows


def odds(pool,
         picks=7):
    """Chance that one line of picks numbers matches k of the picks numbers drawn.

    Hypergeometric: C(picks, k) * C(pool - picks, picks - k) / C(pool, picks), where
    C(n, k) is the number of ways to choose k items from n (bonus not included).
    Returns one dict per k, from picks down to 0: matches, ways, probability, one_in.
    """

    total = comb(pool,
                 picks)
    rows = []
    for matches in reversed(range(picks + 1)):
        # ways to pick the matching numbers from the drawn ones,
        # times ways to pick the rest from the numbers not drawn
        hits = comb(picks,
                    matches)
        misses = comb(pool - picks,
                      picks - matches)
        ways = hits * misses
        rows.append({"matches": matches,
                     "ways": ways,
                     "probability": ways / total,
                     "one_in": total / ways})

    return rows
