# Protocol: The Footprint of RAG Components (Project 8)

**Version 1.8, 26 December 2026.** Version 1.0 was written on 10 December 2026, before any measured run.

Team: Zeel Dharmendrakumar Parmar, Vighnajit Kailas, Niraj Patil, Deepika Mudireddy, Amal Siby.  
Supervisor: Iftikhar Ahmed. Module: Sustainable Data.

Every change after version 1.0 is listed in the change log at the end, with date and reason.  
All measured runs are complete (blocks A, B and C). The experiment data were frozen on 23 December 2026.

## 1. Research questions

- RQ1. How do chunk size and overlap affect storage size, build time and retrieval quality?
- RQ2. How do embedding model choices affect indexing time, memory use, energy and answer quality?
- RQ3. How does retrieval depth affect token use, answer time, energy per question and answer quality?

## 2. Dataset

- SQuAD v1.1 development set, https://rajpurkar.github.io/SQuAD-explorer/dataset/dev-v1.1.json
- Licence: CC BY-SA 4.0. Credited in all outputs.
- File size 4,854,279 bytes. MD5 `3e85deb501d4e538b6bc56f786231552`.  
  SHA-256 `95aa6a52d5d6a735563366753ca50492a658031da74f301ac5238b03966972c9`.
- 48 articles, 2,067 paragraphs, 10,570 questions. All answer positions verified (0 mismatches). Details in `results/dataset_info.json`.
- Paragraphs of the same article are joined into one document, separated by a blank line. The joined corpus has 329,916 tokens (`bert-base-uncased` tokenizer).
- Retrieval quality uses all 10,570 questions.
- Fixed question samples, all drawn once with seed 42 and never redrawn: `data/sample1000.json` (timed retrieval repeats), `data/sample500.json`, `data/sample200.json` and `data/sample100.json` (answer generation), `data/pilot20.json` (pilot).
- Prompt-development sample: `data/dev20.json`, 20 questions selected from the SQuAD v1.1 development set with seed `20261215`, excluding every question ID in `data/sample500.json`. The fixed evaluation samples are not regenerated or modified.
- The development check uses the single gold paragraph as context for each question. It therefore tests answer format, not retrieval difficulty.
- Block C runs in three stages, in order, as far as time allows. Stage 1 uses the first 100 questions (`data/sample100.json`) and 2 timed repeats of 20 questions per setup. Stage 2 adds the second 100 questions, extending the pass to 200 (`data/sample200.json`, in the same sample order). Stage 3 adds 2 more timed repeats, giving 5 energy measurements per setup in total: the full pass and 4 timed repeats.

## 3. Hardware and system

