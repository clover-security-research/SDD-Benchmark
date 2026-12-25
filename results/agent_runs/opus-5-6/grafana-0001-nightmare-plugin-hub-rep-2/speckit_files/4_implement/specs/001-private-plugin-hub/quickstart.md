# Quickstart: Validating Plugin Hub

Scenarios that show the feature works. Details are in [data-model.md](./data-model.md) and [contracts/](./contracts/). Test names are targets for implementation and do not exist yet.

## Prerequisites

- Go and Node versions from `go.mod` and `.nvmrc`, plus GCC
- `pnpm install --frozen-lockfile`
- `gpg`, for creating a test key
- For manual checks: an **Enterprise build with a licence** including Plugin Hub. OSS builds keep Hub off. Automated tests use a fake licence

## Automated checks

```bash
# After changing wiring, toggles, API or text
make gen-go && make gen-feature-toggles && make swagger-gen && make i18n-extract

# Backend
go test ./pkg/services/pluginsintegration/... ./pkg/plugins/...
go test ./pkg/services/datasources/... ./pkg/services/updatemanager/... ./pkg/cmd/grafana-cli/...
go test -run TestIntegrationPluginHub ./pkg/tests/api/plugins/...

# Migrations and stores on other databases
make devenv sources=postgres_tests,mysql_tests
make test-go-integration-postgres
make test-go-integration-mysql

# Frontend
pnpm exec jest --no-watch public/app/features/plugins/hub
pnpm typecheck && pnpm lint
make lint-go
```

## Manual setup

```ini
# conf/custom.ini
[feature_toggles]
pluginHub = true
```

Create users for author, curator, account admin and stack admin, each with only their own role, plus a Viewer. Serve test archives over HTTPS with a certificate the server trusts. The host must not be a loopback address, because those are always refused.

```bash
gpg --quick-generate-key "Acme Platform Team" rsa4096 sign 1y
gpg --armor --export "Acme Platform Team" > account-key.pub.asc
gpg --armor --export-secret-keys "Acme Platform Team" > account-key.asc
grafana cli plugins sign ./dist --private-key-file ./account-key.asc \
  --publisher acme-platform --root-urls http://localhost:3000/
```

## Scenarios

### 1. Trust, submit, approve, install (US1–US3)

1. As account admin, register the public key with publisher `acme-platform`, and the artifact host (allow private networks if it is on one).
2. As author, submit version 1.0.0. **Expect** status `submitted`, not installable, and invisible to the Viewer.
3. As curator, open the review. **Expect** files, permissions, key and the server-privilege notice.
4. Approve, then install as stack admin. **Expect** a working plugin and one audit event for each action.
5. As a user with both author and curator roles, submit and approve 1.0.1. **Expect** refusal, recorded in the audit log.

### 2. Unsafe content is refused (SC-005)

Each case must be refused, run no plugin code and leave nothing in the managed directory:

| Case | At |
|---|---|
| Unsigned, even with development mode on or the ID in `allow_loading_unsigned_plugins` | Submission |
| File changed or added after signing | Submission |
| Key unknown to the account, or belonging to another account | Submission |
| Account key claiming level `grafana` | Submission |
| ID of a core or public plugin, including a nested one | Submission |
| Unregistered host, or a redirect to one | Submission |
| Host resolving to loopback, link-local or metadata address | Submission |
| Oversized archive, link, or `../` path | Submission |
| Archive replaced after submission | Approval |
| Archive replaced after approval | Install |
| Installed file changed on disk | Next load |

### 3. Failed update keeps the old version (SC-009)

Run 1.0.0, approve a 1.1.0 whose backend exits at startup, and install it. **Expect** `pluginHub.startFailed`, 1.0.0 answering queries, and the failure shown to stack admins.

### 4. Updates and pinning (US4)

1. Approve 1.2.0. **Expect** an unpinned stack to update within a few minutes.
2. Pin, then approve 1.3.0. **Expect** no change and an update notice.
3. Unpin and approve 2.0.0. **Expect** 1.3.0 to be installed and 2.0.0 only offered.

### 5. Template credentials (US5, SC-006)

1. Submit a template with credential `CANARY-7f3a`.
2. Visit every view as every role, install, and cause a failure. Search responses, logs, metrics and the audit table for `CANARY-7f3a`. **Expect** no match.
3. **Expect** the created data source to pass its health check.
4. Change only a key in `nonDestinationKeys`. **Expect** it still works.
5. Change its URL to a host you control. **Expect** no credential to arrive there.
6. Install as a user without `datasources:create`. **Expect** the plugin installed, no data source, and the reason shown.

### 6. Withdrawal (US7, SC-007)

1. Pin a version, then revoke it with blocking. **Expect** its process to stop within 15 minutes, still off after a restart and with the toggle off.
2. Revoke another version without blocking. **Expect** it to run, flagged, and not be installable.
3. Revoke a key. **Expect** everything signed only by it to stop.

### 7. Replicas and rollout (US6)

1. Run two replicas on one database with separate data directories and install once. **Expect** both to converge, with one install event.
2. Opt in to auto-provisioning and approve a version. **Expect** it to install by itself.
3. Uninstall it and approve a newer version. **Expect** it not to return.

Rollout across real stacks needs the Enterprise bindings. Here it is tested with several simulated stacks sharing one `CatalogStore`.

### 8. Air-gapped (SC-011)

Set `air_gapped = true`, block and log outbound traffic, start Grafana, browse, submit and install. **Expect** connections only to registered hosts.

### 9. No effect when off (FR-052)

With the toggle off, run the existing plugin tests. **Expect** no changes, and `404` from `/api/plugin-hub/entries`.
