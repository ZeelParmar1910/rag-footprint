# RQ2: Embedding model comparison

Baseline chunking: 512 tokens, 10% overlap. Retrieval hit rate uses all 10,570 questions; generation scores use 200 questions per model. Resource values are medians of successful Block B repeats.

| Model | Model size (MB) | Truncated fraction | Build time (s) | Build CPU energy (Wh) | Retrieval latency (ms) | Hit rate at 4 (%) | Hit-rate verdict | Exact match (%) | F1 (%) | F1 verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| minilm | 90.90 | 49.5% | 35.06 | 0.13 | 13.26 | 65.17 | big loss | 35.00 | 45.82 | unclear |
| bge-small | 133.40 | 0.4% | 168.56 | 0.59 | 27.17 | 74.58 | baseline | 34.50 | 46.42 | baseline |
| bge-base | 437.90 | 0.4% | 539.30 | 1.82 | 60.31 | 76.31 | within limits | 39.00 | 50.58 | within limits |
| bge-large | 1340.60 | 0.4% | 1924.05 | 6.38 | 193.33 | 81.69 | within limits | 34.50 | 47.11 | unclear |

Percentage changes versus bge-small are included in `rq2_summary.csv` for model size, build time, build CPU energy and retrieval latency.

The three-percentage-point quality-limit lines are shown in `rq2_model_size_vs_quality.png` for retrieval hit rate and F1.
