# Validate audit compliance

Run these scenarios against the implemented feature in a disposable environment. Use the Go toolchain declared in `go.mod`, the frontend toolchain from the repository, and a supported database. Build and start Gitea from the repository root.

```sh
make help
make build
./gitea web --config /tmp/gitea-audit-validation.ini
```

Prepare the INI using the sample in `custom/conf/app.example.ini` and complete first-run setup. Create a site admin, two organizations with distinct admins, ordinary members, and test users, credentials and runners. Use fixture credentials only. Set up one HTTPS and one TLS syslog receiver with trusted certificates, plus an isolated integrity journal. Add the receiver hosts to the operator allowlist and set `[audit] COMPLIANCE = true`. Restart after configuration changes. See the [interface contracts](contracts/interfaces.md).

| Scenario | Exercise | Expected outcome |
| --- | --- | --- |
| Capture and rollback | Exercise the privileged-action inventory across entry points, including anonymous denials, token/runner actions and a cross-org transfer. Fault audit persistence at transaction commit and at external-mutation preparation | Successful actions have attributable evidence. Audit failure blocks changes. Transfers produce two scoped projections. A crash after a prepared external write resolves against authoritative state |
| Scope, redaction and export | Insert nested dummy secret markers and use combined filters over multiple pages. Replay a cursor in another org. Start a large export and revoke the reader’s role between chunks | No forbidden scope data or counts. Authorized results contain each expected stable ID once and contain no sentinel secrets. Export stops after authorization is revoked |
| Destination lifecycle | Configure site and org routes, publish org and instance events, interrupt one receiver, restart Gitea, restore the receiver, then replace it with backlog present | Site receives both scopes. Org receives its own. Other receiver progresses during outage. Retried IDs survive restart. Replacement receives new work and cancellation is visible and audited |
| Network and TLS | Try an endpoint outside policy and one with an invalid certificate. Change a permitted hostname’s resolution in the test DNS after saving and attempt a probe and delivery | No payload or authentication reaches the refused peer. Scope-local health reports a classified failure |
| Retention and verification | Create expired events and overlapping org, actor/credential-owner/target and time holds. Run cleanup, lift holds one at a time, then repeat. In disposable DB copies edit, insert, reorder or truncate retained records while preserving the trusted journal | Held and pending records survive. Authorized purges verify. Each unexplained change, including tail deletion, fails verification |
| Feature gate | Start with defaults, activate, capture events, disable, attempt further operations and restart with compliance re-enabled | Compliance starts off. Disable preserves evidence and holds and stops delivery. Verification displays the disabled interval |

Use targeted Go and integration tests as they land. Run the existing audit regression packages and repository formatting and lint gates before sign-off.

```sh
go test ./models/audit/ ./services/audit/
make test-integration
make fmt
make lint-go
make lint-templates
```

For the pilot seed one million retained events with representative org and action distributions. Run ten concurrent readers with mixed filters, measure first-page latency, and time the first record of a 100,000-event export. Check exported IDs against the expected set. Drive capture at 10 events/s and measure receiver arrival lag, then repeat with a 30-minute outage and measure recovery time. Use the thresholds in the [plan](plan.md). Ask five pilot admins to investigate and export evidence using the UI and record first-attempt completion. The pilot passes when at least four succeed without support.
