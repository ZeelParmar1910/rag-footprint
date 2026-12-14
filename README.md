# The Footprint of Retrieval-Augmented Generation Components

Project 8, Sustainable Data, University of Europe for Applied Sciences. Supervisor: Iftikhar Ahmed.

Team: Zeel Dharmendrakumar Parmar (team lead), Vighnajit Kailas, Niraj Patil, Deepika Mudireddy, Amal Siby.

We measure how chunk size, overlap, embedding model and retrieval depth change the storage,
time, tokens, energy and answer quality of a small RAG system. Data: SQuAD v1.1 dev set
(48 articles, 10,570 questions).

**Read `PROTOCOL.md` first.** It is the agreed method: dataset, hardware, metrics, repeats,
exclusion rules. It is at version 1.2.

## Status (14 December 2026)

| Part | Owner | Status |
| --- | --- | --- |
| Environment, protocol (version 1.2), run log, CodeCarbon check | shared | Done |
| Data preparation, chunking, index builder, retrieval evaluation | Zeel | Done |
| Block A (RQ1): quality pass and 120 timed runs for 12 chunk setups | Zeel | Done |
| RQ1 analysis: table, 95% ranges, verdicts, storage-vs-quality plot | Vighnajit | Merged. Update open: rerun on the timed data, fix plot label, add error bars, fix table note |
| Code for block B (embedding models) and block C (generation, scoring) | Deepika | Done, merged |
| Block B quality pass: hit rates for 4 embedding models | Zeel (runs) | Done |
| Block B timed runs: 4 models x 10 repeats | Zeel (runs) | To do |
| RQ2 analysis: table, 95% ranges, verdicts, size-vs-quality plot | Niraj | Merged (resource and generation columns pending). Four small improvements open |
| Generation pilot 1: 9 setups x 20 questions | Zeel (runs) | Done. Timing fine; answers too long, see below |
| Stricter answer prompt, "reference inside answer" score, pilot 2 setup | Niraj, reviewed by Deepika | To do |
| Generation pilot 2, then block C full pass and timed repeats | Zeel (runs) | Waiting for the stricter prompt |
| RQ3 analysis: tokens, time and energy per question against quality; 20 error cases | Vighnajit | To do, after block C |
| Review of protocol sections 5 and 10; log checks after each session | Amal | To do |
| Hand-scoring 50 answers | Deepika | To do, after block C |
| Report and presentation | all | To do. Final submission 24 January 2027 |

## What each teammate needs to do next

**Niraj**
- First: make the answer prompt in `src/generate.py` stricter (only the exact words from
  the context that answer the question, no sentence). Develop it on about 20 questions
  that are not in `data/sample500.json`, because we never tune on test questions.
- Add a third score in `src/scoring.py`: a normalised reference answer appears inside
  the normalised generated answer.
- Give pilot 2 its own block name and file names (for example `C-pilot2`), add a
  change-log row to the protocol, and ask Deepika to review the pull request.
- Then the four RQ2 analysis improvements: truncated fraction in the table, percentage
  change from the baseline for resources, limit line in the plot, a Markdown summary.

**Deepika**
- Review Niraj's pull request for the prompt change.
- After block C: hand-score 50 answers (correct / partly correct / wrong, and whether the
  answer is supported by the retrieved text), together with a second scorer.

**Vighnajit**
- Finish the RQ1 update: pull main, rerun `python src/analyse_rq1.py` so the time,
  energy and latency columns fill in, move the hidden "512" label, add error bars, and
  correct the table note (CPU energy is measured; only RAM energy is an estimate).
- Note for the write-up: measured CPU energy is much steadier than build time, so the
  effect of overlap on build cost can be claimed from CPU energy, not from time.
- Then write `src/analyse_rq3.py` for the k series (1, 3, 4, 5, 10) and the
  no-retrieval control: prompt tokens, answer time and CPU energy per question against
  exact match, F1 and "reference inside answer"; read 20 wrong answers at the chosen k.

**Amal**
- Review `PROTOCOL.md` section 5 (how energy is measured) and section 10 (exclusion rules).
- After each measuring session: check the new rows in `results/run_log.csv` (no zero
  energy values, slow repeats flagged and redone, idle row present).

