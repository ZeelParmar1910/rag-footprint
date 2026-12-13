| Chunk size | Overlap | Chunks | Index (MB) | vs base | Hit@4 (%) | Diff vs base, 95% range (pp) | Verdict | Hit@budget (%) | Diff vs base, 95% range (pp) | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 128 | 0% | 2,602 | 5.85 | +96% | 75.88 | +1.31 [+0.31, +2.29] | within limits | 89.96 | +15.38 [+14.51, +16.24] | within limits |
| 128 | 10% | 2,864 | 6.44 | +116% | 78.88 | +4.30 [+3.36, +5.25] | within limits | 92.18 | +17.60 [+16.76, +18.43] | within limits |
| 128 | 20% | 3,217 | 7.23 | +143% | 79.53 | +4.95 [+4.06, +5.88] | within limits | 92.40 | +17.82 [+16.99, +18.66] | within limits |
| 256 | 0% | 1,314 | 3.75 | +26% | 74.79 | +0.21 [-0.69, +1.08] | within limits | 84.79 | +10.21 [+9.39, +11.03] | within limits |
| 256 | 10% | 1,446 | 4.14 | +39% | 76.13 | +1.55 [+0.70, +2.39] | within limits | 85.48 | +10.90 [+10.10, +11.69] | within limits |
| 256 | 20% | 1,630 | 4.66 | +56% | 78.17 | +3.60 [+2.76, +4.45] | within limits | 86.68 | +12.10 [+11.30, +12.89] | within limits |
| 512 | 0% | 669 | 2.70 | -9% | 74.08 | -0.50 [-1.32, +0.32] | within limits | 74.08 | -0.50 [-1.33, +0.35] | within limits |
| 512 | 10% | 735 | 2.98 | +0% | 74.58 | baseline | baseline | 74.58 | baseline | baseline |
| 512 | 20% | 815 | 3.32 | +11% | 76.19 | +1.61 [+0.82, +2.40] | within limits | 76.19 | +1.61 [+0.83, +2.39] | within limits |
| 1,024 | 0% | 346 | 2.18 | -27% | 66.98 | -7.60 [-8.58, -6.59] | big loss | 51.66 | -22.92 [-23.95, -21.88] | big loss |
| 1,024 | 10% | 376 | 2.39 | -20% | 68.69 | -5.88 [-6.76, -4.98] | big loss | 53.99 | -20.59 [-21.49, -19.67] | big loss |
| 1,024 | 20% | 412 | 2.65 | -11% | 69.42 | -5.16 [-6.11, -4.21] | big loss | 55.93 | -18.65 [-19.63, -17.63] | big loss |

Strict hit, bge-small-en-v1.5, all 10,570 SQuAD v1.1 dev questions. Ranges: paired bootstrap, 10,000 resamples, seed 42. Big loss = more than 2 points below the baseline (512 tokens, 10%). Index size = vectors + chunk text. Energy values are estimates; CPU energy is measured via RAPL, RAM energy is a fixed 10 W estimate.
