# Footprint analysis

Source: `results/run_log.csv`. Only `status=ok` rows are used. CPU energy is measured; RAM energy is estimated using the protocol's fixed 10 W assumption. All CO2 values are estimates.

## Indexing energy

`indexing_energy.csv` reports median one-time index-stage energy for every A/B setup, with measured CPU and estimated RAM in separate columns.

## Query energy per question

`query_energy_per_question.csv` keeps retrieval and generation separate. It includes block-C full-pass energy (C + C-resume divided by 200 questions) and the median of the four C-timed generation repeats. C-timed retrieval rows are reported separately from A/B retrieval rows because the question samples differ.

## Break-even and query scenarios

`break_even.csv` compares the block-B index build for each embedding model at the baseline chunking setup with timed block-C query energy. Break-even is reported both CPU-only and including estimated RAM. `query_scenarios.csv` states the assumed query counts (100, 1,000 and 10,000) and adds index and query energy explicitly.

## CO2 estimates

CO2 estimate = total energy × 344 g/kWh (UBA 2025). Sensitivity estimate = total energy × 353 g/kWh (2024). RAM energy remains an estimate; CPU energy is measured.

## Whole-project measured blocks

Across 693 successful rows in A, B, C, C-timed and C-resume, measured CPU energy is **0.602960436 kWh**. RAM energy is **0.501202472 kWh (estimate)**. Combined energy is **1.104162908 kWh (RAM component estimated)**. CO2 is **379.832 g estimate** at 344 g/kWh and **389.770 g estimate** at 353 g/kWh.

## Plot

![Index build plus per-query energy](index_vs_query_energy.png)

## Scope notes

- Indexing uses stage `index` only; model loading is not folded into the index-build figure.
- Full-pass generation energy sums the first and resumed 100-question portions; it is divided by 200.
- Timed per-question generation and retrieval use the four C-timed repeats, with each run divided by its logged `n_questions` before taking the median.
- Break-even and scenarios use CPU measured + RAM estimated. They exclude unmeasured laptop components and should not be read as whole-device energy.
