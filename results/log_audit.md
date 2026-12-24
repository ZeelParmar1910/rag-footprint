# Run log audit

Source: `results/run_log.csv` (900 rows).

The audit reports the file as found; it does not edit the log.

## Rows per block, stage and status

| block | stage | status | rows |
| --- | --- | --- | --- |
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

Total excluded rows: **55**.

| run_id | timestamp | block | stage | embed_model | chunk_size | overlap | repeat | duration_s | note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 4d29807c | 2026-12-11T10:25:14 | A | load | bge-small | 1024 | 0 | 5 | 6.653 | slow repeat, more than 20% above median; redone |
| 7f104161 | 2026-12-11T10:26:21 | A | index | bge-small | 1024 | 0 | 5 | 65.799 | slow repeat, more than 20% above median; redone |
| 293727dd | 2026-12-11T10:26:50 | A | retrieve | bge-small | 1024 | 0 | 5 | 26.463 | slow repeat, more than 20% above median; redone |
| dd8e0d71 | 2026-12-11T16:04:16 | A | load | bge-small | 256 | 0.2 | 8 | 4.199 | slow repeat, more than 20% above median; redone |
| e0777632 | 2026-12-11T16:07:13 | A | index | bge-small | 256 | 0.2 | 8 | 175.09 | slow repeat, more than 20% above median; redone |
| faf52782 | 2026-12-11T16:07:43 | A | retrieve | bge-small | 256 | 0.2 | 8 | 27.878 | slow repeat, more than 20% above median; redone |
| 1f3de50b | 2026-12-11T17:15:10 | A | load | bge-small | 256 | 0.2 | 7 | 3.983 | slow repeat, more than 20% above median; redone |
| 32386843 | 2026-12-11T17:17:57 | A | index | bge-small | 256 | 0.2 | 7 | 165.407 | slow repeat, more than 20% above median; redone |
| c3b087dd | 2026-12-11T17:18:26 | A | retrieve | bge-small | 256 | 0.2 | 7 | 26.792 | slow repeat, more than 20% above median; redone |
| 8e18235b | 2026-12-11T17:22:51 | A | load | bge-small | 256 | 0.2 | 3 | 3.85 | slow repeat, more than 20% above median; redone |
| 87b9d6de | 2026-12-11T17:25:40 | A | index | bge-small | 256 | 0.2 | 3 | 167.592 | slow repeat, more than 20% above median; redone |
| a6a55b8d | 2026-12-11T17:26:09 | A | retrieve | bge-small | 256 | 0.2 | 3 | 27.074 | slow repeat, more than 20% above median; redone |
| 67375c97 | 2026-12-11T17:58:12 | A | load | bge-small | 512 | 0 | 4 | 3.655 | slow repeat, more than 20% above median; redone |
| 8abdb77d | 2026-12-11T18:00:37 | A | index | bge-small | 512 | 0 | 4 | 144.376 | slow repeat, more than 20% above median; redone |
| c4245b02 | 2026-12-11T18:01:06 | A | retrieve | bge-small | 512 | 0 | 4 | 26.321 | slow repeat, more than 20% above median; redone |
| 3087369f | 2026-12-11T18:06:38 | A | load | bge-small | 128 | 0.2 | 7 | 4.28 | slow repeat, more than 20% above median; redone |
| 1050b8ef | 2026-12-11T18:09:16 | A | index | bge-small | 128 | 0.2 | 7 | 157.448 | slow repeat, more than 20% above median; redone |
| c1278759 | 2026-12-11T18:09:46 | A | retrieve | bge-small | 128 | 0.2 | 7 | 28.147 | slow repeat, more than 20% above median; redone |
| 9d0603e5 | 2026-12-11T18:17:30 | A | load | bge-small | 128 | 0 | 4 | 4.114 | slow repeat, more than 20% above median; redone |
| eb2b5bb4 | 2026-12-11T18:19:39 | A | index | bge-small | 128 | 0 | 4 | 128.265 | slow repeat, more than 20% above median; redone |
| c5bee921 | 2026-12-11T18:20:10 | A | retrieve | bge-small | 128 | 0 | 4 | 28.705 | slow repeat, more than 20% above median; redone |
| d3c895cd | 2026-12-11T18:21:24 | A | load | bge-small | 256 | 0.2 | 4 | 3.864 | slow repeat, more than 20% above median; redone |
| 87187d0a | 2026-12-11T18:24:31 | A | index | bge-small | 256 | 0.2 | 4 | 185.928 | slow repeat, more than 20% above median; redone |
| 42dcb08f | 2026-12-11T18:25:02 | A | retrieve | bge-small | 256 | 0.2 | 4 | 28.645 | slow repeat, more than 20% above median; redone |
| 552408be | 2026-12-11T18:35:19 | A | load | bge-small | 512 | 0 | 9 | 4.485 | slow repeat, more than 20% above median; redone |
| f75b7881 | 2026-12-11T18:38:05 | A | index | bge-small | 512 | 0 | 9 | 164.383 | slow repeat, more than 20% above median; redone |
| 7d12788b | 2026-12-11T18:38:36 | A | retrieve | bge-small | 512 | 0 | 9 | 29.162 | slow repeat, more than 20% above median; redone |
| 9a5aca21 | 2026-12-11T18:43:15 | A | load | bge-small | 512 | 0.2 | 6 | 4.134 | slow repeat, more than 20% above median; redone |
| e8f33910 | 2026-12-11T18:46:42 | A | index | bge-small | 512 | 0.2 | 6 | 205.046 | slow repeat, more than 20% above median; redone |
| c66aeef8 | 2026-12-11T18:47:13 | A | retrieve | bge-small | 512 | 0.2 | 6 | 29.422 | slow repeat, more than 20% above median; redone |
| 5223913e | 2026-12-11T19:00:31 | A | load | bge-small | 128 | 0.2 | 8 | 4.445 | slow repeat, more than 20% above median; redone |
| 68af50e5 | 2026-12-11T19:03:24 | A | index | bge-small | 128 | 0.2 | 8 | 172.067 | slow repeat, more than 20% above median; redone |
| 17869bd6 | 2026-12-11T19:03:57 | A | retrieve | bge-small | 128 | 0.2 | 8 | 30.963 | slow repeat, more than 20% above median; redone |
| cd6483ce | 2026-12-11T19:05:12 | A | load | bge-small | 256 | 0 | 1 | 4.944 | slow repeat, more than 20% above median; redone |
| 51792a90 | 2026-12-11T19:07:49 | A | index | bge-small | 256 | 0 | 1 | 155.537 | slow repeat, more than 20% above median; redone |
| 2dd87b44 | 2026-12-11T19:08:22 | A | retrieve | bge-small | 256 | 0 | 1 | 30.604 | slow repeat, more than 20% above median; redone |
| 4688d7af | 2026-12-11T19:09:36 | A | load | bge-small | 256 | 0 | 5 | 4.1 | slow repeat, more than 20% above median; redone |
| f8c4a8c7 | 2026-12-11T19:12:13 | A | index | bge-small | 256 | 0 | 5 | 155.809 | slow repeat, more than 20% above median; redone |
| 4da6c8ec | 2026-12-11T19:12:45 | A | retrieve | bge-small | 256 | 0 | 5 | 29.672 | slow repeat, more than 20% above median; redone |
| d2d8a368 | 2026-12-11T19:14:00 | A | load | bge-small | 1024 | 0 | 4 | 4.61 | slow repeat, more than 20% above median; redone |
| a5739f26 | 2026-12-11T19:15:26 | A | index | bge-small | 1024 | 0 | 4 | 85.073 | slow repeat, more than 20% above median; redone |
| 12f336f5 | 2026-12-11T19:15:57 | A | retrieve | bge-small | 1024 | 0 | 4 | 28.856 | slow repeat, more than 20% above median; redone |
| 17b8aaec | 2026-12-11T19:17:11 | A | load | bge-small | 128 | 0 | 3 | 3.956 | slow repeat, more than 20% above median; redone |
| 738566f2 | 2026-12-11T19:19:31 | A | index | bge-small | 128 | 0 | 3 | 138.064 | slow repeat, more than 20% above median; redone |
| 84488d7d | 2026-12-11T19:20:03 | A | retrieve | bge-small | 128 | 0 | 3 | 29.722 | slow repeat, more than 20% above median; redone |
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

