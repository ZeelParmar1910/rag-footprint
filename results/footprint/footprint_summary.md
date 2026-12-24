# RAG Footprint Analysis - First Version

## Executive summary

This analysis separates one-time indexing energy from repeated
query energy. CPU energy is measured at the processor package;
RAM energy is estimated using the protocol's fixed 10 W assumption.

The Block B results show that bge-large has the highest median
CPU indexing energy among the four embedding models, while
MiniLM has the lowest.

In Block C, generation accounts for substantially more energy
than retrieval in the measured query configurations. Increasing
top-k for bge-small is associated with higher generation energy
per question.

The no-retrieval baseline has a lower measured query energy,
but quality must be considered before making a system choice.

## Measurement method

- CPU energy is measured using processor package energy readings.
- RAM energy is estimated as 10 W multiplied by stage runtime.
- CPU and RAM energy are reported separately.
- Combined CPU + RAM energy is an explicitly labelled estimate.
- CO2 uses 344 g/kWh (2025) as the primary factor.
- 353 g/kWh (2024) is included as a sensitivity comparison.
- CO2 values are estimates, not direct emissions measurements.
- Indexing uses the Block A and Block B index stages.
- Query comparisons use four official Block C timed repeats.
- Pilot, setup and quality-only runs are excluded.
- Model loading is not included in the indexing-stage totals.

## Indexing cost

Block A varies chunk size and overlap using bge-small.
Block B compares embedding models using the same chunk setup.
These are separate experiments and should be interpreted separately.

