# Run-log audit

Source: `results/run_log.csv`
Rows read: **900**

## Rows per block, stage and status

| Block | Stage | Status | Rows |
|---|---|---:|---:|
| A | idle | ok | 2 |
| A | index | excluded | 17 |
| A | index | ok | 120 |
| A | load | excluded | 17 |
| A | load | ok | 120 |
| A | retrieve | excluded | 17 |
| A | retrieve | ok | 120 |
| A-quality | index | ok | 10 |
| A-quality | load | ok | 10 |
| A-quality | retrieve | ok | 10 |
| B | idle | ok | 2 |
| B | index | excluded | 2 |
| B | index | ok | 40 |
| B | load | excluded | 1 |
| B | load | ok | 41 |
| B | retrieve | excluded | 1 |
| B | retrieve | ok | 40 |
| B-quality | index | ok | 3 |
| B-quality | load | ok | 3 |
| B-quality | retrieve | ok | 3 |
| C | generate | ok | 9 |
| C | idle | ok | 4 |
| C | load | ok | 17 |
| C | retrieve | ok | 8 |
| C-pilot | generate | ok | 9 |
| C-pilot | idle | ok | 1 |
| C-pilot | load | ok | 17 |
| C-pilot | retrieve | ok | 8 |
| C-pilot2 | generate | ok | 9 |
| C-pilot2 | idle | ok | 1 |
| C-pilot2 | load | ok | 17 |
| C-pilot2 | retrieve | ok | 8 |
| C-resume | generate | ok | 9 |
| C-resume | load | ok | 17 |
| C-resume | retrieve | ok | 8 |
| C-timed | generate | ok | 36 |
| C-timed | load | ok | 68 |
| C-timed | retrieve | ok | 32 |
| setup | idle | ok | 36 |
| setup | index | ok | 2 |
| setup | load | ok | 2 |
| setup | retrieve | ok | 3 |

## Excluded rows

Excluded rows: **55**

