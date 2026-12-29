# Python
from collections import Counter
from itertools import combinations
from math import comb

# Django
from django.test import SimpleTestCase

# App
from apps.draws.stats import (check,
                              companions,
                              frequency,
                              gaps,
                              hypergeometric,
                              low_numbers,
                              no_consecutive_chance,
                              odd_numbers,
                              odds,
                              pairs,
                              sum_distribution,
                              summary)


ONE_TO_SEVEN = [1,
                2,
                3,
                4,
                5,
                6,
                7]
TOP_SEVEN = [46,
             47,
             48,
             49,
             50,
             51,
             52]


def by_number(rows):
    """Index frequency() rows by number."""

    return {row["number"]: row for row in rows}


class FrequencyTests(SimpleTestCase):

    def test_one_era(self):

        rows = by_number(frequency([(49,
                                     ONE_TO_SEVEN),
                                    (49,
                                     ONE_TO_SEVEN)],
                                   picks=7))
        self.assertEqual(len(rows),
                         49)
        self.assertEqual(rows[1]["count"],
                         2)
        self.assertEqual(rows[1]["opportunities"],
                         2)
        self.assertEqual(rows[1]["frequency"],
                         1.0)
        self.assertAlmostEqual(rows[1]["expected"],
                               2 * 7 / 49)
        self.assertAlmostEqual(rows[1]["ratio"],
                               2 / (2 * 7 / 49))
        self.assertEqual(rows[8]["count"],
                         0)
        self.assertEqual(rows[8]["ratio"],
                         0.0)


    def test_mixed_eras_count_only_possible_draws(self):

        rows = by_number(frequency([(49,
                                     ONE_TO_SEVEN),
                                    (50,
                                     ONE_TO_SEVEN),
                                    (52,
                                     TOP_SEVEN)],
                                   picks=7))
        self.assertEqual(len(rows),
                         52)
        # 1-49 could be drawn in all three draws.
        self.assertEqual(rows[1]["opportunities"],
                         3)
        self.assertAlmostEqual(rows[1]["expected"],
                               7 / 49 + 7 / 50 + 7 / 52)
        # 50 only from the 1-50 era on.
        self.assertEqual(rows[50]["opportunities"],
                         2)
        self.assertAlmostEqual(rows[50]["expected"],
                               7 / 50 + 7 / 52)
        # 51 and 52 only in the 1-52 era.
        self.assertEqual(rows[51]["opportunities"],
                         1)
        self.assertAlmostEqual(rows[51]["expected"],
                               7 / 52)
        self.assertAlmostEqual(rows[51]["ratio"],
                               52 / 7)


    def test_expected_counts_add_up_to_all_picks(self):

        # Every draw hands out exactly picks expected appearances in total.
        draws = [(49,
                  ONE_TO_SEVEN),
                 (50,
                  ONE_TO_SEVEN),
                 (52,
                  TOP_SEVEN)]
        for picks in (7,
                      8):
            with self.subTest(picks=picks):
                total = sum(row["expected"] for row in frequency(draws,
                                                                 picks=picks))
                self.assertAlmostEqual(total,
                                       picks * len(draws))


    def test_bonus_uses_eight_picks(self):

        rows = by_number(frequency([(50,
                                     ONE_TO_SEVEN + [8])],
                                   picks=8))
        self.assertEqual(rows[8]["count"],
                         1)
        self.assertAlmostEqual(rows[8]["expected"],
                               8 / 50)


    def test_low_sample(self):

        rows = by_number(frequency([(50,
                                     ONE_TO_SEVEN)] * 300,
                                   picks=7))
        # 300 x 7/50 = 42 expected: enough.
        self.assertFalse(rows[1]["low_sample"])
        rows = by_number(frequency([(50,
                                     ONE_TO_SEVEN)] * 100,
                                   picks=7))
        # 100 x 7/50 = 14 expected: too few.
        self.assertTrue(rows[1]["low_sample"])


    def test_no_draws(self):

        self.assertEqual(frequency([],
                                   picks=7),
                         [])


