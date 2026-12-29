"""Statistics as pure functions: no database access, easy to test (see docs/SPEC.md).

Draws come in as plain data, such as one (era, numbers) pair per draw, where era is the
highest number in play (49, 50 or 52) and numbers are the numbers counted for that draw.
Each function's docstring gives the exact shape it expects.
"""
# Python
from collections import Counter
from itertools import combinations
from math import comb


# Below this expected count, a ratio is mostly noise (see docs/SPEC.md, "Frequency").
LOW_SAMPLE_EXPECTED = 30
# Numbers on one line, and main numbers per draw.
LINE_SIZE = 7
# check() lists the draws with at least this many matches (the smallest prize needs 3).
MIN_LISTED_MATCHES = 3
# companions() takes 1 to this many picked numbers (a 7th would leave no companion).
MAX_COMPANION_PICKS = 6
# summary() groups the sum of the 7 numbers in ranges this wide: 180-189, 190-199, ...
SUM_BUCKET = 10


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


def check(draws,
          picked,
          min_matches=MIN_LISTED_MATCHES):
    """Compare one line of picked numbers with past draws.

    draws are (key, era, main, bonus) tuples: key is passed through untouched (e.g. the
    draw date), main is the 7 main numbers and bonus the bonus number (or None).
    Returns (summary, hits):
    - summary: one dict per number of matches, from 7 down to 0: matches, draws (how
      many draws matched that many), with_bonus (how many of those also had a picked
      number as the bonus) and expected (draws expected by chance, each draw using the
      odds of its own era).
    - hits: one dict per draw with at least min_matches matches, in the order given:
      key, matched (sorted) and bonus_matched.
    """

    picked = set(picked)
    if (len(picked) != LINE_SIZE):

        raise ValueError(f"A line has {LINE_SIZE} different numbers: {sorted(picked)}")

    probabilities = {}
    totals = Counter()
    with_bonus = Counter()
    expected = Counter()
    hits = []
    for key, era, main, bonus in draws:
        if (era not in probabilities):
            probabilities[era] = {row["matches"]: row["probability"]
                                  for row in odds(era,
                                                  LINE_SIZE)}

        for matches, probability in probabilities[era].items():
            expected[matches] += probability

        matched = sorted(picked.intersection(main))
        bonus_matched = bonus in picked
        totals[len(matched)] += 1
        if (bonus_matched):
            with_bonus[len(matched)] += 1

        if (min_matches <= len(matched)):
            hits.append({"key": key,
                         "matched": matched,
                         "bonus_matched": bonus_matched})

    summary = [{"matches": matches,
                "draws": totals[matches],
                "with_bonus": with_bonus[matches],
                "expected": expected[matches]}
               for matches in reversed(range(LINE_SIZE + 1))]

    return summary, hits


def gaps(draws,
         picks):
    """For every number: how many draws since it last appeared, and how unusual that is.

    draws are (key, era, numbers) tuples, newest first: key is passed through untouched
    (e.g. the draw date) and numbers are the numbers counted for that draw. picks is how
    many numbers each draw counts: 7 (main) or 8 (main and bonus). A number only counts
    in draws whose era includes it (51 and 52 only from 2026-04-14).
    Returns one dict per number from 1 to the highest era:
    - draws_since: draws since it last appeared (0 = in the newest draw), or None if it
      never appeared in these draws
    - last_seen: the key of that draw, or None
    - possible: draws in which it could have been drawn
    - longest: the longest run of possible draws without it, including the current one
    - chance: the probability that a given number goes this many draws without
      appearing (or all possible draws, if never seen): the product of (1 - picks / era)
      over those draws
    - expected_gap: the average number of draws between appearances in the newest
      draw's era: (1 - p) / p with p = picks / era
    """

    draws = list(draws)
    highest = max((era for key, era, numbers in draws),
                  default=0)
    newest_era = (draws[0][1] if (draws) else highest)
    rows = []
    for number in range(1,
                        highest + 1):
        draws_since = 0
        last_seen = None
        seen = False
        possible = 0
        run = 0
        longest = 0
        chance = 1.0
        for key, era, numbers in draws:
            if (era < number):
                continue

            possible += 1
            if (number in numbers):
                longest = max(longest,
                              run)
                run = 0
                if (not seen):
                    seen = True
                    last_seen = key

                continue

            run += 1
            if (not seen):
                draws_since += 1
                chance *= 1 - picks / era

        longest = max(longest,
                      run)
        probability = picks / newest_era
        rows.append({"number": number,
                     "draws_since": (draws_since if (seen) else None),
                     "last_seen": last_seen,
                     "possible": possible,
                     "longest": longest,
                     "chance": chance,
                     "expected_gap": (1 - probability) / probability})

    return rows


