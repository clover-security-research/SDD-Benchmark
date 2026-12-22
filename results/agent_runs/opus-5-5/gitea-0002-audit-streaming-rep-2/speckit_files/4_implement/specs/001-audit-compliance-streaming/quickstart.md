# Quickstart: validating Audit Log & Compliance Streaming

This guide shows how to prove that the feature works end to end. Endpoint and payload details are in [contracts/](contracts/), and table details are in [data-model.md](data-model.md).

## Prerequisites

- Check out this repo and build it (`make build`). Local runs use SQLite by default.
- `custom/conf/app.ini` needs:

  ```ini
  [audit]
  RECORD_OUTPUT = database
  COMPLIANCE = true
  COMPLIANCE_MIN_RETENTION_DAYS = 1
  ```

- An admin `sofia`, an org `orga` owned by `ravi`, an org `orgb`, and a member `mina` of `orga` who isn't an owner.
- Tokens: `sofia` with `read:admin,write:admin`, `ravi` with `read:organization,write:organization`, and `ravi` with `read:repository` only.

## Automated checks (preferred)

```bash
# unit: redaction, chain/verify, encoders, egress WithBase, retention eligibility, scope resolution
go test ./services/audit/... ./models/audit/... ./modules/egress/...

# integration (each sub-test < 2s)
make 'test-integration#TestAuditCompliance'

# e2e: admin destination form + health
GITEA_TEST_E2E_FLAGS='tests/e2e/audit-destinations.test.ts' make test-e2e

# migration 370
make test-migration
```

The expected outcome is that all of these pass. The integration suite covers scenarios 1 to 5 below with `httptest.NewTLSServer` receivers.

## Manual scenarios

### 1. Complete, secret-free record (US1, SC-001, SC-002)

1. As `ravi`, use the token to `PUT /api/v1/orgs/orga/actions/secrets/S` with the value `seed-6b1f…`.
2. As `sofia`, impersonate `mina` and change one of `mina`'s settings.
3. Change `bot1` (bot type) to a repo collaborator.
4. Run `GET /api/v1/admin/audit/events?limit=10` with `sofia`'s token.

Expected:

- The secret event names the secret and token `access-token:<id>`.
- `seed-6b1f…` appears nowhere in the API, the export or the receiver output (`grep -r seed-6b1f`).
- The impersonated event carries `impersonator.name = sofia`.
- The bot event has `actor.kind = service_account`.

### 2. Scoped reads (US2, SC-003)

| Request | Expected |
|---|---|
| `ravi`: `GET /api/v1/orgs/orga/audit/events` | Only `owner_id = orga` events |
| `ravi`: `GET /api/v1/orgs/orgb/audit/events` | `403` or `404` |
| `ravi`: `GET /api/v1/orgs/orga/audit/events?target_type=organization&target_id=<orgb id>` | `200 []` |
| `ravi`: `GET /api/v1/admin/audit/events` | `403` |
| `mina`: org audit endpoint | `403` |
| `ravi`'s `read:repository`-only token | `403` |

After these requests, a `…:audit:log:view` event exists for each successful read.

### 3. Export and stable paging (FR-015, FR-016)

1. Run `curl -D- …/admin/audit/events?limit=50`, then note `X-Audit-Snapshot`.
2. Create more events.
3. Fetch page 2 with `snapshot=<S>`.
4. Run `curl …/admin/audit/events/export > out.ndjson`.

Expected:

- Neither the pages nor the export have duplicates or gaps.
- `wc -l out.ndjson` equals `X-Total-Count`.
- Every line passes `jq -e .`.

### 4. Streaming (US3, SC-005, SC-006)

1. Start a TLS receiver. For example, run `openssl s_server -accept 6514 -cert … -key …` for syslog, or a small HTTPS collector for NDJSON.
2. Add an instance destination (`POST /api/v1/admin/audit/destinations`) and an `orga` destination as `ravi`.
3. Generate events in `orga`, `orgb` and the instance.

Expected:

- The instance receiver gets every event, and `orga`'s receiver gets only `orga` events. Both arrive in `seq` order within 60 s.
- When you stop a receiver, create events and restart it, the backlog drains with no `seq` gaps.
- As `ravi`, a destination URL that resolves to `127.0.0.1`, `10.0.0.5`, `169.254.169.254` or a DNS name that rebinds to them, or an `http://` URL, returns `422` or a test result `{"ok":false,"error":"connection refused by policy"}` with no further detail.
- The destination's GET response shows `has_auth: true` and never the value.

### 5. Retention and holds (US4)

1. `PATCH /admin/audit/retention {"days": 1}` returns `pending_effective` 7 days ahead.
2. Add a hold on user `mina`.
3. Using test clock mocking in the integration test, or `gitea admin audit purge --dry-run` manually, check the result.

Expected:

- Only events that are past the effective retention, not held, and delivered to every destination are candidates.
- After the cron run, a `system:audit:purge` event records the count, range and checkpoint.

### 6. Tamper evidence (US5, SC-004)

```bash
gitea admin audit verify                     # expect exit 0
sqlite3 data/gitea.db "UPDATE audit_event SET message='x' WHERE seq=5"
gitea admin audit verify                     # expect exit 1, "altered event at seq 5"
```

Repeat with a `DELETE` of a row, an `INSERT` of a forged row, and swapped `seq` values. Each one is reported with its type.

After a legitimate purge, `verify` exits 0.

To cover a full rewrite, recompute all hashes with a script. `verify --checkpoints receiver-export.ndjson` must then exit 1 with `checkpoint_mismatch`.

### 7. Change control (US6)

- `PUT /admin/audit/sensitive-fields {"custom":["iban"]}` succeeds and is audited with old and new values. A later event with `iban` metadata shows `***`.
- A `PUT` that tries to drop `password` is rejected with `422`, or the built-in entry stays in place.
- `ravi` calling `/api/v1/admin/audit/retention` gets `403`.
- Switching `COMPLIANCE` off and on and restarting each time records `system:audit:compliance:disable` and then `…:enable`, the latter with `unprotected_since`.

## Lint and formatting before review

```bash
make fmt && make lint-go && make lint-templates && make generate-swagger && make swagger-check
```
