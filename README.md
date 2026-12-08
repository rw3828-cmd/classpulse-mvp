# ClassPulse
Team 2 · MASY1-GC1800 Emerging Technologies

ClassPulse helps an instructor pick one point to revisit after a lesson. Start with ten fictional reflections about technology readiness. Open a finding to read the original words, edit the teaching response, and approve a follow-up question.

## Try it in two minutes

Download the repository (Code → Download ZIP), extract it, and **open `index.html` in your browser**. The standalone version runs offline and needs no account or installation. If GitHub Pages is enabled for the root of this repository, the same file is the landing page.

1. In **Faculty review**, keep **Technology readiness** selected. The opening batch contains 10 reflections and 3 recurring issues. Expand **Conceptual confusion** to see R124 and R125.
2. Edit the suggested response to “Start with the clinic scanner. Ask what changes when it leaves the lab.” Choose **Edit**, approve the follow-up question and save. The revised wording appears on the card.
3. Expand **Reflections with insufficient evidence**. R128 describes staring at a blank next-step box. The current classifier still misses that implicit application difficulty.
4. Switch to **Student reflection**. Enter “What is the difference between a prototype and a field pilot?” in the confusion box and submit. Switch back. The batch now has 11 reflections and the concept card has three supporting entries. New submissions change the batch and trigger a fresh decision. Reloading the page restores the sample.

The browser demonstration and the default Streamlit application use the same notes, five signal categories, learned weights, cue patterns, counting rules and starting cases. Both use in-memory data. Open the student and faculty views in the **same session**. Separate users do not share submissions. These views demonstrate the workflow and have no access-control boundary.

## Run the Streamlit application

From the extracted repository root, with Python 3.11 or 3.12:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

On Windows, activate with `.venv\Scripts\activate`. The local classifier works without an API key. `analysis.py` contains the topic lookup, classifiers, evidence checks, grouping thresholds and suggested responses. `app.py` contains the two views and the session's review decisions.

### Optional Claude comparison

The Streamlit app offers a Claude option only when the server environment contains both `ANTHROPIC_API_KEY` and `ANTHROPIC_MODEL`. Set the model variable to an exact Sonnet model ID available to the account. Set the key privately outside the project files. Selecting the Claude option and confirming the send transmits the selected fictional batch and its course note to the Anthropic Messages API. Calls can incur charges. The browser-only edition never calls a model.

To compare both prompts, run `python evaluate.py --claude` once with the same model configuration. The script uses the same split, max output length, provider default sampling settings and course note for both. Each output must pass ID, label and exact-quote validation. The short and structured prompts are in `analysis.py`. The version comparison below uses the offline classifiers. The live Claude comparison requires credentials and has not been run.

## What was tested

