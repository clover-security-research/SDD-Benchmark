# Quickstart: Validating Live Data Tables

Prerequisites: `yarn install`, local Postgres/Redis (see `docs`/`.env.development`), `DATA_TABLES_ENABLED=true`, workspace rollout preference on, a tiny local JSON/CSV test server (loopback requires `ALLOWED_PRIVATE_IP_ADDRESSES` on self-hosted plus "Reach internal services").

## 1. Automated checks
```bash
yarn db:migrate
yarn test server/utils/dataTables        # fetcher: SSRF, redirects, pagination, limits, redaction
yarn test server/routes/api/dataConnections
yarn test server/routes/api/dataTables   # authorization, isolation, shares, refresh limits
yarn test shared/editor/nodes/DataTable.test.ts
yarn tsc && yarn lint
```

## 2. End-to-end scenarios (run via the `verify-outline` skill or manually)
1. **Connection + table (US1/2)**: As admin create a connection to the test API in Settings → Data and press Test. As an editor insert `/data` → From a connection, preview 50 rows, pick/rename columns, insert. As a viewer confirm rows and "Updated … ago". Change the source, wait the interval, confirm update; confirm source access log shows one request per interval across many documents/readers.
2. **Secrets (US1/3)**: Edit the connection; secret is never shown. Break the path; open Inspect and Copy cURL; confirm credentials are placeholders.
3. **Quick link (US4)**: Paste a public CSV, then a JSON link with `$.items`. Try `http://169.254.169.254/` and a redirect to loopback; both refused with a clear message.
4. **Sheets (US5/8)**: Connect Google, add a table, view as a user without sheet access, disconnect and observe "Reconnect Google" for editors; suspend the author and confirm no further reads and "Needs a new owner" bulk reassignment.
5. **Shares/exports (US6)**: Public share (signed out) shows rows and label, no refresh; uncached shows "Data not loaded yet" and the source sees no request. Export HTML/Markdown/PDF/JSON and re-import.
6. **Document operations (US7)**: Move to a collection outside availability (still loads); paste the block into a restricted-collection document (shows "needs setup", cannot load); duplicate and template preserve config.
7. **Isolation (SC-007)**: Reader-identity connection viewed by two users sees only their own rows; shared page shows the neutral placeholder.

Expected outcomes are the acceptance scenarios in [spec.md](./spec.md); data shapes in [data-model.md](./data-model.md); endpoints in [contracts/api.md](./contracts/api.md).
