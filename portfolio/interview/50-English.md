# GanthGobhi • English interview practice

## 1. Why combine discovery and creator tools?

A viewer wants relevant choices while a creator needs evidence for the next upload. A shared interface serves both, with separate feedback and analytics tables.

## 2. What is a recommendation system?

It orders a feasible set of items for a context. Retrieval narrows the universe, then scoring and policy determine the visible list.

## 3. Why keep a popularity baseline?

It establishes the value of an inexpensive policy without individual history. A model should justify its additional cost and concentration effects.

## 4. How does TF-IDF help?

It upweights discriminative terms relative to corpus frequency. Sparse vectors work well for precise names but can miss paraphrases.

## 5. What does cosine similarity measure?

It is the normalized dot product. With unit vectors the dot product alone gives the score, while an empty profile needs a fallback.

## 6. How does user KNN work?

Find users with similar interaction vectors, then aggregate their signals for unseen items. Sparse overlap makes neighbours unstable.

## 7. How does item KNN differ?

It compares columns of the interaction matrix. The system aggregates neighbours of items already liked, so item similarities can be reused.

## 8. Why implicit ALS?

Viewing behaviour is abundant but explicit ratings are rare. ALS alternates user and item factor updates while confidence controls the influence of observations.

## 9. Does a missing interaction mean dislike?

An unobserved item may never have been shown. The experimental ranker separates negative evidence from unknown examples and samples the latter.

## 10. What is factor dimension trading off?

More dimensions can represent more patterns but increase memory, computation and variance. Select with a temporal validation set.

## 11. Why normalize signal scores?

Raw scores have different ranges. A large numerical scale can dominate a weighted blend even when its signal is weak.

## 12. How does reciprocal rank fusion work?

Sum a reciprocal term for each ranked position, usually one divided by a constant plus rank. It avoids requiring scores to share units.

## 13. What does adaptive blending change?

The mix can respond to available history and confidence. Compare against fixed weights to check whether complexity earns its keep.

## 14. What is an embedding?

A dense vector represents aspects of text meaning. Nearness supports retrieval, but it does not establish likely watch time.

## 15. How do transformers help here?

Self-attention contextualizes tokens. A sentence encoder pools their representations into a vector that can be indexed or scored directly.

## 16. Why two MiniLM encoders?

The English and multilingual models allow separate retrieval experiments. Queries and catalogue vectors must use matching encoders and preprocessing.

## 17. How are stale embeddings avoided?

Fingerprints include model revision, dependency versions and input hashes. Changes invalidate the corresponding cached representations.

## 18. When does a GPU help?

Batched inference can exploit parallel matrix operations. Measure device transfer, cold loading and batch size before choosing it over CPU.

## 19. What happens under memory pressure?

Inference reduces batch size after CUDA allocation failures and can retry on CPU. This trades latency for continuity and needs dedicated tests.

## 20. What changes in Lite mode?

It uses character n-gram hashing for text similarity. It skips transformer weights and its rankings have no claim to the neural benchmark.

## 21. Why separate retrieval and ranking?

Retrieval limits expensive scoring. Missing relevant candidates impose an upper bound on what reranking can recover.

## 22. What is candidate recall?

It is the share of eligible positives included before final scoring. The stored quarter experiment averaged about 0.439, suggesting retrieval deserves attention.

## 23. Why LightGBM LambdaMART?

Boosted trees model interactions among tabular signals. LambdaRank emphasizes swaps that affect ranking quality inside each query group.

## 24. What is a query group?

Items competing for the same user and snapshot form one group. Mixing unrelated viewers in a group would create meaningless ranking comparisons.

## 25. How were hyperparameters selected?

Validation compared 30 and 70 trees across four pool settings. The selected configuration used 30 trees and a pool setting of 200 before holdout evaluation.

## 26. What is cold start?

A user or item lacks enough interaction history. Use preferences, metadata and popularity, then evaluate empty histories separately because they can still fail.

## 27. How can feedback loops emerge?

Ranking changes exposure, which changes future observations. Track what was shown and use controlled exploration to separate preference from exposure.

## 28. How is interest drift detected?

Compare recent and older category distributions with Jensen–Shannon divergence, then require repeated evidence. One accidental click should have limited influence.

## 29. Why distinguish session and long-term preference?

A temporary task can dominate recent activity. A slower profile gives continuity while the session signal lets the ranking adapt quickly.

## 30. How do you measure diversity?

One measure is the fraction of unlike-category pairs in a list. Also inspect creator and semantic diversity because category labels are coarse.

## 31. What is Precision@10?

Count relevant results in the first ten and divide by ten. It evaluates the displayed list under the chosen label policy.

## 32. What is Recall@10?

Divide retrieved relevant items by all eligible positives. With two hits among five eligible positives, recall is 0.4.

## 33. What is NDCG@10?

Discount relevance by position and divide by the ideal discounted gain. It rewards placing useful items nearer the top.

## 34. What is hit rate?

It counts eligible queries with at least one relevant result. A hit rate of 0.50 says nothing about how many additional hits each list contained.

## 35. What is coverage?

It is the fraction of distinct catalogue items recommended at least once. A high-ranking metric can coexist with concentration on a small subset.

## 36. Why use chronological splits?

Training must reproduce information available at decision time. Future events or future popularity statistics would inflate results.

## 37. Where else could leakage occur?

Feature normalization, candidate construction and hyperparameter choices can inadvertently use test information. Fit transformations within each historical snapshot and freeze decisions.

## 38. Did the learned ranker win?

Its NDCG was 0.08317 against 0.07927. The paired interval included zero and coverage fell from 43.72% to 33.78%, so the evidence does not establish superiority.

## 39. Why keep MovieLens separate?

It measures rating prediction error on a different dataset. RMSE and top-ten ranking utility answer different questions.

## 40. What does FastAPI handle?

It validates inputs, resolves authenticated dependencies and dispatches recommendation, event and Studio operations. The database transaction encloses the operation.

## 41. How does refresh rotation work?

A refresh request replaces the stored digest under an expiry condition. A reused old token no longer matches the current session.

## 42. How is account isolation maintained?

Resolve ownership server-side before accessing a resource. Scope child rows by the owned profile and test that another account cannot read or remove them.

## 43. When would you choose PostgreSQL?

SQLite is convenient for a single-machine demo. PostgreSQL supports a wider concurrency envelope and role management, but requires tested backups and operations.

## 44. How do imports avoid double counting?

The server checks stable IDs, data grain and overlapping windows in a transaction. Totals and traffic breakdowns stay separate from item sums.

## 45. How does the frontend manage state?

React renders components, TanStack Query tracks remote data and Zustand holds UI state. Clear account caches at sign-out to avoid stale private views.

## 46. What is the WebSocket fallback?

Live notifications help refresh visible state. If the connection drops, authenticated HTTP requests still retrieve current data.

## 47. Why use a multi-stage frontend image?

Node builds static assets. The runtime image only serves the compiled site and proxies API traffic, reducing runtime tooling.

## 48. How would you scale this design?

Separate inference workers, centralize session invalidation, paginate Studio queries on the server and measure tail latency. Introduce shared infrastructure only after profiling.

## 49. What protects creator privacy?

The default is local storage. Tokens are encrypted separately, exports exclude them and access is scoped. Public hosting would require stronger isolation, TLS, retention policy and review.

## 50. What would you validate before release to real users?

Rehearse clean installs, provider authorization, native devices, restore drills, load tests and independent security review. Synthetic metrics cannot predict platform outcomes.
