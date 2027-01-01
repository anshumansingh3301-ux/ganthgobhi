# Hybrid architecture | Phase 3

## Execution paths

- main.py options 19 and 20 call src/recommendation/simulator.py. Each session owns a fresh Hybrid fitted on the full demo history. Exit discards changes. Option 21 reads the stored chronological benchmark.
- src/recommendation/hybrid.py supplies Settings, Hybrid, valid_weights, scale, adaptive, reciprocal and select. The five instance methods are get_hybrid_recommendations(user_id, top_n=10), get_hybrid_scores(user_id), explain_hybrid_recommendation(user_id, video_id), update_model_weights(weights) and compare_recommendation_models(user_id).
- src/evaluation/phase3.py loads the original synthetic CSVs and Phase 2 validation settings, fits the individual models from scratch at each boundary, writes config/hybrid_weights.json, then evaluates frozen configurations. The full-history ALS file never enters the benchmark.
- src/evaluation/phase3_charts.py recreates all ten figures and the deterministic U0001 example. Tests live in tests/test_phase3.py.

## Candidate generation

Start with videos uploaded strictly before prediction time. Remove all seen videos, including skips, dislikes and any session items. Query TF-IDF cosine, item and user KNN vote totals, ALS dot products and Phase 1 positive engagement popularity. These raw signals precede the standalone recommenders' backfills and TF-IDF diversity caps. Keep the top positive finite scores up to the per-model pool size. Merge by unique catalogue index. Resolve ties by stable index order. A small pool can return fewer than requested if eligible candidates run out.

The cache exists only inside one validation call. Each user has a union of up to 100 candidates per model with raw scores and ranks. Smaller trials mask ranks above their limit before normalization. Disabled models cannot introduce candidates. If no enabled model provides any positive evidence, popularity is the explicit emergency fallback. A catalogue with no positive evidence may produce an empty list.

## Fusion and interpretation

Weights use the order content, item, user, ALS, popularity. Reject non-finite, negative and all-zero vectors. Normalize after removing unavailable sources. Each contribution is the product of the transformed signal and the applied weight.

- Weighted fusion scales each source's retained scores to [0, 1] using its own min and max. Missing ranks contribute zero. A constant positive column contributes one at each retained position. Negative model predictions are removed before candidate selection.
- Weighted reciprocal rank fusion uses 61/(60 + rank) at one-based ranks. Missing ranks contribute zero. The numerator keeps the highest possible value at one.
- Adaptive fusion scales weights by observed history and renormalizes. Below five training interactions for an item, double its content weight and renormalize again. This helps only when the item enters the candidate union.

| Distinct history | Content | Item | User | ALS | Popularity |
|---|---:|---:|---:|---:|---:|
| 0 | 1 | 0 | 0 | 0 | 1 |
| 1–7 | 2 | .2 | .2 | .1 | 3 |
| 8–29 | 1.6 | .7 | .7 | .5 | 1.5 |
| 30–44 | 1 | 1 | 1 | 1 | 1 |
| 45+ | .8 | 1.3 | 1.2 | 1.4 | .6 |

These are multipliers on the chosen base weights. The selected cut points are 8, 30 and 45. NEW can specify one category for a content centroid. Without that hint NEW begins with popularity. Unrecognized IDs raise an error.

Discovery blends the base score with 45% upload-date percentile, 35% inverse interaction count using 1/(1+count), and 20% seeded random noise. A zero exploration control bypasses this step. Greedy maximal marginal relevance then uses (1 − d) × blended score − d × maximum redundancy with already chosen videos. Pairwise redundancy gives 0.6 for a category match and 0.4 for a creator match. The base rank is preserved. A final score is the sum of the five contributions plus exploration and MMR deltas. Scores can be negative and have no probability interpretation.

## Evaluation protocol

Fit through June 2025, validate July–September, and refit through September for the October–December test. All dates are UTC. Compare on unseen items available at the boundary. A positive requires at least 75% completion, like or share, without skip or dislike. Only users with at least one eligible positive enter the average. All baselines reuse the Phase 2 policies.

The staged validation search tries three weight vectors, pools of 25 and 100 and three adaptive threshold triples. It evaluates 30 initial settings then six combinations of diversity (.04, .14, .30) and exploration (0, .12) around the best fusion. Select the highest mean NDCG@10 among these 36 trials. Fixed is the requested default reference with pool 50. Adaptive, optimized and the unreranked control coincide on this run. The diversity comparison measures the joint effect of exploration and MMR.

Precision and recall average per-user hit fractions. Binary NDCG discounts by log2(rank + 1). Hit rate is the fraction of users with at least one hit. Coverage uses the eligible catalogue denominator. Diversity counts unequal categories or creators among 45 top-ten pairs. Novelty averages −log2((training item views + 1)/(training events + catalogue size)) in bits.

Each paired interval resamples users with replacement 3,000 times using seed 7445, then takes 2.5% and 97.5% quantiles of the mean paired differences. It conditions on this dataset and these fitted models. No adjustment for multiple comparisons. Timings measure uncached serial ranking to IDs, including existing model-specific conversions. Process RSS is a snapshot with all five models resident, not isolated per-model memory. Peak working set includes bootstrap and scenario work.

For the stress test, 200 seeded test users retain zero or their latest three training events. All models are refitted on that reduced training set. Other users retain normal training histories. Ground truth stays fixed. This approximates hidden history and does not measure real onboarding. High overlap between content templates and simulated preferences, prior inspection of the same benchmark and a single time split limit generalization.

## Live session rules

Feedback excludes the video immediately and updates the normalized content query by adding 0.65 times its TF-IDF vector times a signed signal. Watch uses completion fraction, like adds 1, skip uses −0.5, dislike −2 and hide −3. Percent edits retain the previous action. The last event per session video replaces its prior value. Effective history can change tiers. KNN graphs, collaborative votes, ALS factors and popularity stay frozen until a separate training run. No session data enters that run automatically. Export writes a timestamped report with settings, actions and both lists. Never load untrusted joblib files.
