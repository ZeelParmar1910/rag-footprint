# Protocol review — sections 5 and 10

## Section 5 — How energy is measured

The main measurement boundaries are stated clearly: CPU package energy is measured through Windows EMI/RAPL, RAM energy is a fixed 10 W estimate, GPU energy is not tracked, and other laptop components are excluded. The protocol also correctly requires CPU and RAM to be reported separately and CO2 to be labelled as an estimate. The idle reference is reported separately rather than silently subtracted.

Items to clarify or add:

1. **Short-stage sampling resolution.** CodeCarbon samples at one-second intervals, while some retrieval-stage rows are shorter than one second. State how CPU package energy is attributed to these short stages and whether the EMI/RAPL counter is read as a cumulative counter at stage boundaries or sampled only by CodeCarbon. If the latter, short-stage energy may be poorly resolved.
2. **RAM estimate interpretation.** Explicitly state that 10 W is a modelling assumption, not measured RAM power, and that combined CPU+RAM totals and CO2 values inherit that estimate.
3. **Idle/session coverage.** The log has no session identifier. Add a `session_id` or a documented mapping from each idle row to the subsequent measured rows, particularly for C-timed and C-resume, whose session markers are logged under block C.
4. **CO2 boundary.** State explicitly that 344/353 g/kWh is applied to the combined CPU-measured plus RAM-estimated energy, not to total whole-laptop energy.

No change is needed to the stated factors or the requirement to call CO2 an estimate, provided the source/year attribution is retained in the report.

## Section 10 — Run log and exclusion rules

The exclusion criteria, preservation of excluded rows, and one-round application of the slow-repeat rule are understandable. However, the current wording is not fully aligned with the staged block-C design and the actual log:

1. **Stale two-repeat statement.** The sentence saying the 20% slow-repeat rule does not apply because block C has only two timed repeats is outdated after Stage 3. The final design has four timed repeats per setup in `C-timed`, plus the 200-question full pass split between `C` and `C-resume`. Clarify that the no-slow-repeat-exclusion decision applies to all four timed repeats, and state why.
2. **Measured block names.** Section 10 names only A, B and C as measured blocks. The actual log also has `C-timed` and `C-resume`; define these explicitly as measured blocks and state which energy analyses include them.
3. **Session linkage.** The four C idle rows are stored with block `C`, while associated timed/resumed work is stored in `C-timed` and `C-resume`. Document this mapping or add a session ID so the idle-start audit is reproducible.
4. **Repeat-count audit.** In the supplied log, the B / bge-base / 512-token / 10%-overlap `load` stage has 11 successful rows but only 10 distinct repeat IDs (repeat 5 occurs twice). Confirm whether the extra load is intentional, remove neither row from the raw log, and explain the duplicate in a note or audit exception.
5. **Frozen-data date.** The current protocol text says the data were frozen on 23 December 2026, while the task instruction refers to freezing on 26 December after Stages 2 and 3. Align the protocol, README and team instructions to one actual freeze date.

## Result-file audit facts

The supplied `results/run_log.csv` contains 900 rows and 55 excluded rows. This differs from the 796-row count in the task message. All 748 rows in the measured blocks A, B, C, C-timed and C-resume have non-zero, non-missing CPU energy; all 55 excluded rows have notes. The idle markers are 2 for A, 2 for B and 4 for C. The block-C generation job count is 54 rows: nine setups, each with two 100-question full-pass portions and four 20-question timed repeats.