| block   | embed_model   |   chunk_size |   overlap |   n_repeats |   duration_s_median |   duration_s_min |   duration_s_max |   cpu_wh_median |   cpu_wh_min |   cpu_wh_max |   ram_wh_median |   ram_wh_min |   ram_wh_max |   cpu_ram_wh_median |   cpu_ram_wh_min |   cpu_ram_wh_max |   cpu_ram_co2_2025_g_median |   cpu_ram_co2_2025_g_min |   cpu_ram_co2_2025_g_max |   cpu_ram_co2_2024_g_median |   cpu_ram_co2_2024_g_min |   cpu_ram_co2_2024_g_max |
|:--------|:--------------|-------------:|----------:|------------:|--------------------:|-----------------:|-----------------:|----------------:|-------------:|-------------:|----------------:|-------------:|-------------:|--------------------:|-----------------:|-----------------:|----------------------------:|-------------------------:|-------------------------:|----------------------------:|-------------------------:|-------------------------:|
| A       | bge-small     |          128 |       0   |          10 |             96.979  |           91.364 |          119.202 |        0.434886 |     0.431021 |     0.438304 |       0.269386  |    0.253789  |     0.331117 |            0.703732 |         0.689115 |         0.768678 |                    0.242084 |                0.237056  |                0.264425  |                   0.248417  |                0.243258  |                0.271343  |
| A       | bge-small     |          128 |       0.1 |          10 |            134.132  |          102.658 |          150.847 |        0.487441 |     0.476111 |     0.498994 |       0.372589  |    0.285161  |     0.419019 |            0.862004 |         0.761272 |         0.917299 |                    0.296529 |                0.261878  |                0.315551  |                   0.304287  |                0.268729  |                0.323807  |
| A       | bge-small     |          128 |       0.2 |          10 |            126.591  |          114.537 |          153.203 |        0.538207 |     0.522041 |     0.551071 |       0.351642  |    0.318158  |     0.425564 |            0.879085 |         0.855001 |         0.976634 |                    0.302405 |                0.29412   |                0.335962  |                   0.310317  |                0.301815  |                0.344752  |
| A       | bge-small     |          256 |       0   |          10 |            121.308  |          103.784 |          138.304 |        0.487987 |     0.484468 |     0.518376 |       0.336968  |    0.288289  |     0.384178 |            0.84033  |         0.773263 |         0.873943 |                    0.289073 |                0.266002  |                0.300636  |                   0.296636  |                0.272962  |                0.308502  |
| A       | bge-small     |          256 |       0.1 |          10 |            139.776  |          115.769 |          150.015 |        0.539386 |     0.538116 |     0.55009  |       0.388267  |    0.321581  |     0.416708 |            0.927885 |         0.860297 |         0.966798 |                    0.319192 |                0.295942  |                0.332578  |                   0.327543  |                0.303685  |                0.34128   |
| A       | bge-small     |          256 |       0.2 |          10 |            131.674  |          129.761 |          171.95  |        0.603235 |     0.592236 |     0.610184 |       0.365762  |    0.360447  |     0.477639 |            0.967605 |         0.960501 |         1.08782  |                    0.332856 |                0.330412  |                0.374211  |                   0.341565  |                0.339057  |                0.384001  |
| A       | bge-small     |          512 |       0   |          10 |            115.922  |          113.694 |          149.964 |        0.533567 |     0.527338 |     0.548207 |       0.322007  |    0.315817  |     0.416567 |            0.854553 |         0.848571 |         0.944446 |                    0.293966 |                0.291909  |                0.324889  |                   0.301657  |                0.299546  |                0.333389  |
| A       | bge-small     |          512 |       0.1 |          10 |            154.332  |          127.039 |          181.547 |        0.591103 |     0.580331 |     0.603904 |       0.428699  |    0.352886  |     0.504297 |            1.0116   |         0.94511  |         1.1027   |                    0.34799  |                0.325118  |                0.37933   |                   0.357094  |                0.333624  |                0.389254  |
| A       | bge-small     |          512 |       0.2 |          10 |            160.159  |          140.243 |          190.455 |        0.654998 |     0.64444  |     0.661611 |       0.444886  |    0.389564  |     0.529042 |            1.09419  |         1.04745  |         1.18699  |                    0.376402 |                0.360323  |                0.408326  |                   0.38625   |                0.36975   |                0.419008  |
| A       | bge-small     |         1024 |       0   |          10 |             60.2535 |           57.808 |           74.537 |        0.280336 |     0.271197 |     0.293869 |       0.167371  |    0.160578  |     0.207047 |            0.452133 |         0.441013 |         0.487284 |                    0.155534 |                0.151709  |                0.167626  |                   0.159603  |                0.155678  |                0.172011  |
| A       | bge-small     |         1024 |       0.1 |          10 |             78.065  |           62.883 |           85.305 |        0.297978 |     0.29334  |     0.30504  |       0.216847  |    0.174675  |     0.236958 |            0.513377 |         0.479715 |         0.536484 |                    0.176602 |                0.165022  |                0.18455   |                   0.181222  |                0.16934   |                0.189379  |
| A       | bge-small     |         1024 |       0.2 |          10 |             85.943  |           70.304 |          100.394 |        0.329856 |     0.323218 |     0.33902  |       0.238731  |    0.195289  |     0.278872 |            0.56464  |         0.528726 |         0.613365 |                    0.194236 |                0.181882  |                0.210998  |                   0.199318  |                0.18664   |                0.216518  |
| B       | bge-base      |          512 |       0.1 |          10 |            539.303  |          455.883 |          582.358 |        1.81866  |     1.77932  |     1.87466  |       1.49806   |    1.26634   |     1.61766  |            3.31764  |         3.04566  |         3.46876  |                    1.14127  |                1.04771   |                1.19325   |                   1.17113   |                1.07512   |                1.22447   |
| B       | bge-large     |          512 |       0.1 |          10 |           1924.05   |         1822.6   |         2078.11  |        6.37824  |     6.28528  |     6.51349  |       5.34457   |    5.06277   |     5.77254  |           11.7228   |        11.3583   |        12.286    |                    4.03265  |                3.90727   |                4.2264    |                   4.13815   |                4.00949   |                4.33697   |
| B       | bge-small     |          512 |       0.1 |          10 |            168.556  |          127.892 |          171.104 |        0.587113 |     0.58503  |     0.591539 |       0.468213  |    0.355256  |     0.475289 |            1.05533  |         0.946795 |         1.06681  |                    0.363032 |                0.325697  |                0.366983  |                   0.37253   |                0.334219  |                0.376584  |
| B       | minilm        |          512 |       0.1 |          10 |             35.0565 |           30.593 |           38.329 |        0.134967 |     0.133483 |     0.138886 |       0.0973792 |    0.0849806 |     0.106469 |            0.232849 |         0.219298 |         0.245355 |                    0.0801   |                0.0754386 |                0.0844021 |                   0.0821956 |                0.0774123 |                0.0866103 |

