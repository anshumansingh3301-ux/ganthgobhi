# Event architecture

Options 31–45 use src/behaviour/console.py. No background listeners run. Only explicit actions in the local behaviour simulator are tracked. Earlier demo menus keep their original stateless or session-only behavior.

## Contract

Store.create returns a pseudonymous ID. Store.start creates an opaque viewing session. Store.record(uid,sid,kind,vid=None,**fields) submits one event. Store.batch accepts a list and commits atomically. Use an eid when retrying a delivery. Identical retries return False. Conflicting payloads for the same ID fail. Omitting the ID creates a new event. UTC timestamps are numeric Unix seconds. All synthetic examples are local.

| Events | Interpretation |
|---|---|
| session_start, session_end | Open and close boundaries |
| impression, click | Shown position and selected item are separate observations |
| play, pause, resume, seek, progress, completion, replay, skip | Playback controls and cumulative verified seconds |
| like, unlike, dislike, share, save, not_interested | Explicit video signals |
| follow, unfollow, hide, unhide | Supply a video by the relevant creator |
| search | Nonempty query of at most 300 characters |

A video event resolves catalogue duration on the server side. Impression positions are one-based. Each record carries user, session, UTC time, kind, source, registered model version and experiment. Session ownership, allowed fields, bounds and IDs are validated before insertion. A closed session accepts delayed events inside its lifetime. Events before a session starts or after it ends fail. Deliver the start first. Rebuild projections in timestamp order, then insertion sequence for ties.

## Playback and features

Supply actual cumulative viewing seconds for one session–video pair, independent of playhead. Seek uses seek_to, never watch time. Progress while paused is ignored. Resume reopens counting. The reducer takes the maximum bounded counter across playbacks and records replay separately. A completion needs at least 90% observed duration. This conservative policy avoids inflation and undercounts genuine rewatches. Manual input cannot verify attention.

Mean duration and mean completion percentage use observed session–video pairs. Completion, skip and replay rates use their flags. Like and share rates measure viewed pairs whose item has current like or historical share. CTR pairs a click to an unmatched earlier impression of the same session and video and divides matched clicks by impressions. Raw click counts remain separate. Search and engagement frequency use sessions as denominator. Duration runs from session start to end or last event. Recency measures time since the last recorded action.

Transactions insert events, search or impression details, optional ranked results and materialized projections. Cache keys use event count and last sequence. Writes evict the affected user's cache. Read-time decay is recalculated even on cache hits. The current implementation rebuilds one user's history per write. Future large-scale ingestion needs incremental projections, periodic checkpoints and concurrency tests.