## Audit checks

| Check | Result | Counts/details |
| --- | --- | --- |
| Non-zero CPU energy in measured blocks | PASS | 748 / 748 rows valid; 0 missing/zero |
| Idle row at start of each inferred measuring session | PASS | 8 sessions identified; 0 measured rows before any idle row |
| Reason recorded on every excluded row | PASS | 55 / 55 excluded rows have notes |
| 10 successful repeats in A/B and expected Block C generation jobs | PASS | A/B repeat groups failing: 0; Block C generate counts: {'C': 9, 'C-resume': 9, 'C-timed': 36}; expected: {'C': 9, 'C-resume': 9, 'C-timed': 36} |

## Idle CPU power by session

Calculated as `cpu_energy_kwh times 3,600,000 / duration_s` (W). Setup/self-test idle rows are shown separately and are not treated as experimental session baselines.
| run_id | timestamp | block | duration_s | cpu_energy_kwh | cpu_power_w | note | session_type |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 3521b25c | 2026-12-10T19:42:27 | setup | 10.001 | 7.68046e-06 | 2.76469 | self-test idle | setup/self-test |
| 92793101 | 2026-12-10T19:42:39 | setup | 10 | 4.60283e-05 | 16.5702 | self-test busy loop | setup/self-test |
| 860459ce | 2026-12-11T10:16:48 | A | 300 | 0.000142558 | 1.7107 | session idle | experimental session |
| 09fe1403 | 2026-12-11T15:09:00 | A | 300.001 | 0.000340574 | 4.08687 | session idle | experimental session |
| d63ffef9 | 2026-12-14T00:52:26 | C-pilot | 300 | 0.000201404 | 2.41685 | session idle | experimental session |
| 93ce9532 | 2026-12-14T12:10:07 | B | 300 | 0.000338611 | 4.06333 | session idle | experimental session |
| 88ac2903 | 2026-12-14T19:31:12 | B | 300 | 0.000255503 | 3.06604 | session idle | experimental session |
| abcba70f | 2026-12-19T17:24:22 | setup | 10 | 1.25805e-05 | 4.52896 | self-test idle | setup/self-test |
| c8d33914 | 2026-12-19T17:24:35 | setup | 10 | 1.93279e-05 | 6.95806 | self-test busy loop | setup/self-test |
| 76a1e486 | 2026-12-19T17:30:46 | setup | 10 | 3.8895e-06 | 1.40022 | self-test idle | setup/self-test |
| 0d4955b5 | 2026-12-19T17:30:58 | setup | 10 | 4.28576e-05 | 15.4287 | self-test busy loop | setup/self-test |
| 854696d9 | 2026-12-19T17:37:17 | C-pilot2 | 300.001 | 0.000110497 | 1.32596 | session idle | experimental session |
| faaa1129 | 2026-12-19T22:08:35 | setup | 10.001 | 1.07216e-05 | 3.85939 | self-test idle | setup/self-test |
| a7911ed8 | 2026-12-19T22:08:46 | setup | 10 | 4.60673e-05 | 16.5842 | self-test busy loop | setup/self-test |
| 674056d9 | 2026-12-19T22:09:09 | setup | 10.001 | 7.71692e-06 | 2.77781 | self-test idle | setup/self-test |
| 05e10058 | 2026-12-19T22:09:20 | setup | 10 | 4.33587e-05 | 15.6091 | self-test busy loop | setup/self-test |
| 29303053 | 2026-12-19T22:31:00 | setup | 10.001 | 9.95744e-06 | 3.58432 | self-test idle | setup/self-test |
| da5e79b3 | 2026-12-19T22:31:12 | setup | 10 | 4.4387e-05 | 15.9793 | self-test busy loop | setup/self-test |
| 27737e15 | 2026-12-19T22:31:33 | setup | 10.001 | 3.84883e-06 | 1.38544 | self-test idle | setup/self-test |
| cc0fc253 | 2026-12-19T22:31:45 | setup | 10 | 4.36145e-05 | 15.7012 | self-test busy loop | setup/self-test |
| 10222335 | 2026-12-19T22:33:26 | setup | 10.001 | 4.21493e-06 | 1.51722 | self-test idle | setup/self-test |
| 44aae0a3 | 2026-12-19T22:33:37 | setup | 10 | 4.37292e-05 | 15.7425 | self-test busy loop | setup/self-test |
| c9c31a76 | 2026-12-19T22:34:18 | setup | 10.001 | 5.40887e-06 | 1.947 | self-test idle | setup/self-test |
| 24882bad | 2026-12-19T22:34:29 | setup | 10 | 4.13338e-05 | 14.8802 | self-test busy loop | setup/self-test |
| 46813417 | 2026-12-19T22:39:05 | setup | 10.001 | 2.10921e-05 | 7.5924 | self-test idle | setup/self-test |
| 7ac3392a | 2026-12-19T22:39:17 | setup | 10 | 2.81962e-05 | 10.1506 | self-test busy loop | setup/self-test |
| fd3882b7 | 2026-12-19T22:41:40 | setup | 10.001 | 1.47683e-05 | 5.31604 | self-test idle | setup/self-test |
| d766eb60 | 2026-12-19T22:41:51 | setup | 10 | 4.39987e-05 | 15.8395 | self-test busy loop | setup/self-test |
| 1be3477d | 2026-12-20T00:36:07 | setup | 10.001 | 1.5679e-05 | 5.64386 | self-test idle | setup/self-test |
| 6891698f | 2026-12-20T00:36:19 | setup | 10 | 4.24258e-05 | 15.2733 | self-test busy loop | setup/self-test |
| 46dff45e | 2026-12-20T00:37:31 | setup | 10 | 9.36697e-06 | 3.37211 | self-test idle | setup/self-test |
| ff643604 | 2026-12-20T00:37:42 | setup | 10 | 4.35154e-05 | 15.6656 | self-test busy loop | setup/self-test |
| b20b6f12 | 2026-12-20T00:38:18 | setup | 10.001 | 9.7867e-06 | 3.52286 | self-test idle | setup/self-test |
| 1561528f | 2026-12-20T00:38:30 | setup | 10 | 4.09744e-05 | 14.7508 | self-test busy loop | setup/self-test |
| 986f3073 | 2026-12-20T00:38:56 | setup | 10.002 | 9.78206e-06 | 3.52084 | self-test idle | setup/self-test |
| 02cf8636 | 2026-12-20T00:39:08 | setup | 10 | 4.22405e-05 | 15.2066 | self-test busy loop | setup/self-test |
| bb5fadba | 2026-12-20T00:45:51 | C | 300.001 | 0.000299724 | 3.59667 | session idle | experimental session |
| 7c8865d4 | 2026-12-20T22:50:09 | setup | 10.002 | 1.01513e-05 | 3.65373 | self-test idle | setup/self-test |
| 9d05c0ce | 2026-12-20T22:50:21 | setup | 10 | 4.19409e-05 | 15.0987 | self-test busy loop | setup/self-test |
| 6fb06652 | 2026-12-20T22:54:01 | setup | 10.001 | 1.05015e-05 | 3.78016 | self-test idle | setup/self-test |
| e5f577e5 | 2026-12-20T22:54:13 | setup | 10 | 3.72055e-05 | 13.394 | self-test busy loop | setup/self-test |
| 333b6b92 | 2026-12-20T22:56:15 | setup | 10.001 | 9.52307e-06 | 3.42796 | self-test idle | setup/self-test |
| acf33cdc | 2026-12-20T22:56:26 | setup | 10 | 4.33072e-05 | 15.5906 | self-test busy loop | setup/self-test |
| 8bfd8a5f | 2026-12-20T23:01:38 | C | 300 | 0.00028951 | 3.47412 | session idle | experimental session |
| 4adcee15 | 2026-12-22T02:00:47 | C | 300.001 | 0.000342708 | 4.11248 | session idle | experimental session |
| 7d00d20d | 2026-12-23T01:00:51 | C | 300.001 | 0.000396438 | 4.75724 | session idle | experimental session |

## Notes

- Current log row count: **900**. The task message referred to 796 rows; this checked-in file contains 900 rows.
- Block C generation-job expectations are 9 in `C`, 9 in `C-resume`, and 36 in `C-timed`, corresponding to 9 setups and four timed repeats.
- Session detection uses the latest preceding idle row in timestamp order. Review session boundaries if the logging process uses a different session convention.
