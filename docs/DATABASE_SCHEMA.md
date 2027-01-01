# Local database

SQLAlchemy Core 2.0 and SQLite. Development uses .local/development.sqlite. Simulations create a fresh .local/experiments/<opaque-id>.sqlite file. Tests pass a temporary file path. Restricted MovieLens data is separate under .local/research.

| Table | Purpose |
|---|---|
| users | Generated local ID, onboarding category list, creation time |
| videos | Synthetic video ID, category, creator, duration |
| viewing_sessions | User FK, session ID, start and optional end UTC |
| interaction_events | Integer sequence, unique event ID, full event payload |
| watch_history | One projection per session and video |
| search_history | Query and corresponding event FK |
| likes_dislikes | Current explicit vote map per user |
| creator_preferences | Current follows and hides |
| user_interest_profiles | Last projected memory maps |
| recommendation_impressions | Each displayed item, event FK and position |
| recommendation_results | Ordered displayed list and timestamp per session |
| experiment_assignments | Pseudonymous assignment, experiment and variant |
| model_versions | Registered event model identifiers |
| retained_hides | Minimal creator block rules retained during history pruning |
| schema_migrations | Applied migration numbers |

The schema uses indexed user, video and session foreign keys, cascading deletes and a composite timeline index. SQLite connections enable foreign keys and set a five-second busy timeout. Reopening a database checks schema_migrations. Version 1 creates the catalogue and ledger, version 2 projections and results, version 3 retained block rules. Migration steps run on initialization and are idempotent. Schema migration is additive. Back up a private database before changing an existing column layout.

For PostgreSQL, reuse SQLAlchemy metadata and transactions, configure a PostgreSQL driver and connection outside source control, remove SQLite connection pragmas, and validate JSON, timestamp, cascade and generated-sequence semantics on a separate migrated copy. Add uniqueness/locking for concurrent writers. No PostgreSQL deployment has been tested.
