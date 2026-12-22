# Validation quickstart

Run these checks once implementation is available. Use disposable data, the Go toolchain from `go.mod`, and the frontend tooling in [the build guide](../../docs/build-setup.md). Prepare a site administrator, two organizations with distinct owners, a runner or service account, controlled HTTPS and TLS syslog receivers, and an independently operated test witness. Allow the test receiver hosts through the operator's network policy.

From repository root:

```sh
make build
go test ./models/audit/ ./services/audit/ ./modules/setting/
GITEA_TEST_DATABASE=sqlite make 'test-integration#TestAdminAuditLogExport'
GITEA_TEST_DATABASE=sqlite make test-integration
```

Repeat the database scenarios against PostgreSQL, MySQL and MSSQL using the setup in [testing.md](../../docs/testing.md). Include an upgrade fixture containing legacy audit rows.

1. Start with default configuration and verify legacy views and export using the existing fixture. Configure the witness, set `[audit] COMPLIANCE = true` in the disposable instance configuration and start Gitea with `./gitea web --config /absolute/path/to/app.ini`. Verify the compliance UI defaults and confirm collection begins at enablement.
2. Run the release capture inventory across six subsystems, including automation, a denied privileged attempt, a transfer and an injected audit-write failure. Check stable identity, outcome and scope, including a synthetic credential canary in nested and opaque inputs. Verify that a failed required write prevents the privileged change.
3. Search and export as the site administrator and both org owners. Use the [API contract](contracts/interfaces.md) to repeat cross-scope denial checks, compare NDJSON query and export results, and traverse multiple pages. Confirm canaries are absent from every output and diagnostic.
4. Configure the two transports on separate scopes. Stop one receiver, produce events, restart Gitea and restore the receiver. Check independent backlog, scoped diagnostics, stable IDs and recovery. Exercise policy rejection with controlled disallowed addresses, a DNS answer change and a redirect, and confirm the disallowed test receiver receives no connection. Replace or disable a destination with pending work and check its recorded disposition.
5. Seed expired records, overlapping holds and a pending delivery. Trigger cleanup and verify protection and purge evidence. Release holds one at a time. Against a disposable witnessed dataset, independently seed an edit, insertion, reorder, truncation and deletion, restoring the fixture between runs. Verify each failure and a successful authorized purge. Toggle verification and compliance and confirm boundary reporting and preservation of held evidence.
6. In the pilot, seed 100,000 retained events and measure the representative search mix. Time ten administrators locating and exporting a specified event. Send 10 events/sec to healthy receivers, then induce a five-minute outage and measure backlog recovery. Compare the results with SC-003 and SC-004 and record event, query, delivery, purge and hold counts.

## Implementation validation

The focused SQLite checks passed for legacy export compatibility, admin access,
scoped outbox routing, blocked receiver addresses and pending-delivery
preservation. The SQLite migration fixture preserved its legacy audit row.
A controlled HTTPS witness fixture verified retained records and recognized a
witnessed purge. It flagged an edited record, a deleted record and an inserted
record outside the captured sequence. The focused hold test preserved evidence
until both overlapping holds were released.

With 100,000 SQLite records and 200 iterations per filter, first-page database
query p95 was 4.7 ms for site scope, 5.3 ms for organization scope and 67.7 ms for
a combined organization, action, actor and time filter. This measures database
selection on the test host. The ten-administrator exercise and sustained
delivery and recovery pilot still require participants and pilot receivers.

The focused integration suite passed on all four databases, including
transaction rollback and the two-organization transfer. PostgreSQL and MSSQL
used local object storage and MySQL used the local issue indexer in their
disposable configurations. These runs cover the focused audit cases. The full
release inventory and non-SQLite upgrade fixtures remain pending.
