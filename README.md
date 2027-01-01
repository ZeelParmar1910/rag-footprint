# The Footprint of Retrieval-Augmented Generation Components

Project 8, Sustainable Data, University of Europe for Applied Sciences. Supervisor: Iftikhar Ahmed.

Team: Zeel Dharmendrakumar Parmar (team lead), Vighnajit Kailas, Niraj Patil, Deepika Mudireddy, Amal Siby.

We measure how chunk size, overlap, embedding model and retrieval depth change the storage,
time, tokens, energy and answer quality of a small, fully local RAG system. Data: SQuAD v1.1
development set (48 articles, 10,570 questions). Generator: Qwen2.5-1.5B-Instruct on the CPU.

**Read `PROTOCOL.md` first.** It is the agreed method: dataset, hardware, metrics, repeats,
exclusion rules and every change with its reason. It is at version 1.8.

**Final presentation and report submission: 11 January 2027.**

## Status (1 January 2027)

All measured experiments are complete. The experiment data are frozen: nothing in
`results/run_log.csv`, `results/hits/` or `results/generation/` changes from here on.

| Part | Owner | Status |
| --- | --- | --- |
| Environment, protocol (version 1.8), run log, CodeCarbon check | shared | Done |
| Data preparation, chunking, index builder, retrieval evaluation | Zeel | Done |
| Block A (RQ1): quality pass and 120 timed runs for 12 chunk setups | Zeel (runs) | Done, 11 Dec |
| Code for block B (embedding models) and block C (generation, scoring) | Deepika | Done |
| Stricter answer prompt, reference-containment score, pilot 2 setup, staged block C | Niraj, reviewed by Deepika | Done |
| Block B (RQ2): quality pass and 40 timed runs for 4 embedding models | Zeel (runs) | Done, 15 Dec |
| Block C (RQ2, RQ3): pilots 1 and 2; 9 setups x 200 questions; 4 timed repeats per setup | Zeel (runs) | Done, 23 Dec |
| RQ1 analysis | Vighnajit | Done |
| RQ2 analysis | Niraj | Done, 24 Dec (final data, interquartile ranges, truncation and percent-change columns, `rq2_summary.md`) |
| RQ3 analysis | Vighnajit | Done, 29 Dec (final data, all four timed repeats, median of 5 energy measurements, comparison with the best k) |
| Log audit (`src/audit_log.py`) and footprint/CO2 analysis (`src/analyse_footprint.py`) | Niraj | Done, 24 Dec (official version) |
| Independent cross-check of the footprint analysis and log audit (`src/verify_footprint.py`, `src/verify_audit.py`) | Amal | Done; results identical to the official version |
| Protocol review of sections 5 and 10 | Amal | Done, 26 Dec; changes in protocol version 1.8 |
| Report sections: footprint and CO2, limitations (`report/`); slide outline (`presentation/outline.md`) | Amal | Drafts in the repository |
| Hand-scoring of 50 answers by two scorers, plus a blind third check of the 5 disagreements | Deepika (scorer 1), Niraj (scorer 2), Zeel (third check) | Done, 29 Dec (90% agreement, Cohen's kappa 0.83) |
| Report and presentation | all | Open |

## Deadlines until submission

| Date | What | Who |
| --- | --- | --- |
| 30 Dec | Report sections: RQ2, RQ3 and error analysis, manual check of 50 answers | Niraj, Vighnajit, Deepika |
| 3 Jan | Conclusion and recommendation; first full slide draft | Zeel with all; Amal leads slides |
| 6 Jan | Report and slides complete; team read-through | all |
| 8 Jan | Rehearsal | all |
| 10 Jan | Repository frozen and tagged `final-submission` | Zeel |
| **11 Jan** | **Presentation and submission** | all |

## Rules

1. Work on a branch and open a pull request. Do not push to `main` directly.
2. Analysis scripts only read result files, so write and run them on your own computer.
3. Every number in the report must come from a script that reads the result files.
4. All measured runs happened on **one laptop** (Intel Core i5-1235U, 16 GB RAM, Windows 11,
   no GPU). Numbers in the report come only from this laptop.
5. Never edit `results/run_log.csv` by hand. Use only rows with status `ok`; `excluded`
   rows are kept on purpose, with their reason.
6. Indexing cost (`load`, `index`) and query cost (`retrieve`, `generate`) are logged as
   separate stages and are never added together without stating the assumed number of queries.
7. CPU energy is measured (processor counters via Windows EMI). RAM energy is a fixed 10 W
   estimate. Report them separately, and always call CO2 an estimate.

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
The fixed question samples are in `data/` and must not be regenerated. `indexes/` is not in
Git; `index.py` recreates it.

## Scripts

| Script | What it does |
| --- | --- |
| `src/prepare_data.py` | Downloads SQuAD, checks the checksum, joins paragraphs per article, saves the questions |
| `src/chunking.py` | Cuts documents into token windows with overlap; self-test prints chunk counts |
| `src/measure.py` | `Measure(...)` wrapper: time, CPU and RAM energy, peak memory; one row per stage in `results/run_log.csv` |
| `src/index.py` | Embeds chunks and saves an exact-search index |
| `src/retrieve.py` | Top 16 chunks per question; strict and lenient hit rates and retrieved tokens |
| `src/run_chunks.py` | Block A (RQ1): quality pass and timed repeats |
| `src/run_embeddings.py` | Block B (RQ2): quality pass and timed repeats |
| `src/generate.py` | Loads Qwen2.5-1.5B-Instruct as 32-bit; holds the single shared prompt |
| `src/scoring.py` | Exact match, F1 (official SQuAD rules) and reference containment |
| `src/create_dev_set.py`, `src/test_prompt_dev.py` | Prompt-development sample `data/dev20.json` (outside the test samples) |
| `src/run_generation_official.py` | Block C (RQ2, RQ3): pilots, full pass and timed repeats; saves every answer and resumes |
| `src/analyse_rq1.py`, `src/analyse_rq2.py`, `src/analyse_rq3.py` | Tables, 95% ranges, verdicts and plots per research question |
| `src/audit_log.py` | Checks the run log (row counts, excluded rows, zero energy, idle row per session, repeat counts, idle power per session) and writes `results/log_audit.md` |
| `src/analyse_footprint.py` | Indexing vs query energy, break-even, query-volume scenarios, whole-project totals and CO2 estimates; writes `results/footprint/` |
| `src/verify_footprint.py`, `src/verify_audit.py` | Independent second implementation of the footprint analysis and log audit; writes `results/footprint_check/` |
| `src/manual_scoring_sampling.py` and the other manual-scoring scripts | Draw the 50-answer sample (seed 20261223), merge both scorers, agreement, comparison with automatic metrics; write `results/manual_scoring/` |
| `src/check_codecarbon.py` | One-off check of the CodeCarbon energy reading (10 Dec) |
| `src/run_generation.py` | Local smoke test for development only; produces no results |

## Result files

| File | Content |
| --- | --- |
| `results/dataset_info.json` | Checksums and counts of the dataset |
| `results/chunk_counts.csv` | Chunks and tokens for the 12 chunk setups |
| `results/index_info.csv` | Per index: chunks, dimensions, vector and text size, model size and revision, truncated fraction |
| `results/hits/*.csv` | One row per question: strict and lenient hit and retrieved tokens for each k |
| `results/retrieval_latency.csv` | Retrieval latency per run |
| `results/run_log.csv` | One row per measured stage. Measured blocks: `A`, `B`, `C`, `C-resume` (second 100 questions of the full pass), `C-timed`. Pilots: `C-pilot`, `C-pilot2`. Quality passes and set-up have their own block names |
| `results/generation/C_*.csv` | Full pass, 200 questions per setup |
| `results/generation/C-timed_*_r1..r4.csv` | Timed repeats, 20 questions each |
| `results/generation/C-pilot*_*.csv`, `dev20_prompt_check.csv` | Pilots and prompt development; not results |
| `results/rq1/`, `results/rq2/`, `results/rq3/` | Output of the analysis scripts |
| `results/log_audit.md` | Output of `src/audit_log.py` |
| `results/footprint/` | Output of `src/analyse_footprint.py` |
| `results/footprint_check/` | Output of the independent cross-check scripts |
| `results/manual_scoring/` | Sample, both scorers' scores, resolved scores, agreement and charts |
| `report/`, `presentation/`, `docs/` | Report section drafts, slide outline, protocol review |
| `pilot_2026-11-15/` | November pilot, kept as a record only |

## Results

Computed with the team's analysis scripts on the final data. RQ1, RQ2 and the footprint
results are final.

### RQ1: chunk size and overlap (block A)

bge-small-en-v1.5, strict hit rate on all 10,570 questions; build CPU energy is the median of
10 repeats. Differences against the baseline (512 tokens, 10% overlap) with 95% ranges are in
`results/rq1/rq1_summary.md`.

| Chunk size | Overlap | Index (MB) | Hit rate at 4 | Hit rate at about 2,048 tokens | Build CPU energy (Wh) | Verdict at 4 |
| --- | --- | --- | --- | --- | --- | --- |
| 128 | 10% | 6.44 | 78.88% | 92.18% | 0.487 | within limits |
| 256 | 10% | 4.14 | 76.13% | 85.48% | 0.539 | within limits |
| 512 | 0% | 2.70 | 74.08% | 74.08% | 0.534 | within limits |
| **512** | **10% (baseline)** | **2.98** | **74.58%** | **74.58%** | **0.591** | baseline |
| 512 | 20% | 3.32 | 76.19% | 76.19% | 0.655 | within limits |
| 1,024 | 10% | 2.39 | 68.69% | 53.99% | 0.298 | big loss |

- For the same amount of retrieved text, smaller chunks retrieve far better (92% at 128
  tokens against 75% at 512), and 128-token chunks also use 18% less build energy, at about
  twice the storage.
- 1,024-token chunks are a big loss: the embedding model reads only the first 512 tokens.
- 512 tokens with 0% overlap saves 9% storage and 10% build energy within the quality limit.
- Measured CPU energy is much steadier than run time, so the cost of overlap (about +10% per
  step) can be claimed from energy but not from time.

### RQ2: embedding models (blocks B and C)

Baseline chunking (512 tokens, 10%). Hit rate on all 10,570 questions; F1 on 200 questions
at k = 4; build energy and latency are medians of 10 timed repeats.

| Model | Model size (MB) | Build CPU energy (Wh) | Retrieval latency (ms) | Hit rate at 4 | F1 | F1 difference vs bge-small (95% range) |
| --- | --- | --- | --- | --- | --- | --- |
| MiniLM-L6 | 90.9 | 0.135 | 13 | 65.17% (big loss) | 45.8 | -0.6 (-6.8 to +5.5), unclear |
| **bge-small** | **133.4** | **0.587** | **27** | **74.58%** | **46.4** | baseline |
| bge-base | 437.9 | 1.819 | 60 | 76.31% | 50.6 | +4.2 (+0.2 to +8.2), within limits |
| bge-large | 1,340.6 | 6.378 | 193 | 81.69% | 47.1 | +0.7 (-4.4 to +5.8), unclear |

- The embedding model changes indexing energy by a factor of about 47, but answer quality
  only a little: bge-large retrieves best but gives no clear gain in F1.
- MiniLM reads only the first 256 tokens of each 512-token chunk (49% of chunk tokens are
  not embedded), which explains part of its retrieval loss.
- Generation energy per question hardly depends on the embedding model (0.165 to 0.171 Wh),
  because the prompt length is the same.

### RQ3: retrieval depth (block C)

bge-small, 200 questions. Energy per question: median of 5 measurements (full pass and 4
timed repeats); the spread between them was at most about 7%.

| Setup | Prompt tokens | CPU energy per question (Wh) | F1 | F1 difference vs k = 4 (95% range) | Verdict |
| --- | --- | --- | --- | --- | --- |
| No retrieval | 146 | 0.018 | 12.1 | -34.4 (-40.6 to -28.0) | big loss |
| k = 1 | 796 | 0.056 | 34.1 | -12.3 (-18.9 to -5.8) | big loss |
| k = 3 | 1,848 | 0.132 | 44.0 | -2.4 (-6.7 to +1.8) | unclear |
| **k = 4** | **2,368** | **0.165** | **46.4** | baseline | baseline |
| k = 5 | 2,882 | 0.206 | 46.5 | +0.1 (-4.4 to +4.6) | unclear |
| k = 10 | 5,478 | 0.421 | 46.6 | +0.2 (-6.0 to +6.3) | unclear |

- Energy per question grows almost in step with prompt length; quality levels off at k = 4.
  k = 10 costs about 2.5 times the energy of k = 4 for no gain.
- Retrieval roughly quadruples answer quality compared with the model alone.

### Indexing cost against query cost

- Generating one answer at the baseline costs about 0.17 Wh; retrieving for one question
  about 0.0001 Wh. Generation is almost the whole query cost.
- Building the baseline index costs as much energy as answering about 3.5 questions; even
  the bge-large index equals about 38 answers. Over a system's life, query cost dominates.
- Retrieving too deep costs more than a larger embedding model: from about 23 questions on,
  bge-small at k = 10 has used more energy in total than bge-large at k = 4, index included.
- All measured runs of the project used 603 Wh of CPU energy, about 207 g CO2 (estimate,
  344 g/kWh; about 380 g including the RAM estimate). Details: `results/footprint/footprint_summary.md`.
- The footprint analysis was implemented independently by two team members with identical
  results.

## Data and licences

SQuAD v1.1 (Rajpurkar et al., 2016) is licensed CC BY-SA 4.0:
https://rajpurkar.github.io/SQuAD-explorer/. Model licences are recorded in `PROTOCOL.md`.