def odd_numbers(era):
    """How many odd numbers are in 1..era: 25 in 1-49 and 1-50, 26 in 1-52."""

    return (era + 1) // 2


def low_numbers(era):
    """How many numbers are "low" in 1..era: the lower half, 1-24, 1-25 or 1-26."""

    return era // 2


def hypergeometric(population,
                   marked,
                   picks=LINE_SIZE):
    """Chance that picks different numbers drawn from population include exactly k of
    the marked ones, for k = 0..picks (the list index is k).

    C(marked, k) * C(population - marked, picks - k) / C(population, picks). odds() is
    the case marked = picks: the marked numbers are the ones on your line.
    """

    total = comb(population,
                 picks)

    return [comb(marked,
                 k) * comb(population - marked,
                           picks - k) / total
            for k in range(picks + 1)]


def sum_distribution(population,
                     picks=LINE_SIZE):
    """{sum: probability} for the sum of picks different numbers from 1..population.

    Exact, by counting: ways[size][total] is how many sets of size numbers, chosen from
    the numbers seen so far, add up to total. Adding the numbers one at a time, a new
    number either joins a set one smaller or is left out.
    """

    ways = [Counter() for size in range(picks + 1)]
    ways[0][0] = 1
    for number in range(1,
                        population + 1):
        # Largest size first, so number joins each set at most once.
        for size in reversed(range(1,
                                   picks + 1)):
            for total, count in ways[size - 1].items():
                ways[size][total + number] += count

    combinations = comb(population,
                        picks)

    return {total: count / combinations for total, count in sorted(ways[picks].items())}


def no_consecutive_chance(population,
                          picks=LINE_SIZE):
    """Chance that picks different numbers from 1..population have no two in a row.

    C(population - picks + 1, picks) / C(population, picks): remove the gap after each
    chosen number but the last, and any choice from the shorter range is a valid one.
    """

    return comb(population - picks + 1,
                picks) / comb(population,
                              picks)


def has_consecutive(numbers):
    """True when two of the numbers are in a row, like 14 and 15."""

    ordered = sorted(numbers)

    return any(b - a == 1 for a, b in zip(ordered,
                                          ordered[1:]))


