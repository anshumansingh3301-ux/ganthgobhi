# GanthGobhi v1.0.0-rc.2 • playable feed audit

## Review and changes

| Finding checked on RC1 | Resolution |
|---|---|
| The simulator route returned non-playable synthetic rows. Browse showed a separate list ordered by upload time. | Home now offers Synthetic Simulator, Personal Video Library and Personalized Playable Feed. The shared Catalogue validates stable IDs and playability. Each source has a separate retrieval policy. |
| The watch page searched a category string. The import path fixed all creator labels to You. | Imports accept creator metadata. Similar and next videos use the selected private ID, full metadata, category and creator. Unspecified creators receive no shared affinity. |
| Learned inference mapped every weighted event except completion to zero progress. Its event weights did not match preprocessing. | Shared observations, weights, rates and history arrays replace that conversion. The simulator still uses its original synthetic collaborative data. No private interactions enter training. |
| Three frontend unit tests exercised math alone. | Added ten React Testing Library tests with Vitest and jsdom plus real browser checks before and after a service restart. |

## Try it locally

Use normal mode with an account created on this installation. Choose initial categories. Import authorized MP4 or WebM files with useful metadata. Open [Personalized Playable Feed](http://127.0.0.1:5173/home?feed=playable). View a clip, like it and choose Refresh my feed. Select the sparkle on a card for signed contributions. Diversity offers Focused, Balanced and Explore. Dislikes and hidden videos leave the ranked pool. Playback reduces repeat priority but allows rewatching in a small library. A skip is explicit. Closing the player is not counted as a skip.

## Private retrieval

GET /api/v1/media/recommendations accepts diversity from 0 to 1, limit from 1 to 100 and an optional similar media ID. Owner filtering happens before ranking. Unknown or foreign seeds return 404. Only present files with visible records participate. The personal library stays chronological. A separate private search remains available. Raw media and posters require the owner's authenticated stream cookie.

The first feed or similar request automatically indexes title, description, tags, creator and category using character TF-IDF and normalized multilingual MiniLM vectors. A bounded in-memory index per worker holds at most eight owners. An ordered digest of identifiers and metadata invalidates stale matrices. Voting and viewing are read on each request. No global collaborative fallback is used. An unavailable encoder falls back to lexical and behavioural signals. Lite hashing is labelled separately.

Candidate retrieval combines the best lexical, semantic, recent and combined scores. Explicit preferences guide cold start. Signed interactions include duration-normalized playback, likes, saves, dislikes and repeated skips. Recent evidence receives more weight with a one-day half-life above a residual baseline. Greedy selection penalizes repeated creators and categories. Weights are engineering defaults. Scores are not probabilities.

## Training and serving

The simulator's learned ranker uses one observation per session and video. The maximum validated cumulative seconds provides measured progress. A seek position alone cannot create coverage. A skip is a viewing observation. Likes and shares without viewing can affect affinity but never add a zero to the watch-rate denominator. Votes are resolved to the current state. Repeated identical feedback does not refresh recency. The same engagement rule applies to logged and live inputs. Dislikes receive −1, skips −0.25, otherwise weight equals watched fraction plus 0.5 for liking and 0.4 for sharing. Completion uses the same 90% threshold. Playback in the private player instead reports incremental elapsed seconds and unique event IDs. Repeated requests are idempotent and conflicting IDs are rejected.

Tests check matching feature arrays, partial and completed views, repeated feedback, skips, dislikes, elapsed days and missing viewing evidence. This verifies the interaction contract. Offline and online candidate populations remain different. The existing experimental model was not retrained.

## Measured Chrome journey

An isolated local account chose Gaming. Five generated six-second H.264 test patterns with different hues and assigned metadata were imported through the UI. Python systems was played to the end and liked. Both QA services were stopped and started with the same temporary database. A fresh login verified preferences and playback history. A second account had an empty feed. API checks also denied file and similarity access across owners.

| Video | Initial | Refreshed | Restart |
|---|---:|---:|---:|
| Arcade challenge | 1 | 2 | 2 |
| Arcade racing | 2 | 4 | 4 |
| City walks | 3 | 5 | 5 |
| Python hardware | 4 | 1 | 1 |
| Python systems | 5 | 3 | 3 |

The top explanation showed category 0.6500, semantic 0.4695, lexical 0.3804, creator 0.3200 and import order 0.0667. The displayed total of 1.8865 uses unrounded contributions.

[Order evidence](../reports/phase_11_screens/ranking.json) · [Before](../reports/phase_11_screens/before.png) · [Player](../reports/phase_11_screens/watch.png) · [After](../reports/phase_11_screens/after.png) · [Explanation](../reports/phase_11_screens/why.png) · [History](../reports/phase_11_screens/history.png) · [Second account](../reports/phase_11_screens/isolated.png) · [Mobile viewport](../reports/phase_11_screens/mobile.png)

## Coverage and limits

Generated-media tests cover empty and single-item libraries, a new user, gaming, technology, mixed and changing interests, repeat skips, dislike exclusion, watched-item demotion, new imports, deletion, similarity, diversity and cache isolation. Separate tests check metadata revision, account boundaries, encoder fallback and signal decay.

Run Python tests with disposable PostgreSQL targets configured as described in the project test setup. Run npm run unit and npm run build under frontend. From the root run python -m backend.browser_qa for Chrome with two isolated loopback ports. RC_PRIVATE_ONLY=1 selects only the playable workflow. RC_SHOW=1 selects the separate lightweight showcase. Generated videos and QA accounts live in temporary storage.

The experiment measures ranking changes, not real-world recommendation accuracy. No visual or audio understanding is claimed. Metadata is user-supplied. Playback deltas are client observations with bounds and deduplication, not independent proof of attention. Large libraries require full metadata scans and fresh index construction on changes. Cross-device traffic, physical phones and commercial deployment remain unverified.


## Windows verification

The full Python regression suite passed 148 tests with zero failures, zero skips and 13 warnings on the existing project environment, including disposable PostgreSQL 16.2 checks. All three Node tests and ten React component tests passed. Twelve full Chrome journeys, one post-restart run and one separate lightweight demonstration passed. The service recovery scenario intentionally injects HTTP 503 responses. TypeScript and Vite compiled 3,455 modules. This release was verified locally. Earlier RC1 evidence remains historical.
