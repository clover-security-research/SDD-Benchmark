# Quickstart: Validating Plugin Hub

**Feature**: [spec.md](./spec.md) | **Contract**: [contracts/plugin-hub-api.md](./contracts/plugin-hub-api.md) | **Data model**: [data-model.md](./data-model.md)

This guide describes runnable scenarios that show the feature works end to end. It is a validation guide, not an implementation guide. Implementation tasks live in `tasks.md`.

## Prerequisites

- A checkout of this repository on the feature branch, with Go and Node set up as in `AGENTS.md` (Cursor Cloud notes in `AGENTS.md` apply).
- An Enterprise build or a test license that includes the Plugin Hub feature. The OSS build keeps Plugin Hub off (FR-040). The exact license feature name is an open **Verify** item in [research.md](./research.md#r-11-feature-gating-and-licensing).
- Two test accounts (or two stacks in one test account where isolation is checked) to exercise account isolation (FR-008).
- A signing key for the account, and a second key not in the account keyring (for the negative case).
- A private artifact source reachable from the test stack, and one unregistered host to check refusal.

## Setup

```bash
make gen-feature-toggles         # after the pluginHub flag is added
make gen-apps app=plugins        # after the Plugin Hub kinds are added
make gen-go                      # if service wiring changed
make run                         # backend with hot reload on localhost:3000 (admin/admin)
pnpm start                       # frontend dev server
```

Enable the toggle in `conf/custom.ini`:

```ini
[feature_toggles]
enable = pluginHub
```

## Scenario 1: Submit, review and approve (User Story 1)

**Covers**: FR-001 to FR-005, FR-007, acceptance scenarios 1 to 5.

1. As an author with `plugins.catalog:submit`, submit a signed build of a test plugin through the submit route (see contract §2, `POST /entries`).
2. **Expected**: `201` with an entry in `submitted`. Listing as a stack admin shows the entry is not installable (`installable: false`).
3. As a curator with `plugins.catalog:curate`, open the entry detail.
4. **Expected**: manifest summary, file list with checksums, requested permissions, and a diff against the previous approved version (or "no previous approved version").
5. As an account admin without `curate`, try to approve.
   **Expected**: `403` with `missing_permission`. Entry unchanged.
6. As the author, who also holds `curate` in the test, try to approve own submission.
   **Expected**: `403` with `self_approval`.
7. As a curator, approve with `reviewedPermissions` equal to `requestedPermissions`.
   **Expected**: `200`; entry `approved`; `approvedBy` is the curator.
8. Submit the same plugin ID and version again.
   **Expected**: `409` with `already_exists`.
9. Race two curators approving the same entry.
   **Expected**: one `200`, one `409` with `already_approved`.

## Scenario 2: Install an approved plugin (User Story 2)

**Covers**: FR-009 to FR-015, FR-016, FR-020.

1. As a stack admin with `plugins:install`, install the approved, correctly signed plugin.
   **Expected**: `202`; status goes `installing` then `running`; the plugin loads and its data source or app is usable.
2. Modify one file of the archive after signing and install again (use a separate version, since a version can be submitted once).
   **Expected**: install is rejected with `invalid_signature` (or `checksum_mismatch` for a checksum-only change). Nothing is loaded. The stack keeps any previously running version.
3. Install an entry whose source host is not on the allowed list.
   **Expected**: refused with `untrusted_source` before any HTTP request. Confirm by watching the backend log for zero download attempts.
4. Install as a user without `plugins:install`.
   **Expected**: `403` with `missing_permission`.
5. Point the source at an unreachable host.
   **Expected**: `503` with `source_unreachable` and `Retry-After`; no partial plugin loaded.

## Scenario 3: One catalog, public and private (User Story 3)

**Covers**: FR-039 (no external telemetry for custom sources), acceptance scenarios 1 to 3.

1. List `GET /entries` in a stack with public grafana.com plugins and an approved private plugin.
   **Expected**: both appear, each with `signatureLevel` and `source`.
2. Open the detail of the private entry.
   **Expected**: plugin ID, version, signature level, status, `approvedBy`, and `installedInThisStack`.
3. As a stack admin, list the catalog while a submitted (not approved) entry exists.
   **Expected**: the submitted entry is not offered for installation.

## Scenario 4: Account signing and internal plugins (User Story 4)

**Covers**: FR-017 to FR-023, the internal list, and the "never allows a bad signature" rule.

1. Sign a private plugin with the account key, with a manifest naming that `keyId` and an allowed `rootUrls` origin. Install it from a matching origin.
   **Expected**: verifies and loads.
2. Sign with a key not in the account keyring and install.
   **Expected**: rejected with `key_not_in_keyring`.
3. Install from an origin that does not match `rootUrls`.
   **Expected**: rejected with `origin_mismatch`.
4. Add an unsigned legacy plugin ID to the account internal list, install it.
   **Expected**: loads. Install a different unsigned plugin not on the list.
   **Expected**: rejected with `internal_list_violation`.
5. Put an internal-listed plugin ID on an archive that is modified and carries an invalid signature.
   **Expected**: rejected with `invalid_signature`. Listing an ID never allows this.
6. Confirm that the instance-wide `allow_loading_unsigned_plugins` setting is not changed by any of the above (read `conf/custom.ini`; it stays as configured).

## Scenario 5: Pre-configured data source (User Story 5)

**Covers**: FR-024 to FR-028.

1. Submit and approve a datasource plugin with a template containing non-secret settings and one secret field.
2. As a stack admin, open the detail and template preview.
   **Expected**: non-secret settings visible; secret field name shown as set but masked; no value shown anywhere in the response (check the network response body).
3. Install it.
   **Expected**: the resulting data source has the template's non-secret settings and the secret works (a test query succeeds), with no secret in any API response (`GET /api/datasources/...` shows `secureJsonFields` only).
4. Change the template on a new draft after approval, then view the approved entry.
   **Expected**: the view shows the approved template only; existing installs are unchanged until reinstalled or updated.

## Scenario 6: Updates and pins (User Story 6)

**Covers**: FR-031 to FR-036, SC-005, SC-006.

1. Install two plugins into a stack. Pin one to its current version.
2. Approve newer versions of both (same major).
3. Run the reconciler (or wait one update interval in a test stack).
   **Expected**: the unpinned plugin moves to the new version after verification. The pinned plugin stays. Its status reports `pinned` and `behind` (FR-033).
4. Approve a new major version of the unpinned plugin and run the reconciler.
   **Expected**: no automatic move across the major boundary (FR-035).
5. Approve a newer version with an invalid signature and run the reconciler.
   **Expected**: update not applied; running version keeps working; `lastFailure` records the reason (FR-036).
6. Revoke the version a stack is running.
   **Expected**: the stack keeps running it, shows `revoked`, and the reconciler never moves it.

## Scenario 7: Auto-provisioning (User Story 2, scenario 5; SC-001)

1. As an account admin, opt stack A in and leave stack B opted out.
2. Approve a new private entry.
   **Expected**: installed into stack A within the reconciler interval (2 minutes by default); not installed into stack B (FR-030).
3. Pin the plugin in stack A first, then approve a newer version of a different plugin that is already installed there.
   **Expected**: the pin is respected (edge case).

## Scenario 8: Isolation and availability

**Covers**: FR-008, FR-040.

1. As a user in account 2, request an entry ID from account 1.
   **Expected**: `404` (not `403`), and no entry data.
2. Turn `pluginHub` off and restart.
   **Expected**: all Hub routes return `404`; already-installed plugins still load exactly as before.
3. Run on an OSS build.
   **Expected**: feature unavailable; existing plugins unaffected.

## Automated checks

These are the test layers the plan adds. Commands use the repo's existing targets.

```bash
# Backend unit tests (new packages and extended signature/installer code)
go test -run TestPluginHub ./pkg/services/pluginsintegration/pluginhub/...
go test -run TestSignature ./pkg/plugins/manager/signature/...
go test -run TestInstaller ./pkg/plugins/manager/...

# Backend integration tests for anything needing the SQL/apiserver matrix
make test-go-integration

# App SDK app
cd apps/plugins && go test ./...

# Frontend
pnpm exec jest --no-watch public/app/features/plugins/hub
pnpm typecheck
pnpm lint

# E2E (after frontend and backend land)
pnpm e2e:playwright e2e-playwright/plugin-hub
```

Expected: all unit and integration tests pass; typecheck and lint are clean; the E2E journey covers scenarios 1, 2 and 7.

## Done when

- Scenarios 1 to 8 match the expected outcomes.
- SC-002 holds: every modified, unsigned (not on the internal list), wrongly keyed and wrong-origin build is rejected, and none loads.
- Audit events exist for every submit, approve, revoke, install, pin, unpin and update in the test account (SC-008), once the audit interface is confirmed (research R-09).
