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
4. [Shape of draws](#4-shape-of-draws)
5. [Gaps and the look-elsewhere effect](#5-gaps-and-the-look-elsewhere-effect)
6. [Pairs](#6-pairs)
7. [Companions and small samples](#7-companions-and-small-samples)
8. [Why none of this predicts the next draw](#8-why-none-of-this-predicts-the-next-draw)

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

## 4. Shape of draws

*Used on: Stats, "Shape of draws".*

### The sum of the 7 numbers

The smallest possible sum in 1–52 is 1 + 2 + ... + 7 = 28, the largest 46 + ... + 52 = 343.
Sums near the middle are far more common, simply because far more lines add up to them:
only one line sums to 28, but 1,399,069 lines sum to 185, one of the two most common sums
(185 and 186, either side of the middle).

**The average sum.** The average of the numbers 1..N is (N + 1) / 2, and a draw adds up 7
of them, so:

```
average sum = 7 × (N + 1) / 2        1–49: 175     1–50: 178.5     1–52: 185.5
```

Over all draws, each draw adds its own era's average, which gives **177.5**. The real
average was **176.7**.

Is 0.8 below a lot? One draw's sum has a standard deviation of about 36 (for draws without
putting numbers back: √(7 × (N² − 1) / 12 × (N − 7) / (N − 1))). An average over 1,297
draws wobbles much less: 36 / √1,297 ≈ 1.0. So 0.8 off is well within normal.

**The whole distribution, by counting.** The site does not simulate draws; it counts every
possible line exactly. Listing all 133,784,560 lines one by one would be slow, so it builds
the answer up one number at a time:

```
ways[size][total] = how many sets of `size` numbers, from the numbers added so far, sum to `total`
```

Start with only the empty set (size 0, total 0). Adding number m, every set of size s − 1
can either take m (becoming a set of size s with total + m) or leave it out. After adding
1..N, `ways[7][total]` is the exact number of lines with that sum; divide by C(N, 7) for the
chance. The tests compare this with listing every set in small ranges.

The chart groups sums in ranges of 10. Real counts follow the chance line closely: for
example 137 draws summed to 170–179, against 141.2 predicted.

### Odd/even and low/high

How many of the 7 numbers are odd? This is the same hypergeometric idea as matching your
line (section 2), with the odd numbers as the "marked" ones: 25 odd numbers in 1–49 and
1–50, 26 in 1–52.

```
P(j odd) = C(odd, j) × C(N − odd, 7 − j) / C(N, 7)
```

For 1–52 (26 odd, 26 even):

| Odd numbers | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| Chance | 0.5% | 4.5% | 16.0% | 29.1% | 29.1% | 16.0% | 4.5% | 0.5% |

So 3 or 4 odd numbers happen in about 58% of draws, and all 7 odd (or all 7 even) in about
1 draw in 200. Over all draws, 395 had 4 odd numbers (381.2 predicted) and 6 had 7 odd
(6.6 predicted).

**Low/high** works the same way, with "low" meaning the lower half of the range: 1–24 in
1–49, 1–25 in 1–50 and 1–26 in 1–52.

### Two numbers in a row

How likely is a draw with at least two consecutive numbers, like 14 and 15? It is easier
to count the opposite: draws with **no** two numbers in a row.

Take such a draw, sorted: a1 < a2 < ... < a7, each at least 2 more than the one before.
Subtract 0 from a1, 1 from a2, 2 from a3, ..., 6 from a7. The gaps shrink by one each, so
the results are 7 different numbers from 1 to N − 6, and every choice of 7 numbers from
1..N − 6 comes back from exactly one such draw. So:

```
P(no two in a row) = C(N − 6, 7) / C(N, 7)

P(at least two in a row) = 1 − C(46, 7) / C(52, 7) = 0.600        for 1–52
```

(62.5% for 1–49 and 61.6% for 1–50.) Most people guess far lower. Over all draws, chance
predicts 802.5 draws with two numbers in a row; there were **802**.

## 5. Gaps and the look-elsewhere effect

*Used on: Stats, "Draws since last seen".*

### How long a gap is likely

A number is drawn with chance p = 7/N in each draw, so it is missed with chance 1 − p. Being
missed g draws in a row has chance:

```
P(a gap of at least g draws) = (1 − p)^g        (each draw with its own N)
```

Number 18 had not been drawn for 29 draws (all in the 1–52 era):

```
(45/52)^29 = 0.0151        about 1 in 66
```

The average gap between appearances is (1 − p) / p = 45/7 ≈ **6.4 draws** in 1–52: the gold
line on the chart.

### Looking in many places

1 in 66 sounds rare. But the page does not look at one number chosen in advance: it looks
at all 52 and shows the longest gap. The chance that **at least one** of 52 numbers has a
gap that unlikely is about:

```
1 − (1 − 0.0151)^52 ≈ 0.55
```

So a gap like 18's turns up more often than not. This is the **look-elsewhere effect**: the
more things you check, the more surely one of them looks unusual. It is why the page shows
both numbers. (The 52 numbers are not quite independent, since each draw takes exactly 7,
so the page says "about".)

### "Due" numbers

A long gap does not make a number more likely next time. The chance is 7/52 in every draw,
whatever happened before: the balls have no memory. The gap chance answers "how unusual
was the past?", never "what comes next?" (see section 8).

## 6. Pairs

*Used on: Stats, "Pairs".*

### How often should a pair come up?

A draw of 7 numbers contains C(7, 2) = 21 pairs, out of C(N, 2) possible pairs. Each pair
is equally likely, so a given pair, say 7 and 18, is in a draw with chance:

```
21 / C(N, 2)        1–49: 1 in 56     1–50: 1 in 58.3     1–52: 1 in 63.1
```

Over all 1,297 draws, a pair of two numbers up to 49 is expected about **22.5** times. A pair
with 51 or 52 has only had 72 draws, so it is expected about **1.1** times: one draw more or
less doubles or halves its ratio, which is why those rows of the heatmap are so dark.

### 1,326 pairs: some always stand out

For one pair, the count has a standard deviation of about √(22.5 × (1 − 0.017)) ≈ 4.7, so
counts from about 13 to 32 are normal. But there are 1,176 pairs of numbers up to 49, and
about 2% of them land above 32 by luck alone: chance predicts about 25 such pairs. There
were **26**.

The top pair, 7 and 18, came up **42** times. For one pair chosen in advance that would be
very rare (about 1 in 7,600). Across 1,176 pairs, chance gives at least one a count of 42
or more about 1 time in 7. A little lucky, nothing more: it is the same look-elsewhere
effect as with gaps, and it says nothing about the next draw.

## 7. Companions and small samples

*Used on: Companions.*

### A conditional chance

The Companions page asks: **in the draws that had your numbers**, how often was each other
number drawn too? That is a *conditional* chance: the chance of one thing given that
another has happened.

Say you pick k numbers, and a draw from 1..N has all of them. That draw still has 7 − k
other numbers, and those are spread evenly over the N − k numbers left. So every other
number is in it with chance:

```
(7 − k) / (N − k)        (8 − k) / (N − k) when the bonus is counted
```

| Picked | 1–52 |
|---|---|
| 1 number | 6/51 = 11.8% |
| 2 numbers | 5/50 = 10.0% |
| 3 numbers | 4/49 = 8.2% |

Over mixed eras, each draw in the sample adds the chance of its own range, as everywhere
else on the site. For 7 alone that gives 12.3%: number 18 was with 7 in 42 of 206 draws
(20.4%), against 25.4 draws predicted.

The tests check the formula by listing every draw of 4 from 1–10 that has both 1 and 2:
each other number is in exactly 2 of every 8 of them, as (4 − 2) / (10 − 2) says.

### The sample shrinks fast

Only the draws that had **all** your numbers count. A given set of k numbers is in a draw
with chance C(7, k) / C(N, k), so over all 1,297 draws you can expect about:

| Picked | Draws in the sample |
|---|---|
| 1 number | about 183 |
| 2 numbers | about 22 |
| 3 numbers | about 2.4 |
| 4 numbers | about 0.2 |

With 4 or more numbers, most choices were never drawn together at all.

### How far from the line is normal?

A rate measured over n draws, for a number with chance p, has a standard deviation of about
√(p × (1 − p) / n). About 95% of the time a rate lands within two of those:

```
normal range = p ± 2 × √(p × (1 − p) / n)
```

For 7 alone (n = 206, p = 12.3%) that is about **7.7% to 16.9%**. Number 18's 20.4% is
outside it; with 51 other numbers, chance puts two or three outside it anyway (about 1 in
20 each).

With a tiny sample this range stops making sense, and it is easier to look at what can
happen at all. 7, 18 and 30 were drawn together in only **5** draws, so every bar is 0%,
20%, 40%, 60%, 80% or 100%. Number 45 was in 3 of those 5: 60%, against 8.7% predicted. For
one number chosen in advance that is rare (about 1 in 176), but across 49 numbers, chance
gives at least one of them 3 of 5 or more about **1 time in 4**. That is why the page says
"Based on only 5 draws: this is noise, not a pattern."

## 8. Why none of this predicts the next draw

*Used on: every page ("Draws are independent").*

Every Lotto Max draw is **independent**: the machine does not know what it drew before.
Every number has the same chance in every draw (7/52 now), and every line of 7 numbers is
equally likely (1 in 133,784,560), whatever came before.

That is why the statistics on this site only describe the past:

- **"Hot" numbers** (drawn more often than predicted) are not more likely next time. With
  52 numbers, some always run above the line by chance (section 3).
- **"Due" numbers** (a long gap) are not more likely next time. This is the **gambler's
  fallacy**: believing that chance "evens out" in the short run. It evens out only in the
  ratio, over thousands of draws, and only because new draws dilute the old ones, not
  because the balls catch up (section 5).
- **"Lucky pairs" and "companions"** are not more likely to appear together. With 1,326
  pairs, or 51 companions of a small sample, a few always stand out (sections 6 and 7).
- **A "balanced" line** (3 or 4 odd numbers, a sum near the middle) is not more likely to
  win than 1, 2, 3, 4, 5, 6, 7. Balanced *shapes* are common because so many lines have
  them, but each single line is exactly as likely as any other (section 4).

What the statistics **are** good for: seeing that the draws behave the way fair random
draws should. Across this whole document, the counts land close to what chance predicts:
802 draws with two numbers in a row against 802.5, 26 pairs above the normal range against
25, an average sum 0.8 from the prediction. That is what a fair lottery looks like.
