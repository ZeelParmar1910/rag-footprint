# Indexing cost versus query cost and estimated CO2

Index construction is a one-time cost; retrieval and generation are repeated per-question costs. The values below use successful measured runs from `results/run_log.csv`, computed with `src/analyse_footprint.py`; an independent second implementation (`src/verify_footprint.py`) gives identical results. CPU energy is measured through processor-package counters. RAM energy is estimated using the protocol’s fixed 10 W assumption. Combined energy and all CO2 values are therefore estimates. Query costs use the median of the four C-timed repeats; retrieval and generation are kept separate. Retrieval stages in the timed repeats last under one second, close to the one-second sampling interval; the per-question retrieval energy measured over 1,000 questions in blocks A and B is slightly lower (about 0.09 mWh for bge-small), which changes the query totals by less than 0.1%.

## Model comparison

| Configuration | Index CPU (Wh, measured) | Index RAM (Wh, estimate) | Retrieval CPU (mWh/question) | Generation CPU (mWh/question) | Break-even questions (CPU + RAM estimate) | CO2 at 1,000 queries (g, estimate) |
|---|---:|---:|---:|---:|---:|---:|
| baseline | 0.587 | 0.467 | 0.112 | 165.010 | 3.49 | 104.20 |
| bge-base | 1.819 | 1.496 | 0.226 | 171.739 | 10.33 | 111.50 |
| bge-large | 6.378 | 5.336 | 0.746 | 169.177 | 38.30 | 109.25 |
| minilm | 0.135 | 0.097 | 0.065 | 168.727 | 0.75 | 106.82 |
| bge-small k=10 | 0.587 | 0.467 | 0.117 | 421.123 | 1.36 | 266.57 |

The break-even count is the index-build energy divided by the sum of median retrieval and generation energy per question. It is shown both CPU-only and including estimated RAM in `results/footprint/index_vs_query_comparison.csv`. The table uses the latter. The 1,000-query CO2 column explicitly includes one index build plus 1,000 retrieval-and-generation queries.

## Cumulative energy plot

![One-time indexing plus query energy](../results/footprint/cumulative_energy_vs_questions.png)

The plot compares the baseline (bge-small, k=4), bge-large (k=4), and bge-small (k=10). Each curve is one index build plus the stated number of answered queries. The RAM component is estimated; the CPU component is measured.

## Whole-project total

Across 693 successful measured rows in blocks A, B, C, C-timed and C-resume, CPU energy was **0.602960 kWh (measured)**. RAM energy was **0.501202 kWh (estimate)**. Applying 344 g/kWh (UBA 2025) to the measured CPU energy alone gives **207.4 g CO2 estimate**, and to CPU plus estimated RAM energy **379.8 g CO2 estimate**. The 353 g/kWh (2024) sensitivity gives 212.8 g and 389.8 g respectively.

These totals include all successful measured stages, including idle and model-load rows, but exclude setup/quality/pilot blocks and excluded rows. They are project-measurement totals, not per-query totals and not a whole-laptop lifecycle footprint.
