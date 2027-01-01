# Phase 8 API integration report

| Workflow | API | Evidence |
|---|---|---|
| Register and restore | auth/register, browser/login, refresh, session and logout | Chrome journey, expired credentials and cookie tests |
| Onboarding and feed | categories, users/me/preferences, recommendations/feed | Saved preferences, real ranked list and contributions |
| Feedback | events, browser/library, users/me/interests, WebSocket | Likes, dislikes, completion, history and revision messages |
| Retrieval | search, search/semantic, search/suggestions, videos/{id}/similar | Keyword and multilingual comparison |
| Private files | media/import, file, poster, event, history, retrieve | MP4 in Chrome, both MP4 and WebM binary range and cross-account tests |
| Custom ranking | lab/rank, lab/presets | Changed weights, compared lists, saved and isolated presets |
| Experiments | lab/scenario | Scripted replay, coverage and historical model comparison |
| Analytics | users/me/export, analytics/me, media/history | Distinct data sources and windowed counts |
| Operations | admin/statistics, hardware, model-status, health/ready | Isolated administrator screenshot and regular-account route guard |

The current API schema is phase_8_openapi.json. Phase 7 OpenAPI and Postman artifacts are historical snapshots. Browser test failures induced by the outage fixture are deliberate HTTP 503 responses. Final Playwright assertions passed. The integration run uses no permanent PostgreSQL installation. Existing PostgreSQL API and migration coverage ran in a disposable 16.2 cluster. Phase 8 playback file tests and browser workflows ran with isolated SQLite.

Verified viewport widths were 360, 390, 768, 1366, 1440 and 1920. All named screenshots checked page width against viewport width. Mobile results use resized desktop Chrome. Physical iOS Safari, Android hardware and production traffic have not been tested.

The lab and demo are research tools. Live profile ranking, fixed Phase 6 reports and simulated preference shifts must be interpreted separately. No new recommendation accuracy or real engagement uplift is claimed.
