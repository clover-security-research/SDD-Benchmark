# Quickstart: Validating Plugin Hub

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

How to prove the feature works once implemented. Request and response shapes are in
[contracts/plugin-hub-api.yaml](./contracts/plugin-hub-api.yaml); manifest rules in
[contracts/signed-manifest.md](./contracts/signed-manifest.md); settings and permissions in
[contracts/rbac-and-settings.md](./contracts/rbac-and-settings.md); tables in [data-model.md](./data-model.md).

## Prerequisites

- Go and Node versions per `go.mod` and `.nvmrc`; `pnpm install --frozen-lockfile`.
- After backend changes: `make gen-go` (Wire), `make gen-feature-toggles`, `make swagger-gen`; after frontend
  strings: `make i18n-extract`.
- A build whose licensing service reports the `pluginHub` feature. The OSS licensing service reports no features,
  so manual scenarios need an Enterprise build; automated tests use `licensingtest`.
- An HTTPS artifact host you control (any static file server with a certificate the instance trusts).

## Setup (single instance = authority and its only stack)

`conf/custom.ini`:

```ini
[feature_toggles]
pluginHub = true

[plugin_hub]
account_id = acme
account_name = Acme
artifact_store_url = https://artifacts.acme.example/
```

Start with `make run` and `pnpm start`. Create three users: **author** (`fixed:plugins.catalog:submitter`),
**curator** (`fixed:plugins.catalog:curator`), **stack admin** (`plugins:install`), plus the Grafana admin as account
admin.

Prepare a test plugin:

1. As account admin, `POST /api/plugin-hub/keys` with a label → a managed key is created.
2. Build any small data-source plugin; compute SHA-256 of each file.
3. `POST /api/plugin-hub/signing/sign` with the file digests and `rootUrls: ["http://localhost:3000/"]`; save the
   response as `MANIFEST.txt` in the plugin directory, zip it, upload to the artifact host as `orders-1.0.0.zip`.
4. Repeat for `1.1.0` and `2.0.0`.

## Automated checks

```bash
# pkg/plugins module: trust domains, verified install with rollback, extraction limits
go test ./pkg/plugins/manager/signature/... ./pkg/plugins/manager/ ./pkg/plugins/storage/...

# Hub service
go test ./pkg/services/pluginsintegration/pluginhub/...
go test ./pkg/services/pluginsintegration/keyretriever/...

# SQL stores across the database matrix
go test -run TestIntegration ./pkg/services/pluginsintegration/pluginhub/store/...

# Frontend
pnpm exec jest --no-watch public/app/features/plugins/hub public/app/features/plugins/admin

make lint-go && pnpm lint && pnpm typecheck
```

## Scenarios

Each maps to a user story or success criterion. "Expect" is the pass condition.

### 1. Submit (US1)

| Step | Expect |
|---|---|
| Author submits `https://artifacts.acme.example/orders-1.0.0.zip` | 201, `status: submitted`, `signatureLevel: private`; author and curator see it; stack admin does not |
| Submit the same URL again | 409 `duplicate_version` |
| Submit an archive with `MANIFEST.txt` removed / one file altered / signed by a key not in the keyring | 400 with `signature_missing` / `files_modified` / `signature_key_unknown`; no entry |
| Submit a build whose `plugin.json` ID is a core plugin ID (for example `prometheus`) | 400 `plugin_id_reserved` |
| Stack admin (no submit permission) submits | 403; no event with outcome success |

### 2. Review and approve (US2)

| Step | Expect |
|---|---|
| Curator opens the review view of 1.0.0 | Manifest summary, file list, requested permissions, backend flag, source; `previousApproved: null` |
| Give the author the curator role too; author approves own entry | 403 `self_approval` |
| Curator approves | `status: approved`, approver recorded; stack admin now sees it |
| Two curators approve/decline 1.1.0 at the same moment | Exactly one succeeds, the other gets 409 |
| Look for any way to change an approved entry's URL, artifact or template | No such operation exists; re-submitting the version → 409 |

### 3. Install (US3)

| Step | Expect |
|---|---|
| Stack admin installs approved 1.0.0 | 200; plugin listed in `/api/plugins` with a valid `private` signature; usable |
| Install a `submitted` entry / a `revoked` entry | 409 `entry_not_approved`; nothing in the plugins directory |
| Replace the zip on the artifact host with different bytes, then install on a fresh instance | 400 `artifact_digest_mismatch`; plugins directory unchanged; a `refused` event with that reason |
| Catalog browse page | Private entry shows "Verified by your account"; public plugins show "Verified by Grafana" |
| `POST /api/plugins/<private id>/install` (the public install API) | 409 |
| With the toggle off, repeat any call | 404; previously installed public plugins still load |

### 4. Fetch rules (SC-009)