**Zeel**
- Runs every measured experiment on the project laptop and pushes the results.
- Reviews and merges pull requests.
- Informs the supervisor after pilot 2 about the reduced generation plan.

**Everyone**
- Work on a branch and open a pull request. Do not push to `main` directly.
- Analysis scripts only read result files, so write and test them on your own computer.

## Rules for measured runs

1. All measured runs happen on **one laptop** (Zeel's: Intel Core i5-1235U, 16 GB RAM,
   Windows 11, no GPU). Write and test code on your own computer, but numbers in the report
   come only from this laptop.
2. Laptop plugged in, same power mode, other programs closed, not used during runs.
3. Never edit `results/run_log.csv` by hand. Slow or failed runs are marked `excluded`,
   not deleted.
4. Keep each measuring session to about one hour, then let the laptop cool down. In
   block A a four-hour session ran 25 to 30% slower than a short one (see below).
   Measured CPU energy was much less affected than run time.
5. Indexing cost (`load`, `index`) and query cost (`retrieve`, `generate`) are logged as
   separate stages and are not added together without saying so.
6. CPU energy is measured (processor counters via Windows EMI). RAM energy is a fixed
   10 W estimate. Report them separately, and always call energy and CO2 "estimated".

## Setup

Needs Python 3.10 or newer (we use 3.14.3) and Git.

```powershell
git clone https://github.com/ZeelParmar1910/rag-footprint.git
cd rag-footprint
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python src\prepare_data.py
```

On macOS or Linux use `python3 -m venv .venv` and `source .venv/bin/activate`.
The `data/` and `indexes/` folders are not in Git; `prepare_data.py` and `index.py`
recreate them.

## Scripts

| Script | What it does | How to run |
| --- | --- | --- |
| `src/prepare_data.py` | Downloads SQuAD, checks the checksum, joins paragraphs per article, saves questions with answer positions and the fixed samples | `python src\prepare_data.py` |
| `src/chunking.py` | Cuts documents into token windows with overlap; self-test prints chunk counts for the 12 setups | `python src\chunking.py` |
| `src/measure.py` | `Measure(...)` wrapper: time, CPU and RAM energy, peak memory; appends one row to `results/run_log.csv` | `python src\measure.py` (self-test) |
| `src/index.py` | Embeds chunks and saves an exact-search index; logs `load` and `index` | `python src\index.py 512 0.1 bge-small` |
| `src/retrieve.py` | Retrieves the top 16 chunks per question, computes strict and lenient hit rates and retrieved tokens for k = 1, 3, 4, 5, 10 and a 2,048-token budget | `python src\retrieve.py 512 0.1 bge-small` |
| `src/run_chunks.py` | Block A (RQ1): quality pass and 10 timed repeats for 12 chunk setups; can be stopped and resumed | `--plan`, `--quality`, `--timed`, `--check`, `--redo` |
| `src/run_embeddings.py` | Block B (RQ2): quality pass and 10 timed repeats for the 4 embedding models; can be stopped and resumed | `--plan`, `--test MODEL`, `--quality`, `--timed`, `--check`, `--redo MODEL REPEAT` |
| `src/generate.py` | Loads Qwen2.5-1.5B-Instruct as 32-bit and answers one question with or without context; holds the single shared prompt | `python src\generate.py` (one test question) |
| `src/scoring.py` | Exact match and F1 by the official SQuAD rules | `python src\scoring.py` (self-test) |
| `src/run_generation.py` | Small generation smoke test, not a measured run | `python src\run_generation.py --n 3 --k 4` |
| `src/run_generation_official.py` | Block C (RQ2, RQ3): 9 generation setups; saves every answer as it is produced and resumes after a stop | `--plan`, `--pilot`, `--full` |
| `src/analyse_rq1.py` | RQ1 tables, 95% ranges, verdicts and plot from the result files | `python src\analyse_rq1.py` |
| `src/analyse_rq2.py` | RQ2 tables, 95% ranges, verdicts and plot from the result files | `python src\analyse_rq2.py` |

## Result files