class OddsTests(SimpleTestCase):

    def test_reference_table(self):

        # docs/SPEC.md, "Reference odds": "1 in X" for 7, 6, 5, 4 and 3 matches.
        table = {50: [99_884_400,
                      331_842,
                      5_267,
                      231,
                      23],
                 52: [133_784_560,
                      424_713,
                      6_435,
                      269,
                      26]}
        for pool, one_in in table.items():
            with self.subTest(pool=pool):
                rows = odds(pool)
                self.assertEqual([row["matches"] for row in rows[:5]],
                                 [7,
                                  6,
                                  5,
                                  4,
                                  3])
                self.assertEqual([round(row["one_in"]) for row in rows[:5]],
                                 one_in)


    def test_jackpot_is_one_combination(self):

        jackpot = odds(52)[0]
        self.assertEqual(jackpot["ways"],
                         1)
        self.assertEqual(jackpot["one_in"],
                         133_784_560)


    def test_probabilities_add_up_to_one(self):

        for pool in (49,
                     50,
                     52):
            with self.subTest(pool=pool):
                rows = odds(pool)
                self.assertEqual(len(rows),
                                 8)
                self.assertAlmostEqual(sum(row["probability"] for row in rows),
                                       1.0)


# check(): (key, era, main, bonus) per draw, newest first, against ONE_TO_SEVEN.
CHECK_DRAWS = [("seven",
                50,
                ONE_TO_SEVEN,
                8),
               ("three_and_bonus",
                50,
                [1,
                 2,
                 3,
                 10,
                 11,
                 12,
                 13],
                4),
               ("two",
                49,
                [1,
                 2,
                 20,
                 21,
                 22,
                 23,
                 24],
                30),
               ("none",
                52,
                [40,
                 41,
                 42,
                 43,
                 44,
                 45,
                 46],
                None)]


def by_matches(summary):
    """Index check() summary rows by number of matches."""

    return {row["matches"]: row for row in summary}


class CheckTests(SimpleTestCase):

    def test_summary_counts_every_level(self):

        summary, hits = check(CHECK_DRAWS,
                              ONE_TO_SEVEN)
        self.assertEqual([row["matches"] for row in summary],
                         [7,
                          6,
                          5,
                          4,
                          3,
                          2,
                          1,
                          0])
        self.assertEqual({row["matches"]: row["draws"] for row in summary},
                         {7: 1,
                          6: 0,
                          5: 0,
                          4: 0,
                          3: 1,
                          2: 1,
                          1: 0,
                          0: 1})


    def test_bonus_counted_separately(self):

        rows = by_matches(check(CHECK_DRAWS,
                                ONE_TO_SEVEN)[0])
        self.assertEqual(rows[3]["with_bonus"],
                         1)
        self.assertEqual(sum(row["with_bonus"] for row in rows.values()),
                         1)


    def test_hits_from_three_matches_in_order(self):

        summary, hits = check(CHECK_DRAWS,
                              ONE_TO_SEVEN)
        self.assertEqual(hits,
                         [{"key": "seven",
                           "matched": ONE_TO_SEVEN,
                           "bonus_matched": False},
                          {"key": "three_and_bonus",
                           "matched": [1,
                                       2,
                                       3],
                           "bonus_matched": True}])


    def test_min_matches(self):

        summary, hits = check(CHECK_DRAWS,
                              ONE_TO_SEVEN,
                              min_matches=2)
        self.assertEqual([hit["key"] for hit in hits],
                         ["seven",
                          "three_and_bonus",
                          "two"])


    def test_expected_uses_each_eras_odds(self):

        rows = by_matches(check(CHECK_DRAWS,
                                ONE_TO_SEVEN)[0])
        # Two 1-50 draws, one 1-49 draw and one 1-52 draw.
        for chance_50, chance_49, chance_52 in zip(odds(50),
                                                   odds(49),
                                                   odds(52)):
            matches = chance_50["matches"]
            with self.subTest(matches=matches):
                self.assertAlmostEqual(rows[matches]["expected"],
                                       2 * chance_50["probability"] +
                                       chance_49["probability"] +
                                       chance_52["probability"])

        self.assertAlmostEqual(sum(row["expected"] for row in rows.values()),
                               len(CHECK_DRAWS))


    def test_line_needs_seven_different_numbers(self):

        for picked in ([1,
                        2,
                        3,
                        4,
                        5,
                        6],
                       [1,
                        1,
                        2,
                        3,
                        4,
                        5,
                        6]):
            with self.subTest(picked=picked):
                with self.assertRaises(ValueError):
                    check(CHECK_DRAWS,
                          picked)


    def test_no_draws(self):

        summary, hits = check([],
                              ONE_TO_SEVEN)
        self.assertEqual(hits,
                         [])
        self.assertEqual({(row["draws"], row["expected"]) for row in summary},
                         {(0,
                           0)})