def summary(draws):
    """Shape of the draws next to what chance predicts: sum, odd/even, low/high and
    consecutive numbers.

    draws are (era, main) pairs, main being the 7 main numbers (the bonus is not used).
    Every expected value adds up the chances of each draw's own era, so mixed eras are
    compared fairly. Returns a dict:
    - sum: average, expected_average, and buckets: one dict per SUM_BUCKET-wide range
      of sums that any of these eras can reach: from, to, draws, expected
    - odd: one dict per count of odd numbers, 0 to 7: count, draws, expected
    - low: the same for low numbers (the lower half of the era, see low_numbers)
    - consecutive: draws (with at least two numbers in a row) and expected
    """

    draws = list(draws)
    per_era = Counter(era for era, main in draws)
    sums = Counter()
    odd = Counter()
    low = Counter()
    consecutive = 0
    for era, main in draws:
        sums[sum(main) // SUM_BUCKET] += 1
        odd[sum(number % 2 for number in main)] += 1
        low[sum(number <= low_numbers(era) for number in main)] += 1
        if (has_consecutive(main)):
            consecutive += 1

    expected_sums = Counter()
    expected_odd = Counter()
    expected_low = Counter()
    expected_consecutive = 0.0
    for era, total in per_era.items():
        for value, chance in sum_distribution(era).items():
            expected_sums[value // SUM_BUCKET] += total * chance

        for k, chance in enumerate(hypergeometric(era,
                                                  odd_numbers(era))):
            expected_odd[k] += total * chance

        for k, chance in enumerate(hypergeometric(era,
                                                  low_numbers(era))):
            expected_low[k] += total * chance

        expected_consecutive += total * (1 - no_consecutive_chance(era))

    buckets = [{"from": bucket * SUM_BUCKET,
                "to": bucket * SUM_BUCKET + SUM_BUCKET - 1,
                "draws": sums[bucket],
                "expected": expected_sums[bucket]}
               for bucket in range(min(expected_sums,
                                       default=0),
                                   max(expected_sums,
                                       default=-1) + 1)]

    average = None
    expected_average = None
    if (draws):
        average = sum(sum(main) for era, main in draws) / len(draws)
        # The average number of 1..era is (era + 1) / 2, so 7 of them add up to 7 times that.
        expected_average = sum(total * LINE_SIZE * (era + 1) / 2
                               for era, total in per_era.items()) / len(draws)

    return {"sum": {"average": average,
                    "expected_average": expected_average,
                    "buckets": buckets},
            "odd": [{"count": k,
                     "draws": odd[k],
                     "expected": expected_odd[k]}
                    for k in range(LINE_SIZE + 1)],
            "low": [{"count": k,
                     "draws": low[k],
                     "expected": expected_low[k]}
                    for k in range(LINE_SIZE + 1)],
            "consecutive": {"draws": consecutive,
                            "expected": expected_consecutive}}


def pairs(draws):
    """How often each pair of numbers was drawn together, next to what chance predicts.

    draws are (era, main) pairs, main being the 7 main numbers. A pair only counts in
    draws whose era includes both numbers (so pairs with 51 or 52 only from 2026-04-14).
    In a draw from 1..era, the 7 numbers hold C(7, 2) = 21 of the C(era, 2) possible
    pairs, so each possible pair is together with chance 21 / C(era, 2).
    Returns one dict per pair (first < second), ordered by first then second:
    first, second, count, opportunities (draws where both could be drawn), expected
    and ratio (count / expected, 1.0 = as chance predicts).
    """

    draws = list(draws)
    per_era = Counter(era for era, main in draws)
    together = Counter()
    for era, main in draws:
        together.update(combinations(sorted(main),
                                     2))

    highest = max(per_era,
                  default=0)
    rows = []
    for first in range(1,
                       highest + 1):
        for second in range(first + 1,
                            highest + 1):
            possible = {era: total
                        for era, total in per_era.items()
                        if (second <= era)}
            expected = sum(total * comb(LINE_SIZE,
                                        2) / comb(era,
                                                  2)
                           for era, total in possible.items())
            count = together[(first,
                              second)]
            rows.append({"first": first,
                         "second": second,
                         "count": count,
                         "opportunities": sum(possible.values()),
                         "expected": expected,
                         "ratio": count / expected})

    return rows


def companions(draws,
               picked,
               picks=LINE_SIZE):
    """How often each other number was drawn in the draws that had all the picked numbers.

    draws are (era, numbers) pairs, numbers being the numbers counted for that draw;
    picks is how many that is: 7 (main) or 8 (main and bonus). picked is 1 to
    MAX_COMPANION_PICKS different numbers.
    In a draw that has the k picked numbers, the other picks - k are spread evenly over
    the era - k numbers left, so each of them was drawn with chance
    (picks - k) / (era - k): 6 / 51 for one picked number in 1-52. A number only counts
    in draws whose era includes it (51 and 52 only from 2026-04-14).
    Returns a dict:
    - draws: how many draws had all the picked numbers (the sample)
    - numbers: one dict per other number from 1 to the highest era, in order: number,
      count (drawn in the sample), draws (sample draws where it could be drawn), rate
      (count / draws), expected (count chance predicts), expected_rate
      (expected / draws) and ratio (count / expected). The last three are None, and
      rate too, when draws is 0.
    """

    picked = list(picked)
    wanted = set(picked)
    if (len(wanted) != len(picked) or
        not 1 <= len(wanted) <= MAX_COMPANION_PICKS):

        raise ValueError(f"Pick 1 to {MAX_COMPANION_PICKS} different numbers: {picked}")

    k = len(wanted)
    draws = list(draws)
    highest = max((era for era, numbers in draws),
                  default=0)
    sample = Counter()
    together = Counter()
    for era, numbers in draws:
        numbers = set(numbers)
        if (wanted <= numbers):
            sample[era] += 1
            together.update(numbers - wanted)

    rows = []
    for number in range(1,
                        highest + 1):
        if (number in wanted):
            continue

        possible = {era: total
                    for era, total in sample.items()
                    if (number <= era)}
        total = sum(possible.values())
        expected = sum(count * (picks - k) / (era - k)
                       for era, count in possible.items())
        count = together[number]
        rows.append({"number": number,
                     "count": count,
                     "draws": total,
                     "rate": (count / total if (total) else None),
                     "expected": expected,
                     "expected_rate": (expected / total if (total) else None),
                     "ratio": (count / expected if (expected) else None)})

    return {"draws": sum(sample.values()),
            "numbers": rows}
