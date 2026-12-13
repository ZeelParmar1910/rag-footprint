# Pilot run, 15 November 2026

Early pilot made with `rag_pilot.py` before the protocol was written.

**These numbers are NOT used for any result in the report.** The folder is kept as a
record of the early work and for its timing data on answer generation.

## Files

| File | Content |
| --- | --- |
| `rag_pilot.py` | The script that produced everything in this folder |
| `env.json` | Software versions, models and seed of the pilot run |
| `index_log.csv` | One row per chunk setup: chunks, index size, build time, build energy, peak memory |
| `query_log.csv` | One row per chunk setup: hit rate at 4 chunks and at the token budget, context tokens, search time |
| `summary.csv` | Index log and query log joined |
| `generation_log.csv` | 20 questions answered by the language model: prompt tokens, output tokens, seconds, answer, exact match, F1 |
| `emissions.csv` | Raw CodeCarbon output for every stage |
| `storage_vs_hit.png` | Pilot plot of index size against hit rate at 4 |

The twelve saved index files (`index_*.npy`) are not included. They are large binary
files that the script can regenerate.

## How the pilot differs from the final runs

| | Pilot | Final runs (block A) |
| --- | --- | --- |
| Environment | Python 3.11.9, CodeCarbon 3.3.2, transformers 5.23.0 | Python 3.14.3, CodeCarbon 3.3.3, transformers 5.27.0 |
| Questions for hit rates | A random sample of 1,000 (`--questions 1000`, seed 42) | All 10,570 |
| Overlap rounding | Step = round(chunk size x (1 - overlap)), so some chunk counts differ (for example 2,891 chunks at 128 tokens, 10%, against 2,864) | Overlap = chunk size x overlap, rounded down |
| Hit at 4 chunks | Chunk from the correct article that fully contains the answer position | The same definition (strict hit) |
| Hit at the token budget | Chunks are added in rank order until the next one would pass 2,048 tokens | A fixed number of chunks: 2,048 / chunk size |
| Query embedding | All questions embedded in batches of 64, timed once; search time excludes it | One question at a time; latency includes embedding and search |
| Peak memory | Highest value of the whole process so far, so later setups repeat earlier peaks | Sampled inside each measured stage, fresh process per run |
| Truncated chunks | Counts every chunk longer than 510 tokens, so almost all 512-token chunks are counted although they lose only 2 tokens | Fraction of chunk tokens cut off |
| Repeats | One run per setup, all in one process | 10 timed repeats per setup, fresh process each |
| Protocol | None yet | `PROTOCOL.md` version 1.1 |

Because of these differences, pilot numbers and final numbers must not be mixed in one
table or plot.

## What the pilot showed

**Retrieval.** The same pattern as the final results, which is reassuring:

| | Pilot | Final |
| --- | --- | --- |
| Baseline (512 tokens, 10%) hit rate at 4 | 76.0% | 74.58% |
| 128 tokens, 10%, hit rate at the 2,048-token budget | 92.8% | 92.18% |
| 1,024 tokens, 0%, hit rate at 4 | 68.4% | 66.98% |
| Baseline index build time | 176 s (one run) | 154 s (median of 10) |

**Answer generation.** This is the important finding. With Qwen2.5-1.5B-Instruct on the
project laptop (Intel Core i5-1235U, no GPU), at the baseline with 4 retrieved chunks
(about 2,100 prompt tokens):

- 20 questions took 5,245 s in total, about 262 s per question (range 193 to 305 s).
- Energy was about 1.7 Wh per question, of which about 1.0 Wh is measured CPU energy
  and the rest is the fixed 10 W RAM estimate.
- Exact match was 30% and mean F1 about 0.49 on these 20 questions. Six of the 20
  answers were long sentences that ran to the 64-token limit, which lowers exact match
  and adds time. The prompt needs to ask for very short answers.

**Consequence for block C.** At 262 s per question, 500 questions for one setup, run
once, would take about 36 hours. The plan in `PROTOCOL.md` (9 setups x 5 repeats x 500
questions) would take more than 1,600 hours, and the 200-question fallback is also far
out of reach. Block C has to be redesigned before it is run: far fewer questions and
repeats, a faster way to run the model, or both. This is a team decision and should be
agreed with the supervisor, then recorded in the change log of `PROTOCOL.md`.

**A likely cause of the slow generation, to be tested.** The pilot loads the language
model with `torch_dtype="auto"`. The Qwen2.5 weights are stored in 16-bit format
(bfloat16), so "auto" most likely ran the model in bfloat16 on the CPU, which this
processor does not accelerate. Loading with `torch_dtype=torch.float32` may be several
times faster (it needs about 6 GB of memory, which fits in 16 GB). This has not been
measured yet: time 3 questions each way before planning block C. The prompt also only
says "Reply with a short answer"; it should demand a few words with no explanation.