# gaps(): (key, era, numbers) per draw, newest first.
GAP_DRAWS = [("d3",
              52,
              [51,
               1,
               2,
               3,
               4,
               5,
               6]),
             ("d2",
              50,
              [1,
               10,
               11,
               12,
               13,
               14,
               15]),
             ("d1",
              50,
              [20,
               21,
               22,
               23,
               24,
               25,
               26]),
             ("d0",
              49,
              [1,
               30,
               31,
               32,
               33,
               34,
               35])]
# Chance that one number misses a draw, by era (7 numbers drawn).
MISS_52 = 1 - 7 / 52
MISS_50 = 1 - 7 / 50


class GapsTests(SimpleTestCase):

    def setUp(self):

        self.rows = by_number(gaps(GAP_DRAWS,
                                   picks=7))


    def test_one_row_per_number(self):

        self.assertEqual(list(self.rows),
                         list(range(1,
                                    53)))


    def test_in_newest_draw(self):

        row = self.rows[1]
        self.assertEqual((row["draws_since"], row["last_seen"], row["chance"]),
                         (0,
                          "d3",
                          1.0))
        # Missed only d1, between two appearances.
        self.assertEqual(row["longest"],
                         1)


    def test_draws_since_and_chance_mix_eras(self):

        row = self.rows[20]
        self.assertEqual((row["draws_since"], row["last_seen"]),
                         (2,
                          "d1"))
        self.assertAlmostEqual(row["chance"],
                               MISS_52 * MISS_50)


    def test_longest_includes_older_runs(self):

        # 10: missed d3, appeared in d2, then missed d1 and d0.
        row = self.rows[10]
        self.assertEqual(row["draws_since"],
                         1)
        self.assertEqual(row["longest"],
                         2)


    def test_only_possible_draws_count(self):

        self.assertEqual({number: self.rows[number]["possible"] for number in (49,
                                                                                50,
                                                                                51,
                                                                                52)},
                         {49: 4,
                          50: 3,
                          51: 1,
                          52: 1})
        self.assertEqual(self.rows[51]["draws_since"],
                         0)


    def test_never_seen(self):

        row = self.rows[50]
        self.assertEqual((row["draws_since"], row["last_seen"], row["longest"]),
                         (None,
                          None,
                          3))
        self.assertAlmostEqual(row["chance"],
                               MISS_52 * MISS_50 * MISS_50)


    def test_expected_gap_uses_newest_era(self):

        self.assertAlmostEqual(self.rows[1]["expected_gap"],
                               45 / 7)


    def test_no_draws(self):

        self.assertEqual(gaps([],
                              picks=7),
                         [])


# Small ranges where every possible set can be listed (C(14, 7) = 3,432 sets).
SMALL_RANGES = [(10,
                 3),
                (12,
                 4),
                (14,
                 7)]


def every_set(population,
              picks):
    """Every set of picks different numbers from 1..population."""

    return list(combinations(range(1,
                                   population + 1),
                             picks))


