# Persistent database for cpkio-testing

The application keeps its current guest/user authorization behavior. When the server environment contains DATABASE_URL, all sessions, users, tests, documents and notifications use PostgreSQL. Without this variable local development continues with SQLite.

## Prepared project
- Supabase project: vbzhnbtrqktfxqzjunic (cpkio-testing).
- Organization: EvgenyStrelnikov's Org, Free plan.
- Database schema: cpkio, not exposed through the public Data API.
- Runtime role: cpkio_app, limited to the application schema.
- Connection: Session pooler over IPv4 with TLS; use the exact host supplied by Supabase Connect.
- Keep the runtime password and DATABASE_URL only in Render environment variables. Never commit credentials.

## Cutover
1. Export any currently accessible SQLite data before restarting the ephemeral Render instance. A new database cannot recover data erased by earlier deploys.
2. Check the exact pooler host and connect with the application role.
3. Set DATABASE_URL securely in Render when the compatible image is ready.
4. Publish this branch and verify /health reports storage=postgresql.
5. Create an isolated test record, reconnect/restart, verify it persists, then remove the test record.
6. Keep guest access enabled until the user requests restoring mandatory login.

The configured PostgreSQL backend fails closed if unavailable; it never silently writes to temporary SQLite. SQL values stay bound parameters. Mutations that previously used BEGIN IMMEDIATE use a transaction-level advisory lock.

## Validation
- Seven adapter unit tests, including parameter binding, returned IDs, transaction rollback and no fallback on PostgreSQL failure.
- Guest API smoke checks: training and operator/mechanic tests, session isolation and protected admin endpoints.
- Captured application SQL replayed against the new private PostgreSQL schema inside a rolled-back transaction.
