# Authentication aur privacy

POST /api/v1/auth/register mein name, email aur 12–128 character password JSON mein bhejein. Password Argon2id hash mein convert hota hai. Login se access_token, refresh_token, token_type aur expires_in milte hain. Swagger Authorize mein sirf access_token paste karein. REST header Authorization mein Bearer prefix lagta hai. Secrets URLs mein na daalein.

Access JWT 15 minutes valid hai. API fixed HS256, issuer, audience, expiry, issued-at, subject, session ID aur token ID verify karti hai. Har request par current database session aur role dobara read hote hain. Refresh opaque random value ka sirf digest store hota hai. Seven-day absolute lifetime hai. Successful refresh par old refresh value reuse nahi ho sakti. Already issued access tokens expiry ya session revocation tak valid hain. Logout current session revoke karta hai. Password change sab sessions revoke karta hai.

Default signing key process memory mein generate hoti hai. Restart ke baad old access JWT invalid hoga. Stable key ke liye local .env mein RECMIND_SIGNING_KEY ka random private value set karein. Python secrets.token_urlsafe(48) suitable generator hai. .env ko commit, ZIP ya chat mein share na karein. Default local rate 600 requests per minute per IP aur authentication group limit 12 hai. Ye process-local fixed windows hain. Proxy headers disabled hain.

Cookie auth disabled hai. Browser explicitly Bearer header bhejta hai. Is design mein automatic credential cookies use nahi hoti. Origins allowlist mein sirf trusted local clients rakhein. Future cookie workflow ko CSRF token aur cookie settings ke saath separately design karein. Access ya refresh tokens browser localStorage aur request logs mein save na karein.

## Local administrator

Run .venv Python with -m backend.manage admin. Email aur password interactive prompt se enter karein. Public registration role accept nahi karta. Account delete ke liye own password aur confirmation string DELETE followed by a space and own account ID chahiye. Related sessions, events, assignments aur snapshots foreign-key cascade se delete hote hain. Export mein access credentials, hashes aur refresh sessions exclude hote hain. Personal exports ko private rakhein.

## Isolated demo

PowerShell mein $env:RECMIND_DEMO="true" set karke separate server start karein. Existing server pehle stop karein. Explicit development URL unset rakhein. Default demo storage .local/backend/demo.sqlite hai. Run .\.venv\Scripts\python.exe -m backend.manage demo --profile gaming. Each profile ke liye unique email aur password choose karein. Profiles gaming, technology, finance, education, vlogging, comedy, mixed aur new hain. Demo access 24 hours baad expire hota hai. Records automatically purge nahi hote. Demo end par server stop karke Remove-Item Env:RECMIND_DEMO run karein. Single temporary walkthrough ke liye demo_api.ps1 apna random trial account create aur delete karta hai.

Reference implementations [FastAPI OAuth2 and JWT](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/) aur [PyJWT API](https://pyjwt.readthedocs.io/en/stable/api.html) mein available hain.
