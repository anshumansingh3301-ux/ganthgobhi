# Interface guide

| Route | Interaction |
|---|---|
| /login, /register | Email, password reveal, validation, temporary demo |
| /onboarding | Backend categories select karein ya skip karein |
| /home, /trending, /discover | Model-ranked simulator, category chips, refresh, metadata and local library switch |
| /watch/:videoId | Catalogue simulator ya private native player, related results |
| /shorts | Vertical snapping, arrow keys, swipe, auto-pause and mute |
| /channel/:creatorId | Synthetic creator catalogue aur follow state |
| /search | Multilingual semantic, keyword, compare, local retrieval and suggestions |
| /playground | Normalized blend, presets, ranking comparison, contribution details and JSON download |
| /analytics | Separate local playback and simulator activity, charts, CSV and time window |
| /experiments | Scripted preference change and historical benchmark inspection |
| /history, /library | Recent playback, resume, synthetic watches, searches, saves, likes, follows and imports |
| /settings, /profile | Display preferences, account, password, export, history and deletion |
| /admin | Aggregates, system resources, model status, activation and training for administrators |
| Unknown route | 404 with Home link |

The top bar supports Ctrl+K or Cmd+K search. Sidebar collapses to icons. On mobile the bottom navigation shows common destinations. Menu opens remaining routes. The active page, selected tabs, disabled actions and focus state have separate styles.

ui.tsx includes reusable cards, category chips, load states, native dialog, signal bars and feedback actions. The sparkle icon opens a recommendation explanation. The three-dot menu exposes feedback and library actions. Scores are not percentages. A missing reason means there is no saved matching ranking snapshot.

Generated artwork is a shared category poster sheet. Thumbnails can repeat and do not represent actual footage. Initials identify synthetic creator IDs. Synthetic media has no player. Real local files have their own captured posters and duration. Reduced motion uses prefers-reduced-motion and MotionConfig.

Screenshot evidence lives in reports/phase_8_screens. Screenshots show isolated test accounts and a generated colour test pattern. They are not real customer analytics.
