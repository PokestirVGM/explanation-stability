# Explanation review rerun

The first two runs were development trials on the same 120 pairs. Round 3 used 60 held-out pairs from 10 questions to compare rubrics, then applied the revised rubric to all 1,477 eligible pairs from the original collection. The model responses and eligibility rules came from the original experiment.

| Review | Pairs | Raw agreement | Cohen’s κ |
| --- | ---: | ---: | ---: |
| Trial 1 | 120 | 95/120 (79.2%) | .059 |
| Trial 2, before adjudication | 120 | 110/120 (91.7%) | .537 |
| Held-out check, Trial 2 rubric | 60 | 59/60 (98.3%) | .792 |
| Held-out check, revised rubric | 60 | 60/60 (100%) | 1.000 |
| Round 3, revised rubric, full set | 1,477 | 1,425/1,477 (96.5%) | .720 |

Both reviewers used equivalent on 58 of the 60 held-out pairs under the revised rubric. The full-set result measures agreement across all eligible pairs. GPT-6.2 (High) and Claude Opus 5.5 (High) each reviewed 37 blinded batches in separate ChatGPT or Claude Code sessions, for 74 review sessions total. They disagreed on 52 pairs, and 251 pairs had a disagreement or an uncertainty flag. The full-set analysis reports each reviewer’s labels separately.

## How the rubric changed

Trial 2 clarified when added detail changes the reason for the shared answer. The Round 3 rubric treated intermediate steps and compatible qualifications as equivalent when they preserved the reason. It used compatible but different when an explanation added or substituted a distinct reason, and contradictory for explicit conflict. Reviewers flagged uncertain judgments separately.

## Verify the aggregate results

Run the verification script from the repository root with Python 3.

```sh
python3 review-rerun/reproduce.py
```

- [Agreement counts](agreement.json) records the reviewer label cross-tabulations for both development trials, both held-out rubric checks, and the full-set review. The script recomputes agreement and Cohen’s κ from these tables.
- [Full-set summary](summary.json) gives the mean equivalence rates for matched questions, their differences in percentage points, and the uncertainty bounds. The script verifies the plotted differences and bounds from the saved condition rates. It also gives the correct-reference sensitivity results and the number of matched questions with an incorrect reference answer. Reviewer A is GPT and reviewer B is Opus.
- [Figure 2](AMS691-Final-Results.png) shows the full-set reviewer estimates alongside the original differences. The [analysis notebook](../Analysis.ipynb) displays the figure and runs the aggregate checks.

The repository contains the aggregate Round 3 data. The underlying reviewer packets and individual judgments are held with the project records.

On macOS, regenerate Figure 2 from the checked-in summary.

```sh
swift review-rerun/render_final_figure.swift review-rerun/summary.json review-rerun/AMS691-Final-Results.png
```