## Query cost by stage

The following table separates retrieval and generation.
Energy is normalised per question within each timed repeat.

| embed_model   |   top_k | stage    |   n_repeats |   duration_s_median |   duration_s_min |   duration_s_max |   cpu_wh_per_question_median |   cpu_wh_per_question_min |   cpu_wh_per_question_max |   ram_wh_per_question_median |   ram_wh_per_question_min |   ram_wh_per_question_max |   cpu_ram_wh_per_question_median |   cpu_ram_wh_per_question_min |   cpu_ram_wh_per_question_max |   cpu_ram_co2_2025_g_per_question_median |   cpu_ram_co2_2025_g_per_question_min |   cpu_ram_co2_2025_g_per_question_max |   cpu_ram_co2_2024_g_per_question_median |   cpu_ram_co2_2024_g_per_question_min |   cpu_ram_co2_2024_g_per_question_max |
|:--------------|--------:|:---------|------------:|--------------------:|-----------------:|-----------------:|-----------------------------:|--------------------------:|--------------------------:|-----------------------------:|--------------------------:|--------------------------:|---------------------------------:|------------------------------:|------------------------------:|-----------------------------------------:|--------------------------------------:|--------------------------------------:|-----------------------------------------:|--------------------------------------:|--------------------------------------:|
| bge-base      |       4 | generate |           4 |           1072.38   |         1018.82  |         1128.72  |                  0.171739    |               0.170048    |               0.173335    |                  0.148942    |               0.141502    |               0.156767    |                      0.320839    |                   0.31155     |                   0.329787    |                              0.110368    |                           0.107173    |                           0.113447    |                              0.113256    |                           0.109977    |                           0.116415    |
| bge-base      |       4 | retrieve |           4 |              1.0205 |            1.003 |            1.133 |                  0.000225889 |               0.000219786 |               0.000227269 |                  0.000141736 |               0.000139306 |               0.000157361 |                      0.00036617  |                   0.000363258 |                   0.000383375 |                              0.000125962 |                           0.000124961 |                           0.000131881 |                              0.000129258 |                           0.00012823  |                           0.000135331 |
| bge-large     |       4 | generate |           4 |            976.99   |          940.121 |         1115.71  |                  0.169177    |               0.166217    |               0.172719    |                  0.135693    |               0.130572    |               0.154959    |                      0.30418     |                   0.298168    |                   0.327678    |                              0.104638    |                           0.10257     |                           0.112721    |                              0.107376    |                           0.105253    |                           0.11567     |
| bge-large     |       4 | retrieve |           4 |              3.3445 |            2.829 |            4     |                  0.000746374 |               0.00071056  |               0.000755898 |                  0.000464514 |               0.000392917 |               0.000555556 |                      0.00121929  |                   0.00110348  |                   0.00129466  |                              0.000419434 |                           0.000379596 |                           0.000445363 |                              0.000430408 |                           0.000389527 |                           0.000457015 |
| bge-small     |       1 | generate |           4 |            307.588  |          294.39  |          373.279 |                  0.0559192   |               0.0550107   |               0.0578639   |                  0.0427206   |               0.0408875   |               0.0518443   |                      0.0985783   |                   0.0960209   |                   0.109708    |                              0.0339109   |                           0.0330312   |                           0.0377396   |                              0.0347982   |                           0.0338954   |                           0.038727    |
| bge-small     |       1 | retrieve |           4 |              0.4085 |            0.389 |            0.468 |                  0.000116862 |               0.000105972 |               0.000121482 |                  5.67361e-05 |               5.40278e-05 |               6.5e-05     |                      0.000171376 |                   0.000170972 |                   0.000179955 |                              5.89533e-05 |                           5.88145e-05 |                           6.19044e-05 |                              6.04957e-05 |                           6.03532e-05 |                           6.3524e-05  |
| bge-small     |       3 | generate |           4 |            805.706  |          745.047 |          890.535 |                  0.132242    |               0.130587    |               0.135777    |                  0.111904    |               0.103479    |               0.123685    |                      0.244146    |                   0.234066    |                   0.259462    |                              0.0839861   |                           0.0805186   |                           0.089255    |                              0.0861835   |                           0.0826252   |                           0.0915902   |
| bge-small     |       3 | retrieve |           4 |              0.422  |            0.407 |            0.528 |                  0.000113143 |               0.000109202 |               0.00011653  |                  5.86111e-05 |               5.65278e-05 |               7.33333e-05 |                      0.000170851 |                   0.000167535 |                   0.000189864 |                              5.87728e-05 |                           5.76321e-05 |                           6.53131e-05 |                              6.03104e-05 |                           5.91399e-05 |                           6.70219e-05 |
| bge-small     |       4 | generate |           4 |            985.581  |          822.221 |         1111.64  |                  0.16501     |               0.16333     |               0.169945    |                  0.136886    |               0.114197    |               0.154395    |                      0.301896    |                   0.277527    |                   0.32434     |                              0.103852    |                           0.0954695   |                           0.111573    |                              0.106569    |                           0.0979672   |                           0.114492    |
| bge-small     |       4 | retrieve |           4 |              0.4395 |            0.404 |            0.469 |                  0.000111702 |               0.000106309 |               0.0001213   |                  6.10417e-05 |               5.61111e-05 |               6.51389e-05 |                      0.000174429 |                   0.000167125 |                   0.000178362 |                              6.00037e-05 |                           5.74911e-05 |                           6.13566e-05 |                              6.15736e-05 |                           5.89952e-05 |                           6.29618e-05 |
| bge-small     |       5 | generate |           4 |           1168.12   |         1072.35  |         1352.27  |                  0.205098    |               0.202536    |               0.209425    |                  0.162238    |               0.148937    |               0.187815    |                      0.36672     |                   0.352705    |                   0.39724     |                              0.126152    |                           0.121331    |                           0.136651    |                              0.129452    |                           0.124505    |                           0.140226    |
| bge-small     |       5 | retrieve |           4 |              0.4125 |            0.367 |            0.488 |                  0.000122225 |               0.000105915 |               0.000124814 |                  5.72917e-05 |               5.09722e-05 |               6.77778e-05 |                      0.000175689 |                   0.000167304 |                   0.000189829 |                              6.04371e-05 |                           5.75524e-05 |                           6.53013e-05 |                              6.20183e-05 |                           5.90581e-05 |                           6.70098e-05 |
| bge-small     |      10 | generate |           4 |           2542.28   |         2128.26  |         2920.5   |                  0.421123    |               0.411237    |               0.439148    |                  0.353095    |               0.295591    |               0.405625    |                      0.774218    |                   0.706828    |                   0.844773    |                              0.266331    |                           0.243149    |                           0.290602    |                              0.273299    |                           0.24951     |                           0.298205    |
| bge-small     |      10 | retrieve |           4 |              0.443  |            0.394 |            0.802 |                  0.000116724 |               0.000106166 |               0.000147337 |                  6.15278e-05 |               5.47222e-05 |               0.000111389 |                      0.000175265 |                   0.000166861 |                   0.000258726 |                              6.02912e-05 |                           5.74001e-05 |                           8.90017e-05 |                              6.18686e-05 |                           5.89018e-05 |                           9.13302e-05 |
| minilm        |       4 | generate |           4 |           1019.98   |          991.158 |         1096.55  |                  0.168727    |               0.167476    |               0.170284    |                  0.141664    |               0.137661    |               0.152299    |                      0.310391    |                   0.305137    |                   0.322583    |                              0.106775    |                           0.104967    |                           0.110969    |                              0.109568    |                           0.107713    |                           0.113872    |
| minilm        |       4 | retrieve |           4 |              0.2135 |            0.206 |            0.227 |                  6.49692e-05 |               5.87871e-05 |               6.60833e-05 |                  2.96528e-05 |               2.86111e-05 |               3.15278e-05 |                      9.37192e-05 |                   9.03148e-05 |                   9.65e-05    |                              3.22394e-05 |                           3.10683e-05 |                           3.3196e-05  |                              3.30829e-05 |                           3.18811e-05 |                           3.40645e-05 |
| none          |       0 | generate |           4 |             98.3045 |           85.981 |          100.542 |                  0.0173554   |               0.0171254   |               0.0177068   |                  0.0136534   |               0.0119418   |               0.0139642   |                      0.0310657   |                   0.0290672   |                   0.031557    |                              0.0106866   |                           0.00999913  |                           0.0108556   |                              0.0109662   |                           0.0102607   |                           0.0111396   |

