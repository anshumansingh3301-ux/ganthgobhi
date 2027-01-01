# Phase 7 | Backend development aur 25 interview questions

Backend recommendation engine ko controlled API ke through accessible banata hai. Client request bhejta hai, backend identity aur input check karta hai, phir database ya model se result laata hai. Swagger se aap client interface banaye bina ye flow dekh sakte hain.

## Architecture

1. **FastAPI kya karta hai?** Python functions ko HTTP routes se map karta hai. Type annotations se input validation aur OpenAPI schema generate hote hain. GanthGobhi mein Pydantic models extra input fields reject karte hain.
2. **REST resource kya hota hai?** Video, profile aur session jaise entities ko URLs identify karte hain. GET read karta hai, PATCH partial update karta hai aur DELETE resource remove karta hai. Version prefix future contract changes manage karta hai.
3. **ASGI ka benefit kya hai?** Ek process multiple open connections aur asynchronous events handle kar sakta hai. CPU-bound inference ko directly event loop par chalane se baaki clients wait karenge, isliye sync worker aur inference lock use hua.
4. **Dependency injection kyun useful hai?** Authentication, admin checks aur database transaction reusable dependencies hain. Service ko manually har route mein token parsing repeat nahi karni padti. Shared dependency ek request mein same identity resolve karti hai.
5. **Liveness aur readiness mein difference?** Live endpoint batata hai process HTTP serve kar raha hai. Ready endpoint catalogue aur database connectivity bhi check karta hai. Lazy model warm-up status separate field mein hai.

## Storage

6. **SQLite kab suitable hai?** Single-machine local development mein simple file aur zero external service useful hain. Concurrent writes par locking bottleneck aa sakta hai. PostgreSQL multiple clients aur centrally managed connections ke liye suitable hai.
7. **SQLAlchemy Core ka role kya hai?** Python table metadata aur parameterized SQL expressions ek jagah define hote hain. Dialect SQLite aur PostgreSQL ke differences handle karta hai. Actual compatibility ke liye dono databases par tests zaruri hain.
8. **Alembic migration kya hai?** Versioned revision database schema ko repeatable steps mein change karti hai. Revision 0001 required tables create karti hai. Future changes ke liye new revision add karna chahiye aur existing revision freeze rakhni chahiye.
9. **Foreign key kyun chahiye?** Account delete ke baad orphan refresh sessions ya histories privacy problem ban sakti hain. Database cascade dependent rows remove karta hai. Shared catalogue rows doosre accounts ke liye intact rehte hain.
10. **Transaction atomicity ka example?** Batch mein first watch valid aur second video invalid ho sakta hai. Exception par sequence, watch update aur event insert ek saath rollback hote hain. Client partial success assume nahi karta.
11. **Index ka trade-off kya hai?** User aur sequence index profile update mein sirf unseen event rows find karne mein help karta hai. Har insert par index maintain karna padta hai. Query patterns ke basis par indexes choose karte hain.
12. **Connection pool kaise kaam karta hai?** Already established connections reuse hote hain. Context close hone par connection pool ko return hota hai. Bounded size exhaustion limit karta hai aur pre-ping stale connections detect karta hai.
13. **Idempotency ka meaning kya hai?** Response lost hone par same event_id ke saath request retry karne se duplicate event create nahi hona chahiye. Existing payload match hone par duplicate count milta hai. Different payload 409 deta hai.

## Security

14. **Authentication aur authorization kaise alag hain?** Authentication account identify karta hai. Authorization decide karta hai ki current account requested resource ya admin operation access kar sakta hai ya nahi. Own history query mein server token ka uid use karta hai.
15. **Password hash kyun?** Login par original password recover karne ki zarurat nahi hai. Argon2id stored verifier ke against submitted secret verify karta hai. Password fields response aur export se exclude hote hain.
16. **JWT mein kya hota hai?** Signed claims mein account ID, session, issuer, audience aur expiry hote hain. Payload readable ho sakta hai, isliye credentials include nahi karte. Decoding ke saath signature aur claims validation zaruri hai.
17. **Refresh rotation ka benefit kya hai?** Successful redemption stored digest ko atomic update se replace karti hai. Same old value ki next request reject hoti hai. Client ko refresh requests serialize karke new pair preserve karna chahiye.
18. **JWT ko logout par revoke kaise karte hain?** Signature expiry tak valid reh sakti hai. API har request par session ID ka database record bhi check karti hai. Logout record delete karta hai, jis se next authenticated request reject hoti hai.
19. **CORS kya protect karta hai?** Browser ko approved origins se responses read karne ki permission milti hai. Direct HTTP clients par CORS ka same control nahi hai. Actual permission checks backend par har private endpoint mein hote hain.
20. **Rate limiting kaise test karein?** Isolated configuration mein limit one set karke same minute mein second request ko 429 expect karein. Shared test workload ko adequate quota dein. Real multi-worker deployment mein coordinated limiter evaluate karna hoga.

## Recommendations aur operations

21. **Cursor pagination feed ke liye useful kyun hai?** Changing scores ke beech fresh offset query previous items repeat kar sakti hai. Snapshot ID aur position same order continue karte hain. Feedback revision change ho to stale cursor reject hota hai.
22. **Cache key mein user kyun include karna hai?** Do users ka model same ho sakta hai aur recommendations different. User ID, profile revision, version aur pool caching ko isolate karte hain. TTL stale time-decay effects limit karta hai.
23. **WebSocket aur REST ka role kya hai?** Socket lightweight change notification deta hai. Client relevant endpoint refetch karta hai. Connection drop hone par reconnect ke saath current state fetch karne se missed notices recover hote hain.
24. **API performance kaise measure hoti hai?** P50 typical request aur P95/P99 slow tail dikhate hain. RPS total requests divided by elapsed seconds hai. Cold startup, warmed reads, errors aur concurrency ko separately report karna chahiye.
25. **Model deployment aur training alag kyun hain?** Training candidate create karti hai. Serving stable validated model use karti hai. Candidate activate karne se pehle chronological evaluation, user exclusions, latency aur rollback plan check karna chahiye. Phase 7 admin retraining candidate ko separate directory mein rakhti hai.
