# Validation guide

Run after implementation on a disposable checkout and database. Use the toolchain declared in `go.mod`, frontend build prerequisites from [development.md](../../docs/development.md), SQLite for local integration, two organizations, a site admin, separate org owners and a regular user. Provision an isolated HTTPS witness and external test SIEM with trusted HTTPS and TLS syslog endpoints. Configure only the permitted test endpoints in the site egress policy.

```sh
make build
./gitea web --config /absolute/path/to/test-app.ini
```

Start with a configured test instance and confirm compliance routes are unavailable by default. Add `COMPLIANCE = true` under `[audit]`, configure the independently controlled witness as described in the [transport contract](contracts/transport.md), and restart. Use the [HTTP contract](contracts/http.md) for routes, filters and success criteria. After implementation, run:

```sh
go test ./models/audit/ ./services/audit/ ./modules/setting/
make test-integration
make test-e2e
make fmt
make generate-swagger
make lint-go lint-templates
```

Run integration checks against MySQL, PostgreSQL and MSSQL using the [database test instructions](../../docs/testing.md), focusing on append ordering, hold versus purge and outbox claims.

| Scenario | Expected result |
| --- | --- |
| Generate actions in every catalog subsystem with human, token, service-account and runner actors. Include denials, business failures and a repository transfer. Seed test credentials in submitted fields and nested structures. | Each covered action has the expected actor, outcome and original scope. Safe context survives. Seeded credentials are absent from saved events, export, queues, transport and diagnostics. |
| Query and export mixed records with each account. Insert events between pages. Revoke org ownership after export begins. | No scope spills. No post-snapshot insert appears. The revoked export stops and has no completion record. |
| Inject an audit write failure before a privileged operation and a sensitive admin read. | The mutation has no effect and the read releases no sensitive data. |
| Age records beyond retention, add overlapping holds, trigger cleanup, lift each hold and trigger cleanup again. Include pending stream deliveries. | Held records survive until the last hold lifts. Pending deliveries remain recoverable after local purge. |
| Verify after authorized cleanup. On disposable copies, alter, insert or delete rows, truncate the tail, restore an earlier DB snapshot and make the witness unavailable. | Witnessed cleanup verifies. Tampering and rollback fail. Unavailable evidence or ambiguous commit reports inconclusive coverage. |
| Send organization and instance events to both transports. Interrupt one destination for ten minutes and restart Gitea. Replace a destination with pending work, then cancel the retired generation explicitly. Exercise an egress policy change using isolated test receivers. | Routing matches event-time scope. Pending work retries with stable IDs and remains bound to its original endpoint. Cancel is audited. Prohibited receivers see no connection and health reports a sanitized failure. |

In the external SIEM pilot, drive 10,000 events per day and measure delivery and recovery against SC-004. Have pilot administrators find and export the specified incident using their own scope and record first-attempt time against SC-003. Check daily usage reports against generated activity and require the coverage, confidentiality and integrity acceptance results in SC-001, SC-002, SC-005 and SC-006.