class MathHelperTests(SimpleTestCase):

    def test_odd_and_low_numbers_per_era(self):

        self.assertEqual({era: (odd_numbers(era), low_numbers(era)) for era in (49,
                                                                                50,
                                                                                52)},
                         {49: (25,
                               24),
                          50: (25,
                               25),
                          52: (26,
                               26)})


    def test_hypergeometric_matches_counting(self):

        for population, picks in SMALL_RANGES:
            sets = every_set(population,
                             picks)
            odd = odd_numbers(population)
            counts = Counter(sum(number % 2 for number in chosen) for chosen in sets)
            with self.subTest(population=population,
                              picks=picks):
                chances = hypergeometric(population,
                                         odd,
                                         picks)
                for k, chance in enumerate(chances):
                    self.assertAlmostEqual(chance,
                                           counts[k] / len(sets))


    def test_hypergeometric_is_odds_for_your_line(self):

        for pool in (49,
                     50,
                     52):
            with self.subTest(pool=pool):
                chances = hypergeometric(pool,
                                         7)
                for row in odds(pool):
                    self.assertAlmostEqual(chances[row["matches"]],
                                           row["probability"])


    def test_sum_distribution_matches_counting(self):

        for population, picks in SMALL_RANGES:
            sets = every_set(population,
                             picks)
            counts = Counter(sum(chosen) for chosen in sets)
            with self.subTest(population=population,
                              picks=picks):
                self.assertEqual(sum_distribution(population,
                                                  picks),
                                 {total: counts[total] / len(sets) for total in sorted(counts)})


    def test_sum_distribution_for_52(self):

        chances = sum_distribution(52)
        self.assertEqual((min(chances), max(chances)),
                         (1 + 2 + 3 + 4 + 5 + 6 + 7,
                          46 + 47 + 48 + 49 + 50 + 51 + 52))
        self.assertAlmostEqual(sum(chances.values()),
                               1.0)
        # Average sum: 7 times the average number, (52 + 1) / 2.
        self.assertAlmostEqual(sum(total * chance for total, chance in chances.items()),
                               7 * 53 / 2)


    def test_no_consecutive_matches_counting(self):

        for population, picks in SMALL_RANGES:
            sets = every_set(population,
                             picks)
            apart = [chosen
                     for chosen in sets
                     if (all(b - a != 1 for a, b in zip(chosen,
                                                        chosen[1:])))]
            with self.subTest(population=population,
                              picks=picks):
                self.assertAlmostEqual(no_consecutive_chance(population,
                                                             picks),
                                       len(apart) / len(sets))


    def test_consecutive_pair_is_likely(self):

        # About 60% of 1-52 draws have at least one pair like 14-15.
        self.assertAlmostEqual(1 - no_consecutive_chance(52),
                               1 - comb(46,
                                        7) / comb(52,
                                                  7))
        self.assertEqual(round(1 - no_consecutive_chance(52),
                               2),
                         0.6)


# summary(): (era, main) per draw.
# 1-7: sum 28, 4 odd, 7 low (1-24), in a row.
# 10-52: sum 253, 1 odd (51), 2 low (1-26), 50-51-52 in a row.
# 2-14 even: sum 56, 0 odd, 7 low (1-25), none in a row.
SUMMARY_DRAWS = [(49,
                  ONE_TO_SEVEN),
                 (52,
                  [10,
                   20,
                   30,
                   40,
                   50,
                   51,
                   52]),
                 (50,
                  [2,
                   4,
                   6,
                   8,
                   10,
                   12,
                   14])]
# 25 is low in 1-50 (1-25) but high in 1-49 (1-24).
TWENTY_FIVE_UP = [25,
                  27,
                  29,
                  31,
                  33,
                  35,
                  37]


def by_count(rows):
    """Index summary() odd/low rows by count, keeping only counts that happened."""

    return {row["count"]: row["draws"] for row in rows if (row["draws"])}


