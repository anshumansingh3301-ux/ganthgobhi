# GanthGobhi • offline model evaluation

These are archived experiments. The RC audit recomputed six means per Phase 6 row from 4,400 user-model records. No retraining is implied. The local generator supplies 5,000 catalogue items, 1,000 user profiles and 50,000 interactions. Separate continuations contain 14,000 and 14,000 rows. No YouTube or Instagram behaviour was used to fit this benchmark. Generated affinities may favour models with similar features.

## How to read the tables

P10 counts relevant hits divided by ten. R10 divides hits by eligible positives. NDCG10 discounts later hits against the ideal list. HR10 is the fraction of eligible queries with a hit. Coverage is the catalogue fraction reached. Category diversity measures the fraction of unlike-category pairs. Latency is archived mean local scoring time in milliseconds. Retrieval, request overhead and cold loading differ across experiments. Each table has a distinct denominator.

## Phase 6 • 400 synthetic users, April through June 2026

Implicit labels group positives, observations, unknowns and negatives. Skips and dislikes exclude an item from the positive set. Likes, shares or 75% viewing qualify. Training features use pre-cutoff history in July and October 2025 snapshots. Each subsequent quarter supplies labels. Up to 40 unknowns per query complement observed candidates. LambdaMART fits 88,805 query-item examples. Validation on 200 users in January–March compared 30 and 70 trees and pools of 50, 100, 200 and 500. The locked selection used 30 trees and a 200-item pool setting. A separate 400-user slice from the seeded permutation was evaluated against a new continuation after configuration lock. Existing users can have earlier training history.

Retrieval combines content, neighbourhood, factor and semantic signals. Candidate recall averaged 0.43888. A ranker cannot recover a relevant item absent from its candidates. The optimized hybrid remains the serving default. Learned ranking had higher point NDCG and lower coverage. Paired learned minus optimized NDCG was +0.00389, with the archived 95% bootstrap interval from −0.00890 to +0.01688. Zero is plausible. A rollout decision needs independent traffic, exposure logs and a prespecified test.

![NDCG and coverage](benchmark.svg)

|Model|P10|R10|NDCG10|HR10|Coverage|Cat. diversity|Mean ms|
|---|---:|---:|---:|---:|---:|---:|---:|
|rrf|0.05950|0.08113|0.07075|0.47000|0.50280|0.00000|6.19601|
|optimized|0.06425|0.09038|0.07927|0.48500|0.43720|0.00561|6.19575|
|semantic|0.06575|0.09153|0.07821|0.48750|0.51400|0.00506|6.19565|
|behaviour|0.06375|0.08973|0.07853|0.48250|0.43600|0.00472|21.62539|
|logistic|0.06225|0.08668|0.07749|0.49250|0.44480|0.00000|7.98441|
|learned|0.06675|0.09204|0.08317|0.50000|0.33780|0.00000|7.57367|
|adaptive|0.06650|0.09154|0.08230|0.49750|0.34080|0.00344|7.51881|
|balanced|0.06550|0.09175|0.08272|0.49750|0.36820|0.04528|7.81659|
|discovery|0.05475|0.07725|0.07499|0.42500|0.40020|0.05672|7.77605|
|trending|0.06575|0.09307|0.08102|0.49000|0.33380|0.00450|7.53220|
|session|0.06325|0.08706|0.07801|0.47500|0.34980|0.04083|7.50820|

### 95% user bootstrap ranges for Phase 6 NDCG10

- adaptive 0.07187 to 0.09333
- balanced 0.07269 to 0.09381
- behaviour 0.06819 to 0.08848
- category 0.07049 to 0.09204
- creator 0.07598 to 0.09728
- discovery 0.06500 to 0.08553
- explore 0.07112 to 0.09223
- learned 0.07232 to 0.09434
- logistic 0.06843 to 0.08733
- mmr 0.06627 to 0.08740
- optimized 0.06925 to 0.08986
- repeat 0.06063 to 0.08170
- rrf 0.06210 to 0.08035
- semantic 0.06827 to 0.08832
- semantic_mmr 0.07124 to 0.09213
- session 0.06784 to 0.08859
- trending 0.07093 to 0.09163

## Phase 3 • 1,000 users, historical test

July–September validation precedes the October cutoff. Content is TF-IDF, user and item are KNN, ALS learns implicit factors, RRF combines ranks. Adaptive and diverse represent hybrid and reranking policies.

