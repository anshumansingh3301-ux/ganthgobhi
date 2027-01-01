# Database operations

Use the project environment. Commands below use python after activation. Default storage is a dedicated local SQLite file. RECMIND_DATABASE_URL can target a dedicated PostgreSQL database. Migration 0001 creates accounts, catalogue and event records. 0002 adds playback and presets. 0003 adds owner-scoped Studio tables. Startup applies pending migrations. Stop managed writers before maintenance and retain a tested backup.

```
python -m backend.dbops dry-run
python -m backend.dbops init
python -m backend.dbops health
python -m backend.dbops backup --file private-backup.sqlite
python -m backend.dbops restore --file private-backup.sqlite
```

Set RECMIND_RESTORE_URL in the private process environment before restore. Use a new, nonexistent SQLite path or a different empty PostgreSQL database name on a trusted server. Existing SQLite files and populated PostgreSQL databases are refused. Restore never switches application URLs. Inspect health and data in isolation first. Backups are sensitive and must stay outside the release. Securely store uploaded media separately with its matching DB snapshot and back up encryption keys separately. Revoke credentials if needed. Never load an untrusted backup.

SQLite uses its native backup API and a temporary migration copy. PostgreSQL requires matching pg_dump and pg_restore on PATH, uses custom format and single-transaction restore. The PostgreSQL dry run rolls back transactional DDL and may take locks. Test it on a clone for production change planning. Configure transport, pgpass or environment access privately. Use a separate migration owner for deployment. Check revision 0003 and 5,000 videos, then inspect representative account data in your authorized restore. The demo launcher seeds temporary profiles on Explore Demo.

The automated tests create dedicated test databases, verify revision and catalogue counts after restore and reject repeated writes to an existing target. They do not certify disaster recovery of private uploads, external credentials, or every row of a live database.
