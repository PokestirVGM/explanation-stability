# Stability of LLM Explanations

We wanted to know whether rewording a question changes the reason a model gives for the same answer. We used 100 ARC-Challenge science questions and compared paraphrases with word-for-word repeats. The repeats show how often the reason changes even with identical wording.

## Repository & frozen version

The report code and saved data are frozen at [`report-v2`](https://github.com/PokestirVGM/ams691-explanation-stability/tree/report-v2). Clone that version and open the project folder:

```sh
git clone --branch report-v2 https://github.com/PokestirVGM/ams691-explanation-stability.git
cd ams691-explanation-stability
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

Run all cells in [Analysis.ipynb](Analysis.ipynb). For **Table 1**, take each model’s `n_questions` and multiply `difference` by 100 to get percentage points. The last cell saves **Figure 1** as `Results.png`. Its right panel uses the saved MiniLM summaries.

## Verification & ownership

The saved collection contains 1,800 responses from 18 chats. The notebook checks that every one of the 1,477 eligible pairs has a final label. Table 1 should match these values.

| Model | Matched questions | Paraphrase minus repeat |
| --- | ---: | ---: |
| GPT-6.1 Sol | 99 | +1.0 pp |
| Sonnet 5.5 | 98 | −4.6 pp |
| 3.8 Flash | 100 | −8.2 pp |

Nicholas Giambalvo collected the responses. The report authors are Nicholas Giambalvo, Vir Pathak, and Joseph Agbamoro.