|Model|P10|R10|NDCG10|HR10|Coverage|Cat. diversity|Mean ms|
|---|---:|---:|---:|---:|---:|---:|---:|
|popularity|0.00180|0.00295|0.00245|0.01800|0.00260|0.71813|0.03778|
|content|0.02630|0.04097|0.04638|0.24300|0.78300|0.46920|1.63174|
|user|0.03060|0.04734|0.04419|0.25500|0.61100|0.10758|0.27944|
|item|0.03150|0.04787|0.04296|0.27000|0.68320|0.13411|0.28960|
|als|0.02640|0.04146|0.03624|0.22200|0.51040|0.14804|0.27384|
|fixed|0.05520|0.08470|0.07319|0.43300|0.70680|0.01458|1.82298|
|rrf|0.05750|0.08987|0.07761|0.44900|0.81820|0.00067|1.69512|
|adaptive|0.05490|0.08478|0.07391|0.43500|0.66660|0.00958|1.91839|
|optimized|0.05490|0.08478|0.07391|0.43500|0.66660|0.00958|1.98373|
|diverse|0.05430|0.08386|0.07272|0.43000|0.66460|0.01309|2.21678|
|unreranked|0.05490|0.08478|0.07391|0.43500|0.66660|0.00958|1.87739|

## Phase 4 • fresh semantic continuation

English and multilingual MiniLM retrieval were evaluated separately. The locked English representation uses full metadata. Only the fresh continuation is shown here. Six-signal configurations include semantic hybrid weights.

|Model|P10|R10|NDCG10|HR10|Coverage|Cat. diversity|Mean ms|
|---|---:|---:|---:|---:|---:|---:|---:|
|content|0.03020|0.04250|0.05112|0.27300|0.75800|0.46836|1.61219|
|item|0.04330|0.06091|0.05523|0.35400|0.60660|0.06556|0.23752|
|optimized|0.05950|0.08410|0.07275|0.46700|0.62740|0.01096|1.86338|
|rrf|0.06790|0.09623|0.08334|0.52700|0.78220|0.00020|1.74119|
|semantic|0.06240|0.08714|0.07578|0.48100|0.73900|0.00629|0.62317|
|six_weighted|0.06550|0.09277|0.07818|0.50000|0.73200|0.00207|2.98671|
|six_adaptive|0.06070|0.08536|0.07298|0.47500|0.78140|0.00976|2.90320|
|six_rrf|0.06500|0.09131|0.07851|0.50700|0.76940|0.00229|2.87294|
|initial|0.06540|0.09240|0.07827|0.50000|0.67900|0.00213|2.98760|
|balanced|0.05610|0.07927|0.06873|0.44400|0.76740|0.02407|3.57203|
|high_diversity|0.05060|0.07089|0.06215|0.41100|0.74720|0.03864|3.53632|
|new_content|0.05540|0.07768|0.06800|0.44300|0.75520|0.03158|3.45120|

## Phase 5 • session replay

100 users, 1,400 sequential requests and 745 positives. Feedback arrives after scoring each prefix. Session, decay and dynamic profiles should be compared within this replay.

|Model|P10|R10|NDCG10|HR10|Coverage|Cat. diversity|Mean ms|
|---|---:|---:|---:|---:|---:|---:|---:|
|optimized|0.00765|0.07651|0.03442|0.07651|0.17780|0.01311|0.51164|
|rrf|0.00953|0.09530|0.04158|0.09530|0.18800|0.00000|0.23024|
|semantic|0.00913|0.09128|0.04075|0.09128|0.18680|0.01444|0.24423|
|session|0.00792|0.07919|0.03501|0.07919|0.20500|0.01419|4.57563|
|decay|0.00779|0.07785|0.03461|0.07785|0.21760|0.02997|4.33473|
|dynamic|0.00779|0.07785|0.03461|0.07785|0.21100|0.01708|4.23476|
|balanced|0.00309|0.03087|0.01777|0.03087|0.33560|0.21857|4.59727|

## MovieLens 100K • independent rating prediction

The historical regularized bias run used 79,999 training and 20,001 testing ratings from 943 users and 1,682 movies. MAE 0.83712 and RMSE 1.03662 measure rating error. Do not compare with top-ten ranking or interpret as platform accuracy. Raw MovieLens data is excluded.

Evidence files in reports include phase_3_evaluation.csv, phase_4_evaluation.csv, phase_5_evaluation.csv, phase_5_movielens.json, phase_6_evaluation.csv, phase_6_user_metrics.csv, phase_6_intervals.csv and phase_6_vs_optimized.csv.