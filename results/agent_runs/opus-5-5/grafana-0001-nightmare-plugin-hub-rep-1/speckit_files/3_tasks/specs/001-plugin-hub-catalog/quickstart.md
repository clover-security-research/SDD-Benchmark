# Quickstart: Validating Plugin Hub End to End

This guide shows how to check that the feature works once it is implemented. It does not describe how to implement it. Contracts: [http-api](./contracts/http-api.md), [signing-and-verification](./contracts/signing-and-verification.md), [audit-events](./contracts/audit-events.md), [configuration](./contracts/configuration.md). Entities: [data-model](./data-model.md).

## Prerequisites

- The Go and Node toolchains pinned in `go.mod` and `.nvmrc`, plus GCC for SQLite (see AGENTS.md).
- A license with the `pluginhub` feature. For local development, use the test licensing stub that the plugin hub tests provide.
- `conf/custom.ini`:

  ```ini
  app_url = http://localhost:3000/
  [feature_toggles]
  pluginHub = true
  [plugin_hub]
  reconcile_interval = 30s
  ```

- Three users:
  - `admin` (Grafana Admin, which is the account admin and curator)
  - `author` (granted `fixed:pluginhub:submitter`)
  - `viewer` (Viewer)

## Automated checks

```bash
# Backend unit tests (trust roots, strict extract, fetch guard, lifecycle, reconciler, audit redaction)
go test ./pkg/plugins/manager/signature/... ./pkg/plugins/storage/... ./pkg/plugins/repo/fetchguard/...
go test ./pkg/services/pluginsintegration/pluginhub/...
(cd apps/pluginhub && go test ./...)

# CLI signing
go test -run TestSign ./pkg/cmd/grafana-cli/commands/

# API integration (SQLite + DB matrix)
go test -run TestIntegrationPluginHub ./pkg/tests/apis/pluginhub/...

# Frontend
pnpm exec jest --no-watch public/app/features/plugins/hub

# E2E
pnpm e2e:playwright e2e-playwright/plugin-hub/plugin-hub.spec.ts
```

Expected result: everything passes. The negative suites below must show 100% refusal (SC-005, SC-007) and zero secret leaks (SC-006).

## Manual scenarios

Start the server with `make run` and the frontend with `pnpm start`.

### 1. Keyring (US4)

1. As `admin`, run `grafana cli plugins keygen --key-id acme-2026 --name "ACME" --out /tmp/keys`.
2. As `admin`, create a `SigningKey` with the contents of `/tmp/keys/acme-2026.public.asc`. **Expect** `201` and an audit `keyring_change`.
3. As `author`, try the same request. **Expect** `403`.
4. As `admin`, try to create a key whose body contains a private key block. **Expect** `400`.

### 2. Submit (US1)

1. Sign a sample data-source plugin:

   ```bash
   grafana cli plugins sign --key-file /tmp/keys/acme-2026.private.asc --key-id acme-2026 \
     --root-urls http://localhost:3000/ ./sample-ds
   ```

2. Zip the plugin and submit it as `author` with `POST …/namespaces/default/submit`. **Expect** `201` with `status.phase=submitted` and `signatureLevel=private`.
3. **Negative cases.** Each must fail with the error code shown, and no entry must be created:

   | Archive change | Expected code |
   |---|---|
   | One byte of `module.js` changed | `checksum_mismatch` |
   | An unlisted file added | `unlisted_file` |
   | A symlink added | `unsafe_archive` |
   | A `../evil` entry added | `unsafe_archive` |
   | Signed with an unregistered key | `key_unknown` |
   | Empty `rootUrls` | `root_urls_missing` |
   | Same ID and version resubmitted | `409 AlreadyExists` |
   | ID of a core plugin (for example `prometheus`) | `id_collision` |

### 3. Review and approve (US2)

1. As `author`, call `POST …/approve` on the author's own entry. **Expect** `403 self_approval`.
2. As `admin`, call `GET …/review`. **Expect**:
   - the file list, `hasBackend`, `serverSideExecutionNotice`, and the requested permissions
   - template `secureFields` that show names only
3. As `admin`, approve the entry. **Expect** `approved`, `decidedBy=admin`, and an audit `approve`.
4. As `viewer`:
   - Before step 3, list the catalog. **Expect** that the submitted entry is absent.
   - After step 3, list the catalog. **Expect** that the entry is present.

### 4. Install (US3)

1. As `admin`, create an `Installation` in the stack namespace. **Expect** `status.state` to move to `loaded` and the plugin to appear in `/plugins`.
2. Edit `app_url` so it no longer matches `rootUrls`, then restart. **Expect** that the plugin does not load and that `lastError.code=root_url_mismatch`.
3. Register `AllowedSource` `artifacts.example.com`, and submit by `url` with a URL that redirects to `http://169.254.169.254/`. **Expect** `source_not_allowed`, with no request made to the metadata address (check with a local listener).
4. Try to install a `rejected` or `revoked` entry. **Expect** `400 entry_not_approved`.
5. Put a tampered archive in the artifact blob store for an approved entry (test hook). **Expect** the install to fail, the staging directory to be gone, and the previous version (if any) to stay loaded.

### 5. Updates and pinning (US5)

1. Install 1.0.0 on two stacks (or two orgs in a test harness that sets up two stacks), and pin 1.0.0 on stack B.
2. Submit and approve 1.1.0. Within `reconcile_interval`:
   - stack A runs 1.1.0
   - stack B stays on 1.0.0 with `updateAvailable=1.1.0`
3. Approve 2.0.0. **Expect** no automatic upgrade. Patching `spec.version=2.0.0` upgrades the plugin.
4. Revoke 1.0.0. **Expect** that stack B unloads the plugin with `pinBroken=true`, and that a notification and an audit event are emitted.
5. Revoke key `acme-2026`. **Expect** that every plugin signed only with that key is unloaded within one cycle.

### 6. Template (US6)

1. Submit an entry with template `jsonData.tlsAuth=true` and `secure.password=s3cr3t`.
2. Run `grep -r s3cr3t` over these:
   - every API response captured for `viewer`, the curator review, the catalog list, and the audit log output
   - the server log

   **Expect** no matches (SC-006).
3. Install with `applyTemplate=true` but without the confirmation header. **Expect** `400 template_not_confirmed`.
4. Install with the confirmation header. **Expect** a data source whose `secureJsonFields.password=true`, and whose plaintext is never returned.

### 7. Federation and air-gapped (US7)

1. With `air_gapped=false`, call `GET …/catalog?source=all`. **Expect** both private and public items, each with `source` and `signatureLevel`.
2. With `air_gapped=true`, run the integration test with an HTTP transport that fails on any `grafana.com` host. **Expect** the test to pass and the catalog to list only private items.

### 8. Auto-provisioning (US8)

1. Set `StackSettings.autoProvision=true` on two of three stacks.
2. Approve an entry. **Expect** `Installation`s with `trigger=auto` on exactly those two stacks, reaching `loaded` in under 10 minutes (SC-002).

### 9. Toggle off (FR-040)

1. Turn off `pluginHub` and restart.
2. **Expect**:
   - Hub API routes return `404`.
   - Installed Hub plugins still load, verified against the cached keyring.
   - Plugins whose key was revoked before shutdown do not load.
