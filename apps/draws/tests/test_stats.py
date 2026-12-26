# Django
from django.test import SimpleTestCase

# App
from apps.draws.stats import frequency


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
