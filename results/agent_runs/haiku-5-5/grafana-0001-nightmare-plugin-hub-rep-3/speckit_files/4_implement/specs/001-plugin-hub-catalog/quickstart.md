# Quickstart: Plugin Hub Validation

**Feature**: `001-plugin-hub-catalog` | **Plan**: [plan.md](./plan.md) | **Contract**: [contracts/plugin-hub-api.md](./contracts/plugin-hub-api.md) | **Data model**: [data-model.md](./data-model.md)

This guide runs the feature end to end and shows the expected outcome of each check. It is a validation guide. Implementation details belong in `tasks.md`.

## Prerequisites

- Enterprise build of Grafana (`ENTERPRISE_EXT_FILE` set so the Enterprise overlay is compiled in), or a Cloud stack with the Enterprise license.
- A valid Enterprise license on the test instance. Without one, Hub stays off (FR-046).
- Go and Node versions as pinned in `go.mod` and `.nvmrc`. Use a login shell (`bash -lc`) for Node so the pinned version is used.
- Backing services as needed: `make devenv sources=postgres_tests,mysql_tests` only for the database matrix.
- Two test stacks (or two orgs) for the fleet checks, one with an installed pinned plugin.
- A test signing key registered as an account key, and a test plugin built and signed with it.

## Setup

```bash
# Install frontend dependencies
pnpm install --frozen-lockfile

# Regenerate code after changes
make gen-feature-toggles
make gen-go
make gen-cue
cd apps/plugins && make generate && cd -
```

Enable the feature in `conf/custom.ini`:

```ini
[feature_toggles]
pluginHub = true
```

Start the backend and frontend:

```bash
make run          # backend on http://localhost:3000 (admin/admin)
pnpm start        # frontend dev server
```

## Scenario 1: Publish and approve (US1)

1. As an author with `submit`, submit a signed build of `test-internal-ds`.
   - **Expect**: `201`, entry `status: submitted`, visible in the review queue.
2. As the same author, open the review view.
   - **Expect**: manifest summary, complete file list, requested permissions, and a `firstVersion` indicator.
3. As the author, try to approve the entry.
   - **Expect**: `409 separation_of_duties`; status unchanged.
4. As a curator (not the author), approve it.
   - **Expect**: `status: approved`, `approvedBy` and `approvedAt` set.
5. As a user without `curate`, try to approve another entry.
   - **Expect**: refused; status unchanged (US1 scenario 4).
6. Submit the same `pluginID` and version again.
   - **Expect**: `409 duplicate_version` (FR-005).
7. Submit a build with a tampered file or no signature.
   - **Expect**: `422 signature_modified` or `signature_missing`; no entry created (US1 scenario 6).

## Scenario 2: Install with signature enforcement (US2)

1. As a stack admin with `install`, install the approved entry into a stack.
   - **Expect**: `202`, then operation `installed`; plugin is listed as installed and its data source is usable in a dashboard.
2. Modify one byte of an installed archive's file (in a test copy) and install from that archive.
   - **Expect**: `failed` with `signature_modified`; nothing left in the plugins directory (FR-022).
3. Remove the signing key from the account keyring, then trigger a reload.
   - **Expect**: plugin does not load; reason `signature_unverifiable`; no unsigned fallback (FR-017, edge case).
4. Add a manifest `rootUrls` that excludes the install origin, then install.
   - **Expect**: `failed` with `origin_not_allowed`; nothing unpacked (US2 scenario 4).
5. Corrupt one file's checksum in the archive.
   - **Expect**: `failed` with `checksum_mismatch`; unpacking stops; nothing loaded (US2 scenario 5).
6. As a user without `install`, try to install.
   - **Expect**: refused (US2 scenario 6).

## Scenario 3: Template-backed data source (US3)

1. Publish an entry with a template holding a non-secret URL and a secret token.
2. As a stack admin, open the detail view.
   - **Expect**: non-secret settings shown; secret shows as masked placeholder only.
3. Install the plugin.
   - **Expect**: data source created with non-secret settings; secret stored in GSM and not entered by the admin.
