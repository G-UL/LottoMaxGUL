# Probability behind the pages

How LottoMaxGUL works out every "chance predicts" number, in plain language, with real
numbers from the app (all 1,297 draws up to 2026-12-18). Each section says which page uses
it. The code is in `apps/draws/stats.py`; its tests (`apps/draws/tests/test_stats.py`)
check the formulas against brute-force counting.

One thing to keep in mind throughout: **every draw is independent.** Nothing on this site
predicts the next draw (see section 8).

1. [Counting combinations](#1-counting-combinations)
2. [The chance of matching k numbers](#2-the-chance-of-matching-k-numbers)
3. [Expected vs observed](#3-expected-vs-observed)
4. Shape of draws (coming next)
5. Gaps and the look-elsewhere effect (coming next)
6. Pairs (coming next)
7. Companions and small samples (coming next)
8. Why none of this predicts the next draw (coming next)

The three number ranges (eras) of Lotto Max:

| Era | Numbers | Draws in the data |
|---|---|---|
| 2009-09-25 to 2019-05-13 | 1–49 | 503 |
| 2019-05-14 to 2026-04-13 | 1–50 | 722 |
| 2026-04-14 onward | 1–52 | 72 |

## 1. Counting combinations

*Used on: Odds.*

A Lotto Max draw picks 7 different numbers, and the order does not matter: 3, 15, 22 is
the same as 22, 3, 15. The number of ways to choose k things out of n, ignoring order, is
written **C(n, k)** ("n choose k"):

```
C(n, k) = n! / (k! × (n − k)!)        where n! = n × (n − 1) × ... × 2 × 1
```

Why: there are n × (n − 1) × ... × (n − k + 1) ways to pick k numbers **in order**, and
each set of k numbers turns up in k! different orders, so divide by k!.

A small example: choose 2 of the 4 numbers 1, 2, 3, 4.

```
C(4, 2) = (4 × 3) / (2 × 1) = 6        {1,2} {1,3} {1,4} {2,3} {2,4} {3,4}
```

For Lotto Max:

| Range | Possible lines of 7 |
|---|---|
| 1–49 | C(49, 7) = 85,900,584 |
| 1–50 | C(50, 7) = 99,884,400 |
| 1–52 | C(52, 7) = 133,784,560 |

Every one of those lines is equally likely, so one line has a 1 in 133,784,560 chance of
matching all 7 numbers in a 1–52 draw. Going from 50 to 52 numbers added about 34 million
lines: the jackpot became about 1.34 times harder to win.

In Python: `math.comb(52, 7)`.

## 2. The chance of matching k numbers

*Used on: Odds, Check.*

You play one line of 7 numbers, and 7 are drawn from N (49, 50 or 52). How likely is it
that **exactly k** of your numbers are among the drawn ones?

Count the draws that do it. Such a draw must take k numbers from your 7, and the other
7 − k from the N − 7 numbers you did not pick:

```
ways(k) = C(7, k) × C(N − 7, 7 − k)

P(k matches) = ways(k) / C(N, 7)
```

This is the **hypergeometric distribution**: drawing without putting numbers back, from a
pool that holds some "marked" numbers (yours) and some unmarked ones.

### Worked example: 3 of 7 in the 1–52 era

```
ways(3) = C(7, 3) × C(45, 4) = 35 × 148,995 = 5,214,825
P(3)    = 5,214,825 / 133,784,560 = 0.0390        about 1 in 25.7
```

The whole table for 1–52 (it is what the Odds page shows):

| Matches | Ways | Chance | About 1 in |
|---|---|---|---|
| 7 | 1 | 0.00000075% | 133,784,560 |
| 6 | 315 | 0.00024% | 424,713 |
| 5 | 20,790 | 0.0155% | 6,435 |
| 4 | 496,650 | 0.37% | 269 |
| 3 | 5,214,825 | 3.90% | 25.7 |
| 2 | 25,656,939 | 19.2% | 5.2 |
| 1 | 57,015,420 | 42.6% | 2.3 |
| 0 | 45,379,620 | 33.9% | 2.9 |

The ways add up to 133,784,560: every draw matches your line in some number of places.
Most lines match 1 number; matching none is more likely than matching 2.

### Checking the formula by brute force

Big ranges are too large to list, but a small one is not. Take the range 1–10, draws of 3
numbers, and the line {1, 2, 3}. There are C(10, 3) = 120 possible draws; list them all
and count how many of your numbers each one has:

| Matches | Counted | Formula C(3, k) × C(7, 3 − k) |
|---|---|---|
| 0 | 35 | 1 × 35 = 35 |
| 1 | 63 | 3 × 21 = 63 |
| 2 | 21 | 3 × 7 = 21 |
| 3 | 1 | 1 × 1 = 1 |

The tests do exactly this for several small ranges (`MathHelperTests` in
`test_stats.py`), so the formula the site uses is checked against plain counting.

### Expected counts on the Check page

On the Check page, every past draw is compared with your line. In a draw from 1..N, the
chance of k matches is P(k) for that N, so over many draws:

```
expected draws with k matches = sum of P(k) over all the draws, each with its own N
```

For 3 matches over all 1,297 draws that is about 57, for 4 matches about 5.7: whatever 7
numbers you pick, a few 4-of-7 draws in the history are normal.

## 3. Expected vs observed

*Used on: Frequency, and every "chance predicts" line on the site.*

### How often should a number come up?

A draw from 1..N picks 7 of the N numbers, and each number is equally likely, so each one
is drawn with chance **7 / N**:

| Range | Chance per draw |
|---|---|
| 1–49 | 7/49 = 14.29% |
| 1–50 | 7/50 = 14.00% |
| 1–52 | 7/52 = 13.46% |

The **expected count** of a number is the sum of that chance over every draw in which the
number could have been drawn:

```
expected = sum over those draws of 7 / N        (8 / N when the bonus is counted)
```

Number 1 could be drawn in all 1,297 draws:

```
503 × 7/49 + 722 × 7/50 + 72 × 7/52 = 71.86 + 101.08 + 9.69 = 182.63
```

Number 50 only joined on 2019-05-14 (794 draws), and 51 and 52 on 2026-04-14 (72 draws):

```
50:      722 × 7/50 + 72 × 7/52 = 101.08 + 9.69 = 110.77
51, 52:              72 × 7/52 =          9.69
```

### Why the raw count is not fair

Number 1 was drawn 185 times and number 52 only 11 times. That does not make 52 "cold": it
only had 72 chances. Dividing by the number of draws does not fix it either, because the
chance per draw also changed (14.29% in 1–49, 13.46% in 1–52), so even a perfectly fair
number 52 would show a lower frequency than a fair number 1.

### The ratio

The fair comparison is **observed ÷ expected**:

```
ratio = count / expected        1.0 = exactly as chance predicts
```

| Number | Drawn | Expected | Ratio |
|---|---|---|---|
| 1 | 185 | 182.6 | 1.01 |
| 18 | 190 | 182.6 | 1.04 |
| 49 | 158 | 182.6 | 0.87 |
| 50 | 114 | 110.8 | 1.03 |
| 52 | 11 | 9.7 | 1.13 |

Each number is measured against its own chances, so 52 and 1 can be compared directly.

### How far from 1.0 is normal?

Even with perfectly fair draws, counts wobble. For a number with chance p per draw over n
draws, the count has a **standard deviation** of about:

```
sd = √(n × p × (1 − p))
```

For number 1: √(1,297 × 0.14 × 0.86) ≈ 12.5. About 95% of the time a count lands within
two standard deviations of the expected one, here 182.6 ± 25, so a ratio between about
**0.86 and 1.14** is normal. Number 49 (0.87) is near the edge, and with 52 numbers one or
two near or past the edge are expected (see section 5 on looking in many places).

The fewer the draws, the wider this band. For 51 and 52 (expected 9.7) the standard
deviation is about 2.9, so anything from about 4 to 16 times, a ratio from about 0.4 to
1.6, is normal. That is why the Frequency page marks numbers expected fewer than 30 times
as "too few draws to judge".