- `data/reflections.csv`: 150 fictional reflections across 15 scenarios, with ten per scenario. The course split has 90 development, 30 validation and 30 test reflections. A scenario belongs to only one split. Development and validation reuse sentence frames. The test set uses three separately written cases. No student records are included.
- `data/course_notes.json`: three short prototype notes and candidate teaching responses. Instructor approval is pending.
- `evaluation/reference_labels.json` and `reference_issues.json`: provisional design labels and expected topic/issue pairs. They were authored with the scenarios. The proposed independent reviewer process is still needed.
- Run `python evaluate.py` for the course comparison or add `--split validation` to check a different split. The classifier receives only ID, topic and text. The evaluation code loads reference labels separately. Submitted results and individual errors are in `evaluation/course_results.json`.
- Run `python evaluation/public_benchmark.py PATH_TO_CSV` to reproduce the separate ReflectSumm experiment using the [pinned upstream CSV](https://raw.githubusercontent.com/EngSalem/ReflectSUMM/6b4704bc01b30ca62393b544237ee66655ecad93/data/ReflectSumm.csv). No source reflections or reference extracts are redistributed. `public_selection.csv` records all 60 collections and their splits. `public_results.json` contains per-collection counts and the source hash.

### What changed in the local classifier

The original version used a short list of phrases. The revised version combines phrase and context rules with five logistic regression classifiers using English words and adjacent word pairs. It checks individual clauses for multiple signals, keeps their original wording as evidence, and filters some quotations, resolved confusion and negated expressions. Weights ship with both demonstrations. Inference runs offline.

The fit used the original 90 development reflections plus 240 simulated comments from the earlier error analysis. Performance on those 240 is a development diagnostic. A further 90 comments about station alarms, dining plans and rehearsal recordings were labeled and set aside before the revision. They were not used to fit the classifiers. All comments and provisional labels were prepared in the same AI-assisted process, with no independent faculty review.

| New test, 90 fictional comments | Original phrase rules | Revised classifier |
| --- | ---: | ---: |
| All labels correct on the same comment | 28/90 (31.1%) | 82/90 (91.1%) |
| Macro F1 across five signals | 0.485 | 0.948 |
| Label precision | 78.6% | 98.8% |
| Label recall | 36.7% | 92.2% |
| Expected issue cards displayed across nine batches | 10/24 | 22/24 |
| Extra issue cards | 1 | 0 |

The revised version still missed the pacing signal in “The lecture practically sprinted through the bit about winter trials.” It also treated a comment about the cover of the field notes as evidence of comprehension.

Run `python evaluation/compare_versions.py` to reproduce the paired results and see each prediction. The input is `evaluation/new_evaluation.csv`; the saved metrics are in `evaluation/version_comparison.json`. To reproduce the in-sample diagnostic separately, pass `evaluation/development_audit.csv` as the argument. To refit, install the scikit-learn version recorded in `data/signal_weights.json`, run `python evaluation/train_signals.py`, then `python evaluation/sync_demo.py` to refresh the offline browser data. No fitting packages are required to run the shipped demo.

| Original study measure | Simple comparator | First version | Revised version |
| --- | ---: | ---: | ---: |
| Course macro F1, original 30 test comments | 0.305 | 0.927 | 0.956 |
| Course issue recall, 9 expected cards | 0/9 | 8/9 | 9/9 |
| Public themes represented by three extracts, 12 collections | 26/60 | 31/60 | 31/60 |

The course comparator looks for one keyword pattern per label. The public comparator chooses the first three comments. The public selector uses repeated content words and discounts redundant excerpts. The 36/12/12 public split keeps course/semester/lecture combinations disjoint. The public score counts each reference theme once when a normalized support phrase matches one of three selected comments (exact, or a contained phrase of at least four words). It measures which themes have evidence in the shortlist. A reviewer can use the extracts as a starting point, but the count does not measure a generated summary's semantic accuracy.

### Reading a label

| Signal | Evidence needed |
| --- | --- |
| Demonstrated comprehension | A correct explanation or example tied to the course concept. Local mode checks topic vocabulary, the relationships described, and learned wording. A plausible sentence can still be factually wrong. |
| Conceptual confusion | The writer signals uncertainty about the meaning of, or distinction between, ideas. |
| Application difficulty | The writer knows the task but cannot choose or carry out a next step. |
| Pacing concern | The writer describes difficulty following the speed of instruction. |
| Course help requested | An explicit request for a course explanation, example or resource. |
| Insufficient evidence | No supported label. This is a review queue, excluded from the five-class average. |

A reflection can have multiple labels. A card appears only for a topic with at least five submissions and at least two distinct reflection IDs for that issue. A submission can support several cards. Counts do not establish unique people. The local comprehension heuristic can miss mixed signals and can accept flawed reasoning. Quote validation checks provenance only. An independent semantic audit and the proposal's 5% unsupported-finding target remain open.

## Next classroom test

Use this version with fictional text. An instructor should review the notes and inspect excerpts before choosing a teaching response. A classroom pilot would require access separation, student disclosure, an approved retention and deletion policy, and a process for removing identifying details. There are no scores for individuals, attendance records, disciplinary alerts or student profiles.

The benchmark comes from [ReflectSumm](https://github.com/EngSalem/ReflectSUMM) and Zhong et al., *ReflectSumm: A Benchmark for Course Reflection Summarization*, LREC-COLING 2024.
