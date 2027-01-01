# PostgreSQL setup aur migration

Local default SQLite file .local/backend/api.sqlite hai. Terminal ki .local/development.sqlite alag rehti hai. SQLAlchemy Core aur Psycopg 3 same service code ko PostgreSQL par run karte hain. API startup mein Alembic upgrade head run hota hai. Time columns timezone-aware hain. SQLite UTC timezone information strip karta hai, read par UTC restore hota hai.

Original machine par installed PostgreSQL service aur Docker nahi mile. Tests ke liye PyPI pgserver 0.1.4 Windows wheel ke portable PostgreSQL 16.2 executables se temporary cluster, random port, SCRAM aur 127.0.0.1 binding use hui. Test cluster shutdown ke baad remove hua. Ye isolated verification version hai. Persistent setup mein maintained patched release use karein. Binary tools ZIP mein nahi hain.

## Dedicated development database

Existing PostgreSQL mein dedicated non-superuser login aur uske ownership mein empty recmind_dev database banayein. Database owner ko schema migration rights chahiye. Local .env.example ko .env mein copy karke RECMIND_DATABASE_URL line ko configure karein. URL form postgresql+psycopg://ROLE:PASSWORD@127.0.0.1:5432/recmind_dev hai. Special password characters percent-encode karein. Real credential file local hi rakhein. Public schema mein unrelated tables ke saath startup refuse hota hai. PostgreSQL explicitly select ho aur unavailable ho to startup fail hota hai.

Docker optional hai. Installed Docker ke saath POSTGRES_PASSWORD privately set karne ke baad docker compose -f backend/compose.yaml up -d chalayein. User recmind, database recmind_dev aur port 5432 hai. Compose bootstrap role development ke liye hai. Docker path local machine par verify nahi hua.

~~~powershell
$py=".\.venv\Scripts\python.exe"
& $py -m backend.manage migrate
.\start_backend.ps1 -NoBrowser
.\check_backend.ps1
~~~

## Non-destructive transfer

1. Server stop karein. Source backup preserve karein. Target ek fresh empty database ho. Target par pehle backend start na karein.
2. Dry run source ko SQLite read-only URI se open karta hai. Copy command ke liye RECMIND_TARGET_URL environment variable privately configure karein.
3. Copy mein foreign-key order, 500-row chunks, destination transaction aur per-table row verification use hoti hai. Refresh sessions skip hote hain. Target par previous tables ho to utility refuse karti hai. Failure par empty schema reh sakta hai. Retry ke liye fresh destination use karein.
4. Verified destination ko RECMIND_DATABASE_URL mein select karke restart karein. Old SQLite source untouched rehta hai. Restore ke liye original configuration select kar sakte hain.

~~~powershell
& $py -m backend.migrate .local/backend/api.sqlite --dry-run
& $py -m backend.migrate .local/backend/api.sqlite --apply
~~~

Optional --legacy flag se Phase 5 ledger ko ek separate empty PostgreSQL database mein historical archive ke roop mein preserve kar sakte hain. Original schema intact rahta hai. Archive credentials ya API accounts create nahi karta. Is archive ko API database ki tarah use na karein. Personal ledger ko is implementation mein migrate nahi kiya gaya. Verification synthetic temporary sources ke saath hui.

Full PostgreSQL tests ke liye three separate disposable local URLs RECMIND_TEST_PG, RECMIND_COPY_PG aur RECMIND_ARCHIVE_PG environment mein supply karein. Tests populated targets reuse nahi karte. Normal startup ko in test variables ki zarurat nahi hai. Cluster setup reference [PostgreSQL initdb](https://www.postgresql.org/docs/current/app-initdb.html).
