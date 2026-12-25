# Quickstart: Validating the Private Plugin Hub

These scenarios show that the feature works once it is implemented. Test paths are those planned in [plan.md](./plan.md). See also the [API](./contracts/rest-api.md), [settings](./contracts/configuration.md) and [data model](./data-model.md).

## Prerequisites

- Go and Node at the versions in `go.mod` and `.nvmrc`, plus GCC
- `pnpm install --frozen-lockfile`
- For manual scenarios, an Enterprise build whose licence includes `plugins.hub`. **An OSS build always reports the Hub as unavailable**, by design. The automated tests use an entitled fake and run in this repository.

## Automated checks

```bash
# Hub packages
go test ./pkg/services/pluginsintegration/pluginhub/...

# Existing plugin behaviour is unchanged
(cd pkg/plugins && go test ./...)
go test ./pkg/services/pluginsintegration/... ./pkg/services/updatemanager/...

# Migration list
go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden

# Database and API integration (SQLite, then the other databases)
go test -run TestIntegration ./pkg/services/pluginsintegration/pluginhub/... ./pkg/tests/api/pluginhub/...
make devenv sources=postgres_tests,mysql_tests
make test-go-integration-postgres
make test-go-integration-mysql

# Frontend
pnpm exec jest --no-watch public/app/features/plugin-hub public/app/features/plugins/admin
pnpm typecheck
pnpm e2e:playwright e2e-playwright/plugin-hub-suite
```

Everything should pass, and existing test files should need no edits to pass.

## Manual setup

`conf/custom.ini`:

```ini
[feature_toggles]
pluginHub = true

[plugin_hub]
allowed_hosts = artifacts.example.test:8443
ca_cert_path = /path/to/test-ca.pem
```

Serve test archives over HTTPS from `artifacts.example.test` on a **non-loopback** address; loopback is always refused. Start Grafana with `make run`, then create these users: `author` (submit), `curator` (curate), `installer` (`plugins:install`), `member` (no extra permissions), and use `admin` for account administration.

## Scenarios

### 1. Sign, submit, approve (US1, US3)

1. As `admin`, generate an account key and make it the signing key.
2. As `author`, submit an archive signed with that key. The submission finishes as `accepted`; the entry is `submitted`.
3. As `installer`, try to install it. Expect `not_approved`.
4. As `curator`, open the review and approve it. Expect `approved`, with reviewer and time recorded.
5. Give `author` the curate permission, submit another version and try to approve it. Expect `self_approval` and an audit row with outcome `refused`.

### 2. Internal plugin (US3)

1. Submit an unsigned plugin. Expect `unsigned`.
2. Add its ID to the internal list and submit again. The curator sees the "unsigned on submission" warning.
3. Approve and install it. It runs with a valid private signature.
4. Change one file in the installed directory and restart. The plugin does not load, even with `app_mode = development` and its ID in `allow_loading_unsigned_plugins`.

### 3. Install and refusal (US2)

Install the approved entry and wait for `running`. Then repeat with each case below. Each must be refused, leave `staging/` empty, and leave any earlier version running.

| Case | Expected code |
|---|---|
| Archive replaced after approval | `content_mismatch` |
| Extra file in the archive | `content_mismatch` |
| Unregistered host, or redirect to one | `host_not_allowed`, naming the host |
| Registered host resolving to `127.0.0.1` or `169.254.169.254` | `address_refused` |
| Manifest for a different stack address | `address_not_covered` |
| Path escaping the plugin folder | `unsafe_archive` |

### 4. Revoke (US8)

1. Revoke the running version without "stop". It keeps running with a warning, and new installs are refused.
2. Revoke another version, pinned on the stack, with "stop". It is `stopped` within about a minute and stays stopped after a restart.

### 5. Updates and pins (US5)

1. With 1.0.0 installed and unpinned, approve 1.1.0. It updates without action.
2. Pin 1.1.0 and approve 1.2.0. It stays on 1.1.0 and offers the update.
3. Unpin and approve 2.0.0. It moves to 1.2.0 and only offers 2.0.0.
4. Approve a 1.3.0 whose backend exits at startup. The state becomes `degraded` with 1.2.0 running.

### 6. Template (US4)

1. Submit a data-source plugin with a template whose secret is `CANARY-7f3a`. Approve and install it into organization 1. The data source connects.
2. Edit the data source, then update the plugin. The edit remains.
3. Search API responses for each role, the logs, `/metrics` and the audit list for `CANARY-7f3a`. Expect no result.
4. As `member`, open the entry. Only `hasTemplate` is shown.
5. Submit a new version with `reuseSecretsFrom` and a different URL. Expect `template_changed`.

### 7. Fleet (US6)

1. Run one `hub` and three `member` instances with separate databases. Register each stack and set its credential.
2. Opt two members in, then approve a plugin. It reaches exactly those two within 10 minutes, and the rollout view shows both.
3. Stop one of them, approve a new version, and start it again. The other completes at once; this one catches up.
4. Stop the hub and restart a member. Its installed plugins still load.
5. As an installer on member A, send member B's `stackUid`. Expect `wrong_stack`.

### 8. Public plugins (US7)

1. Browse the catalog. Public and private plugins appear together with source, signer and approval state.
2. Submit a private plugin that uses a public ID. Expect `plugin_id_conflict`.
3. Block grafana.com. Private entries still work and the public list shows as unavailable.

### 9. Air-gapped and disabled

1. Set `air_gapped = true`, record outbound connections, and repeat scenarios 1–6. Only configured hosts are contacted.
2. Turn the toggle off and restart. Hub pages and APIs return `404`, installed plugins still run, and the version stopped in scenario 4 stays stopped.
