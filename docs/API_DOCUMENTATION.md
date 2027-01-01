# GanthGobhi API v1

Local base http://127.0.0.1:8000/api/v1 hai. Swagger /docs, ReDoc /redoc aur schema /openapi.json root par hain. Launcher fallback port print karta hai. Postman ke liye reports/phase_7_postman.json import karein. Email, password aur tokens collection mein blank hain. Values sirf local unsynced environment mein fill karein. Auth endpoints JSON accept karte hain.

## Walkthrough

1. POST /auth/register par name, email aur unique password submit karein. Login mein email aur password bhejein. Access token Swagger Authorize mein paste karein. Responses aur headers ko screen recordings se private rakhein.
2. PUT /users/me/preferences mein {"categories":["Gaming"]} send karein. GET /recommendations/feed?model=optimized&limit=3 se start karein. Next page ke liye same path mein &cursor=RETURNED_VALUE add karein. Per page 1–50 items hain. Semantic aur learned modes 10 tak, remaining up to 50 ranked results dete hain. Catalogue aur histories limit 1–100 aur offset support karte hain.
3. POST /events par below JSON bhejein. Retry ke liye same event_id rakhein. First event auto-session start karta hai. /events/batch ke events array mein max 100 records hain. Follow/unfollow us video ke creator par apply hote hain.

~~~json
{"event_id":"trial-watch-001","kind":"watch","video_id":"V0001","seconds":5}
~~~

4. Feed ko bina old cursor reload karein. Returned ID ke saath /recommendations/{video_id}/explain call karein. Latest matching ranking snapshot ka score aur contributions milte hain. Sample response reports/phase_7_sample.json mein actual isolated HTTP run se captured hai.
5. GET /search?q=Gaming keyword search aur /search/semantic?q=Gaming embedding search karta hai. Search history retained hoti hai. Sensitive information queries mein na bhejein. GET /analytics/recommendation-quality mein explicitly logged impression aur matched click signals hain. Zero impressions par CTR null hai.
6. POST /auth/refresh mein refresh_token JSON field send karein. Logout par current session revoke hota hai. Password change mein current aur new fields chahiye. Account delete ka confirmation AUTHENTICATION.md mein hai.

Default optimized hai. Valid model names optimized, rrf, content, collaborative, semantic, behaviour, learned, balanced, discovery, trending aur session hain. Method details BACKEND_ARCHITECTURE.md mein hain. Experiment endpoints Phase 6 offline reports aur independent synthetic simulator use karte hain.

Errors mein error.status, error.message aur request_id milte hain. 401 par credentials check karein. 403 role, 404 missing resource, 409 stale snapshot ya conflict, 413 body size, 422 validation, 429 rate aur 503 dependency availability indicate karte hain. WebSocket /api/v1/ws ka protocol FRONTEND_INTEGRATION.md mein hai.

## HTTP endpoint index

| Method | Path | Access |
|---|---|---|
| POST | /api/v1/auth/register | public |
| POST | /api/v1/auth/login | public |
| POST | /api/v1/auth/refresh | public |
| POST | /api/v1/auth/logout | bearer |
| POST | /api/v1/auth/change-password | bearer |
| GET | /api/v1/users/me | bearer |
| DELETE | /api/v1/users/me | bearer |
| PATCH | /api/v1/users/me | bearer |
| GET | /api/v1/auth/me | bearer |
| POST | /api/v1/sessions/start | bearer |
| GET | /api/v1/sessions/current | bearer |
| POST | /api/v1/sessions/end | bearer |
| POST | /api/v1/events | bearer |
| POST | /api/v1/events/batch | bearer |
| POST | /api/v1/interactions/like | bearer |
| POST | /api/v1/interactions/dislike | bearer |
| POST | /api/v1/interactions/save | bearer |
| POST | /api/v1/interactions/share | bearer |
| POST | /api/v1/interactions/skip | bearer |
| POST | /api/v1/interactions/watch | bearer |
| POST | /api/v1/interactions/not-interested | bearer |
| POST | /api/v1/interactions/follow | bearer |
| POST | /api/v1/interactions/unfollow | bearer |
| GET | /api/v1/users/me/preferences | bearer |
| PUT | /api/v1/users/me/preferences | bearer |
| GET | /api/v1/users/me/history | bearer |
| GET | /api/v1/users/me/export | bearer |
| GET | /api/v1/users/me/interests | bearer |
| GET | /api/v1/analytics/recommendation-quality | bearer |
| GET | /api/v1/analytics/watch-time | bearer |
| GET | /api/v1/analytics/categories | bearer |
| GET | /api/v1/analytics/interests | bearer |
| GET | /api/v1/analytics/me | bearer |
| GET | /api/v1/videos | public |
| GET | /api/v1/videos/{video_id} | public |
| GET | /api/v1/videos/{video_id}/similar | bearer |
| GET | /api/v1/categories | public |
| GET | /api/v1/creators | public |
| GET | /api/v1/creators/{creator_id} | public |
| GET | /api/v1/search/suggestions | bearer |
| GET | /api/v1/search/semantic | bearer |
| GET | /api/v1/search | bearer |
| GET | /api/v1/search/history | bearer |
| DELETE | /api/v1/search/history | bearer |
| GET | /api/v1/recommendations/feed | bearer |
| GET | /api/v1/recommendations/trending | bearer |
| GET | /api/v1/recommendations/discover | bearer |
| GET | /api/v1/recommendations/balanced | bearer |
| GET | /api/v1/recommendations/semantic | bearer |
| GET | /api/v1/recommendations/session | bearer |
| GET | /api/v1/recommendations/{video_id}/explain | bearer |
| GET | /api/v1/models | bearer |
| GET | /api/v1/models/active | bearer |
| GET | /api/v1/models/performance | bearer |
| GET | /api/v1/experiments | bearer |
| POST | /api/v1/experiments/compare | bearer |
| POST | /api/v1/experiments/simulate | bearer |
| GET | /api/v1/admin/statistics | admin |
| GET | /api/v1/admin/model-status | admin |
| POST | /api/v1/admin/models/activate | admin |
| POST | /api/v1/admin/models/retrain | admin |
| GET | /api/v1/health/live | public |
| GET | /api/v1/health | public |
| GET | /api/v1/health/ready | public |