| File | Content |
| --- | --- |
| `results/dataset_info.json` | Checksums and counts of the dataset |
| `results/chunk_counts.csv` | Number of chunks and tokens for the 12 chunk setups |
| `results/index_info.csv` | Per index: chunks, dimensions, vector and text size, model size and revision, truncated fraction |
| `results/hits/*.csv` | One row per question: strict and lenient hit and retrieved tokens for each k |
| `results/retrieval_latency.csv` | Median and 95th percentile retrieval latency per run |
| `results/run_log.csv` | One row per measured stage: duration, energy, peak memory, status. Measured blocks are `A`, `B`, `C` and `C-timed`; set-up, quality and pilot rows have their own block names. Use only rows with status `ok`; `excluded` rows are kept on purpose |
| `results/done_A.jsonl`, `results/done_B.jsonl` | Which timed runs of blocks A and B are finished (used to resume) |
| `results/generation/*.csv` | One row per question and setup: answer, reference answers, prompt and generated tokens, answer time, exact match, F1. Files starting with `C-pilot` are pilot 1 |
| `results/rq1/`, `results/rq2/` | Output of the analysis scripts: summary tables and plots |
| `pilot_2026-11-15/` | The November pilot, kept as a record only. Not used for results |

## RQ1 results (block A)

Embedding model bge-small-en-v1.5. Confidence ranges, energy figures and verdicts against
the 2-point limit come from the analysis (Vighnajit); the numbers below are read directly
from the result files.

### Quality and storage

Strict hit rate on all 10,570 questions. A strict hit means a retrieved chunk comes from
the correct article and contains the answer's position. Index size is vectors plus chunk
text. These numbers are exact and do not change between runs.

| Chunk size | Overlap | Chunks | Index size (MB) | Hit rate at 4 chunks | Hit rate at about 2,000 tokens |
| --- | --- | --- | --- | --- | --- |
| 128 | 0% | 2,602 | 5.85 | 75.88% | 89.96% |
| 128 | 10% | 2,864 | 6.44 | 78.88% | 92.18% |
| 128 | 20% | 3,217 | 7.23 | 79.53% | 92.40% |
| 256 | 0% | 1,314 | 3.75 | 74.79% | 84.79% |
| 256 | 10% | 1,446 | 4.14 | 76.13% | 85.48% |
| 256 | 20% | 1,630 | 4.66 | 78.17% | 86.68% |
| 512 | 0% | 669 | 2.70 | 74.08% | 74.08% |
| 512 | 10% (baseline) | 735 | 2.98 | 74.58% | 74.58% |
| 512 | 20% | 815 | 3.32 | 76.19% | 76.19% |
| 1,024 | 0% | 346 | 2.18 | 66.98% | 51.66% |
| 1,024 | 10% | 376 | 2.39 | 68.69% | 53.99% |
| 1,024 | 20% | 412 | 2.65 | 69.42% | 55.93% |

### Index build time

Median and range over 10 timed repeats (after one round of redoing slow repeats).

| Chunk size | Overlap 0% | Overlap 10% | Overlap 20% |
| --- | --- | --- | --- |
| 128 | 97.0 s (91.4 to 119.2) | 134.1 s (102.7 to 150.8) | 126.6 s (114.5 to 153.2) |
| 256 | 121.3 s (103.8 to 138.3) | 139.8 s (115.8 to 150.0) | 131.7 s (129.8 to 171.9) |
| 512 | 115.9 s (113.7 to 150.0) | 154.3 s (127.0 to 181.5) | 160.2 s (140.2 to 190.5) |
| 1,024 | 60.3 s (57.8 to 74.5) | 78.1 s (62.9 to 85.3) | 85.9 s (70.3 to 100.4) |

Retrieval for the 1,000-question sample took a median of 21.8 to 28.1 s in every setup,
so query time does not depend visibly on chunk size or overlap.

### What the results show so far

- For the same amount of retrieved text (about 2,000 tokens), smaller chunks retrieve
  better: about 92% at 128 tokens, 85% at 256, 75% at 512 and 54% at 1,024.
- 1,024-token chunks lose 6 to 8 points against the baseline at 4 chunks. The embedding
  model reads only the first 512 tokens of a chunk, so half of each chunk is not embedded.
  They are also the fastest to build, for the same reason.
