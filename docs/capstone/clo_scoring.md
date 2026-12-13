# Group-to-Individual Scoring for Capstone PIs (TABEE)

## Problem

TABEE needs a score per student for each Performance Indicator (PI), but capstone work is done in groups of 3-5 students. Two kinds of evaluators see very different things:

| Evaluator | What they know | Suitable for |
|---|---|---|
| External committee | Only the report and presentation | Judging the **group's** overall quality |
| Advisor | Knows each member throughout the project | Judging **differences between individuals** |

## Idea

Let each evaluator do what they can judge reliably:

- The **committee** sets the *level* (how good is the group's work on this PI).
- The **advisor** sets the *spread* (how do members differ from each other).
- The group mean of the final scores is forced to equal the committee's score.

## Procedure (per PI or CLO)

All ratings use the same **0-4 rubric**.

1. **Committee** rates the group as a whole. Average across committee members to get **μ**.
2. **Advisor** rates each student individually on the same 0-4 rubric, considering only their contribution to *this* PI. Call these raw scores r_i.
3. Compute the advisor's mean: **r̄ = mean(r_i)**.
4. Compute each student's adjustment: **a_i = r_i - r̄** (always sums to 0).
5. Compute the preliminary score: **s_i = μ + a_i**.
6. **Boundary check** (see below). If any s_i would fall outside [0, 4], scale all adjustments down.
7. Final score: **s_i = μ + k · a_i**, where k is the scaling factor (k = 1 if no boundary is hit).

Result: mean of the s_i equals μ exactly, and relative differences reflect the advisor's judgment.

## Boundary handling

If μ is near 0 or 4, adjustments may push scores out of range. Scale **all** adjustments by the same factor k, never scaling up:

```
k = min( 1,
         (4 - μ) / max(a_i)   if max(a_i) > 0,
         μ / |min(a_i)|       if min(a_i) < 0 )
```

Using one common k keeps the zero-sum property and preserves the advisor's relative spread.

## Worked examples

**Example 1: no boundary issue**

- Group of 3, μ = 3.0
- Advisor raw scores: 3, 3, 4 → r̄ = 3.333
- Adjustments: -0.333, -0.333, +0.667
- Final scores: **2.667, 2.667, 3.667** (mean = 3.0)

**Example 2: boundary hit**

- Group of 3, μ = 3.8
- Advisor raw scores: 3, 3, 4 → adjustments: -0.333, -0.333, +0.667
- Headroom = 4 - 3.8 = 0.2, so k = 0.2 / 0.667 = 0.3
- Scaled adjustments: -0.1, -0.1, +0.2
- Final scores: **3.7, 3.7, 4.0** (mean = 3.8)

**Example 3: no differentiation**

- Advisor gives everyone the same raw score → all adjustments = 0
- Everyone receives **μ**. No spread is forced when none is justified.

## Why this works

- The advisor does a familiar task: grade each student 0-4.
- External committee calibration is fully preserved in the group mean.
- Zero-sum and boundary safety come from the formula, not from advisor discretion, so groups are treated consistently.
- Advisors cannot inflate a whole group; they can only redistribute within it.

## Things to keep in mind

- **Rubric scale for the advisor must be 0-4.** Free-form numbers would make the spread depend on each advisor's habits.
- **Some PIs may not need differentiation.** Collectively owned work (e.g., problem definition) may reasonably give everyone μ. Decide this deliberately per PI.
- **Advisor judgment should be evidence-based.** Suggested evidence: meeting logs or design documents, section authorship, individual performance in the defense Q&A, direct observation. A one-line justification per student is enough for an audit trail.
- **Rounding.** Final scores are decimals. Decide whether TABEE records need rounding and apply it after the calculation, not before.

## Records to keep as TABEE evidence

- Each committee member's group score and the resulting μ
- The advisor's raw 0-4 score per student, with brief justification
- The adjustments, k, and final score per student

Keeping the raw inputs together with the formula shows how every official score was derived.
