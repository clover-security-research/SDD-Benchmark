# Quickstart: Validating Plugin Hub

How to show that the feature works. Request formats are in [contracts/user-api.md](./contracts/user-api.md), signing in [contracts/signing-and-manifest.md](./contracts/signing-and-manifest.md), and states in [data-model.md](./data-model.md#state-transitions).

## Prerequisites

- Go and Node.js as pinned in `go.mod` and `.nvmrc`, GCC, and `gpg`.
- `pnpm install --frozen-lockfile`
- For the manual scenarios: a build whose license includes the `pluginhub` feature. OSS builds always report Hub as unavailable. The automated tests use a fake license and work in OSS.
- For the manual scenarios: an `https` file server with a certificate that the server trusts, and a private or public address. Loopback addresses are always refused, so `localhost` does not work. For a private address, leave `stack_id` unset.

## Automated checks

```bash
# Unit tests
go test ./pkg/services/pluginsintegration/pluginhub/...

# Existing plugin behaviour (pkg/plugins is a separate module)
go test ./pkg/services/pluginsintegration/... ./pkg/services/updatemanager/...
(cd pkg/plugins && go test ./...)

# Migration list
go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden

# Store and end-to-end API tests
go test -run TestIntegration ./pkg/services/pluginsintegration/pluginhub/store/...
go test ./pkg/tests/api/plugins/pluginhub/...
make devenv sources=postgres_tests,mysql_tests
make test-go-integration-postgres
make test-go-integration-mysql

# Frontend
pnpm exec jest --no-watch public/app/features/plugins/hub public/app/features/plugins/admin
pnpm typecheck
```

**Expected**: all pass. The existing plugin tests need no changes to their assertions.

## Manual setup

`conf/custom.ini`:

```ini
[feature_toggles]
pluginHub = true

[plugin_hub]
mode = standalone
```

Start with `make run` and `pnpm start`. Create an author, a curator and a stack admin, and assign the fixed roles from [configuration-and-permissions.md](./contracts/configuration-and-permissions.md#permissions).

Create a key and sign a built plugin:

```bash
gpg --quick-generate-key "ACME Plugins <plugins@acme.example>" rsa4096 sign never
gpg --armor --export plugins@acme.example > acme.pub.asc
gpg --armor --export-secret-keys plugins@acme.example > acme.key.asc

grafana cli plugins sign --plugin-dir ./acme-orders-datasource --key acme.key.asc \
  --signature-type private --root-urls http://localhost:3000/ --org acme --org-name "ACME Corp"
zip -r acme-orders-datasource-1.0.0.zip acme-orders-datasource
```

Upload the zip file to the file server. Keep `acme.key.asc` out of Grafana.

## Scenarios

### 1. Submit (US1)

1. As account admin, add `acme.pub.asc` and register the file server's host.
2. As author, submit the archive's address.

**Expected**: a `submitted` entry with the ID, version and signature level from the manifest. It cannot be installed.

Then try each of these. Each is refused and creates no entry:

| Submission | `messageId` ends with |
|---|---|
| No `MANIFEST.txt` | `signature-missing` |
| A file changed after signing | `content-modified` |
| Signed with an unregistered key | `key-not-trusted` |
| Unregistered host (also check that the host's log shows no request) | `source-not-registered` |
| `acme.key.asc` uploaded as a key | Refused; nothing is stored |
| Same version with different content | `version-exists` |

### 2. Review (US2)

1. Give the author the curator role too, and approve their own entry. **Expected**: `self-approval`.
2. Approve as another curator. **Expected**: `approved`, with name and time.
3. Submit 1.1.0 with a changed file and a new permission. **Expected**: the review view shows both, with the permission marked as new.
4. Open that review in two sessions; approve in one and reject in the other. **Expected**: the second gets `state-conflict`.

### 3. Install (US3)

1. As stack admin, install 1.0.0. **Expected**: the plugin works, and its directory is under `<data path>/plugin-hub/plugins/`.
2. Replace the archive on the file server and install on a clean stack. **Expected**: `fingerprint-mismatch`.
3. Stop Grafana, change a file in the installed directory, and start. **Expected**: the plugin does not load and an error is shown. Adding its ID to `allow_loading_unsigned_plugins` makes no difference.
4. Copy the signed plugin into the normal plugins directory of a stack without Hub plugins. **Expected**: it does not load.
5. Update to a version whose backend exits at once. **Expected**: the update fails and the previous version still answers.

### 4. Unified catalog (US4)

1. Open the catalog. **Expected**: private and public plugins in one list with origin, signature level and approval state.
2. Set `air_gapped = true` and restart. **Expected**: private entries still work, and a notice explains the missing public ones.

### 5. Template (US5)

1. Submit a data-source plugin with a template containing the password `canary-7f3a91`. Approve and install it with the template.
2. **Expected**: the data source works.
3. View the entry as every role. **Expected**: the field appears only as set; an org member sees only that a template exists.
4. Search the server log, a database dump, the audit view and `/metrics` for `canary-7f3a91`. **Expected**: no match.

### 6. Update, pin and revoke (US6)

1. With 1.0.0 installed and unpinned, approve 1.1.0. **Expected**: installed within about a minute.
2. Pin 1.1.0 and approve 1.2.0. **Expected**: no change, including with `pluginsAutoUpdate` on.
3. Unpin and approve 2.0.0. **Expected**: 1.2.0 is installed; 2.0.0 is offered and needs acceptance.
4. Pin the running version, then revoke it with "stop running". **Expected**: the plugin stops within a minute and does not return after a restart.

### 7. Fleet (US7)

1. Run a second Grafana with its own database and address, and use an `https` address for the hub. Enroll it on the hub and set `mode = member`, `hub_url` and `stack_token`. Sign plugins with a `private-glob` pattern that covers both addresses.
2. Opt in only the member and approve a new plugin. **Expected**: installed on the member only; the fleet view shows both stacks.
3. Uninstall it on the member and wait for two polls. **Expected**: it is not reinstalled.
4. Stop the hub and restart the member. **Expected**: installed plugins run; new installs return `hub-unreachable`.

The pause rule needs several stacks and is covered by the automated tests.

### 8. Existing unsigned plugin (US8)

1. Designate its ID as internal, sign the existing build unchanged, and go through submit, approve and install, choosing to adopt it.
2. Remove its ID from `allow_loading_unsigned_plugins` and restart. **Expected**: it loads as a signed private plugin.

### 9. Unavailable

Turn off the toggle and restart. **Expected**: Hub pages and APIs return 404. Installed Hub plugins still run and are still verified, revoked ones stay stopped, and the normal uninstall button removes them.