- More overlap gives a gain of 0.5 to 3 points in hit rate for 10 to 13% more storage
  per step.
- Better retrieval costs storage: the 128-token setups need about two to two-and-a-half
  times the baseline index size.

### Caution about the timings

The timed runs were done in two sessions on 11 December. The second, four-hour session ran
about 25 to 30% slower than the first with the laptop untouched. Because the run order was
shuffled, every setup has repeats from both sessions. The effect of chunk size on build
time is much larger than this variation. Differences between overlap levels are not, so
they should not be claimed from the build times.

Measured CPU energy is much steadier than time. For the baseline, build time ranged from
127.0 to 181.5 s but CPU energy only from 0.580 to 0.604 Wh. Median build CPU energy:
0.534 Wh at 0% overlap, 0.591 Wh at 10% and 0.655 Wh at 20% (512-token chunks), with
ranges that do not overlap. So the cost of overlap is visible in CPU energy (about 10%
more per step). Details are in the change log of `PROTOCOL.md`.

## RQ2 results so far (block B, quality pass)

Baseline setup (512-token chunks, 10% overlap), strict hit rate on all 10,570 questions.
Differences are against bge-small, with 95% ranges from a paired bootstrap. Build time,
energy, memory and latency follow after the 40 timed runs.

| Model | Dimensions | Model size (MB) | Index size (MB) | Chunk tokens not embedded | Hit rate at 4 | Difference (95% range) | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- |
| MiniLM-L6 | 384 | 90.9 | 2.98 | 49% | 65.17% | -9.41 (-10.34 to -8.50) | big loss |
| bge-small (baseline) | 384 | 133.4 | 2.98 | 0.4% | 74.58% | baseline | baseline |
| bge-base | 768 | 437.9 | 4.11 | 0.4% | 76.31% | +1.73 (+0.98 to +2.50) | within limits |
| bge-large | 1,024 | 1,340.6 | 4.86 | 0.4% | 81.69% | +7.11 (+6.36 to +7.90) | within limits |

MiniLM reads only the first 256 tokens of each 512-token chunk, so about half of every
chunk is not embedded. That explains part of its loss and must be stated with its result.

## Generation pilot 1 (block C, 14 December)

9 setups x 20 questions with Qwen2.5-1.5B-Instruct loaded as 32-bit. Pilot numbers are
for planning only and are not results.

| Setup | Seconds per question | CPU energy per question (Wh) | Exact match | F1 | Reference inside answer |
| --- | --- | --- | --- | --- | --- |
| No retrieval | 9.5 | 0.035 | 5% | 0.14 | 20% |
| bge-small, k = 1 | 16.7 | 0.061 | 10% | 0.25 | 45% |
| bge-small, k = 3 | 38.4 | 0.126 | 15% | 0.36 | 55% |
| bge-small, k = 4 (baseline) | 52.6 | 0.169 | 10% | 0.31 | 55% |
| bge-small, k = 5 | 58.1 | 0.202 | 15% | 0.33 | 60% |
| bge-small, k = 10 | 121.8 | 0.422 | 5% | 0.23 | 55% |
| MiniLM, k = 4 | 51.2 | 0.166 | 15% | 0.42 | 65% |
| bge-base, k = 4 | 50.9 | 0.171 | 15% | 0.35 | 60% |
| bge-large, k = 4 | 43.8 | 0.164 | 5% | 0.29 | 55% |

What the pilot showed:
- Timing: one question across all 9 setups takes about 443 s, so 200 questions would
  take about 24.6 hours. The rule fixed in advance (more than 23 hours means 100
  questions) would apply.
- Quality: the model usually finds the answer but writes a full sentence (typically 17
  tokens against a reference of one to three words), so exact match and F1 are low even
  when the answer is right. The prompt is being made stricter, on questions outside the
  test sample, and the pilot will be repeated. The 23-hour rule is applied to pilot 2.
- With 20 questions these scores are rough. Differences between setups should not be
  read from this table.

## Data and licences

SQuAD v1.1 (Rajpurkar et al., 2016) is licensed CC BY-SA 4.0:
https://rajpurkar.github.io/SQuAD-explorer/. Model licences are recorded in `PROTOCOL.md`.