| run_id | timestamp | block | stage | embed_model | chunk_size | overlap | repeat | duration_s | note |
|---|---|---|---|---|---|---|---|---|---|
| 4d29807c | 2026-12-11T10:25:14 | A | load | bge-small | 1024 | 0.0 | 5 | 6.653 | slow repeat, more than 20% above median; redone |
| 7f104161 | 2026-12-11T10:26:21 | A | index | bge-small | 1024 | 0.0 | 5 | 65.799 | slow repeat, more than 20% above median; redone |
| 293727dd | 2026-12-11T10:26:50 | A | retrieve | bge-small | 1024 | 0.0 | 5 | 26.463 | slow repeat, more than 20% above median; redone |
| dd8e0d71 | 2026-12-11T16:04:16 | A | load | bge-small | 256 | 0.2 | 8 | 4.199 | slow repeat, more than 20% above median; redone |
| e0777632 | 2026-12-11T16:07:13 | A | index | bge-small | 256 | 0.2 | 8 | 175.09 | slow repeat, more than 20% above median; redone |
| faf52782 | 2026-12-11T16:07:43 | A | retrieve | bge-small | 256 | 0.2 | 8 | 27.878 | slow repeat, more than 20% above median; redone |
| 1f3de50b | 2026-12-11T17:15:10 | A | load | bge-small | 256 | 0.2 | 7 | 3.983 | slow repeat, more than 20% above median; redone |
| 32386843 | 2026-12-11T17:17:57 | A | index | bge-small | 256 | 0.2 | 7 | 165.407 | slow repeat, more than 20% above median; redone |
| c3b087dd | 2026-12-11T17:18:26 | A | retrieve | bge-small | 256 | 0.2 | 7 | 26.792 | slow repeat, more than 20% above median; redone |
| 8e18235b | 2026-12-11T17:22:51 | A | load | bge-small | 256 | 0.2 | 3 | 3.85 | slow repeat, more than 20% above median; redone |
| 87b9d6de | 2026-12-11T17:25:40 | A | index | bge-small | 256 | 0.2 | 3 | 167.592 | slow repeat, more than 20% above median; redone |
| a6a55b8d | 2026-12-11T17:26:09 | A | retrieve | bge-small | 256 | 0.2 | 3 | 27.074 | slow repeat, more than 20% above median; redone |
| 67375c97 | 2026-12-11T17:58:12 | A | load | bge-small | 512 | 0.0 | 4 | 3.655 | slow repeat, more than 20% above median; redone |
| 8abdb77d | 2026-12-11T18:00:37 | A | index | bge-small | 512 | 0.0 | 4 | 144.376 | slow repeat, more than 20% above median; redone |
| c4245b02 | 2026-12-11T18:01:06 | A | retrieve | bge-small | 512 | 0.0 | 4 | 26.321 | slow repeat, more than 20% above median; redone |
| 3087369f | 2026-12-11T18:06:38 | A | load | bge-small | 128 | 0.2 | 7 | 4.28 | slow repeat, more than 20% above median; redone |
| 1050b8ef | 2026-12-11T18:09:16 | A | index | bge-small | 128 | 0.2 | 7 | 157.448 | slow repeat, more than 20% above median; redone |
| c1278759 | 2026-12-11T18:09:46 | A | retrieve | bge-small | 128 | 0.2 | 7 | 28.147 | slow repeat, more than 20% above median; redone |
| 9d0603e5 | 2026-12-11T18:17:30 | A | load | bge-small | 128 | 0.0 | 4 | 4.114 | slow repeat, more than 20% above median; redone |
| eb2b5bb4 | 2026-12-11T18:19:39 | A | index | bge-small | 128 | 0.0 | 4 | 128.265 | slow repeat, more than 20% above median; redone |
| c5bee921 | 2026-12-11T18:20:10 | A | retrieve | bge-small | 128 | 0.0 | 4 | 28.705 | slow repeat, more than 20% above median; redone |
| d3c895cd | 2026-12-11T18:21:24 | A | load | bge-small | 256 | 0.2 | 4 | 3.864 | slow repeat, more than 20% above median; redone |
| 87187d0a | 2026-12-11T18:24:31 | A | index | bge-small | 256 | 0.2 | 4 | 185.928 | slow repeat, more than 20% above median; redone |
| 42dcb08f | 2026-12-11T18:25:02 | A | retrieve | bge-small | 256 | 0.2 | 4 | 28.645 | slow repeat, more than 20% above median; redone |
| 552408be | 2026-12-11T18:35:19 | A | load | bge-small | 512 | 0.0 | 9 | 4.485 | slow repeat, more than 20% above median; redone |
| f75b7881 | 2026-12-11T18:38:05 | A | index | bge-small | 512 | 0.0 | 9 | 164.383 | slow repeat, more than 20% above median; redone |
| 7d12788b | 2026-12-11T18:38:36 | A | retrieve | bge-small | 512 | 0.0 | 9 | 29.162 | slow repeat, more than 20% above median; redone |
| 9a5aca21 | 2026-12-11T18:43:15 | A | load | bge-small | 512 | 0.2 | 6 | 4.134 | slow repeat, more than 20% above median; redone |
| e8f33910 | 2026-12-11T18:46:42 | A | index | bge-small | 512 | 0.2 | 6 | 205.046 | slow repeat, more than 20% above median; redone |
| c66aeef8 | 2026-12-11T18:47:13 | A | retrieve | bge-small | 512 | 0.2 | 6 | 29.422 | slow repeat, more than 20% above median; redone |
| 5223913e | 2026-12-11T19:00:31 | A | load | bge-small | 128 | 0.2 | 8 | 4.445 | slow repeat, more than 20% above median; redone |
| 68af50e5 | 2026-12-11T19:03:24 | A | index | bge-small | 128 | 0.2 | 8 | 172.067 | slow repeat, more than 20% above median; redone |
| 17869bd6 | 2026-12-11T19:03:57 | A | retrieve | bge-small | 128 | 0.2 | 8 | 30.963 | slow repeat, more than 20% above median; redone |
| cd6483ce | 2026-12-11T19:05:12 | A | load | bge-small | 256 | 0.0 | 1 | 4.944 | slow repeat, more than 20% above median; redone |
| 51792a90 | 2026-12-11T19:07:49 | A | index | bge-small | 256 | 0.0 | 1 | 155.537 | slow repeat, more than 20% above median; redone |
| 2dd87b44 | 2026-12-11T19:08:22 | A | retrieve | bge-small | 256 | 0.0 | 1 | 30.604 | slow repeat, more than 20% above median; redone |
| 4688d7af | 2026-12-11T19:09:36 | A | load | bge-small | 256 | 0.0 | 5 | 4.1 | slow repeat, more than 20% above median; redone |
| f8c4a8c7 | 2026-12-11T19:12:13 | A | index | bge-small | 256 | 0.0 | 5 | 155.809 | slow repeat, more than 20% above median; redone |
| 4da6c8ec | 2026-12-11T19:12:45 | A | retrieve | bge-small | 256 | 0.0 | 5 | 29.672 | slow repeat, more than 20% above median; redone |
| d2d8a368 | 2026-12-11T19:14:00 | A | load | bge-small | 1024 | 0.0 | 4 | 4.61 | slow repeat, more than 20% above median; redone |
| a5739f26 | 2026-12-11T19:15:26 | A | index | bge-small | 1024 | 0.0 | 4 | 85.073 | slow repeat, more than 20% above median; redone |
| 12f336f5 | 2026-12-11T19:15:57 | A | retrieve | bge-small | 1024 | 0.0 | 4 | 28.856 | slow repeat, more than 20% above median; redone |
| 17b8aaec | 2026-12-11T19:17:11 | A | load | bge-small | 128 | 0.0 | 3 | 3.956 | slow repeat, more than 20% above median; redone |
| 738566f2 | 2026-12-11T19:19:31 | A | index | bge-small | 128 | 0.0 | 3 | 138.064 | slow repeat, more than 20% above median; redone |
| 84488d7d | 2026-12-11T19:20:03 | A | retrieve | bge-small | 128 | 0.0 | 3 | 29.722 | slow repeat, more than 20% above median; redone |
| f34b8235 | 2026-12-11T19:21:17 | A | load | bge-small | 128 | 0.1 | 4 | 4.209 | slow repeat, more than 20% above median; redone |
| a9ee0abf | 2026-12-11T19:24:06 | A | index | bge-small | 128 | 0.1 | 4 | 167.651 | slow repeat, more than 20% above median; redone |
| 9a2d10c7 | 2026-12-11T19:25:04 | A | retrieve | bge-small | 128 | 0.1 | 4 | 54.377 | slow repeat, more than 20% above median; redone |
| 0348e455 | 2026-12-11T19:26:29 | A | load | bge-small | 512 | 0.2 | 1 | 8.7 | slow repeat, more than 20% above median; redone |
| e9e23463 | 2026-12-11T19:31:55 | A | index | bge-small | 512 | 0.2 | 1 | 324.731 | slow repeat, more than 20% above median; redone |
| e1089383 | 2026-12-11T19:33:10 | A | retrieve | bge-small | 512 | 0.2 | 1 | 70.95 | slow repeat, more than 20% above median; redone |
| 799a665f | 2026-12-14T12:15:55 | B | load | bge-small | 512 | 0.1 | 0 | 4.298 | slow repeat, more than 20% above median; redone |
| 88cb1c68 | 2026-12-14T12:20:54 | B | index | bge-small | 512 | 0.1 | 0 | 297.559 | slow repeat, more than 20% above median; redone |
| 49715462 | 2026-12-14T12:21:34 | B | retrieve | bge-small | 512 | 0.1 | 0 | 36.966 | slow repeat, more than 20% above median; redone |
| 60abe7ec | 2026-12-14T13:03:17 | B | index | bge-base | 512 | 0.1 | 5 | 154.368 | KeyboardInterrupt() |

