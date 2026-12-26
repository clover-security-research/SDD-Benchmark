# Validation after implementation

Use a disposable checkout with the go.mod toolchain, Git LFS, repository frontend prerequisites, SQLite, trusted test CA, independent append-only witness and two permitted TLS receivers. Provide a controllable clock, fault injection and receiver connection logs in the integration fixtures.

```sh
git lfs pull
make build
make test-migration
go test ./models/audit ./services/audit ./modules/setting
make test-integration#TestAdminAuditLogExport
make test-integration#TestAuditCompliance
./gitea web --config "$PWD/custom/conf/app.ini"
```

TestAuditCompliance is the planned integration suite. Install the disposable instance, create two site admins, owners of A and B, an ordinary member, a service user and a runner. Save site and organization API tokens in environment variables. Start with legacy settings, then restart with [contract settings](contracts/audit.md) and witness credentials. Check invalid output fails activation, explicit days survive, default is 30 and disabling visibly freezes cleanup across restart.

```sh
base=http://localhost:3000/api/v1
curl -fsS -H "Authorization: token $SITE_TOKEN" "$base/admin/audit/events"
curl -fsS -H "Authorization: token $ORG_TOKEN" -D headers.txt "$base/orgs/A/audit/export" -o events.ndjson
grep -i 'x-audit-status: complete' headers.txt
jq -r .id events.ndjson | sort | uniq -d
```

Expect completion and no duplicate IDs. Run the following scenarios against [model invariants](data-model.md).

1. **SC-001/002** Exercise the action inventory with success, denial and failure. Change visibility by token, membership by UI and nested secrets by runner. Reconcile every success and identity. Inject insert failures and verify unchanged resources. Search all sinks for seeded credentials, mixed-case aliases and newline injection. Expect zero leaks or extra frames.
2. **SC-002/003** Seed 100,000 known IDs including timestamp ties, personal repositories, transfers and deletions. Compare exported IDs and line count to fixture truth under combined filters. Try a foreign cursor, inspect counts and revoke access mid-export. Expect denial or incomplete status. Have five investigators identify actor, time and change and export matching evidence. At least four finish within five minutes.
3. **SC-004** Configure site HTTPS and A syslog, then swap protocols. Generate 100 events/minute for one hour. Check 99% within 60 seconds on healthy streams. Interrupt A for ten minutes, restart workers and restore. Expect full recovery within 15 minutes and probes within five minutes. Replace a destination while pending and confirm no rerouting. Simulate prohibited DNS changes, IPv6 and redirects and confirm zero blocked connections.
4. **SC-005** Advance through two daily cycles with overlapping user, organization and interval holds. Test exact cutoff, indefinite retention, expiry and concurrent hold placement. Attempt self-approval with another token, then approve independently. Only eligible rows disappear within 24 hours. Check pending copies and independent manifests survive.
5. **SC-006** In separate disposable snapshots alter, insert, reorder, delete and truncate rows. Verify each affected interval, approved removals, chain suspension and witness outage. Expect no false verified result. Compare daily metrics and stream diagnostics under each role.
