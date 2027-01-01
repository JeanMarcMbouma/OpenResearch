# What can changing the delivery order achieve?

[Progressive exchange](../README.md) · [Program](schedules.py) · [Recorded results](results.txt)

**In all 17,576 complete orders, someone has the full incoming set while still owing the final piece.** With three pieces each, 8 of the 20 orders keep the lead to one piece. In all eight, the last sender can keep the complete set and walk away.

## What we counted

Each party owes the other exactly n ordered pieces. The letter **A** means that A has irrevocably delivered the next valid piece to B. **B** means the reverse. Only one delivery takes effect at a time. Either party can stop after any letter. We examine all complete orders for n from 1 to 8 and every interruption along each order. The same early interruption may belong to multiple complete orders. No distribution over interruptions or human behaviour is assumed.

After A has delivered *a* pieces and B has delivered *b*, A has received b and B has received a. The peak piece gap is the largest absolute difference between a and b at any point. The peak benefit gap is the largest absolute difference between the fractions of each person's desired benefit already received. We take that peak **before** minimising over orders.

| Model | Benefit after receiving k pieces |
| --- | --- |
| Equal | Each person receives k/n of their own benefit. Each design works alone. |
| Whole | Each person receives zero until all n pieces arrive, then one. A single artwork requires every panel. |
| Range | A gets k/(2n) until the final design completes a coordinated range and raises the benefit to one. B uses designs separately and gets k/n. |

These are hypothetical valuations. Equal fractions need not mean equal utility, production costs or tolerable loss. A missing piece that can be reconstructed or a single design that meets the entire need could move full benefit earlier.

## Why the final handoff matters

Immediately before the last delivery, the counts must be (n, n−1) or (n−1, n). The person who still owes a piece has received all n. That person can walk away. This proves the result for any positive n under these delivery assumptions, even for an adaptive or random choice of order. If both refuse to deliver the final piece while awaiting their own, no complete order is possible. The [pilot](../README.md) can deliberately stop early. These counts describe possible completed sequences regardless of pilot settings.

There are C(2n, n) orders, from choosing A's positions. Maintaining a gap of at most one requires each pair of consecutive positions starting at an odd position to be AB or BA. That gives 2ⁿ orders. In the first table, **full/owing** counts orders with a full recipient who still owes something in all three models. **First debt=1** counts orders where the first such recipient owes exactly one piece at that first moment. If they owe k, the last k letters are all theirs, preceded by the other party's final delivery. Choosing the remaining positions gives 2 × C(2n−k−1, n−1) orders. For example, AAABBB first gives B full benefit with three still owed. At AAABB, B owes just one.

## When a one-piece lead costs more

At eight pieces each, the smallest possible peak benefit gap is **1/8** for equal designs and **1** for a whole artwork. For the coordinated range it is **5/16**. Restricting the count gap to one raises that minimum to **7/16**.

Just before and after A receives the eighth design, A's benefit jumps from 7/16 to 16/16. B's benefit stays fixed at a multiple of 2/16 during that step. The best placement is 12/16, leaving gaps of 5/16 and 4/16. The order printed in the second table attains this lower bound across every prefix. With a one-piece lead limit every order visits seven deliveries each. There A has 7/16 and B has 14/16. Repeating BA eight times attains that larger bound.

A smaller benefit gap can therefore require a larger advance in pieces. Neither metric measures an individual's actual exposure. The model excludes coupled delivery, repair after interruption and judging whether a received piece meets its specification.

## Reproduce

Run `python3 schedules.py` here with Python 3.9 or newer and compare the output with [results.txt](results.txt). No dependencies are required beyond the standard library. The program uses integers scaled by 2n and prints exact fractions. Assertions check the counts and bounds for each size. The second table gives one order attaining the unrestricted range minimum for each size.
