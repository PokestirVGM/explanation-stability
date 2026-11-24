# Stability of LLM Explanations

We asked whether rewording a science question changes the reason a model gives. We compared paraphrases with word-for-word repeats and included only pairs where the model chose the same answer.

## Repository & frozen version

Use [`report-v2`](https://github.com/PokestirVGM/ams691-explanation-stability/tree/report-v2) for the report. After cloning the repo, run `git checkout --detach report-v2`.

## Architecture & execution path

- `Experiment Desk.html` collected the model replies. `experiment.py` checks the response export, builds the comparison pairs, and prepares the blinded review packets. It uses `full_set.py` and `review-template.html`.
- `score_pairs.py` proposed labels and calculated text similarity. `resolve_labels.py` applied review corrections. `Analysis.json` contains the original scores and final labels.

## Environment & dependencies

Use Python 3.12 and Jupyter Notebook. The figure was made with Matplotlib 3.11.2.

## Reproduction procedure

From the repo folder, run:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install notebook matplotlib==3.11.2
.venv/bin/python -m notebook Analysis.ipynb
```

On Windows, use `.venv\Scripts\python.exe` for the last two commands.

Run all cells. The notebook uses the two saved JSON files. For **Table 1**, read `n_questions` and multiply `difference` by 100 to get percentage points. **Figure 1** is saved as `Results.png`.

## Verification & ownership

The notebook checks 18 chats, 1,800 responses, and 1,477 eligible pairs. Table 1 should give **+1.0**, **−4.6**, and **−8.2** percentage points for GPT-6.1 Sol, Sonnet 5.5, and 3.8 Flash, respectively.

Nicholas Giambalvo collected the responses. The report authors are Nicholas Giambalvo, Vir Pathak, and Joseph Agbamoro.
