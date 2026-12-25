# Quickstart: Plugin Hub Validation

**Feature**: `001-plugin-hub-catalog` | **Plan**: [plan.md](./plan.md) | **API**: [contracts/catalog-api.md](./contracts/catalog-api.md) | **Verification**: [contracts/verification.md](./contracts/verification.md)

This guide shows how to run Plugin Hub locally and check the feature end to end. It does not repeat the design; follow the links for details.

## Prerequisites

- Go toolchain matching `go.mod`, GCC (for SQLite), and Node.js matching `.nvmrc`.
- Dependencies installed: `pnpm install --frozen-lockfile`.
- A Grafana Enterprise license for the test account. Without one, the routes return `404` (FR-041).
- An account signing key pair and a test plugin built and signed with it (the signing tooling already used for private plugins).

## Setup

Enable the toggle in `conf/custom.ini`:

```ini
[feature_toggles]
pluginHub = true
```

Start the backend and frontend:

```bash
make run          # backend with hot reload, localhost:3000 (admin/admin)
pnpm start        # frontend dev server (frontend PR only)
```

Generate code after changing the toggle registry or service wiring:

```bash
make gen-feature-toggles
make gen-go
```

## Scenario 1: Submit, review, and approve (User Story 1)

1. As a user with submit permission, submit the signed build: `POST /api/plugin-hub/entries`. Expect `201` and `status: "submitted"`.
2. Try to install it: `POST /api/plugin-hub/stacks/{stackId}/installations`. Expect `409 not_approved`.
3. As a curator, open the review package: `GET /api/plugin-hub/entries/{entryId}/review`. Expect the manifest summary, file list, requested permissions, and either a diff or `noPriorVersion: true`.
4. As the submitter, try to approve the same version: `POST .../approve`. Expect `403 self_approval_refused`.
5. As a different curator, approve: `POST .../approve`. Expect `status: "approved"` with `approvedBy` set.
6. Confirm the entry lists as installable (`GET /api/plugin-hub/entries?status=approved`).

Expected outcome: the entry was not installable before approval and is installable after (spec Independent Test for US1).

## Scenario 2: Install with signature enforcement (User Story 2)

1. As a stack admin, install the approved entry: `POST /api/plugin-hub/stacks/{stackId}/installations`. Expect `202`, then `state: "installed"`.
2. Check that the plugin loads and its data source or app is available in dashboards, with no restart step outside the normal loader.
3. Modify one file in the installed archive, then trigger an install or update. Expect `422 signature_invalid` (or `verification_failed`), and that the plugin does not load.
4. Corrupt a file's checksum in the manifest, then submit it. Expect `422 verification_failed` naming the file, and no partial install left behind (check that the plugin directory is unchanged).

## Scenario 3: Account keys and internal designation (User Story 3)

1. Add the account signing key: `POST /api/plugin-hub/keyring/keys`. Expect success.
2. Sign a build with that key and install it from its root URL origin. Expect it to load.
3. Sign a build with a key that is not in the keyring. Expect `key_not_in_keyring` naming the key ID.
4. Install from a different origin than the manifest's `rootUrls`. Expect `origin_mismatch`.
5. Retire the key: `POST /api/plugin-hub/keyring/keys/{keyId}/retire`. Try a new install signed with it. Expect `key_retired`. Confirm the already-installed copy still loads.
6. With `allow_loading_unsigned_plugins` unset, designate an unsigned plugin ID: `PUT /api/plugin-hub/designations`. Confirm it loads, and that an `internal_load` audit event is recorded.
7. Undesignate a second unsigned plugin. Confirm it is rejected (`unsigned_not_allowed`), even when the global setting lists it.
8. As a user with only submit permission, try `PUT /api/plugin-hub/designations`. Expect `403`.

## Scenario 4: Mixed catalog and labels (User Story 4)

1. Make one public and one approved private entry visible.
2. `GET /api/plugin-hub/entries`. Expect both items, each with `signatureSource` set to `public` or `account`.
3. Confirm a submitted or revoked private entry does not appear to a stack admin's install options.

## Scenario 5: Template preview and secrets (User Story 5)

1. Attach a template with a non-secret URL and a secret field: `PUT /api/plugin-hub/entries/{entryId}/template`.
2. `GET /api/plugin-hub/entries/{entryId}`. Expect the URL and the secret field name, with no secret value in the response.
3. `GET .../installations/{id}/preview` (after a preview request for the stack). Expect `willBeConfigured` only.
4. Install with `confirmTemplate: true`. Confirm the data source connects using the template.
5. Attach a template with an empty secret. Install. Expect the install to complete with a `secret_not_configured` warning.

Confirm no response contains a secret value: search response bodies for the test secret string. It must not appear.

## Scenario 6: Updates and pinning (User Story 6)

1. Install version `1.0.0` unpinned. Approve `1.0.1`. Run the update check (or wait for the background worker, or use the test hook). Expect the install to move to `1.0.1` only after verification.
2. Pin the plugin to `1.0.0`: `PUT /api/plugin-hub/pins/{pluginId}`. Approve `1.0.2`. Run the update check. Expect the installed version to stay at `1.0.0`.
3. Unpin. Approve `2.0.0`. Run the update check. Expect no automatic install of `2.0.0` and a `major_upgrade_available` flag.
4. Approve a `1.0.3` build with a broken signature. Run the update check. Expect the running version to stay in place and a failure reported.

## Scenario 7: Allowlist (User Story 7)

1. Register an internal host: `POST /api/plugin-hub/allowlist`.
2. Install an approved entry from that host. Expect success.
3. Submit an entry whose archive is on an unregistered host. Expect `422 host_not_allowed`. Confirm in network traces that no connection was made to that host.
4. Add a manifest-listed asset on an unregistered host. Expect the install to be refused before the asset is fetched.
5. Remove the registered host. Confirm already-installed copies keep running, and that future installs and updates from that host are refused.

## Scenario 8: Interrupted install (FR-015)

1. Start an install and kill the process mid-unpack.
2. Restart. Confirm no staged directory is loaded and the stack state is the prior state.

## Automated tests

Backend unit tests (fast, run in the normal suite):

```bash
go test -run 'TestSignature|TestPluginHub|TestAllowlist|TestDesignation' ./pkg/plugins/manager/signature/ ./pkg/services/pluginhub/
```

Backend integration tests across the SQL matrix (requires the devenv databases):

```bash
make devenv sources=postgres_tests,mysql_tests
make test-go-integration-postgres
```

Frontend tests (frontend PR only):

```bash
pnpm exec jest --no-watch public/app/features/plugins
pnpm e2e:playwright e2e/plugin-hub/
```

## Success check

Map results to the spec's success criteria:

| Criterion | Check |
| --------- | ----- |
| SC-001 | All rejected cases in the verification test matrix are rejected, with reasons shown. |
| SC-002 | Fleet of 30 test stacks: median approval-to-installed time under 10 minutes. |
| SC-003 | Single-action install completes for 95% of test installs. |
| SC-004 | No pinned plugin changes version during routine updates. Update lag under 48 hours at p90. |
| SC-005 | Search all catalog, detail, and install responses for secret test values: none found. |
| SC-006 | Each action in the test run has an audit event with actor, plugin, version, and target. |
| SC-007 | Custom-host run: no outbound request carries plugin content or telemetry. |
| SC-010 | Every approval in the test run was made by a user other than the submitter. |
