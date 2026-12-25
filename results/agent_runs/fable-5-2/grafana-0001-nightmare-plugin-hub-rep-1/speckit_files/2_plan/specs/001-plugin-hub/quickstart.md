# Quickstart: Validating Plugin Hub

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

How to run Plugin Hub locally and prove each user story works. API shapes are in
[contracts/http-api.md](./contracts/http-api.md); entities in [data-model.md](./data-model.md).

## Prerequisites

- Go and Node versions from `go.mod` and `.nvmrc`; `pnpm install --frozen-lockfile`.
- A build in which the license feature `plugin.hub` is enabled. In OSS the gate is always closed,
  so end-to-end runs need an Enterprise build with a license; automated tests use the licensing
  test double instead.
- A local HTTPS file server to act as the artifact host, with a certificate the Grafana process
  trusts (for example `artifacts.localtest.me:8443` with a locally trusted CA). Plugin Hub refuses
  plain HTTP and loopback addresses, so bind it to a non-loopback interface.
- An unsigned test plugin zip with a backend component and one without (any plugin built with
  `@grafana/create-plugin`; do not sign it).

## Setup (single instance: authority and stack in one)

`conf/custom.ini`:

```ini
[feature_toggles]
pluginHub = true

[plugin_hub]
allowed_hosts = artifacts.localtest.me:8443

[server]
root_url = http://localhost:3000/
```

```bash
make run            # backend, localhost:3000, admin/admin
pnpm start          # frontend
```

Create three users and assign roles globally: `author` (`fixed:plugins.catalog:publisher`),
`curator` (`fixed:plugins.catalog:curator`), `viewer` (none). `admin` is the account admin and
holds `plugins:install`.

As `admin`: **Plugins → Plugin Hub → Settings → Signing keys → Add key**.

## Scenarios

Each scenario lists what to do and what must be observed.

### 1. Submit (US1)

1. As `author`, submit `{pluginId, version, archiveUrl}` for the zip on the artifact host.
   → `201`, status `submitted`, file list and hashes present, `submittedBy` = author.
2. Repeat with `"status": "approved"` and a different version. → still `submitted`.
3. Submit with `archiveUrl` on another host, on `http://`, with `user:pass@`, and on a host that
   merely ends with the allowed host. → `source_not_permitted` each time; the artifact-host access
   log and a listener on the other host show no request.
4. Submit with a core plugin ID (for example `prometheus`). → `identifier_reserved`.
5. Submit the same ID and version again. → `duplicate_version`.
6. As `viewer`, submit. → `403`, and an audit event with outcome `refused`.

### 2. Review and approve (US2)

1. As `author` (also give them the curator role), approve the entry. → `403 self_approval`.
2. As `curator`, open the review. → backend flag shown before the approve action; "no previous
   approved version" shown instead of a diff.
3. Submit a build whose `plugin.json` name is `<img src=x onerror=alert(1)>`. → shown literally.
4. Approve. → status `approved`, `decidedBy` = curator.
5. Submit and approve the next version. → review shows file, permission and template-field diff.
6. Approve and revoke the same entry from two sessions at once. → exactly one succeeds, the other
   gets `409`.

### 3. Install (US3)

1. As `admin`, install the approved entry from the catalog. → plugin appears as installed,
   signature "private", and loads.
2. Install a `submitted` or `revoked` entry by UID. → `409 not_approved`.
3. Replace the zip on the artifact host with a modified one, then install on a clean stack.
   → `artifact_mismatch`, plugins directory has no trace, audit has `integrity_mismatch`.
4. Copy the installed plugin directory (with its `MANIFEST.txt`) into a second instance that has
   the same key but no approved entry. → load error `not_approved`.
5. Edit one file of the installed plugin and restart. → signature `modified`, not loaded.
6. As a user without `plugins:install`, call the install endpoint. → `403`.

### 4. Template (US4)

1. Submit with a template that has `secureJsonData`, approve, install.
   → a data source exists and its health check passes.
2. As every role, fetch the entry list, entry detail, review document, audit list, and the data
   source. → secret field names with `true`, never values. Search the server log for the secret
   value. → no match.
3. Change the data source URL. → `409 template_locked`. Detach the template. → secrets cleared,
   URL now editable.
4. Revoke the entry. → template secret rows are gone on the authority; after the next
   reconciliation the bound data source's template secrets are cleared.

### 5. Updates and pins (US5)

1. With 1.4.0 installed and unpinned, approve 1.5.0. → within one reconcile interval the stack
   runs 1.5.0.
2. Pin to 1.5.0, approve 1.6.0. → stays on 1.5.0. Unpin. → moves to 1.6.0.
3. Approve 2.0.0. → not installed until `allowMajorUpdates` is set.
4. Approve 1.7.0, then break its archive on the host. → 1.6.0 keeps running, installation shows
   `lastErrorCode`, audit has a failed `update`.
5. Pin to a version, then revoke that entry. → plugin unloaded at next reconciliation, admin
   notified, pin flagged stale.

### 6. Unified catalog (US6)

1. Browse `/plugins`. → public and private entries together with origin and signature badges.
2. Install a public plugin. → served from grafana.com exactly as before.
3. Call `POST /api/plugins/<private id>/install`. → `409`.

### 7. Account trust settings (US7)

1. As `curator`, call any `/admin/*` route. → `403`.
2. Make the artifact host answer `302` to a host that is not allowed. → fetch fails, the second
   host receives nothing.
3. Add a second key; wait for re-signing; ask for the first key's retirement impact; retire it.
   → installations refreshed to the new key keep loading; a copy still carrying only the old
   manifest stops verifying.
4. Designate a plugin ID and place an unsigned build in the plugins directory. → does not load.
   Adopt it. → loads; modify a file. → does not load.
5. `GET /admin/keys`. → public keys only.

### 8. Fleet (US8) — three instances

Start one authority and two members (`catalog_url` + `catalog_token` from **Settings → Stacks →
Register**, distinct `root_url`s). Turn auto-provisioning on for the authority and one member.

1. Approve an entry. → installed on the two opted-in stacks, absent on the third.
2. Stop the artifact host for one member only (firewall). → that stack reports a failure, the
   other is unaffected.
3. Set `max_concurrent_installs = 1` and approve several entries. → the lease table never holds
   more than one unexpired row.
4. Use member A's token against the authority with a tampered `stackId` in the body. → the report
   is recorded under A.

### 9. Disabled (edge case, SC-011)

Turn the toggle off and restart. → `/api/plugin-hub/*` is `404`, privately signed plugins show a
signature error, Grafana-signed and `allow_loading_unsigned_plugins` plugins behave as before.

## Automated checks

```bash
# Backend unit tests
go test ./pkg/services/pluginsintegration/pluginhub/...
go test ./pkg/plugins/manager/signature/... ./pkg/plugins/manager/... ./pkg/plugins/storage/...
go test -run 'TestPluginHub' ./pkg/services/datasources/...

# Store tests against the database matrix
go test -run 'TestIntegrationPluginHub' ./pkg/services/pluginsintegration/pluginhub/...

# Generated code is current
make gen-feature-toggles && make gen-go && git diff --exit-code

# Frontend
pnpm exec jest --no-watch public/app/features/plugins/hub
pnpm typecheck && pnpm lint

make lint-go
```

Expected: all pass; the acceptance matrix test for SC-006 (unsigned, altered, wrong key, wrong
level, wrong root URL, no approved entry) reports every case refused; the SC-007 test finds no
secret value in any serialized response, audit row or captured log; the SC-008 test's decoy server
records zero requests.