## Combined retrieval and generation cost per question

For each setup and repeat, retrieval and generation costs are
added before calculating the median across repeats. The no-retrieval
baseline includes generation only.

| embed_model   |   top_k |   n_repeats |   cpu_wh_per_question_median |   cpu_wh_per_question_min |   cpu_wh_per_question_max |   ram_wh_per_question_median |   ram_wh_per_question_min |   ram_wh_per_question_max |   cpu_ram_wh_per_question_median |   cpu_ram_wh_per_question_min |   cpu_ram_wh_per_question_max |   cpu_ram_co2_2025_g_per_question_median |   cpu_ram_co2_2025_g_per_question_min |   cpu_ram_co2_2025_g_per_question_max |   cpu_ram_co2_2024_g_per_question_median |   cpu_ram_co2_2024_g_per_question_min |   cpu_ram_co2_2024_g_per_question_max |
|:--------------|--------:|------------:|-----------------------------:|--------------------------:|--------------------------:|-----------------------------:|--------------------------:|--------------------------:|---------------------------------:|------------------------------:|------------------------------:|-----------------------------------------:|--------------------------------------:|--------------------------------------:|-----------------------------------------:|--------------------------------------:|--------------------------------------:|
| bge-base      |       4 |           4 |                    0.171962  |                 0.170275  |                 0.173561  |                    0.149091  |                 0.141642  |                 0.15691   |                        0.321213  |                     0.311917  |                      0.33015  |                                0.110497  |                            0.107299   |                             0.113572  |                                0.113388  |                             0.110107  |                             0.116543  |
| bge-large     |       4 |           4 |                    0.169931  |                 0.166927  |                 0.173458  |                    0.136127  |                 0.131027  |                 0.155515  |                        0.305399  |                     0.299272  |                      0.328973 |                                0.105057  |                            0.10295    |                             0.113167  |                                0.107806  |                             0.105643  |                             0.116127  |
| bge-small     |       1 |           4 |                    0.0560386 |                 0.055127  |                 0.0579699 |                    0.0427773 |                 0.0409415 |                 0.0519093 |                        0.098754  |                     0.0961923 |                      0.109879 |                                0.0339714 |                            0.0330901  |                             0.0377984 |                                0.0348602 |                             0.0339559 |                             0.0387874 |
| bge-small     |       3 |           4 |                    0.132352  |                 0.130702  |                 0.135893  |                    0.111961  |                 0.103538  |                 0.123759  |                        0.244313  |                     0.23424   |                      0.259652 |                                0.0840438 |                            0.0805785  |                             0.0893204 |                                0.0862426 |                             0.0826867 |                             0.0916572 |
| bge-small     |       4 |           4 |                    0.165121  |                 0.163451  |                 0.170051  |                    0.136947  |                 0.114253  |                 0.15446   |                        0.302069  |                     0.277705  |                      0.324512 |                                0.103912  |                            0.0955305  |                             0.111632  |                                0.10663   |                             0.0980298 |                             0.114553  |
| bge-small     |       5 |           4 |                    0.205221  |                 0.202658  |                 0.209531  |                    0.162299  |                 0.148988  |                 0.187876  |                        0.366902  |                     0.352881  |                      0.397408 |                                0.126214  |                            0.121391   |                             0.136708  |                                0.129517  |                             0.124567  |                             0.140285  |
| bge-small     |      10 |           4 |                    0.421232  |                 0.411357  |                 0.439295  |                    0.353157  |                 0.295646  |                 0.405736  |                        0.774389  |                     0.707003  |                      0.845031 |                                0.26639   |                            0.243209   |                             0.290691  |                                0.273359  |                             0.249572  |                             0.298296  |
| minilm        |       4 |           4 |                    0.168792  |                 0.167542  |                 0.170343  |                    0.141693  |                 0.13769   |                 0.152331  |                        0.310486  |                     0.305232  |                      0.322674 |                                0.106807  |                            0.105      |                             0.111     |                                0.109601  |                             0.107747  |                             0.113904  |
| none          |       0 |           4 |                    0.0173554 |                 0.0171254 |                 0.0177068 |                    0.0136534 |                 0.0119418 |                 0.0139642 |                        0.0310657 |                     0.0290672 |                      0.031557 |                                0.0106866 |                            0.00999913 |                             0.0108556 |                                0.0109662 |                             0.0102607 |                             0.0111396 |