Run against a local TLS test server (these are the `fetch` package tests; reproduce manually if desired):

| Case | Expect |
|---|---|
| URL on a host that is not registered | Refused `source_not_permitted`; test server receives no request |
| Permitted host answers 302 to an unregistered host | Refused `source_redirect_not_permitted`; second host receives no request |
| Permitted host name resolves to `127.0.0.1`, `169.254.169.254`, or `10.0.0.5` (not marked internal) | Refused `source_address_not_permitted`; no connection made |
| Same `10.0.0.5` host registered with `internal: true` | Fetch proceeds |
| `http://` URL, URL with userinfo, host with a different port | Refused `source_not_permitted` |
| Manifest `assets` entry on an unregistered host | Asset not fetched; submission refused `asset_not_permitted` |
| Archive with `../` member, an escaping symlink, or exceeding size limits | Refused `archive_unsafe` / `artifact_too_large`; staging directory removed |

### 5. Signing and trust (US6, SC-007)

| Step | Expect |
|---|---|
| With an imported account key, sign a manifest that declares `signatureType: grafana` (or `commercial`) and submit it | 400 `signature_level_mismatch`; dropped into the plugins directory instead, it does not load |
| Manifest `signedByOrg` of another account, or `rootUrls` not matching this instance | `invalid` |
| Register an account key whose key ID equals a Grafana key ID | 409 |
| Retire the key; submit a new version signed with it | 400 `signature_key_retired`; installed plugin still loads |
| Revoke the key | Install and update refused; within one reconcile pass the installed plugin is unloaded, and it does not load after a restart |
| Put a plugin ID in `internal_plugin_ids`, drop an unsigned copy in the plugins directory, restart | Plugin does not load |
| Curator calls any `/keys`, `/hosts`, `/internal-plugins` write | 403 |
| `GET /api/plugin-hub/keys` and every other response | No private key material anywhere |

### 6. Templates (US4, SC-008)

| Step | Expect |
|---|---|
| Submit a data-source plugin with a template containing `secureJsonData: {apiKey: "s3cr3t-marker"}` | 201; response shows `secureFields: {apiKey: true}` only |
| As author, curator, stack admin and a Viewer: list, detail, review, events; search server logs for `s3cr3t-marker` | Never present |
| Submit a template with a panel plugin | 400 `template_not_datasource` |
| Approve and install | A data source exists in the installer's organization, health check passes, marked read-only |
| Try to edit its URL or delete it through the data source API or UI | 403 |
| Uninstall through Hub | Plugin and data source removed |

### 7. Updates and pinning (US5, SC-011)

Use two instances as stacks of the same account if available; otherwise run the pinned and unpinned cases in turn.

| Step | Expect |
|---|---|
| 1.0.0 installed, approve 1.1.0, wait for the next update check | Unpinned stack on 1.1.0; `update` event with actor `system` |
| Pin to 1.0.0 before approving 1.1.0 | Stays on 1.0.0; installation shows `updateAvailable: 1.1.0`, `updateBlockedBy: pin` |
| Approve 2.0.0 | Not installed automatically (`updateBlockedBy: major`); explicit install of 2.0.0 works |
| Leave 1.2.0 only `submitted`, or make its artifact fail verification | Not installed; current version keeps running; `lastErrorCode` set in the second case |
| Revoke the installed version while a newer approved same-major version exists | Unpinned stack moves to it |
| Revoke the version a stack is pinned to | Stack stays; revoked warning shown to stack and account admins |
| Make the new version's backend fail to start | Previous version is running again after the attempt |

### 8. Fleet provisioning (FR-025, SC-002)

Second instance with `catalog_url` pointing at the first, enrolled through `POST /api/plugin-hub/stacks`
(see [contracts/stack-sync.md](./contracts/stack-sync.md)).

| Step | Expect |
|---|---|
| Member opts in to auto-provisioning; curator approves an entry on the authority | Member installs it within a few sync intervals; authority's `/stacks` shows a per-stack outcome |
| Member not opted in | Nothing installed |
| Set `max_concurrent_installs = 1` with several members | Installs proceed one lease at a time; none fail from rate limiting |
| Stop the authority | Member keeps running installed plugins, shows a stale-snapshot warning, installs nothing new |
| Call lifecycle or trust write endpoints on the member | 404 |

### 9. Audit and telemetry (SC-010)

| Step | Expect |
|---|---|
| After the scenarios above, `GET /api/plugin-hub/events` | One event per submit, approve, decline, revoke, install, uninstall, pin, unpin, update, sign, key and host change, with actor, plugin, version, stack, outcome; refusals carry a reason |
| `GET /metrics` | Hub counters and gauges present; no plugin IDs, URLs or secrets in label values |
| `isolated = true` | No request to grafana.com from Hub code paths; Hub usage stats not registered |