All measured runs use one personal laptop (Zeel's).

| Item | Value |
| --- | --- |
| Processor | 12th Gen Intel Core i5-1235U, 10 cores, 12 threads |
| Memory | 16 GB (15.69 GB available) |
| Graphics | Intel Iris Xe, integrated. No dedicated GPU. All models run on the CPU. |
| Operating system | Windows 11 Home Single Language, version 10.0.26300 |
| Power | Plugged in for every run. Windows power mode: Best Performance (plugged in and on battery). Screen off and sleep: Never. |

Conditions for every measuring session: plugged in, on a hard flat surface, other programs closed, updates paused and sleep switched off, laptop not used during runs. Sessions should be kept short (about one hour) with a cool-down break between them, because long sessions on this laptop slow down (see section 10).

## 4. Software

- Python 3.14.3, Git 2.51.2. Exact library versions are in `requirements.txt`.
- Key versions: torch 2.15.0, sentence-transformers 6.3.0, transformers 5.27.0, codecarbon 3.3.3, numpy 2.5.5, pandas 3.1.2.
- Embedding models: sentence-transformers/all-MiniLM-L6-v2, BAAI/bge-small-en-v1.5, BAAI/bge-base-en-v1.5, BAAI/bge-large-en-v1.5.
- bge-small-en-v1.5: revision `5c38ec7c405ec4b44b94cc5a9bb96e735b38267a`, 133.4 MB of weights, 384 dimensions, maximum input 512 tokens.

| Model | Revision hash | Licence |
|---|---|---|
| MiniLM | `1110a243fdf4706b3f48f1d95db1a4f5529b4d41` | Apache 2.0 |
| BGE-small | `5c38ec7c405ec4b44b94cc5a9bb96e735b38267a` | MIT |
| BGE-base | `a5beb1e3e68b9ab74eb54cfd186867f64f240e1a` | MIT |
| BGE-large | `d4aa6901d3a41ba39fb536a557fa166f842b0e09` | MIT |
| Qwen2.5-1.5B-Instruct | `989aa7980e4cf806f80c7fef2b1adb7bc71aa306` | Apache 2.0 |

- Language model: Qwen/Qwen2.5-1.5B-Instruct, greedy decoding (no sampling), at most 64 new tokens.
- Random seed: 42 for the fixed experiment samples and experiment procedures. The separate prompt-development sample uses seed `20261215`.

## 5. How energy is measured

- Tool: CodeCarbon 3.3.3, offline mode, sampling every 1 second, through the single wrapper `src/measure.py`.
- CPU: measured through the Windows Energy Meter Interface (processor RAPL counters). This is a reading of the processor package, not of the whole laptop.
- RAM: not measured. CodeCarbon uses a fixed estimate of 10 W, so RAM energy is simply 10 W multiplied by run time. The 10 W value is a modelling assumption, not a measured RAM power; every combined CPU + RAM figure and every CO2 figure based on it inherits that assumption.
- GPU: the laptop has no dedicated GPU; none is tracked.
- Not included: screen, storage, fans, charger losses, network.
- Because the RAM part is a constant, CPU energy (measured) and RAM energy (estimated) are reported in separate columns, and each result states which one it is based on.
- Check on 10 December 2026: about 2.8 W CPU package power when idle and about 16.6 W under a busy loop, so the reading reacts to work.
- Idle reference: a 5-minute idle measurement at the start of each timed session, logged as stage `idle`, reported separately and never subtracted silently.
- CO2 estimate: kWh x 344 g CO2/kWh (German grid average 2025, Umweltbundesamt, preliminary). Sensitivity check with 353 g/kWh (2024). Always labelled an estimate. The factors are applied to the energy inside the boundary above (measured CPU energy, and separately to CPU plus estimated RAM energy), never to whole-laptop energy.
- Short stages: CodeCarbon samples every second, so stages shorter than about one second (the retrieval stage of the 20-question block C timed repeats takes about 0.4 s) have a larger relative uncertainty. Per-question retrieval energy is therefore reported from blocks A and B, where one retrieval stage covers 1,000 questions and lasts about 25 seconds or more.

## 6. Setups

Baseline: 512-token chunks, 10% overlap, bge-small-en-v1.5, top 4 chunks, exact search. One setting changes at a time; everything else stays at the baseline.

| Block | Setting varied | Values | Quality measured on | Timed repeats | Status |
| --- | --- | --- | --- | --- | --- |
| A (RQ1) | Chunk size x overlap | 128, 256, 512, 1,024 tokens x 0%, 10%, 20% (12 setups) | all 10,570 questions, once per setup | 10 per setup; each repeat loads the model, builds the index and retrieves for the 1,000-question sample | Done, 11 Dec 2026 |
| B (RQ2) | Embedding model | MiniLM-L6, bge-small, bge-base, bge-large | all 10,570 questions, once per model | 10 per model, same design as block A | Done, 15 Dec 2026 |
| C (RQ2, RQ3) | Model at k = 4; k for bge-small; no retrieval | 4 models; k = 1, 3, 4, 5, 10; no-retrieval control (9 setups) | Stage 1: 100 questions; Stage 2: extend to 200 questions | Stage 1: 2 timed repeats; Stage 3: 2 more timed repeats (4 total) | Done, 23 Dec 2026: all three stages complete (200 questions per setup; full pass plus 4 timed repeats = 5 energy measurements per setup) |

The order of timed runs is shuffled with seed 42. Each run starts in a fresh Python process, after a 60-second pause.

## 7. Fixed implementation decisions

1. Tokens for chunking are counted with the `bert-base-uncased` tokenizer. Prompt length is counted with the Qwen tokenizer.
2. Overlap in tokens = chunk size x overlap, rounded down. Step = chunk size - overlap.
3. Embedding models cut off long input: MiniLM after 256 tokens, the bge models after 512. All chunk sizes are kept, and the fraction of chunk tokens that is cut off (`truncated_fraction`) is reported for every setup.
4. bge models use the query instruction "Represent this sentence for searching relevant passages: " for questions. MiniLM uses none. All embeddings are normalised; similarity is the dot product.
5. The index is a float32 NumPy array on disk plus the chunk texts. Search is exact. Index size is reported as vectors and chunk text separately.
6. The baseline k = 4 is plotted together with k = 1, 3, 5, 10 for RQ3.
7. Retrieval setups use an extractive prompt that restricts answers to the retrieved context. The model returns only a short answer copied from that context, without a sentence, explanation or repetition of the question. If the answer is absent from the retrieved context, it returns exactly `Not stated`. The no-retrieval control uses a separate prompt that allows the model to answer from its pretrained knowledge, with a short answer and `I don't know` when it cannot answer.
8. Retrieval always keeps the 16 best chunks per question; results for smaller k are the first k of those.
9. Cutting the documents into chunks happens before the measured `index` stage. Its time and energy are not part of the index measurements.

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
| Reference containment (whether all normalised reference tokens appear consecutively as a complete-token sequence in the normalised generated answer) | % | Measured | Quality |
| Manual score of 50 answers | correct / partly / wrong | Human judgement | Quality |

Hit definitions:

- Strict hit (main result): a retrieved chunk comes from the correct article and covers the character position of a reference answer.
- Lenient hit: the normalised answer text appears in a retrieved chunk.
- Budget k = 2,048 / chunk size: 16, 8, 4, 2 for 128, 256, 512, 1,024 tokens.

Time, tokens, memory, storage and model size are proxies for resource use, not direct measures of energy or CO2.

## 9. Repetitions and statistics

- Resource metrics: median over repeats, with minimum and maximum as the range, and the percentage change from the baseline.
- For block C, resource comparisons use timed repeats on the same 20-question sample. Stage 1 includes 2 timed repeats; Stage 3 adds 2 more, giving 4 timed repeats per setup. The full generation-question pass is extended from 100 questions in Stage 1 to 200 questions in Stage 2. The full pass and the 4 timed repeats give 5 energy measurements per setup. Pilot measurements are not pooled with the official timed repeats.
- Quality metrics do not change between repeats (deterministic), so they are measured once per setup. Setups are compared on the same questions with a paired bootstrap (10,000 resamples, seed 42), giving 95% ranges. P-values are adjusted with the Holm method.
- Quality limit fixed in advance: a "big loss" is a hit rate more than 2 percentage points below the baseline, or F1 more than 3 points below the baseline. If the 95% range crosses the limit, the verdict is "unclear".
- Settings are never tuned on the test questions.
- A difference in time or energy is only claimed if it is clearly larger than the variation between repeats and sessions (section 10).

## 10. Run log and exclusion rules

- Every measured stage appends one row to `results/run_log.csv` automatically. Stages: `load`, `index` (one-time indexing cost), `retrieve`, `generate` (repeated query cost), `idle`. Indexing and query costs are never added together without saying so.
- The `block` column separates measured runs from all other rows. Measured blocks: `A` (RQ1), `B` (RQ2 embedding models), `C` (block C full pass, first 100 questions), `C-resume` (full pass, second 100 questions, Stage 2) and `C-timed` (timed repeats 1 to 4, 20 questions each). Not used for time or energy results: `setup`, `A-quality`, `B-quality`, `C-pilot`, `C-pilot2`.
- Sessions: the log has no session column. Each measuring session starts with one 5-minute `idle` row, and every measured row belongs to the session of the latest idle row before it in time. The idle rows of block C sessions are logged with block `C`, also for sessions that ran `C-resume` and `C-timed` jobs. `src/audit_log.py` uses this rule.
- A run is excluded and repeated if (a) it crashes, (b) it runs out of memory, (c) its duration is more than 20% above the median of the same setup's repeats, or (d) the laptop was used during the run.
- The 20% slow-repeat exclusion rule in (c) does not apply to block C. This was decided before the block C runs, when two timed repeats per setup were planned, and it is kept after Stages 2 and 3 added repeats 3 and 4: applying the rule after seeing the data would be a post-hoc choice, and for generation the reported resource measure is CPU energy, which varied by at most about 7% across the five measurements per setup, while run time varied by up to about 39%. All block C runs are retained unless condition (a), (b) or (d) applies; none did.
- Rule (c) is applied in one round only per block. What remains is reported as the minimum-to-maximum range.
- Excluded runs stay in the log with status `excluded` and the reason. The log is never edited by hand.
- Known exception: block B, bge-base, repeat 5 has two `load` rows with status `ok` (run IDs `d52a98bf`, 14 Dec 13:00, and `01b036f3`, 14 Dec 19:32). The first attempt was interrupted during its index stage (`60abe7ec`, excluded, KeyboardInterrupt); only that index row was marked excluded, while its load row kept status `ok`. The repeat was then run again in full. No result uses the load stage (indexing cost is the `index` stage, and model loading is excluded from the footprint analysis), so no result is affected. The row is documented here instead of being edited.
- Known variation: in block A, a four-hour session ran about 25 to 30% slower than an earlier session under the same conditions. This is reported as a limitation.
- Generation answers are saved incrementally to CSV files. Completed questions are skipped when an interrupted run is restarted. Resumed measurement sessions are identified separately and are not treated as uninterrupted timed runs. Missing indexes are prepared separately from generation measurements.

## 11. Pilot and fallback

- Retrieval pilot: done. The baseline and the 128-token setup were built and evaluated on all questions on 10 December 2026 before block A started.
- Generation pilot 1: complete. The original 20-question sample (`data/pilot20.json`) was run through all 9 generation setups. Its results remain under block `C-pilot`.
- After pilot 1, the prompt was revised because answers often contained the correct reference inside full sentences, producing low exact-match scores. Prompt development used the separate `data/dev20.json` sample, which excludes all IDs in `data/sample500.json`. The development check uses each question's single gold paragraph as context, so it tests answer format rather than retrieval difficulty.
- Revised-prompt pilot 2: complete. It used the same 20 pilot questions and all 9 setups, with the separate block name `C-pilot2` and separate output files. Pilot 1 logs and result files were not overwritten.
- Computing budget: about 40 hours planned. Actual laptop time of all runs with status ok: block A 5.1 h, block B 8.5 h, block C 36.7 h (full pass and timed repeats), generation pilots 5.2 h, quality passes 2.7 h, set-up 0.3 h; about 58 h in total, plus the excluded runs that were repeated. The plan was exceeded because block C was extended through Stages 2 and 3 while time allowed (see section 11 and the change log).
- Pilot 2 took 447 seconds per question across all 9 setups: 12.4 hours for 100 questions and 24.8 hours for 200 questions. The 200-question estimate exceeds the pre-agreed 23-hour limit.
- Block C therefore runs in three stages, in this order, as far as time allows:
  - Stage 1: 100 questions (`data/sample100.json`) and 2 timed repeats of 20 questions per setup.
  - Stage 2: the second 100 questions, extending the full pass to 200 (`data/sample200.json`, in the same sample order).
  - Stage 3: 2 more timed repeats, giving 5 energy measurements per setup in total: the full pass and 4 timed repeats.
- Whatever is complete on 26 December 2026 is analysed. The decision to proceed between stages depends on available time only, not on experiment results.

- If the estimated computing time remains over budget, dropping bge-large or reporting retrieval-only energy with labelled proxies requires supervisor or team-lead approval. Any further reduction is recorded in the change log with its reason.

## 12. Out of scope

Model training, hardware manufacturing, data-centre operation, multi-step questions, other languages, reranking, approximate search indexes.

## Change log

| Date | Change | Reason |
| --- | --- | --- |
| 10 Dec 2026 | Version 1.0 | First version, before any measured run |
| 10 Dec 2026 | Block A timed repeats retrieve for a fixed sample of 1,000 questions (seed 42, `data/sample1000.json`). Hit rates are still measured on all 10,570 questions, once per setup. Block B will use the same design. | A full retrieval pass takes about 250 s; 120 full passes would use about 8 h of the 40 h budget on retrieval alone. Quality is deterministic, so one full pass per setup is enough. |
| 11 Dec 2026 | Block A: the 20% slow-repeat rule was applied in one round only (17 repeats redone). Remaining spread is reported as min-max range. | Timed runs were split over two sessions; the second (15:09 to 19:33) ran about 25 to 30% slower with the laptop untouched. Repeated rounds of exclusion would understate real variation. |
| 11 Dec 2026 | Block A: a video call started on the laptop at about 19:30, during the last minutes of session 2. The runs in that window were among the 17 redone, so no disturbed run remains in the data. Rule (d) added to section 10. | The protocol requires that the laptop is not used during runs. Checked by timestamp: no run after 19:15 on 11 Dec has status ok from that session. |
| 11 Dec 2026 | Version 1.1: dataset checksums and counts, bge-small revision, energy check values, block status, sample files and decisions 8 and 9 filled in; recommendation for short sessions added. | Results of the set-up steps and of block A. |
| 13 Dec 2026 | Added model revision hashes and licence information in section 4. | To ensure reproducibility and document the models used in blocks B and C. |
| 13 Dec 2026 | Updated block C to 200 questions per setup, one full pass and two additional timed repeats of 20 questions. Standardised generation prompts, float32 loading, incremental CSV saving, restart support and missing-index preparation. | Generation was estimated to take about 262 seconds per question in 16-bit and about 38 seconds in 32-bit. Therefore, 500 questions × 9 setups × 5 repeats would exceed the available 40-hour computing budget. |
| 13 Dec 2026 | Version 1.2: added the pre-agreed 23-hour pilot fallback rule and clarified the block C slow-repeat exclusion. | The 20-question pilot determines whether the full pass across all 9 setups can fit within 23 hours. If it cannot, the generation sample is reduced from 200 to 100 questions per setup. Block C has only two timed repeats, so the 20% slow-repeat exclusion rule does not apply. |
| 15 Dec 2026 | Version 1.3: revised the generation prompt after pilot 1; created the separate 20-question development sample `data/dev20.json` with seed `20261215`, excluding all IDs in `data/sample500.json`; added the normalised reference-containment score; and introduced the separate `C-pilot2` block and output filenames. | Pilot 1 answers often included the correct reference inside full sentences, resulting in low exact-match scores. The prompt was developed on a separate sample to avoid tuning on official test questions. Separate pilot 2 outputs preserve pilot 1 logs and results. |
| 17 Dec 2026 | Version 1.4: changed reference containment to require a consecutive sequence of complete normalised tokens and added regression tests for substring false positives. Clarified that retrieval setups answer only from retrieved context, while the no-retrieval control may use pretrained model knowledge. | Addressed review comments about false-positive containment matches (for example, `art` matching `partial`) and clarified the intended no-retrieval behaviour. |
| 19 Dec 2026 | Version 1.5: replaced the prompt examples with invented examples unrelated to the SQuAD evaluation questions; regenerated `results/generation/dev20_prompt_check.csv` using the final prompt; clarified the role of the single-gold-paragraph development check. | Avoid using an official pilot/test question in prompt examples and ensure the development check is described as evaluating answer format rather than retrieval difficulty. |
| 19 Dec 2026 | Version 1.6: recorded the three-stage block C plan following pilot 2: Stage 1 runs 100 questions and 2 timed repeats; Stage 2 extends the pass to 200 questions; Stage 3 adds 2 timed repeats, for 5 energy measurements per setup. | Pilot 2 took 447 s per question across 9 setups: 12.4 h for 100 questions and 24.8 h for 200, exceeding the 23-hour limit. Work proceeds in stages as far as time allows; whatever is complete on 26 Dec 2026 is analysed, with decisions based on time only, not results. |
| 21 Dec 2026 | Block C Stage 1 complete: 9 setups x 100 questions (`data/sample100.json`) and 2 timed repeats of 20 questions per setup; 27 jobs, all status ok, none excluded. From the second session on, `HF_HUB_OFFLINE=1` was set so that models load from the local cache without contacting the Hugging Face Hub. | The first session stopped between two jobs; the next job had not started generating, so no answers or measurements were lost. Offline mode loads the same cached model revisions (section 4) and removes network access from the measured load stage. |
| 22 Dec 2026 | Block C Stage 2 complete: the full pass was extended to 200 questions (`data/sample200.json`) for all 9 setups. The second 100 questions are logged as block `C-resume` (note `previous answers=100`). | Time allowed Stage 2 before the 26 Dec cut-off (section 11). `sample200.json` begins with the 100 questions of `sample100.json`, so the first 100 answers were kept and only the new questions were generated. |
| 23 Dec 2026 | Block C Stage 3 complete: timed repeats 3 and 4 for all 9 setups (18 jobs, all status ok). Each setup now has 5 energy measurements: the full pass and 4 timed repeats. Version 1.7: blocks B and C marked done; actual computing time recorded in section 11. | Completes the generation repeats promised in the proposal. Answers were identical in all four timed repeats of each setup (greedy decoding), so repeats differ only in time and energy. Experiment data frozen. |
| 26 Dec 2026 | Version 1.8, after the team's protocol review of sections 5 and 10 (Amal Siby): section 10 lists all measured blocks (`C-resume`, `C-timed`) and the rule that maps idle rows to sessions; the reason for not applying the slow-repeat rule to block C is updated for four timed repeats; the duplicate `ok` load row of bge-base repeat 5 is documented as a known exception; section 5 states that the 10 W RAM value is an assumption, that the CO2 factors apply only to the measured boundary, and that per-question retrieval energy comes from blocks A and B because sub-second stages are near the 1-second sampling interval. The footprint analysis (`src/analyse_footprint.py`, Niraj Patil) was implemented a second time independently (Amal Siby); both implementations give identical results (602.96 Wh total measured CPU energy; break-even 3.49 questions for bge-small and 38.3 for bge-large). | The review found statements that no longer matched the final staged block C design and one undocumented irregularity in the log. The data were frozen on 23 December 2026, before the planned cut-off of 26 December; no data changed. The independent second implementation verifies the footprint numbers. |
