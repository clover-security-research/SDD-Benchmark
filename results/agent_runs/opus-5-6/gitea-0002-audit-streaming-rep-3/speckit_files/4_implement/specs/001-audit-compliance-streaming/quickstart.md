# Quickstart: Validating Audit Log & Compliance Streaming

Shows that the feature works end to end. Formats and endpoints are in [contracts/](contracts/), tables in [data-model.md](data-model.md).

## Prerequisites

- A development build: `make build` (see `docs/build-setup.md`)
- `curl`, `jq`, `openssl` and `sqlite3`
- An HTTPS receiver on `localhost:8443` that logs request bodies and returns 200
- A certificate for `localhost` used by the receivers and trusted by Gitea: create it with `gitea cert --host localhost --ca` and start Gitea with `SSL_CERT_FILE` set to it

## Setup

Use a disposable instance with a SQLite database. Start the web server once before using the command line, because only the web server generates the key; until then the other commands stop with an error that says so. Then create a site admin `sofia`, users `ravi` and `mina`, and organizations `acme` (owner `ravi`) and `other` (owner `mina`), each with one repository. In `app.ini`:

```ini
[audit]
COMPLIANCE = true

[security]
ALLOWED_HOST_LIST = loopback
```

Create tokens with all permissions and set `ADMIN` and `RAVI`:

```bash
API=http://localhost:3000/api/v1
admin() { curl -sS -H "Authorization: token $ADMIN" -H 'Content-Type: application/json' "$@"; }
ravi()  { curl -sS -H "Authorization: token $RAVI"  -H 'Content-Type: application/json' "$@"; }
```

**Expect**: `app.ini` now has `INTEGRITY_KEY`, and **Admin → Audit** warns that there is no instance destination.

## 1. Record and redaction (US1)

```bash
ravi -X PATCH $API/repos/acme/api -d '{"private":true}'
ravi -X POST $API/repos/acme/api/hooks -d '{"type":"slack","active":true,"events":["push"],"config":{"url":"https://hooks.slack.com/services/T0/B0/FAKESECRET123","content_type":"json","channel":"#a"}}'
sleep 2
ravi "$API/orgs/acme/audit/events" | jq '.[0:3][] | {action, actor, metadata}'
sqlite3 data/gitea.db .dump | grep '"audit_event"\|audit_event' | grep -c FAKESECRET123
```

**Expect**: one event per action, the visibility with old and new value of `private`; the webhook shows only `https://hooks.slack.com`; the count is 0.

**Store unavailable**: in `sqlite3`, create a trigger that raises an error on insert into `audit_event`, then add a team member. Expect 503 and unchanged membership. Drop the trigger.

## 2. Scope and export (US2)

```bash
ravi -o /dev/null -w '%{http_code}\n' $API/admin/audit/events                        # 403
ravi -o /dev/null -w '%{http_code}\n' $API/orgs/other/audit/events                   # 403
ravi -o /dev/null -w '%{http_code}\n' "$API/orgs/acme/audit/events?scope=instance"   # 403
admin -o /dev/null -w '%{http_code}\n' "$API/admin/audit/events?since=yesterday"     # 422
admin -D headers -o audit.jsonl $API/admin/audit/events/export
grep -i x-total-count headers; wc -l < audit.jsonl; jq -c . audit.jsonl > /dev/null
```

**Expect**: the codes shown, equal counts, valid JSON, and an export event in the log. Transfer a repository from `acme` to `other`: `ravi` sees events up to and including the transfer, `mina` the transfer and later ones.

## 3. Streaming (US3, US6)

```bash
admin -X POST $API/admin/audit/streams -d '{"name":"siem","type":"https","url":"https://localhost:8443/","header_name":"Authorization","header_value":"Bearer FAKE"}'
ravi -X POST $API/orgs/acme/audit/streams -d '{"name":"bu","type":"https","url":"https://10.0.0.1/"}'   # 422, not allowed by the network policy
```

1. Change a repository setting. **Expect** the event within 60 seconds, with the header.
2. Stop the receiver, make changes, restart Gitea, start the receiver. **Expect** every event, without action.
3. Change the destination's port without `header_value`. **Expect** 422.
4. Disable the destination. **Expect** the receiver to get that event last.
5. Run `openssl s_server -accept 6514 -cert cert.pem -key key.pem` and add a `syslog_tls` destination at `syslog+tls://localhost:6514`. **Expect** length-prefixed `<109>1` messages.
6. Add a destination for `acme`. **Expect** only `acme` events, without `sequence` or `mac`.

## 4. Retention and holds (US4)

```bash
admin -X PUT $API/admin/audit/retention -d '{"days":30}'     # 422
admin -X PUT $API/admin/audit/retention -d '{"days":120}'    # effective in 7 days
admin -X POST $API/admin/audit/holds -d '{"user":"ravi","reason":"case 1"}'
admin -X POST $API/admin/cron/delete_old_audit_events
```

**Expect**: a notice, and an email if mail is configured, to all site admins for the reduction, and no recent event removed. Removal of old events is covered by automated tests, since changing times in the store would rightly count as tampering.

## 5. Integrity (US5)

```bash
admin -X POST $API/admin/audit/verifications -d '{}' | jq -r .id
admin $API/admin/audit/verifications/<id>
```

**Expect**: `passed`. Note a `sequence` and `mac` from the receiver, then in a copy of the instance:

| Change in `sqlite3` while the instance is stopped | Expected result |
|---|---|
| Update one `message` | `edited` at that sequence |
| Delete a middle row | `missing` at that sequence |
| Swap two `seq` values | `reordered` at the first |
| Delete the newest rows and verify with the noted checkpoint | `truncated`, `checkpoint_result: missing` |

## 6. Switching off

Set `COMPLIANCE = false` and restart. **Expect** the receiver to get `system:audit:compliance`, the new endpoints to return 404, and the earlier audit pages to work as before. Turn it on again and verify: `passed`.

## Automated checks

```bash
go test ./models/audit/... ./services/audit/... ./modules/setting/
make test-integration#TestAudit
make test-migration
GITEA_TEST_E2E_FLAGS='tests/e2e/audit.test.ts' make test-e2e
make lint-go lint-js lint-templates lint-swagger
```

Repeat the integration tests on PostgreSQL, MySQL and MSSQL as in `docs/testing.md`, because locking differs between them. Run the 10-million-event benchmark on PostgreSQL and MySQL and compare with SC-005.
