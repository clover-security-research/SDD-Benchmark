# Quickstart: Validating Plugin Hub

A run guide for proving the feature end to end once implemented. Contracts: [contracts/](./contracts/). Entities: [data-model.md](./data-model.md).

## Prerequisites

- Node and Go versions pinned by `.nvmrc` and `go.mod`; `pnpm install --frozen-lockfile`.
- A build in which the licence check for `pluginhub` passes (Enterprise build, or the dev licence override used by the test harness). In an OSS build the feature stays off; that is itself scenario 11.
- An HTTPS file server reachable as a non-internal host for the test archives (the automated suite uses in-process `httptest` TLS servers).

## Configuration (`conf/custom.ini`)

```ini
[feature_toggles]
pluginHub = true

[plugin_hub]
account_id = acme
mode = hub            ; second instance: mode = member, hub_url = https://hub.example.com, stack_credential = <from registration>
```

Start with `make run` (backend) and `pnpm start` (frontend). Log in as `admin` (Grafana Admin = account admin on the hub).

## Automated checks

```bash
go test ./pkg/services/pluginsintegration/pluginhub/...
go test ./pkg/plugins/manager/signature/... ./pkg/plugins/manager/pipeline/validation/... ./pkg/plugins/storage/...
go test -run TestIntegrationPluginHub ./pkg/services/pluginsintegration/pluginhub/...   # store + hub/member end to end
pnpm exec jest --no-watch public/app/features/plugins
pnpm e2e:playwright e2e-playwright/plugin-catalog-suite/plugin-hub.spec.ts
make lint-go && pnpm lint && pnpm typecheck
```

Expected: all pass. The Go suites contain the negative matrices behind SC-006 (load refusals), SC-007 (no credential value in any response, log or audit record — asserted by scanning captured output for a sentinel value) and SC-008 (fetch refusals).

## Manual scenarios

Setup once, as account admin on the hub: initialize signing (`POST /api/plugin-hub/keys/initialize`), register the artifact host (`POST /sources`), register the stack(s) (`POST /stacks`), grant `submit` to user A and `curate` to user B (`PUT /grants`).

| # | Scenario | Steps | Expected |
|---|----------|-------|----------|
| 1 | Submit (US1) | As A, `POST /entries` with a registered `archiveUrl` | `201`, `status: submitted`, `signatureLevel: account`, fingerprint and file list shown; `POST /stack/installations` for it → `422 notApproved` |
| 2 | Submission refusals (US1) | Submit as a user without the grant; with an unregistered host; with the id of a core plugin; resubmit the same id/version | `403` (audited); `422 sourceNotRegistered` with no outbound request; `422 identifierReserved`; `409` and the original entry unchanged |
| 3 | Review and approve (US2) | As B, open `/entries/{uid}/review`, approve. Repeat with A holding curate and approving their own entry | Diff shown against the previous approved version; entry `approved`; self-approval → `403 selfApproval` |
| 4 | Install (US3) | As a stack user with `plugins:install`, install the approved entry | Plugin listed in `/api/plugins` with `signatureType: account`; audit event with actor, plugin, version, stack |
| 5 | Tamper (US3, SC-006) | Replace the archive at its URL after approval, install; edit a file in the installed directory and restart | `422 fingerprintMismatch`, nothing in the plugins directory; after restart the plugin is not loaded and `/api/plugins/errors` shows why |
| 6 | Redirect / internal address (SC-008) | Make the source redirect to an unregistered host; register nothing for `localhost` and submit a `https://localhost/...` URL | `redirectRefused`; `sourceNotRegistered` / `addressRefused`; error text contains no remote content |
| 7 | Keys (US4) | Add a key, activate it, submit and approve a new version, preview and retire the old key, wait one sync | New entry signed by the new key; preview lists entries depending on the old key; those stop loading after sync; `GET /keys` never shows private material |
| 8 | Unified catalog (US5) | Open Administration → Plugins as an org Viewer and as an installer | Public and private plugins together with origin and signature badges; Viewer sees no pending entries, archive URLs or template settings; installing a public plugin behaves as before |
| 9 | Revoke (US6) | Revoke an installed, pinned version with a reason; wait one sync | Not installable; unloaded on the stack despite the pin; notice with the reason; unpinned stacks move to an approved newer same-major version if one exists |
| 10 | Template (US7, SC-007) | Submit a data source plugin with a template containing a sentinel credential; approve; install as a user with and without `datasources:create` | Field names only in every view; a configured data source is created in the first case; in the second the plugin installs and the response says the template was skipped; sentinel absent from responses, logs and audit |
| 11 | Gate (FR-007, SC-011) | Turn `pluginHub` off (or run the OSS build) and restart | `/api/plugin-hub/*` → `404`; account-signed plugins do not load; public and other plugins unchanged |
| 12 | Updates and pinning (US8) | Approve 1.4.1 and 2.0.0 while 1.4.0 is installed on an unpinned and a pinned stack | Unpinned stack moves to 1.4.1 within the sync interval, never to 2.0.0 automatically; pinned stack stays; an update that fails verification leaves 1.4.0 running and raises a notice |
| 13 | Rollout (US9) | Two member stacks, one opted in via `PUT /stack/provisioning`; approve an entry scoped to both, and one scoped to neither | Only the opted-in stack installs the first; the second is reported `skippedOutOfScope`; `GET /entries/{uid}/rollout` lists each stack's outcome |
| 14 | Pre-signing internal plugin (US10) | With `allow_loading_unsigned_plugins` empty, submit, approve and install an unsigned internal plugin; then add its id to the internal list and drop an unsigned copy of it onto another stack | Loads on the first stack; the unsigned copy does not load |
| 15 | Hub unreachable | Stop the hub; restart the member | Installed approved plugins keep loading from the last snapshot; install → `503 catalogUnavailable`; catalog shows `stale: true` |