## One-time indexing versus repeated query cost

This comparison matches each Block B embedding model with its
Block C top-k=4 query configuration. The break-even value is the
index-build energy divided by median query energy per question.
It is an approximate energy comparison, not a quality or cost
break-even result. Model loading is excluded.

| embed_model   |   index_cpu_ram_wh_per_build |   index_co2_2025_g_per_build |   query_cpu_ram_wh_per_question |   query_co2_2025_g_per_question |   approx_break_even_questions |
|:--------------|-----------------------------:|-----------------------------:|--------------------------------:|--------------------------------:|------------------------------:|
| bge-base      |                     3.31764  |                     1.14127  |                        0.321213 |                        0.110497 |                      10.3285  |
| bge-large     |                    11.7228   |                     4.03265  |                        0.305399 |                        0.105057 |                      38.3852  |
| bge-small     |                     1.05533  |                     0.363032 |                        0.302069 |                        0.103912 |                       3.49366 |
| minilm        |                     0.232849 |                     0.0801   |                        0.310486 |                        0.106807 |                       0.74995 |

## Interpretation

- Block B bge-large has the highest median CPU indexing energy.
- MiniLM has the lowest median CPU indexing energy in Block B.
- In Block C, generation energy is much larger than retrieval
  energy for the measured configurations.
