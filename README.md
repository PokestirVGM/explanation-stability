# Stability of LLM Explanations

We asked whether rewording a science question changes a model’s stated reason more often than asking it again word for word. We compared explanations only when the model chose the same answer. The repository contains the responses, scoring records, and code used for the AMS 691 Group 10 report.

## Repository & frozen version

The report snapshot is tagged [`report-v1`](https://github.com/PokestirVGM/ams691-explanation-stability/tree/report-v1). Check it out with `git checkout --detach report-v1`, then run `git rev-parse HEAD` to see the exact commit. The saved collection and analysis files are included, so you can reproduce the reported outputs without using the original chat apps.

## Architecture & execution path

1. Open [Experiment Desk.html](Experiment%20Desk.html) in a browser to inspect the saved collection. During the experiment, we copied each question set into a fresh chat and pasted the reply back into the desk. It preserved the raw reply, parsed the answers and explanations, and flagged missing or duplicate items. [Collected responses.json](Collected%20responses.json) is the completed export.
2. [experiment.py](experiment.py) checks the export and pairs each question’s first original-wording response with two repeats and three paraphrases. [full_set.py](full_set.py) contains the prompt and batch checks. Each pair gets an ID and a status, including whether the answer changed or the response had a format problem.
3. [score_pairs.py](score_pairs.py) runs DeBERTa in both directions for eligible pairs, proposes a label, and flags uncertain cases. It also saves a separate MiniLM cosine similarity score. The two model revisions are pinned in the script.
4. The `prepare-review` command uses [review-template.html](review-template.html) to make two blinded packets with the same 120 sampled pairs. Codex and Claude rated them separately. [resolve_labels.py](resolve_labels.py) applies the saved [review decisions](reviewed-overrides.json) by pair ID and preserves the original automated label next to the final label.
5. [Analysis.json](Analysis.json) contains the original scores, review records, final labels, and summaries. [Analysis.ipynb](Analysis.ipynb) checks those records, recalculates the matched-question rates, and draws the figure.

## Environment & dependencies

The analysis notebook records Python 3.12.14. Use Python 3.12 for the commands below. The table checks use only the Python standard library. [requirements.txt](requirements.txt) pins Matplotlib to the recorded version for plotting. [requirements-scoring.txt](requirements-scoring.txt) records the packages for an optional fresh scoring run, which downloads the pinned DeBERTa and MiniLM weights on first use.

The original collection used ChatGPT, Claude, and Gemini in a web browser. The saved export records the model names and settings displayed in those apps.

## Reproduction procedure

Clone the repository, check out `report-v1`, and run these commands from the repository root. To verify Table 1 without installing dependencies, run:

```sh
python3 reproduce.py --checks-only
```

To reproduce both Table 1 and Figure 1 from the saved responses and labels, run:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python reproduce.py
```

On Windows, use `.venv\Scripts\python.exe` for the last two commands. You can also run all cells in `Analysis.ipynb` with the two JSON inputs beside it. The terminal or notebook prints the matched-question counts and the two equivalence rates for each model. For Table 1, multiply `difference` by 100 and round to one decimal place. Figure 1 is written to `Results.png`. The left panel uses the recalculated equivalence rates. The right panel uses the saved MiniLM summaries.

For a fresh local scoring run from the saved responses, run the commands below. Keep the saved review decisions so the outputs use the same corrections as the report. Start with a new `reproduction/` directory path because these scripts protect existing outputs.

```sh
.venv/bin/python -m pip install -r requirements-scoring.txt
.venv/bin/python experiment.py prepare-review "Collected responses.json" reproduction --sample-per-stratum 20
.venv/bin/python score_pairs.py reproduction/pairs.json reproduction/auto-labels.json --threshold 0.80
.venv/bin/python resolve_labels.py finalize reproduction/auto-labels.json reviewed-overrides.json reproduction/final-labels.json
.venv/bin/python experiment.py summarize "Collected responses.json" reproduction/final-labels.json reproduction/summary
```

The review sample is fixed by seed `69129`. A fresh collection in the chat apps is a separate experiment because the model outputs and hosted versions can change.

## Verification & ownership

The saved analysis contains 18 chats, 1,800 responses, and 1,477 eligible comparison pairs. The notebook checks that each eligible pair has exactly one final label. It also verifies that the original automated predictions matched 71 of 120 AI-assisted reference labels. The independent Codex and Claude ratings agreed on 95 of 120 pairs before adjudication.

| Model | Matched questions | Paraphrase minus repeat |
| --- | ---: | ---: |
| GPT-6.1 Sol | 99 | +1.0 percentage points |
| Sonnet 5.5 | 98 | −4.6 percentage points |
| 3.8 Flash | 100 | −8.2 percentage points |

The report authors are Nicholas Giambalvo, Vir Pathak, and Joseph Agbamoro. Nicholas collected the responses. The analysis file records which labels came from automated scoring and which came from AI-assisted review.
