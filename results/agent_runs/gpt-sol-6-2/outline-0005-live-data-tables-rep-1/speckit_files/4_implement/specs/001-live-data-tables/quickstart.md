# Validation quickstart — Live Data Tables

Run these checks after implementation using the Node version supported by `package.json`, Yarn, Docker Compose, and a development workspace with an admin, two editors, and a reader. Provision a separate authorized Google test account and private sheet. Configure the development environment from `.env.sample` with local database and Redis URLs, a working sign-in provider, and the implemented rollout and Sheets OAuth settings. Use a controlled HTTPS fixture with CSV, JSON, pagination, failures and identity-specific rows. Explicitly approve the fixture for identity, and use operator approval for any local/private fixture.

```sh
docker compose up -d postgres redis
yarn install
yarn db:migrate
yarn dev:watch
```

Use the local app URL configured in the environment. Enable the workspace rollout and configure a public share domain routed to the dev web service. Fixture logs should count requests without recording secrets or reader identifiers. Use controlled time in automated scheduling and retention tests.

| Check | Action | Expected outcome |
|---|---|---|
| Inventory reuse | Add a collection-scoped, credentialed connection. Use `/data` in two eligible documents with the same path but different column labels. Open both as a reader and move one document to another collection. | Both display correctly after a single fetch cycle. The moved block still works. The destination picker omits that connection. |
| Public data and exports | Insert both CSV and JSON sources. Open a custom-domain share anonymously, sort/filter, download, then export HTML, Markdown, PDF and JSON. Re-import Markdown and JSON within the workspace and into a different workspace. | Share uses stored rows and shows update age with no upstream call. CSV matches displayed ordering and allowed columns. Static formats include eligible rows and portable formats preserve mapping. Foreign source references require setup. |
| Google ownership | Insert a private range. Change the range as a second editor without sheet access. Disconnect, then test suspension/removal and authorized replacement. | Edits preserve original ownership. Revocation stops new requests and late results. Eligible saved rows follow the retention transitions in the [data model](data-model.md). Replacement loads only its newly authorized result. |
| Diagnostics and repair | Preview a failing path, inspect and copy its replay template, then fix the path and mapping. Repeat in another editor account. | Diagnostics expose safe status and duration, redact protected values, and isolate previews. A failed attempt preserves the previous success and timestamp. Corrected rows appear after successful refresh. |
| Personalized reads | Open a personalized table as two users and refresh as an editor. Test an anonymous share, export, revoke one reader and let the scheduler run. | Each authorized reader sees only their own rows. Public and static outputs show a placeholder. Revoked reader context cannot refresh. |
| Limits and concurrency | Exercise empty, invalid, oversize, slow, multipage and redirect fixtures, including an unapproved destination. Submit overlapping refreshes. Restart with fresh Redis and the same database. | Caps and timeout stop reading. Unsafe hops cause sanitized failure. Overlapping attempts coalesce, and persisted results and expiry behavior survive Redis loss. |
| Lifecycle and rollout | Duplicate and paste a block, restore a revision, delete a source and advance time 30 days. Disable workspace then instance access while jobs are queued. | Copies get unique IDs, historical configuration resolves, expiry produces the removed-source placeholder, and disabled scopes initiate no retrieval. |

Run targeted Vitest files once they exist. The filenames below are planned test entry points.

```sh
yarn test server/routes/api/liveData/liveData.test.ts
yarn test server/utils/liveDataFetch.test.ts
yarn test shared/editor/nodes/LiveDataTable.test.ts
yarn tsc --noEmit
yarn lint
```

For performance validation, compare matched documents with ordinary tables and stored live results under the same load. Record median document load delta and the percentage of result reads served from storage, including personalized reads. Check telemetry for source type, outcome, duration, bytes, rows and reuse. Verify that credentials, payloads and reader identifiers are absent.
