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

### Results

Measured on 2026-12-25 on a shared host with 192 cores and a load average of 200 to 600, so absolute times vary a lot. Databases ran in containers: PostgreSQL 17, MySQL 8.4 and MSSQL 2022.

**Reading (SC-009, SC-010)**, with 16.4 million events over one year. One month then has 1.37 million events. Times are for the first page, and the slowest filter is always one without a match, because it reads the whole month.

| Database | Other filters | Name without a match | 1 million events exported during writes | Peak heap |
|----------|---------------|----------------------|----------------------------------------|-----------|
| SQLite | up to 1.5 s | 1.8 s | 194 s, complete (2 million stored) | 125 MiB |
| PostgreSQL | up to 0.6 s | 2.5 s | 37 s, complete | 129 MiB |
| MySQL | up to 3.7 s | 4.5 s | 61 s, complete | 128 MiB |
| MSSQL | up to 1.0 s, 6.3 s for an actor name with a cold cache | 6.3 s | 183 s, complete | 126 MiB |

The limit applies to 10 million events, which have 0.83 million in a month. MySQL needs 2.0 s for both slow filters then. **MSSQL misses the limit for a name without a match**: 3.4 to 4.1 s in one database and 15 to 18 s in another.

**Recording (SC-011)**, median time of an API request with the mode off and on, with an unreachable destination:

| Action | Load | PostgreSQL | MySQL |
|--------|------|------------|-------|
| Add a webhook | 1 client | 7.4 → 11.5 ms | 10.1 → 10.5 ms |
| | 20 clients, one request per second each | 9.5 → 13.2 ms | 52.8 → 100.6 ms |
| | 20 clients without pause | 51 → 73 ms | 15 → 122 ms |
| Create a user | 1 client | 22.2 → 26.4 ms | 22.0 → 24.0 ms |
| | 20 clients, one request per second each | 21.5 → 34.6 ms | 27.9 → 27.3 ms |
| | 20 clients without pause | 177 → 204 ms | 87 → 618 ms |
| Create a repository | 1 client | 167 → 157 ms | 167 → 168 ms |
| | 20 clients, one request per second each | 228 → 203 ms | 205 → 243 ms |
| | 20 clients without pause | 583 → 565 ms | 454 → 515 ms |

An event costs four short statements more, about 2 to 4 ms. **The 10% limit is met with one client on MySQL and for creating a repository, but not for faster actions on PostgreSQL**, and not on MySQL when 20 clients change things without pause, because commits that record an event wait for each other (R3). Recording on MSSQL was not measured.

**Scenarios 1 to 7** were run on 2026-12-25 against a server with SQLite, and all behaved as expected. Configuring and testing a destination took less than 1 s with the API and about 4 s in a scripted browser, so the limit of SC-012 depends only on the person. Expiry of old events and the 7-day waiting period were only checked with the mocked clock of the automated tests.