class SummaryTests(SimpleTestCase):

    def setUp(self):

        self.result = summary(SUMMARY_DRAWS)


    def test_observed(self):

        self.assertEqual(by_count(self.result["odd"]),
                         {0: 1,
                          1: 1,
                          4: 1})
        self.assertEqual(by_count(self.result["low"]),
                         {2: 1,
                          7: 2})
        self.assertEqual(self.result["consecutive"]["draws"],
                         2)
        self.assertAlmostEqual(self.result["sum"]["average"],
                               (28 + 253 + 56) / 3)


    def test_sum_buckets(self):

        buckets = self.result["sum"]["buckets"]
        # 28 (lowest for any era) to 343 (highest for 1-52), in steps of 10.
        self.assertEqual((buckets[0]["from"],
                          buckets[0]["to"],
                          buckets[-1]["from"]),
                         (20,
                          29,
                          340))
        self.assertEqual([bucket["from"] for bucket in buckets],
                         list(range(20,
                                    341,
                                    10)))
        self.assertEqual({bucket["from"]: bucket["draws"] for bucket in buckets if (bucket["draws"])},
                         {20: 1,
                          50: 1,
                          250: 1})
        self.assertAlmostEqual(sum(bucket["expected"] for bucket in buckets),
                               3)


    def test_expected_mixes_eras(self):

        expected_odd = [a + b + c for a, b, c in zip(hypergeometric(49,
                                                                    25),
                                                     hypergeometric(52,
                                                                    26),
                                                     hypergeometric(50,
                                                                    25))]
        for row in self.result["odd"]:
            with self.subTest(count=row["count"]):
                self.assertAlmostEqual(row["expected"],
                                       expected_odd[row["count"]])

        self.assertAlmostEqual(self.result["consecutive"]["expected"],
                               3 -
                               no_consecutive_chance(49) -
                               no_consecutive_chance(52) -
                               no_consecutive_chance(50))
        self.assertAlmostEqual(self.result["sum"]["expected_average"],
                               7 * (50 + 53 + 51) / 2 / 3)


    def test_low_depends_on_era(self):

        result = summary([(49,
                           TWENTY_FIVE_UP),
                          (50,
                           TWENTY_FIVE_UP)])
        self.assertEqual(by_count(result["low"]),
                         {0: 1,
                          1: 1})


    def test_no_draws(self):

        result = summary([])
        self.assertEqual((result["sum"]["average"],
                          result["sum"]["expected_average"],
                          result["sum"]["buckets"]),
                         (None,
                          None,
                          []))
        self.assertEqual({(row["draws"],
                           row["expected"]) for row in result["odd"] + result["low"]},
                         {(0,
                           0)})
        self.assertEqual(result["consecutive"],
                         {"draws": 0,
                          "expected": 0.0})


# pairs(): (era, main) per draw. 1 and 2 are together in all three draws.
PAIR_DRAWS = [(49,
               ONE_TO_SEVEN),
              (52,
               [1,
                2,
                10,
                11,
                12,
                51,
                52]),
              (50,
               [1,
                2,
                20,
                21,
                22,
                23,
                50])]


def pair_chance(era):
    """Chance that a given pair is drawn together in one draw from 1..era."""

    return comb(7,
                2) / comb(era,
                          2)


class PairsTests(SimpleTestCase):

    def setUp(self):

        self.rows = {(row["first"], row["second"]): row for row in pairs(PAIR_DRAWS)}


    def test_every_pair_in_order(self):

        self.assertEqual(list(self.rows),
                         list(combinations(range(1,
                                                 53),
                                           2)))


    def test_pair_in_every_draw(self):

        row = self.rows[(1,
                         2)]
        self.assertEqual((row["count"], row["opportunities"]),
                         (3,
                          3))
        expected = pair_chance(49) + pair_chance(52) + pair_chance(50)
        self.assertAlmostEqual(row["expected"],
                               expected)
        self.assertAlmostEqual(row["ratio"],
                               3 / expected)


    def test_only_draws_with_both_numbers_possible(self):

        # 50 joined in 2019, 51 and 52 in 2026.
        self.assertEqual({pair: self.rows[pair]["opportunities"] for pair in ((1, 50),
                                                                              (1, 51),
                                                                              (51, 52))},
                         {(1, 50): 2,
                          (1, 51): 1,
                          (51, 52): 1})
        self.assertAlmostEqual(self.rows[(51,
                                          52)]["expected"],
                               pair_chance(52))
        self.assertEqual(self.rows[(51,
                                    52)]["count"],
                         1)


    def test_counts_and_expected_add_up(self):

        # Every draw holds 21 pairs, and chance spreads those 21 over the possible pairs.
        self.assertEqual(sum(row["count"] for row in self.rows.values()),
                         21 * 3)
        self.assertAlmostEqual(sum(row["expected"] for row in self.rows.values()),
                               21 * 3)


    def test_no_draws(self):

        self.assertEqual(pairs([]),
                         [])