- For bge-small, generation energy per question increases as
  top-k increases from 1 to 10.
- The no-retrieval baseline has lower query energy, but its
  answer quality must be considered separately.
- Indexing is a one-time corpus preparation cost, whereas query
  energy is incurred repeatedly as questions are processed.

## Limitations

- CPU energy measures processor-package energy, not whole-laptop
  energy consumption.
- RAM energy is a fixed 10 W estimate, not a direct measurement.
- Screen, storage, fans, charger losses and network are excluded.
- GPU energy is not included in this CPU + RAM comparison.
- The CO2 figures depend on the assumed German grid factor.
- Block A had session variation; the protocol records a session
  that was approximately 25-30% slower.
- Block C timed repeats use the same 20-question sample.
- Resumed full-pass runs are separate sessions, not uninterrupted
  timed runs.
- The indexing and query comparisons come from different blocks
  and experimental stages.
- Results describe this machine, software and experimental setup.
- Final figures should be rerun after the dataset is frozen.

## Generated files

- `indexing_summary.csv`
- `query_summary.csv`
- `combined_query_summary.csv`
- `index_vs_query_comparison.csv`
- `query_energy_per_question.png`
- `footprint_summary.md`

This is a first analysis version and requires final validation
against the frozen dataset and protocol before submission.