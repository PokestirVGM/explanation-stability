# Stability of LLM Explanations

We wanted to know whether rewording a question changes the reason a model gives for the same answer. We used 100 ARC-Challenge science questions and compared paraphrases with word-for-word repeats. The repeats show how often the reason changes even with identical wording.

## Repository & frozen version

The original scoring workflow is frozen at [`report-v2`](https://github.com/PokestirVGM/explanation-stability/tree/report-v2) (commit `7248471`). The final reviewer analysis and Figure 2 are frozen at [`a8840d9`](https://github.com/PokestirVGM/explanation-stability/commit/a8840d9d8f0773ad208f46943ccdb399d03bdec8), based on the same saved responses. The checkout below includes Table 1, both figures, and the Round 3 verification script.

```sh
git clone https://github.com/PokestirVGM/explanation-stability.git
cd explanation-stability
git checkout --detach a8840d9
```

## Architecture & execution path

- We used [Experiment Desk.html](Experiment%20Desk.html) to copy question sets into the chat apps and paste the replies back in. The desk saved the raw replies and split them into answers and explanations. The completed export is [Collected responses.json](Collected%20responses.json).
- [experiment.py](experiment.py) pairs the first original-wording response with each repeat and paraphrase. It marks which pairs have valid responses with the same answer and prepares the blinded review packets.
- [score_pairs.py](score_pairs.py) uses DeBERTa to propose labels and MiniLM to measure text similarity. [resolve_labels.py](resolve_labels.py) applies the review corrections. [Analysis.json](Analysis.json) keeps the original scores and the final labels.

## Environment & dependencies

We used Python 3.12.14 and Matplotlib 3.11.2. Jupyter opens the notebook. After setup, the analysis runs offline using the saved responses and labels.

## Reproduction procedure

From the project folder, run:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install notebook matplotlib==3.11.2
.venv/bin/python -m notebook Analysis.ipynb
```

On Windows, use `py -3.12` for the first command and `.venv\Scripts\python.exe` for the next two.

Run all cells in [Analysis.ipynb](Analysis.ipynb). For **Table 1**, take each model’s `n_questions` and multiply `difference` by 100 to get percentage points. The original figure cell saves **Figure 1** as `Results.png`. Its right panel uses the saved MiniLM summaries.

## Final reviewer analysis

The first two rounds were development trials on the same 120 pairs. The third round compared rubrics on 60 held-out pairs and applied the revised rubric to the full set of 1,477 eligible pairs. GPT-6.2 and Claude Opus 5.5 each reviewed 37 batches in separate sessions, for 74 sessions total. They agreed on 1,425 pairs (96.5%, Cohen’s κ = .720). The two reviewers' labels are analyzed separately.

Recompute agreement from the aggregate label counts and check the figure values from the saved condition rates. Run this from the repository root.

```sh
python3 review-rerun/reproduce.py
```

| Source model | Original labels | GPT reviewer | Opus reviewer |
| --- | ---: | ---: | ---: |
| GPT-6.1 Sol | +1.0 pp | +1.2 pp | −0.7 pp |
| Sonnet 5.5 | −4.6 pp | −0.5 pp | −0.9 pp |
| 3.8 Flash | −8.2 pp | +2.2 pp | +0.5 pp |

Values show mean explanation equivalence after paraphrasing minus identical repeats, with equal weight for each matched question. See [Figure 2](review-rerun/AMS691-Final-Results.png), the [machine-readable results](review-rerun/summary.json), and the [review methods and agreement counts](review-rerun/README.md). To regenerate Figure 2 from the published summary, use the [macOS rendering command](review-rerun/README.md#verify-the-aggregate-results).

## Verification & ownership

The saved collection contains 1,800 responses from 18 chats. The notebook checks that every one of the 1,477 eligible pairs has a label in the original scoring records. Table 1 reproduces these original values.

| Model | Matched questions | Paraphrase minus repeat |
| --- | ---: | ---: |
| GPT-6.1 Sol | 99 | +1.0 pp |
| Sonnet 5.5 | 98 | −4.6 pp |
| 3.8 Flash | 100 | −8.2 pp |

Nicholas Giambalvo collected the responses. The report authors are Nicholas Giambalvo, Vir Pathak, and Joseph Agbamoro.
