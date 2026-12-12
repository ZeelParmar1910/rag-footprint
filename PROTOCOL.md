# Protocol: The Footprint of RAG Components (Project 8)

Version 1.0, written 10 December 2026, before any measured run.
Team: Zeel Dharmendrakumar Parmar, Vighnajit Kailas, Niraj Patil, Deepika Mudireddy, Amal Siby.
Supervisor: Iftikhar Ahmed. Module: Sustainable Data.

Any change after the first measured run is added to the change log at the end, with date and reason.
Items marked TODO are filled in at the step named beside them, before the full runs start.

## 1. Research questions

- RQ1. How do chunk size and overlap affect storage size, build time and retrieval quality?
- RQ2. How do embedding model choices affect indexing time, memory use, energy and answer quality?
- RQ3. How does retrieval depth affect token use, answer time, energy per question and answer quality?

## 2. Dataset

- SQuAD v1.1 development set, https://rajpurkar.github.io/SQuAD-explorer/dataset/dev-v1.1.json
- Licence: CC BY-SA 4.0. Credited in all outputs.
- File size 4,854,279 bytes. MD5 3e85deb501d4e538b6bc56f786231552.
  SHA-256 95aa6a52d5d6a735563366753ca50492a658031da74f301ac5238b03966972c9.
- 48 articles, 2,067 paragraphs, 10,570 questions. All answer positions verified.
- Paragraphs of the same article are joined into one document, separated by a blank line.
- Retrieval quality uses all questions. Answer generation uses a fixed random sample
  (seed 42) saved in `data/sample500.json`. The sample is drawn once and never redrawn.
- Number of generation questions: 500 planned. Final number: TODO (decided after the pilot, Step 8).

## 3. Hardware and system

All measured runs use one personal laptop.

| Item | Value |
| --- | --- |
| Processor | 12th Gen Intel Core i5-1235U, 10 cores, 12 threads |
| Memory | 16 GB (15.69 GB available) |
| Graphics | Intel Iris Xe, integrated. No dedicated GPU. All models run on the CPU. |
| Operating system | Windows 11 Home Single Language, version 10.0.26300 |
| Power | Plugged in for every run. Windows power mode: TODO (choose one, keep it fixed) |

Conditions for every measuring session: plugged in, on a hard flat surface, other programs
closed, updates and sleep switched off, laptop not used during runs.

## 4. Software

- Python 3.14.3, Git 2.51.2. Exact library versions are in `requirements.txt`.
- Key versions: torch 2.15.0, sentence-transformers 6.3.0, transformers 5.27.0,
  codecarbon 3.3.3, numpy 2.5.5, pandas 3.1.2.
- Embedding models: sentence-transformers/all-MiniLM-L6-v2, BAAI/bge-small-en-v1.5,
  BAAI/bge-base-en-v1.5, BAAI/bge-large-en-v1.5.
- Language model: Qwen/Qwen2.5-1.5B-Instruct, greedy decoding (no sampling),
  at most 64 new tokens.
- bge-small-en-v1.5 revision 5c38ec7c405ec4b44b94cc5a9bb96e735b38267a, 133.4 MB of weights.
### Model revisions and licences

| Model | Revision hash | Licence |
| --- | --- | --- |
| sentence-transformers/all-MiniLM-L6-v2 | 1110a243fdf4706b3f48f1d95db1a4f5529b4d41 | Apache 2.0 |
| BAAI/bge-small-en-v1.5 | 5c38ec7c405ec4b44b94cc5a9bb96e735b38267a | MIT |
| BAAI/bge-base-en-v1.5 | a5beb1e3e68b9ab74eb54cfd186867f64f240e1a | MIT |
| BAAI/bge-large-en-v1.5 | d4aa6901d3a41ba39fb536a557fa166f842b0e09 | MIT |
| Qwen/Qwen2.5-1.5B-Instruct | 989aa7980e4cf806f80c7fef2b1adb7bc71aa306 | Apache 2.0 |

Revision hashes were collected from the local development environment.
The same revisions must be confirmed on the measurement laptop before
the official experiments.

- Random seed: 42 everywhere.

## 5. How energy is measured

- Tool: CodeCarbon 3.3.3, offline mode, sampling every 1 second.
- CPU: measured through the Windows Energy Meter Interface (processor RAPL counters).
  This is a reading of the processor package, not of the whole laptop.
- RAM: not measured. CodeCarbon uses a fixed estimate of 10 W, so RAM energy is
  simply 10 W multiplied by run time.
- GPU: none tracked.
- Not included: screen, storage, fans, charger losses, network.
- Because the RAM part is a constant, we report CPU energy (measured) and RAM energy
  (estimated) in separate columns, and state which one a result is based on.
- Idle reference: a 5-minute idle measurement at the start of each session, reported
  separately and never subtracted silently. First check on 10 December 2026: about 2 W
  CPU package power at idle.
- CO2 estimate: kWh x 344 g CO2/kWh (German grid average 2025, Umweltbundesamt,
  preliminary). Sensitivity check with 353 g/kWh (2024). Always labelled an estimate.

## 6. Setups

