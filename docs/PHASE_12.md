# RC3 • Playback timing and coverage

## Root cause

RC2 sent elapsed seconds to both analytics and ranking. Dividing elapsed seconds by video length understated fast viewing and overstated slow or repeated viewing. The issue affected private imported media. The simulator has a separate cumulative counter for simulated content at 1×. Its historical training inputs remain unchanged.

## Chrome measurements

The Playwright test generates a 60-second 320×180 H.264 clip locally using FFmpeg. Each speed uses a separate registered QA account. Browser time runs from play promise resolution to the ended event. Stored seconds are read after reopening the video through History. All durations are seconds.

| Speed | Expected | Browser time | Stored elapsed | Unique | Completion |
|---|---:|---:|---:|---:|---:|
| 0.5× | 120.00 | 120.015 | 120.010 | 60.00 | 100.00% |
| 0.75× | 80.00 | 80.013 | 80.009 | 60.00 | 100.00% |
| 1× | 60.00 | 60.012 | 60.008 | 60.00 | 100.00% |
| 1.25× | 48.00 | 48.013 | 48.011 | 60.00 | 100.00% |
| 1.5× | 40.00 | 40.009 | 40.007 | 60.00 | 100.00% |
| 2× | 30.00 | 30.013 | 30.009 | 60.00 | 100.00% |

The mixed run changed from 1× to 2×, paused, revisited an earlier section, jumped forward near the end and replayed the beginning. It recorded 7.566 elapsed seconds, 12.719 played seconds, 9.045 unique seconds, 50.955 still skipped seconds, 1 replay and 15.07% completion. Reaching the end by seeking cannot grant full completion.

[Recorded speeds](../reports/phase12/speeds.json) · [Mixed run](../reports/phase12/mixed.json)

## API contract

POST /api/v1/media/{mid}/event accepts the original fields and optional rate, span and seek_from. An example of five elapsed seconds at double speed follows.

    {"kind":"progress","position":22,"rate":2,"seconds":5,"span":[12,22]}

The player serializes events and gives each one an ID. Identical retries are ignored and conflicting IDs return 409. New payloads use one monotonic interval per constant speed, with a 30-second maximum elapsed chunk. End position, media bounds, speed and timing are checked. Tolerance for timer jitter is 350 ms. A seek reports its origin and destination with no played span. Automatic resume restores position without marking a manual skip.

GET /api/v1/media/{mid}/metrics returns the owner's totals over retained history, optionally filtered by days. It uses the same reducer as private ranking.

- elapsed_seconds sums active playback time. Paused and waiting periods do not run the clock. A callback delayed by more than 300 ms relative to the media clock uses timeline movement divided by rate as an estimate.
- content_seconds sums measured spans including repeats. unique_seconds measures their union. Completion is 100 times unique seconds divided by duration, capped at 100. Private affinity and repeat penalties use this fraction. Analytics counts a completed video at 90% unique coverage within its reporting window.
- playback_speed is the last reported rate. Each measured interval retains its rate. replay_count counts new viewing from the beginning after an end or rewind to the start. Repeating a middle section adds consumed time without increasing unique coverage twice.
- skipped_seconds measures forward jumps and explicit skipped tails minus portions later or previously viewed. Untouched content alone is not an explicit skip.

## Compatibility and scope

Existing JSON event rows need no schema migration. Legacy elapsed time remains in totals and is separately identified as legacy_seconds. Without any measured spans, elapsed-only history uses a labelled estimate for completion. With measured spans, only those spans establish coverage. Missing historical coordinates cannot be reconstructed. Clearing history removes the underlying measurements.

The browser is the source of timing observations. Buffering transitions are exercised with a controlled player clock. The measurements are not proof of attention. A browser or network failure before a flush can lose the unreported tail. Metrics currently scan retained events for the selected video.

## Reproduction

Use the existing development setup with Chrome and FFmpeg. Run python -m pytest tests backend/tests with the disposable PostgreSQL settings, npm run unit and npm run build under frontend, then python -m backend.browser_qa from the root. RC_SPEED=1 selects the playback checks alone. The second browser pass uses a fresh login after stopping and restarting both QA services. QA data stays separate from personal libraries.
