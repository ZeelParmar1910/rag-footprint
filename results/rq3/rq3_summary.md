| Setup | Questions | Prompt tokens | Answer time median (s) | Generate CPU Wh/question, median of 5 [min, max] (measured) | CPU energy vs k = 4 | Generate RAM Wh/question, median of 5 (estimate) | EM (%) | F1 (%) | F1 diff vs k = 4 [95% range] | Reference inside (%) | Verdict (F1) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| no retrieval | 200 | 146 | 4.9 | 0.0175 [0.0171, 0.0182] | -89% | 0.0138 | 5.0 | 12.1 | -34.4 [-40.6, -28.0] | 7.0 | big loss |
| k = 1 | 200 | 796 | 16.1 | 0.0564 [0.0550, 0.0581] | -66% | 0.0444 | 25.5 | 34.1 | -12.3 [-18.9, -5.8] | 33.5 | big loss |
| k = 3 | 200 | 1,848 | 42.5 | 0.1324 [0.1306, 0.1358] | -20% | 0.1144 | 33.0 | 44.0 | -2.4 [-6.7, +1.8] | 42.5 | unclear |
| k = 4 (baseline) | 200 | 2,368 | 54.3 | 0.1653 [0.1633, 0.1702] | baseline | 0.1372 | 34.5 | 46.4 | baseline | 45.0 | baseline |
| k = 5 | 200 | 2,882 | 63.1 | 0.2064 [0.2025, 0.2150] | +25% | 0.1693 | 32.0 | 46.5 | +0.1 [-4.4, +4.6] | 46.0 | unclear |
| k = 10 | 200 | 5,478 | 123.8 | 0.4212 [0.4112, 0.4391] | +155% | 0.3519 | 31.5 | 46.6 | +0.2 [-6.0, +6.3] | 52.0 | unclear |

Block C. bge-small-en-v1.5, 512-token chunks, 10% overlap, Qwen2.5-1.5B-Instruct (32-bit, greedy, at most 64 new tokens), CPU only. Ranges: paired bootstrap against k = 4, 10,000 resamples, seed 42. Big loss = F1 more than 3 points below k = 4. CPU energy is measured (RAPL via Windows EMI) and divided by the questions answered; RAM energy is an estimate (10 W x time). Energy per question includes checkpoint writing; model loading is a one-time cost and is not included. Energy is the median of 5 measurements per setup (the 200-question full pass and timed repeats 1 to 4 of 20 questions each), with minimum and maximum. Answer time is the median over the 200 questions of the full pass. Retrieval energy per question is reported from blocks A and B (PROTOCOL.md section 5), because the block C retrieval stages are shorter than about one second.

## Smallest k within the limit of the best k

Best k (highest F1 among k = 1, 3, 4, 5, 10): **k = 10**. Each k is compared with it on the same 200 questions (paired bootstrap, 10,000 resamples, seed 42; limit 3 F1 points).

| k | F1 (%) | F1 diff vs best k [95% range] | Verdict vs best k | Prompt tokens | CPU Wh/question | Energy vs best k |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 34.1 | -12.4 [-19.0, -5.9] | big loss | 796 | 0.0564 | -87% |
| 3 | 44.0 | -2.6 [-9.4, +4.1] | unclear | 1,848 | 0.1324 | -69% |
| 4 | 46.4 | -0.2 [-6.3, +6.0] | unclear | 2,368 | 0.1653 | -61% |
| 5 | 46.5 | -0.1 [-5.9, +5.9] | unclear | 2,882 | 0.2064 | -51% |
| 10 | 46.6 | - | best k | 5,478 | 0.4212 | +0% |

- Smallest k **within limits** of the best k: **k = 10** (no smaller k is within limits; the 95% ranges are too wide to show that a smaller k loses less than 3 F1 points).
- Smallest k **without a big loss** against the best k (verdict 'unclear' or better): **k = 3**.