## Four audit checks

| Check | Result | Counts / detail |
|---|---|---|
| CPU energy non-zero and present in measured blocks | **PASS** | 748/748 rows valid; 0 zero/missing |
| Idle row at start of each measuring session | **PASS** | A: 2/2 idle markers, B: 2/2 idle markers, C: 4/4 idle markers; C markers cover C-timed and C-resume sessions |
| Every excluded row has a reason | **PASS** | 55/55 have a note; 0 missing |
| Ten ok repeats in A/B and expected block-C jobs | **PASS** | A/B stages checked: load, index, retrieve; C generation: 54 rows across 9 setups (expected 54 = 9 × [2 full-pass parts + 4 timed repeats]) |

### Duplicate successful load rows (review; not extra repeat IDs)

| Block | Setup (chunk_size, overlap, model) | Repeat ID | Rows |
|---|---|---:|---:|
| B | 512, 0.1, bge-base | 5 | 2 |

## Idle CPU package power

Formula: `cpu_energy_kwh × 3,600,000 / duration_s`.

| Block | Timestamp | Duration (s) | CPU energy (kWh) | Idle CPU power (W) |
|---|---|---:|---:|---:|
| A | 2026-12-11T10:16:48 | 300.000 | 0.000142558 | 1.711 |
| A | 2026-12-11T15:09:00 | 300.001 | 0.000340574 | 4.087 |
| B | 2026-12-14T12:10:07 | 300.000 | 0.000338611 | 4.063 |
| B | 2026-12-14T19:31:12 | 300.000 | 0.000255503 | 3.066 |
| C | 2026-12-20T00:45:51 | 300.001 | 0.000299724 | 3.597 |
| C | 2026-12-20T23:01:38 | 300.000 | 0.000289510 | 3.474 |
| C | 2026-12-22T02:00:47 | 300.001 | 0.000342708 | 4.112 |
| C | 2026-12-23T01:00:51 | 300.001 | 0.000396438 | 4.757 |

## Audit notes

- The row count is read from the CSV.
- The log has no explicit session ID. The audit uses the `idle` rows as session-start markers. The four C-block idle markers are shared by the C, C-timed and C-resume work performed in those measuring sessions.
- A/B repeat validation uses unique repeat IDs per setup and stage. One duplicate successful B / bge-base / load row is present for repeat 5 (11 rows, 10 distinct repeat IDs); it is retained and flagged for team review.
