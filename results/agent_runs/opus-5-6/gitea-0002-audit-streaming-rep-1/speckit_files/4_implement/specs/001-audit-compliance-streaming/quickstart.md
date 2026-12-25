# Quickstart: Validating Audit Log & Compliance Streaming

Formats, options and endpoints are defined in [contracts/](./contracts/).

## Setup

```bash
make build
./gitea generate secret AUDIT_INTEGRITY_KEY
```

In `custom/conf/app.ini` of a **disposable** SQLite instance:

```ini
[audit]
RECORD_OUTPUT = database
COMPLIANCE_ENABLED = true
INTEGRITY_KEY = <generated key>

[security]
ALLOWED_HOST_LIST = loopback   ; only so that a local test receiver is reachable
```

Start with `./gitea web`. Create a site admin, organizations `alpha` and `beta` with different owners, and one repository in each. You also need an HTTPS receiver whose certificate the system trusts, which logs request bodies.

## Automated checks

```bash
go test ./models/db/ ./models/audit/ ./modules/setting/ ./services/audit/...
make test-integration#TestAuditCompliance
make test-integration#TestAPIAudit
make test-integration#TestAuditStream
make test-migration
GITEA_TEST_E2E_FLAGS='tests/e2e/audit.test.ts' make test-e2e
make swagger-check lint-go lint-templates
```

Run the chain, migration and concurrency tests on PostgreSQL, MySQL and MSSQL as well (see `docs/testing.md`).

## Scenarios

### 1. Recording and redaction (US1)

1. Make a repository in `alpha` public. **Expect** one event with old and new visibility, actor, credential type and IP.
2. Add a webhook to `https://hooks.example.com/T0KEN-MARKER?key=MARKER`. **Expect** the event to show only `https://hooks.example.com` and the webhook ID.
3. Fail a sign-in with an unknown name. **Expect** an event without the submitted name.
4. Search the database, an export and the receiver for `MARKER`. **Expect** nothing.

### 2. Refusal (US1)

1. With `sqlite3`, rename the table `audit_chain_state`.
2. Try to transfer a repository. **Expect** a clear error, an unchanged owner, and the repository directory in its original place.
3. Fail a sign-in. **Expect** a file in `data/audit/spool`.
4. Rename the table back. **Expect** the spooled event in the log within a minute, and an empty spool.

### 3. Scoped access (US2)

```bash
curl -i -H "Authorization: token $ALPHA_OWNER" "$URL/api/v1/orgs/alpha/audit-log?limit=5"   # 200, alpha only
curl -i -H "Authorization: token $ALPHA_OWNER" "$URL/api/v1/orgs/beta/audit-log"            # 403
curl -i -H "Authorization: token $ALPHA_OWNER" "$URL/api/v1/admin/audit-log"                # 403
curl -i -H "Authorization: token $ADMIN" "$URL/api/v1/admin/audit-log?since=yesterday"      # 422
curl -sD headers -o audit.ndjson -H "Authorization: token $ADMIN" "$URL/api/v1/admin/audit-log/export"
grep -i x-total-count headers; wc -l audit.ndjson                                          # equal
```

Transfer a repository from `alpha` to `beta`. **Expect** both owners to see the transfer, `alpha` the events before it, and `beta` those after it.

### 4. Streaming (US3, US6)

1. Add the receiver as a site destination and test it. **Expect** a test record, then events within 60 seconds.
2. Stop the receiver, cause events, and wait for `unhealthy`. **Expect** one health event and one notification. Restart it. **Expect** every event to arrive.
3. Remove `loopback` from the allow list, restart, and test. **Expect** "blocked by network policy" and no connection at the receiver.
4. As the owner of `alpha`, enter an internal address with an open port, then one with a closed port. **Expect** identical messages.
5. Add a destination for `alpha`. Cause events in both organizations. **Expect** it to receive only `alpha` events, and the site destination both.
6. Remove a destination. **Expect** it to receive the removal event, and other site admins to be notified.

### 5. Retention and holds (US4)

1. Set retention to 30 days. **Expect** rejection, because the minimum is 90.
2. Shorten it from 365 to 100. **Expect** a pending change in 7 days, a notification, and nothing purged when the task runs now.
3. As another site admin, cancel it.

Overlapping holds, waiting periods and purging depend on time and are covered by the automated tests with an injected clock.

### 6. Integrity (US5)

```bash
./gitea admin audit verify; echo $?     # 0
```

Save a checkpoint from the receiver. Stop Gitea and copy the database before each alteration, restoring it afterwards:

| Alteration in `sqlite3` | Expected |
|---|---|
| Change an event's `actor_name` | Exit 1 at that position |
| Delete an event from the middle | Exit 1 at that position |
| Exchange the content of two events | Exit 1 at the first of them |
| Insert a copy of an event with a new ID | Exit 1 |
| Delete the newest events and reset the chain head | Exit 1 with `--checkpoint`, naming the missing range |

### 7. Turning it on and off

1. Set `RECORD_OUTPUT = disabled` with compliance mode on. **Expect** startup to stop with an explanation.
2. Set `COMPLIANCE_ENABLED = false` and restart. **Expect** the previous audit pages, a 404 from the API, and held events kept by the cleanup task.
3. Turn it on again and verify. **Expect** exit 0, with the interval listed as not covered.
4. On an instance that never enabled it, compare the audit pages, export and stored metadata with the main branch. **Expect** no difference.

### 8. Performance

```bash
go test -bench 'Audit|InsertEvent' -run '^$' ./models/audit/ ./services/audit/
```

With 10 million events in PostgreSQL or MySQL, open an organization's events filtered to one month. **Expect** the first page within 2 seconds, and recording to add at most 100 ms at p95 with 20 concurrent writers.
