# GanthGobhi | Browser architecture

Browser ka frontend React, TypeScript, Vite aur Tailwind CSS par based hai. Production build ko local Vite preview process serve karta hai. Node server requests ko /api/v1 prefix se localhost FastAPI worker par forward karta hai. Browser ko backend port guess nahi karna padta. WebSocket bhi isi prefix se connect hota hai. Preview local use ke liye hai.

| Area | Implementation |
|---|---|
| Routing | React Router, protected shell, role guard, lazy route modules and error boundary |
| API | src/api.ts, typed fetch aur generated src/schema.ts. Schema ko reports/phase_8_openapi.json se npm run schema regenerate karta hai |
| Forms | React Hook Form, Zod and native constraints |
| Server data | TanStack Query owns caches, cancellation, cursor pages and explicit invalidation |
| Local UI | Zustand stores active account, drawer, menu, socket state, notices and display settings |
| Charts | Recharts renders measured values. Lucide icons, Framer Motion and local fonts support navigation |
| Storage | Alembic 0002 adds local_media, playback_events and lab_presets. Phase 7 account IDs remain authoritative |
| Verification | Playwright with installed Chrome, isolated Python API, SQLite, generated test pattern and temporary admin |

## Authentication

Initial load par POST /browser/refresh cookie session restore karta hai. Login response access JWT deta hai. Access token module memory mein hai. HttpOnly SameSite Strict refresh cookie /api/v1/browser path par hai. Video aur poster requests ke liye short-lived access cookie /api/v1/media path par hai. Browser endpoints require X-RecMind header, allowed Origin and same-origin fetch metadata when present. Writes to owned media use a Bearer token. Loopback HTTP ke liye Secure cookie flag off hai. Public hosting ke liye HTTPS aur separate security review required hai.

Refresh requests single tab mein shared promise use karti hain aur supported browsers mein Web Locks use hota hai. Session expiry par access refresh fail hone se user aur query cache clear hote hain. Local storage mein theme, language, sidebar, autoplay aur default model preferences hain. Personal video metadata, refresh token aur password local storage mein save nahi hote. Browser settings same device profile share karte hain. Model presets server par account-specific hain.

## Data and performance

Feed request query key model-specific hai. TanStack Query next_cursor follow karta hai. Grid video ID se duplicates filter karta hai. WebSocket profile, interests, recommendations aur session changes par notice aur invalidation karta hai. Admin status notification role-checked hai. Disconnect par exponential reconnect aur 30-second REST fallback hai. Reconnection ke time server latest state deta hai. Search 350 ms debounce aur request cancellation use karta hai.

Model loading first request tak defer hota hai. Existing Python snapshot user-specific profile ko request time par fold karta hai. Language encoder ka lock ranking se separate hai. Multilingual search Phase 4 encoder aur cached vectors reuse karta hai. Phase 6 experiment timeline optional title output ke saath run hota hai. Library videos ke liye text retrieval separately owned metadata par hoti hai. Original catalogue training matrices change nahi hoti.

## Development

Frontend directory mein npm ci, npm run build aur npm run dev use kar sakte hain. Manual dev default 5173 aur API 8000 hai. Ek hi frontend process run karein. Launcher alternative available ports select karta hai. API docs /docs par hain. Server variables ko VITE_ environment mein expose na karein. POST /browser/login, /browser/demo, /browser/refresh, /browser/logout aur GET /browser/session browser-specific adapters hain. Previous Bearer endpoints terminal aur other API clients ke liye available hain.

## Boundaries

Single process aur local file storage hai. Media import ke liye database backup ke saath corresponding private files ka separate backup chahiye. Metadata transfer script video bytes transfer nahi karti. Account export JSON mein media metadata aur events milte hain. Actual files separate rehti hain. Phase 7 docs mein cookie-free authentication description original client contract par apply hota hai. New browser paths above use scoped cookies.