Baseline: 512-token chunks, 10% overlap, bge-small-en-v1.5, top 4 chunks, exact search.
One setting changes at a time; everything else stays at the baseline.

| Block | Setting varied | Values | Questions | Repeats |
| --- | --- | --- | --- | --- |
| A (RQ1) | Chunk size x overlap | 128, 256, 512, 1,024 tokens x 0%, 10%, 20% (12 setups) | all, search only | 10 |
| B (RQ2) | Embedding model | MiniLM-L6, bge-small, bge-base, bge-large | all, search only | 10 |
| C (RQ2, RQ3) | Model at k = 4; k for bge-small; no retrieval | 4 models; k = 1, 3, 4, 5, 10; no-retrieval control (9 setups) | generation sample | 5 |

The order of runs is shuffled with seed 42. Each run starts in a fresh Python process,
after a 60-second pause.

## 7. Fixed implementation decisions

1. Tokens for chunking are counted with the `bert-base-uncased` tokenizer. Prompt length
   is counted with the Qwen tokenizer.
2. Overlap in tokens = chunk size x overlap, rounded down. Step = chunk size - overlap.
3. Embedding models cut off long input: MiniLM after 256 tokens, the bge models after 512.
   We keep all chunk sizes and report the fraction of chunk tokens that is cut off
   (`truncated_fraction`) for every setup.
4. bge models use the query instruction "Represent this sentence for searching relevant
   passages: " for questions. MiniLM uses none. All embeddings are normalised; similarity
   is the dot product.
5. The index is a float32 NumPy array on disk plus the chunk texts. Search is exact.
6. The baseline k = 4 is plotted together with k = 1, 3, 5, 10 for RQ3.
7. The same prompt wording is used for all setups with retrieval; the no-retrieval control
   uses the same wording without the context.

## 8. Metrics

| Metric | Unit | Kind | Cost type |
| --- | --- | --- | --- |
| CPU energy | Wh | Measured (RAPL via Windows EMI) | Indexing and query, logged separately |
| RAM energy | Wh | Estimate (10 W x time) | Indexing and query, logged separately |
| CO2 | g | Estimate | Both |
| Number of chunks, index size on disk | count, MB | Measured | Indexing |
| Index build time | s | Measured | Indexing |
| Peak memory of the process | GB | Measured | Indexing |
| Model size | MB | Measured | Indexing |
| Retrieval latency (median, 95th percentile) | ms per question | Measured | Query |
| Retrieved tokens, prompt tokens | tokens | Measured, proxy for cost | Query |
| Answer time | s per question | Measured | Query |
| Hit rate at 4, hit rate at a 2,048-token budget | % | Measured | Quality |
| Exact match, F1 (official SQuAD rules) | % | Measured | Quality |
| Manual score of 50 answers | correct / partly / wrong | Human judgement | Quality |

Hit definitions:
- Strict hit (main result): a retrieved chunk comes from the correct article and covers
  the character position of a reference answer.
- Lenient hit: the normalised answer text appears in a retrieved chunk.
- Budget k = 2,048 / chunk size: 16, 8, 4, 2 for 128, 256, 512, 1,024 tokens.

Time, tokens, memory, storage and model size are proxies for resource use, not direct
measures of energy or CO2.

## 9. Repetitions and statistics

- Resource metrics: median over repeats, with minimum and maximum as the range, and the
  percentage change from the baseline.
- Quality metrics do not change between repeats (deterministic). Setups are compared on
  the same questions with a paired bootstrap (10,000 resamples, seed 42), giving 95%
  ranges. P-values are adjusted with the Holm method.
- Quality limit fixed in advance: a "big loss" is a hit rate more than 2 percentage points
  below the baseline, or F1 more than 3 points below the baseline. If the 95% range
  crosses the limit, the verdict is "unclear".
- Settings are never tuned on the test questions.

## 10. Run log and exclusion rules

- Every measured stage appends one row to `results/run_log.csv` automatically. Stages:
  `load`, `index` (one-time indexing cost), `retrieve`, `generate` (repeated query cost),
  `idle`. Indexing and query costs are never added together without saying so.
- A run is excluded and repeated if (a) it crashes, (b) it runs out of memory, or
  (c) its duration is more than 20% above the median of the same setup's repeats, which
  we treat as heat throttling or background activity.
- Excluded runs stay in the log with status `excluded` and the reason.

## 11. Pilot and fallback

- Pilot: 20 questions (`data/pilot20.json`) through all 9 generation setups, and all 12
  chunk setups indexed once. The pilot gives the time estimate for the full runs.
- Computing budget: about 40 hours.
- Fallback if the estimate is over budget, in this order: 200 generation questions
  (`data/sample200.json`), drop bge-large, report retrieval-only energy with labelled
  proxies. Any further reduction is recorded in the change log with its reason.
- Pilot timings and the decision: TODO (Step 8).

## 12. Out of scope

Model training, hardware manufacturing, data-centre operation, multi-step questions,
other languages, reranking, approximate search indexes.

## Change log
- 12 December 2026: Added model revision hashes and licence information for reproducibility.

| Date | Change | Reason |
| --- | --- | --- |
| 10 Dec 2026 | Version 1.0 | First version |
