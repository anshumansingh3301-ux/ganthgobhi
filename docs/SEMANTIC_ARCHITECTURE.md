# Semantic retrieval and six-signal ranking

## Data flow

1. src/recommendation/model_files.py retrieves pinned Hugging Face model assets. src/recommendation/embeddings.py caches normalized float32 rows in .semantic_cache using content hashes and model metadata. No training events are needed for these static video features.
2. src/recommendation/semantic.py exposes semantic_search, get_semantically_similar_videos, get_video_embedding, build_user_embedding, get_semantic_recommendations and explain_semantic_recommendation on Semantic. Keyword is a TF-IDF search comparator. Both catalogue search modes use full metadata. Recommender metadata and model selection are independent of the multilingual search mode.
3. src/recommendation/neural_fusion.py wraps an unchanged Phase 3 Hybrid. Six configures weights, pool, fusion strategy, relevance floor, cap, repetition penalty, discovery bonus and seed. SemanticConsole handles options 22–30.
4. src/evaluation/search4.py defines query labels. phase4.py performs chronological selection and evaluation. future4.py generates a separate continuation. charts4.py writes figures and examples.

## Profile and retrieval

For each event, reuse Phase 1 completion fraction + 0.5 like + 0.4 share. Skip overrides with −0.25 and dislike with −1. Decay by 2 raised to the power of negative age in days divided by 120. Normalize the positive centroid and subtract 0.25 times the normalized negative centroid. Normalize again. A zero-positive history uses popularity. Seen IDs are always excluded for personalized results. A positive historical match is a nearby positive example, not a causal attribution.

The alternative groups positive vectors by category, keeps the three highest masses and uses square-root mass when combining centroids. It blends 70% combined cosine and 30% best individual interest cosine. Separate validation trials compare both profiles, two encoders and two metadata sets. Full uses title, description, category and tags. Short uses title and tags.

A normalized 5,000 × 384 matrix uses 7.32 MiB. Search performs one matrix-vector product and a stable sort. Related videos exclude the seed. No catalogue-wide item similarity matrix is stored. Full catalogue exact search is small enough to avoid another vector index dependency.

## Fusion

For each source keep top positive unseen candidates and merge unique IDs. Normalize retained scores per source or use weighted reciprocal ranks 61/(60+rank). Missing candidates receive zero contribution. Weight vectors follow semantic, TF-IDF, item KNN, user KNN, ALS, popularity. Sources without positive candidates are removed and active weights are renormalized. For cold users the semantic signal abstains and popularity fills the list.

Adaptive multipliers for those six weights are [2,2,.2,.2,.1,3] below eight interactions, [1.4,1.6,.7,.7,.5,1.5] below 30, all ones below 45 and [.9,.8,1.3,1.2,1.4,.6] thereafter. Published settings are base weights. Per-result explanations include effective weights, contributions, their collaborative subtotal, the signed reranking adjustment and actual semantic matches.

Reranking only considers candidates passing a relative score floor or in the original top ten. The maximum redundancy term uses 55% cosine similarity, 25% category match and 20% creator match. Repeated categories and topics add count penalties of 0.12 each. The category cap relaxes when no remaining candidate can satisfy it. Exploration blends upload recency, inverse historical frequency and seeded noise (60/25/15). These are heuristic controls. They cannot recover topics absent from all source lists. A discovery preset changes only the selected experiment.

## Chronology and selection

Fit through June 2025. Validate July–September 2025. Choose the embedding by semantic-only validation NDCG@10. Compare three fusion modes, two candidate budgets (25,100) and three weight vectors. Evaluate three discovery presets around the winning semantic fusion. Keep Phase 3 alternatives in the selection. Freeze config/semantic_weights.json before generating the new events. Keep the earlier config/hybrid_weights.json intact.

Historical benchmark refits through September and tests October–December 2025. This period was inspected in previous phases. Fresh continuation refits through December 2025 and tests January–March 2026. A separate seed 409172 draws 14 distinct unseen videos for each existing simulated user using original primary, secondary and favourite topics. The simulator mirrors the original category, completion and engagement assumptions. Synthetic preference labels are used only by the generator. Training inputs never include future events. This is a new draw, not independent real-world validation or an unseen population.

The eligibility window filters upload time and prior watches. Ground truth requires completion of at least 75%, a like or a share, without skip or dislike. Average over users with eligible positives. P@K and R@K divide hits by K and available positives respectively. HR@10 indicates at least one hit. NDCG@10 discounts binary hits by log2(rank + 1). Coverage is distinct recommended items divided by available catalogue size. Diversity uses 45 within-list pairs, measuring category and creator inequality plus mean semantic cosine distance. The selected embedding also defines semantic diversity, which can favour its own geometry. Novelty uses smoothed negative log2 historical frequency.

Paired percentile intervals resample the same eligible users 2,500 times using seed 7445. They condition on fitted models and do not adjust for multiple comparisons. The additional stress test removes all or retains the latest three pre-2026 events for 200 seeded users and refits all models. It uses unchanged fresh ground truth.

Ranking latency measures serial inference with resident embeddings, excluding model download, text encoding and terminal formatting. The RSS column is process memory with shared models resident. Search CSV times exclude query encoding for neural retrieval, while the keyword path includes query vectorization. Consult the separate synchronized device benchmark for encoder timing.

## Search judgments

Five English, five Hindi and five Hinglish queries map to five existing exact topics, each covering 50 videos. Labels were defined before predictions. These are coarse proxies. Communication skills is mapped to public speaking and beginner fitness to bodyweight exercises. Human reviewers could disagree. Unmatched intents for earning online, zero-investment business, comedy gaming, horror games and budget travel in India remain visible in the JSON examples with null labels. They are excluded from precision. Zero-overlap TF-IDF returns no hit. Results cannot establish general multilingual quality.