# companions(): (era, numbers) per draw. 7 is in the first three draws.
COMPANION_DRAWS = [(49,
                    ONE_TO_SEVEN),
                   (50,
                    [7,
                     10,
                     11,
                     12,
                     13,
                     14,
                     50]),
                   (52,
                    [1,
                     7,
                     20,
                     21,
                     22,
                     51,
                     52]),
                   (52,
                    [30,
                     31,
                     32,
                     33,
                     34,
                     35,
                     36])]


class CompanionsTests(SimpleTestCase):

    def rows(self,
             picked,
             draws=COMPANION_DRAWS,
             picks=7):
        """companions() rows indexed by number."""

        result = companions(draws,
                            picked,
                            picks)

        return result["draws"], {row["number"]: row for row in result["numbers"]}


    def test_one_picked_number(self):

        sample, rows = self.rows([7])
        self.assertEqual(sample,
                         3)
        # Every number but 7, up to the highest era.
        self.assertEqual(list(rows),
                         [number for number in range(1,
                                                     53) if (number != 7)])
        # 1 was with 7 in the 1-49 and the 1-52 draws.
        self.assertEqual((rows[1]["count"], rows[1]["draws"]),
                         (2,
                          3))
        self.assertAlmostEqual(rows[1]["rate"],
                               2 / 3)
        expected = 6 / 48 + 6 / 49 + 6 / 51
        self.assertAlmostEqual(rows[1]["expected"],
                               expected)
        self.assertAlmostEqual(rows[1]["expected_rate"],
                               expected / 3)
        self.assertAlmostEqual(rows[1]["ratio"],
                               2 / expected)


    def test_only_draws_where_the_number_could_be_drawn(self):

        sample, rows = self.rows([7])
        # 50 joined in 2019, 51 and 52 in 2026.
        self.assertEqual({number: (rows[number]["count"],
                                   rows[number]["draws"]) for number in (50,
                                                                         51)},
                         {50: (1,
                               2),
                          51: (1,
                               1)})
        self.assertAlmostEqual(rows[51]["expected_rate"],
                               6 / 51)


    def test_two_picked_numbers(self):

        sample, rows = self.rows([7,
                                  1])
        self.assertEqual(sample,
                         2)
        self.assertNotIn(1,
                         rows)
        self.assertEqual((rows[2]["count"],
                          rows[20]["count"]),
                         (1,
                          1))
        self.assertAlmostEqual(rows[20]["expected"],
                               5 / 47 + 5 / 50)


    def test_bonus_counts_eight_numbers(self):

        sample, rows = self.rows([7],
                                 picks=8)
        self.assertAlmostEqual(rows[1]["expected"],
                               7 / 48 + 7 / 49 + 7 / 51)


    def test_expected_matches_counting(self):

        # In 1..10 with 4 drawn and 2 picked, list every draw that has both picked
        # numbers: each other number is in (4 - 2) / (10 - 2) of them.
        sets = [chosen for chosen in every_set(10,
                                               4) if ({1,
                                                       2} <= set(chosen))]
        sample, rows = self.rows([1,
                                  2],
                                 draws=[(10,
                                         chosen) for chosen in sets],
                                 picks=4)
        self.assertEqual(sample,
                         len(sets))
        for number, row in rows.items():
            with self.subTest(number=number):
                self.assertAlmostEqual(row["rate"],
                                       row["expected_rate"])
                self.assertAlmostEqual(row["expected_rate"],
                                       2 / 8)


    def test_picked_numbers_never_drawn_together(self):

        sample, rows = self.rows([1,
                                  30])
        self.assertEqual(sample,
                         0)
        self.assertEqual({(row["count"],
                           row["draws"],
                           row["rate"],
                           row["expected"],
                           row["expected_rate"],
                           row["ratio"])
                          for row in rows.values()},
                         {(0,
                           0,
                           None,
                           0,
                           None,
                           None)})


    def test_bad_picks(self):

        for picked in ([],
                       [1,
                        2,
                        3,
                        4,
                        5,
                        6,
                        7],
                       [7,
                        7]):
            with self.subTest(picked=picked):
                with self.assertRaises(ValueError):
                    companions(COMPANION_DRAWS,
                               picked)


    def test_no_draws(self):

        self.assertEqual(companions([],
                                    [7]),
                         {"draws": 0,
                          "numbers": []})
