# The Footprint of Retrieval-Augmented Generation Components

Project 8, Sustainable Data, University of Europe for Applied Sciences. Supervisor: Iftikhar Ahmed.

Team: Zeel Dharmendrakumar Parmar (team lead), Vighnajit Kailas, Niraj Patil, Deepika Mudireddy, Amal Siby.

We measure how chunk size, overlap, embedding model and retrieval depth change the storage,
time, tokens, energy and answer quality of a small RAG system. Data: SQuAD v1.1 dev set
(48 articles, 10,570 questions).

**Read `PROTOCOL.md` first.** It is the agreed method: dataset, hardware, metrics, repeats,
exclusion rules. A few items in it are still marked TODO.

## Status (11 December 2026, after block A)

| Part | Owner | Status |
| --- | --- | --- |
| Environment, protocol (version 1.1), run log, CodeCarbon check | shared / Amal | Done (protocol TODOs left for blocks B and C) |
| Data preparation | Zeel | Done |
| Chunking (12 setups) | Zeel | Done |
| Index builder and retrieval evaluation | Zeel | Done, works for all 4 embedding models |
| RQ1 quality pass: hit rates for 12 chunk setups | Zeel | Done |
| RQ1 timed runs: 12 setups x 10 repeats (block A) | Zeel | Done |
| RQ1 analysis: summary table, confidence ranges, storage-vs-quality plot | Vighnajit | To do |
| RQ2: runs for the 4 embedding models | Niraj, Deepika | To do |
| Answer generation and EM / F1 scoring | Niraj, Deepika | To do (not written yet) |
| RQ3: top-k runs with generated answers | Vighnajit (on Zeel's laptop) | Waiting for the generation code |
| RQ3 analysis: tokens and energy vs quality plot, 20 error cases | Vighnajit | To do |
| Idle baselines, log checks | Amal | To do |
| Hand-scoring 50 answers | Deepika | To do, after generation |
| Report, presentation | all | To do |

## What each teammate needs to do

**Niraj and Deepika (embeddings, RQ2)**
- `src/index.py` and `src/retrieve.py` already support `minilm`, `bge-small`, `bge-base`
  and `bge-large`. Do not rewrite them.
- Write the RQ2 run script. The easiest way is to copy `src/run_chunks.py` and loop over
  the 4 models at the baseline (512 tokens, 10% overlap) instead of over chunk setups.
  Use block name `B` in the log. Keep the same design as block A: hit rates once per
  model on all 10,570 questions, and 10 timed repeats that build the index and retrieve
  for `data/sample1000.json`. The bge-small baseline is already measured in block A.
- Write `src/generate.py` (Qwen2.5-1.5B-Instruct, greedy, at most 64 new tokens) and
  `src/scoring.py` (official SQuAD exact match and F1). Zeel's top-k runs need these.
- Record each model's revision hash and licence in `PROTOCOL.md` section 4. The revision
  is written to `results/index_info.csv` automatically.

**Amal (measurement)**
- `src/measure.py` is the single measurement wrapper. Every measured stage must go
  through it so all rows in `results/run_log.csv` are comparable.
- Review `PROTOCOL.md` section 5 (how energy is measured) and section 10 (exclusion rules).
- Check the log after each session: no zero energy values, slow repeats flagged and redone.

**Vighnajit (analysis for RQ1 and RQ3, top-k runs)**
- Write `src/analyse_rq1.py`. Inputs: `results/run_log.csv` (rows with block `A` and
  status `ok`), `results/index_info.csv`, `results/hits/*.csv`,
  `results/retrieval_latency.csv`. You can do this on your own computer; it only reads
  result files.
- Resource numbers: median, minimum and maximum over the 10 repeats per setup, and the
  percentage change from the baseline (512 tokens, 10% overlap). Keep CPU energy
  (measured) and RAM energy (estimate) in separate columns.
- Quality numbers: compare each setup with the baseline on the same questions with a
  paired bootstrap (10,000 resamples, seed 42) and give 95% ranges; adjust p-values with
  the Holm method. Verdict per setup: within limits, big loss (more than 2 points below
  the baseline) or unclear. See `PROTOCOL.md` section 9.
- Plot: index size (MB) against strict hit rate at 4 chunks for the 12 setups, baseline
  marked, the 2-point limit as a dashed line. Add the hit rate at the 2,048-token budget
  as a second plot or column.
- RQ3: once `generate.py` and `scoring.py` exist, run k = 1, 3, 5, 10 and the
  no-retrieval control on Zeel's laptop, then analyse tokens, answer time and energy per
  question against F1, and read 20 wrong answers.

**Everyone**
- Read `PROTOCOL.md` and tell the group if you disagree with anything before more
  measured runs are done.
- Decide together how many generation questions are possible. The laptop has no GPU, so
  answer generation is slow. A 20-question pilot must give the timing first
  (see `PROTOCOL.md` section 11).

## Rules for measured runs

1. All measured runs happen on **one laptop** (Zeel's: Intel Core i5-1235U, 16 GB RAM,
   Windows 11, no GPU). Write and test code on your own computer, but numbers in the report
   come only from this laptop.
2. Laptop plugged in, same power mode, other programs closed, not used during runs.
3. Never edit `results/run_log.csv` by hand. Slow or failed runs are marked `excluded`,
   not deleted.
4. Keep each measuring session to about one hour, then let the laptop cool down. In
   block A a four-hour session ran 25 to 30% slower than a short one (see below).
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
| `src/run_chunks.py` | The RQ1 experiment: quality pass and 10 timed repeats for 12 chunk setups; can be stopped and resumed | `--plan`, `--quality`, `--timed`, `--check`, `--redo` |

## Result files

| File | Content |
| --- | --- |
| `results/dataset_info.json` | Checksums and counts of the dataset |
| `results/chunk_counts.csv` | Number of chunks and tokens for the 12 chunk setups |
| `results/index_info.csv` | Per index: chunks, dimensions, vector and text size, model size and revision, truncated fraction |
| `results/hits/*.csv` | One row per question: strict and lenient hit and retrieved tokens for each k |
| `results/retrieval_latency.csv` | Median and 95th percentile retrieval latency per run |
| `results/run_log.csv` | One row per measured stage: duration, energy, peak memory, status. Use rows with block `A` and status `ok` for RQ1; `excluded` rows are kept on purpose |
| `results/done_A.jsonl` | Which timed runs of block A are finished (used to resume) |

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
time is much larger than this variation. Differences between overlap levels are not:
they should not be claimed from the build times. Details are in the change log of
`PROTOCOL.md`.

## Data and licences

SQuAD v1.1 (Rajpurkar et al., 2016) is licensed CC BY-SA 4.0:
https://rajpurkar.github.io/SQuAD-explorer/. Model licences are recorded in `PROTOCOL.md`.