4. Read the data source configuration via the API and the UI, as the installing admin and as another user.
   - **Expect**: no plaintext secret in any response (FR-032, SC-006).
5. Change the template on the approved entry, then check an existing stack.
   - **Expect**: existing stack configuration unchanged; the new template applies only to a new install (FR-033).

## Scenario 4: One catalog for public and private (US4)

1. Open the catalog in the UI.
   - **Expect**: public and approved private plugins in one list, each labelled with origin and signature level.
2. Install one public plugin.
   - **Expect**: fetched from grafana.com and verified against Grafana's published key (FR-014).
3. Look for a submitted private entry as a plain org member.
   - **Expect**: not listed as installable (FR-009).
4. Revoke an approved private entry, then view it as a stack admin.
   - **Expect**: shown as revoked; cannot be newly installed (US4 scenario 4).

## Scenario 5: Internal plugins without the unsigned switch (US5)

1. With `allow_loading_unsigned_plugins` unset, load an unsigned plugin that is not on the account list.
   - **Expect**: does not load.
2. Designate its ID as an internal plugin, then reload.
   - **Expect**: loads. Other unsigned plugins still do not load. The instance-wide switch is still off (FR-016).
3. Sign the designated plugin with the account key, then reload.
   - **Expect**: loads and its signature is verified.
4. Modify the signed content of the designated plugin, then reload.
   - **Expect**: does not load (`signature_modified`). Being designated never bypasses a present signature (FR-015).
5. Remove the ID from the designation list, then reload the unsigned plugin.
   - **Expect**: does not load on its next load attempt (US5 scenario 5).

## Scenario 6: Updates and pins (US6)

1. Approve version 1, install it in stack A and stack B. Pin the plugin in stack B.
2. Approve version 2 of the same plugin.
   - **Expect**: after the update cycle (or a manually triggered run in test), stack A is on version 2 and stack B stays on version 1 (SC-008).
3. Approve a version 3 with a bad signature in a test copy, then run the update cycle.
   - **Expect**: stack A keeps its installed version and reports the failure to the admin and the audit log (FR-037).
4. Approve a version 3.0.0 major upgrade (from 2.x).
   - **Expect**: no automatic update; the stack admin is shown an available upgrade (FR-038).
5. Unpin stack B, run the update cycle.
   - **Expect**: stack B moves to the latest approved version within its major version (US6 scenario 5).
6. Revoke the plugin, run the update cycle.
   - **Expect**: no update applied; installed copies flagged as revoked, not uninstalled (FR-041).

## Scenario 7: Feature off and license lapse

1. Set `pluginHub = false`, restart.
   - **Expect**: no Hub endpoints listed; existing instance-local plugins load as before (FR-047, SC-011).
2. Re-enable the toggle, remove the license, restart.
   - **Expect**: installed Hub plugins keep loading; new installs, submissions, approvals, and updates are blocked with `forbidden_feature_off` (FR-048).

## Automated checks

```bash
# Backend: signature, installer, keyring, Hub services (targeted)
go test -run 'TestValidateSignature|TestInternalDesignation|TestAccountKeyRetriever|TestHubInstall|TestHubUpdater' ./pkg/plugins/... ./pkg/services/pluginsintegration/... ./pkg/services/pluginhub/...

# Backend: time-based logic uses testing/synctest, not sleeps
go test -run TestHubUpdater ./pkg/services/pluginhub/updater/...

# Backend: database matrix (only for tests named TestIntegration*)
make test-go-integration-postgres

# Frontend: admin Hub pages and state
pnpm exec jest --no-watch public/app/features/plugins/admin

# Lint and types
make lint-go
pnpm lint
pnpm typecheck

# End to end
pnpm e2e:playwright e2e-playwright/plugin-hub
```

## Expected outcomes summary

| Check | Expected |
|---|---|
| Hub off | No change in plugin install or load behaviour |
| Approved private plugin installs | Loads, data sources usable, no secret in responses |
| Any tamper, bad key, or bad origin | Not loaded; specific reason shown (SC-004) |
| Disallowed host | Refused before any request (SC-005) |
| Pinned install through update cycles | Version unchanged (SC-008) |
| Logs and audit records | No secret values or credential material (SC-006) |
