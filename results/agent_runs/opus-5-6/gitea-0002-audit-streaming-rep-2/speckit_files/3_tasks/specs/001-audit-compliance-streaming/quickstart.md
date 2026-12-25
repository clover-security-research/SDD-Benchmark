# Quickstart: Validating Audit Compliance

These scenarios prove the feature works. Formats and routes are in [contracts](contracts/), tables in [data-model.md](data-model.md).

## Prerequisites

- The tools in `docs/build-setup.md`, `jq` and `openssl`.
- A test receiver with a certificate your system trusts. For a local receiver, add its CA to the system trust store and allow loopback, as shown below.

```bash
make build
./gitea generate secret AUDIT_INTEGRITY_KEY
```

```ini
[audit]
COMPLIANCE_MODE = true
INTEGRITY_KEY = <printed key>

[security]
ALLOWED_HOST_LIST = loopback
```

```bash
./gitea web
export API=http://localhost:3000/api/v1
export AUTH="Authorization: token <site admin token with write:admin, write:organization, write:repository>"
```

## Automated checks

```bash
go test ./models/db/ ./models/audit/ ./services/audit/... ./modules/setting/
make test-integration#TestAuditCompliance
make test-migration
GITEA_TEST_E2E_FLAGS='tests/e2e/audit.test.ts' make test-e2e
make generate-swagger swagger-validate
```

Run the integration tests on SQLite, PostgreSQL, MySQL and MSSQL. Locking and text handling differ between them.

## 1. Complete and secret-free events (story 1)

1. Make a private organization repository public:
   `curl -X PATCH -H "$AUTH" -H 'Content-Type: application/json' -d '{"private":false}' $API/repos/acme/billing`
2. Add a webhook to `https://hooks.example.com/services/PLANTED?token=PLANTED`.
3. `curl -H "$AUTH" "$API/admin/audit/events?limit=5" | jq`

**Expected**: one event each. The first has old and new visibility, organization `acme`, your token's id and your IP address. `PLANTED` appears nowhere, including `message` and the server log.

4. Make recording fail by renaming `audit_chain_state` in the database, then repeat step 1 with `true`.

**Expected**: an error, and the repository is still public. Restore the table.

## 2. Scope (story 2)

As an owner of `acme` only:

| Request | Expected |
|---------|----------|
| `/orgs/acme/audit/events` | Organization and repository events, without `integrity` |
| `/orgs/other/audit/events` | Refused, the same with and without events |
| `/admin/audit/events` | 403 |
| `/orgs/acme/audit/events?scope_type=repository&scope_id=<repository of other>` | 403, same message as for an id that does not exist |
| `/orgs/acme/audit/events?origin=nonsense` | 422 |

Transfer a repository from `acme` to `other`. Both owners see the transfer, and only `other` sees later events.

Export while creating events. The last line has `"type":"export_end"`, its count matches, and all `id` values are unique.

## 3. Integrity (story 3)

```bash
./gitea admin audit checkpoint --output cp.json
./gitea admin audit verify --checkpoint cp.json; echo $?
```

**Expected**: passed, exit code 0. On a copy of the database, make each change below and verify again:

| Change | Expected reason |
|--------|-----------------|
| Update a message | `altered` |
| Delete a row in the middle | `missing` |
| Insert a row without a sequence number | `inserted` |
| Swap two sequence numbers | `reordered` |
| Delete the newest rows and set the head back | Passes alone, `truncated` with a newer checkpoint |
| Change `INTEGRITY_KEY` | Unverifiable, exit code 2 |

## 4. Streaming (story 4)

1. Configure the destination under **Admin → Audit → Streaming** and send a test.
2. Create events. They arrive within seconds.
3. Stop the receiver, create events, restart Gitea, start the receiver. All events arrive without intervention, within 5 minutes.
4. Have the receiver accept a batch but close the connection before responding. The batch arrives again with the same `id` values.
5. Try each of these addresses: `http://…`, a self-signed host, `https://169.254.169.254/`, a name resolving to a private address, and a receiver that redirects to one. All fail, and no connection reaches the forbidden address.
6. Change the address. The old receiver gets the event describing the change.

Repeat 1 to 3 with syslog over TLS.

## 5. Retention and holds (story 5)

Covered mainly by unit tests with a mocked clock (`modules/timeutil`). By hand:

1. Set retention to 30 days: refused. Set 180: listed as pending, and all site admins are notified.
2. Hold `acme` and run the **delete_old_audit_events** task. Old events of `acme` remain, other expired events are gone, and one purge event exists.
3. `./gitea admin audit verify` passes and lists the purge.
4. As an owner of `acme`, the hold is not visible, nor are events older than the retention age.

## 6. Organization streams and service accounts (stories 6 and 7)

- Two organizations with separate receivers get only their own events, and the site receiver gets all. Stop one receiver: the others are unaffected.
- Disable organization streaming as site admin. Owners can no longer configure a stream.
- Mark an account as a service account and act with it. The event is labeled, hidden by the human-activity filter and still streamed. Earlier labels do not change.

## 7. Compliance mode off

Remove `COMPLIANCE_MODE` and restart with `RECORD_OUTPUT = database`. The existing tests in `tests/integration/admin_audit_test.go` pass unmodified. Existing holds still protect events.

## Performance

```bash
go test -run '^$' -bench 'BenchmarkInsertEvent|BenchmarkFindEvents' ./models/audit/ ./services/audit/
```

| Check | Limit |
|-------|-------|
| Privileged action with compliance mode on, against off, 20 parallel clients, unreachable destination | +10% (SC-011) |
| First page of a filtered month, 10 million events | 3 seconds (SC-009) |
| Export of 1 million events during writes | Complete, no duplicates, constant memory (SC-010) |
