# Quickstart: Validating Audit Compliance Mode

This guide shows that the feature works end to end. The contracts are in [contracts/](contracts/), and the tables are in [data-model.md](data-model.md).

## Prerequisites

- A Gitea build from this branch (`make build`), plus Git LFS for integration tests.
- `openssl` and `ncat`, or any TLS listener, to stand in for the SIEM receivers.

## 1. Automated checks

```bash
make fmt && make lint-go && make lint-templates
go test ./models/audit/... ./services/audit/... ./modules/setting/
make test-integration#TestAuditCompliance        # all compliance integration tests share this prefix
make test-migration
GITEA_TEST_E2E_FLAGS='tests/e2e/audit.test.ts' make test-e2e
```

Expected: all checks pass. The unit tests cover the pieces that work in isolation:

| Area | Unit test focus |
|---|---|
| Redaction (FR-013/014) | Nested keys, case-insensitivity, substring keys, credential formats, SHA exemption, truncation before redaction |
| Canonical hash, verifier (FR-023/024/027) | `altered`, `gap`, `broken_link`, anchors covering gaps with held events in between |
| Syslog and NDJSON (FR-040) | Hostile values: `\n`, `"`, `]`, `\`, NUL, U+2028 |
| Retention and hold matching (FR-030…033) | Pending vs. applied changes, overlapping holds, user hold matching actor, impersonator and target |
| Settings validation (FR-001) | `COMPLIANCE` without database output fails |

## 2. Manual end-to-end run

### Setup

```ini
; custom/conf/app.ini
[audit]
RECORD_OUTPUT = database
COMPLIANCE = true
[security]
ALLOWED_HOST_LIST = external,127.0.0.1   ; loopback only to reach the local test receivers
```

Start Gitea. **Expect**: Admin → Monitor → Audit shows `audit:compliance:enable`, retention shows 365 days, and Integrity shows head seq ≥ 1.

### Completeness and attribution (US1, SC-001)

1. As an org owner, add a member to a team through the UI and through the API with a token.
2. As a site admin, impersonate a user and change a repository's visibility.
3. Set a user's type to `bot`, then perform an action as that user.

**Expect**:

- Each action produces one event with the right actor, credential, impersonator, target, IP and origin.
- The bot user's event has `actor.service_account: true`.
- The type change is itself an event.

### Fail closed (US1-6)

Make the audit table unwritable. With SQLite, for example, `CREATE TRIGGER block BEFORE INSERT ON audit_event BEGIN SELECT RAISE(ABORT,'x'); END;`.

**Expect**:

- The next privileged UI or API request returns 503 and the action does not happen.
- Page views still work.
- After the trigger is dropped, unsafe requests are accepted again within about 10 s.

### Scope (US2, SC-003)

Use orgs A and B with separate owners.

```bash
curl -H "Authorization: token $OWNER_A" "$URL/api/v1/orgs/A/audit/events?actor=ravi&since=2026-11-01T00:00:00Z"
curl -H "Authorization: token $OWNER_A" "$URL/api/v1/orgs/B/audit/events"                     # expect 403
curl -H "Authorization: token $OWNER_A" "$URL/api/v1/orgs/A/audit/events?repo=B/repo1"         # expect 422
curl -H "Authorization: token $OWNER_A" "$URL/api/v1/admin/audit/events"                       # expect 403
curl -H "Authorization: token $OWNER_A" "$URL/api/v1/orgs/A/audit/events/export" -o a.jsonl    # NDJSON, repo events of A included
```

**Expect**: Only A's events, including its repositories, are returned. Each query and export appears as `audit:log:query` / `audit:log:export`.

### Confidentiality (US3, SC-002)

Create an Actions secret, a webhook with a secret, an access token, an LDAP source with a bind password, and a destination with an auth secret. Also put `gto_…` and a 40-character hex token into an issue title.

```bash
for s in "$SECRETS"; do grep -c "$s" a.jsonl gitea.db receiver.log; done   # expect 0 everywhere
curl -X PUT -H "Authorization: token $ADMIN" "$URL/api/v1/admin/audit/sensitive-fields/ssn"         # 204
```

**Expect**: No secret value appears anywhere. No `DELETE` route exists for sensitive fields.

### Streaming (US5, SC-004)

1. Start an HTTPS receiver (`ncat --ssl -lk 8443` with a trusted certificate) and a syslog receiver (`ncat --ssl -lk 6514`).
2. As site admin, `POST /api/v1/admin/audit/destinations` both receivers.
3. Generate events and stop the receivers. Generate more events and restart Gitea. Then restart the receivers.

**Expect**:

- Every `seq` arrives in order, at least once, without permanent gaps.
- While the receivers are down, the health shows `failing`, `failing_since`, a growing backlog and an error category such as `connect`, and no response body.
- Syslog frames use octet counting, and hostile values are escaped.
- With an org destination added (after enabling org streaming), it receives only that org's events, and the site destination still receives them too.

### Outbound safety (US6)

As an org owner, try these destinations:

- `https://169.254.169.254/`
- `https://10.0.0.1/`
- a hostname resolving to `127.0.0.1` (with loopback not allowed)
- `http://example.com/`
- `syslog://…`
- an endpoint that answers `302` to an internal host

**Expect**: The saves return 422 with a generic message. The redirecting endpoint shows `failing / redirect`. Disabling org streaming pauses org destinations.

### Tamper-evidence (US4, SC-005)

```bash
sqlite3 gitea.db "UPDATE audit_event SET message='x' WHERE chain_seq=5"; gitea admin audit verify   # altered at seq=5, exit 1
# restore from backup, then:
sqlite3 gitea.db "DELETE FROM audit_event WHERE chain_seq=7"; gitea admin audit verify             # gap at seq=7
# restore, then delete the newest delivered events and compare:
sqlite3 gitea.db "DELETE FROM audit_event WHERE chain_seq > 20"
```

**Expect**: The SIEM's max received seq is greater than the store head, which reveals the truncation. No UI, API or CLI path edits or deletes an event.

### Retention and holds (US7)

1. `PATCH /api/v1/admin/audit/settings {"retention_days": 30}` → 422.
2. `{"retention_days": 120}` → 200, with `pending_retention.effective_at` 7 days out. An event is recorded and streamed.
3. Place holds on org A, user U, and a time range.
4. Backdate test events (`UPDATE audit_event SET timestamp_unix = …`) and run the `delete_old_audit_events` cron from Admin → Monitor → Cron.

**Expect**:

- Only unheld old events that were already delivered to site destinations are purged.
- An `audit:retention:purge` event lists the count and range.
- `gitea admin audit verify` still reports `ok`.

### Switching compliance off (US4-6)

Set `COMPLIANCE = false` and restart.

**Expect**: `audit:compliance:disable` is recorded and reaches the site destinations before streaming stops.
