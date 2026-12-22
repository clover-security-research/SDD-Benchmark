# Contract: Audit events and metrics

## Audit events (FR-041, SC-008)

Emitted through `pluginhub/audit.Recorder`. OSS writes them to logger `pluginhub.audit` at info
level, one structured line per event. The Enterprise build forwards them to Enterprise auditing.

```go
type Event struct {
    Action   Action    // see table
    Outcome  Outcome   // success | denied | failed
    Actor    Actor     // {UID, Login, Type: user|service}
    Account  string    // account namespace
    Stack    string    // stack namespace, empty for account-plane-only actions
    PluginID string
    Version  string
    Reason   string    // error reason code from pluginhub-api.md, never free-form user input
    Fields   []string  // names only (e.g. changed secure field names, added source hosts)
}
```

The type has no field that can hold a secret value. A unit test checks the struct shape, so
adding a value field fails the build's tests.

| Action | Emitted when |
|---|---|
| `entry.submit` | create on `catalogentries` (success, denied, or failed with reason) |
| `entry.approve` / `entry.reject` / `entry.revoke` | subresource calls, including `denied` for self-approval |
| `template.submit` / `template.approve` / `template.reject` / `template.revoke` | |
| `template.materialize` / `template.apply` / `template.reapply` | Fields = secure field names |
| `plugin.install` / `plugin.uninstall` / `plugin.update` | per stack, including auto-provisioned and reconciler-driven ones (`Actor.Type=service`) |
| `plugin.pin` / `plugin.unpin` | |
| `plugin.disable` | revocation or key removal (FR-034) |
| `verification.failed` | any failure in submit, install, update, or restart verification, with Reason |
| `keyring.add` / `keyring.retire` / `keyring.reactivate` / `keyring.remove` / `keyring.sign` | |
| `sources.add` / `sources.update` / `sources.remove` | |
| `internal.update` | Fields = added and removed plugin IDs |
| `settings.update` / `stack.autoprovision` | |

## Metrics (FR-043)

Prefix `grafana_pluginhub_`. Registered once through the injected `prometheus.Registerer`. Labels
are bounded: there is no plugin ID or stack label.

| Metric | Type | Labels | Purpose |
|---|---|---|---|
| `grafana_pluginhub_entries_submitted_total` | counter | `outcome` | Entries published (SC-001) |
| `grafana_pluginhub_entries_decisions_total` | counter | `decision` (`approve\|reject\|revoke`) | Approvals |
| `grafana_pluginhub_installs_total` | counter | `source` (`private\|public`), `trigger` (`manual\|autoprovision\|update`), `outcome` | Installs |
| `grafana_pluginhub_verification_failures_total` | counter | `reason` (closed enum from the error table) | SC-005 monitoring |
| `grafana_pluginhub_update_lag_seconds` | histogram | — | Time from approval to running on this stack (SC-003) |
| `grafana_pluginhub_approval_to_install_seconds` | histogram | `trigger` | SC-002 |
| `grafana_pluginhub_installations` | gauge | `state`, `pinned` (`true\|false`) | Pin coverage |
| `grafana_pluginhub_install_slots_in_use` | gauge | — | Concurrency (account plane) |

Air-gapped mode only exposes these on the local `/metrics` endpoint. Plugin Hub adds no
usage-stats reporter.
