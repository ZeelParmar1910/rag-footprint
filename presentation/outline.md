# Project 8 presentation outline

## Slide 1 — The footprint of retrieval-augmented generation
- Measure the resource cost of a small, fully local RAG pipeline.
- Separate one-time indexing cost from repeated query cost.
- SQuAD v1.1 development set; CPU-only Qwen2.5-1.5B-Instruct generator.

## Slide 2 — Problem and motivation
- RAG quality and operating cost depend on design choices, not only model size.
- Smaller chunks, embedding choice and retrieval depth change storage and compute.
- A system can save query energy while increasing one-time index cost, or vice versa.

## Slide 3 — Research questions
- RQ1: how do chunk size and overlap affect storage, build cost and retrieval quality?
- RQ2: how do embedding models affect indexing, resource use and answer quality?
- RQ3: how does retrieval depth affect tokens, query energy and answer quality?

## Slide 4 — Experimental setup
- One Windows laptop: Intel Core i5-1235U, 16 GB RAM, no dedicated GPU.
- SQuAD v1.1: 48 articles, 2,067 paragraphs and 10,570 questions.
- Exact-search index; Qwen2.5-1.5B-Instruct runs locally on CPU.

## Slide 5 — Measurement and audit method
- CPU package energy measured through Windows EMI/RAPL; RAM energy estimated at fixed 10 W.
- CodeCarbon offline logging; one row per measured stage in `results/run_log.csv`.
- Excluded rows retained with reasons; medians used for repeat-level resource comparisons.

## Slide 6 — RQ1: chunk size and overlap
- Compare 12 chunk configurations across 128, 256, 512 and 1,024 tokens.
- Show strict retrieval hit rate at k=4 and at the 2,048-token budget.
- Pair retrieval quality with index storage and build-energy trade-offs.

## Slide 7 — RQ2: embedding models
- Compare MiniLM, bge-small, bge-base and bge-large at the agreed baseline chunking.
- Report index build energy, latency and memory use separately.
- Present answer-quality differences with uncertainty and the agreed quality limits.

## Slide 8 — RQ3: retrieval depth
- Compare k=1, 3, 4, 5 and 10, plus the no-retrieval control.
- Show retrieved tokens, generation cost and answer-quality metrics.
- Identify the smallest k that remains within the quality limit of the best k.

## Slide 9 — Indexing cost versus query cost
- Show measured CPU and estimated RAM indexing energy separately.
- Compare retrieval and generation energy per question.
- Show break-even and cumulative energy for explicitly stated query volumes.

## Slide 10 — Limitations
- CPU package is not whole-laptop energy; RAM is a fixed estimate.
- One laptop, one dataset, one generator; generation sample is 200 questions.
- One-factor-at-a-time design and session variation limit generalisation.

## Slide 11 — Recommendation and conclusion
- Recommend settings based on quality, storage, indexing and repeated-query cost together.
- State the workload assumption behind any preferred configuration.
- Distinguish measured results from RAM and CO2 estimates.

## Slide 12 — Reproducibility and next steps
- Scripts read the committed result files and regenerate tables, audit and plots.
- Keep the raw run log unchanged; review exceptions rather than editing measurements.
- Confirm final report, slides and repository tag before submission.
