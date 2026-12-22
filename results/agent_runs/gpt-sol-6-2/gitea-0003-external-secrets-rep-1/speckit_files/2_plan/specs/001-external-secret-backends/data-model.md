# Data Model

| Entity | Fields and relationships | Invariants |
| --- | --- | --- |
| Backend connection | ID, org ID, name, provider, endpoint, auth kind, public provider settings, encrypted auth material where required, enabled, passthrough opt-in, policy generation, last checked timestamp and reachability result | Unique org and normalized name. Provider immutable after creation. Provider options are typed and validated. Health results are redacted and generation-bound. |
| Usage grant | ID, connection ID, all-repositories flag or repository IDs, optional environment name, set of canonical resource paths | Selected repositories must belong to the org at save and evaluation. Each requested resource must match one complete grant. Empty or ambiguous path lists are invalid. |
| Environment decision | Job attempt ID, repository ID, normalized environment, status, reviewer ID and timestamp | Repository administrators approve or deny after the job becomes eligible. A named environment blocks external-secret jobs pending approval. Decisions apply once per attempt and are re-established on rerun. Trigger trust remains independently required. |
| External reference | Job declaration alias, connection name, path template, field key when applicable, delivery mode | Alias unique within effective job secret namespace. Provider-specific canonicalization and exact grant matching precede access. Evaluated paths cannot use secrets or step outputs. |
| Active delivery | Task ID, attempt, runner ownership, connection/grant revision and lease-owner heartbeat | Durable metadata only. A claim may transition to delivered or failed. Reconcile stale ownership against existing task status. |
| Job lease | Task ID, reference, provider expiry and explicit maximum lifetime, renewability and release state, opaque handle in memory | Exclusive to one task. Credential values, masks and handles remain in memory. Release or expiry is terminal. |
| Audit event | Timestamp, scope, actor/repository/environment/job IDs where applicable, connection/grant ID, reference alias or approved safe identifier, event type and outcome | Immutable metadata via existing organization audit subsystem. Exclude raw expanded paths when denied, provider response bodies, credentials and handles. Authorized job summaries show declared aliases and connection names for completed resolutions. |

Connection or grant mutations increment the policy generation. Disablement, deletion or narrower grants invalidate matching active authorization. The lease owner keeps bounded cleanup state on deletion. Version checks prevent an old health result or an obsolete job decision from replacing current state.

A lease moves from acquired to active at delivery, renews only while eligible, and enters release-pending on terminal or invalidated task state. Confirmed release and bounded provider expiry end cleanup. Unconfirmed renewal at expiry or reported revocation fails the task. Missing lease ownership after server loss fails the task and leaves expiry enforcement to the provider.

Register new XORM tables and indexes through the repository migration path. Existing jobs have no external declaration or approval and existing configurations default the flag off.
