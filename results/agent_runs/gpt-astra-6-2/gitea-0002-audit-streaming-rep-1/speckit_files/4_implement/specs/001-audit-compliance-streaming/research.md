# Research decisions

## Existing audit data and rollout

**Decision.** Introduce a separate compliance event family within `models/audit`. Keep legacy settings, tables, routes and the legacy cron query compatible. Treat the first successful activation as the beginning of coverage. Store effective coverage state durably and reconcile it with operator configuration before accepting privileged work. Coordinate application nodes through the same persisted epoch. Drain or upgrade all legacy writers before activating the feature.

**Rationale.** `modules/setting/audit.go` defaults to disabled output and 30-day retention, including a legacy keep-forever option. `services/audit/event.go` renders a message from arbitrary metadata and logs insertion failures. Historical ownership, actor type and safe original field values cannot be inferred reliably. Compliance needs its own positive 180-day default, independent of whether legacy output is enabled.

**Alternatives considered.** Backfilling by joining the current repository owner would expose transferred history. Promoting the notifier to the compliance writer would miss failed permissions and permit mutations after evidence writes fail.

## Operation boundary and confidentiality

**Decision.** Use existing action names where semantics match. Define each privileged action's source of authority, eligible entry points, safe typed payload, actor resolver and outcome once. Record at the shared mutation transaction, or at the authorization/authentication decision for denials. Pass authenticated principals through existing request and background contexts. Persist an explicit service-account designation distinct from login permissions and take its value at event time. Supply stable credential references from authentication and discard bearer values.

**Rationale.** The audit notifier also observes ordinary comments and issue titles. `services/audit/scoped.go` resolves repo scope before organization scope, while the new read boundary needs the owning organization as of the mutation. One typed projection shared by SQL, export, delivery and diagnostics prevents unsafe intermediate copies. Apply mandatory and site rules recursively to classified fields and old/new wrappers before rendering even a legacy message for the same operation. Remove URL credentials, fragments and unclassified query values, omit free-form strings and reject input outside the action schema. Configuration secrets belong only in encrypted credential storage.

**Alternatives considered.** Filtering final JSON misses database messages, logs and queued retries. Router-only capture misses CLI, Git hooks and jobs. Reclassifying a user as a built-in bot could change existing account behavior.

## Read isolation and delivery

**Decision.** Authorize the selected audit area for each request. Freeze a committed high-water sequence and use bounded keyset reads through a single query builder for list and export. Store independent work for each eligible destination in the local event transaction. Send at least once and preserve its sanitized payload until a successful handoff.

**Rationale.** A timestamp or allocated SQL identity alone can precede an uncommitted transaction. Serialize publication of the high-water sequence through a transactional head update. Cheap keyset seeks then work across the four database families. GitHub documents prospective enterprise streaming, at-least-once delivery and health checks. GitLab assigns group stream management to group owners. These support additive destinations and receiver deduplication by event ID. [GitHub audit streaming](https://docs.github.com/en/enterprise-cloud@latest/admin/monitoring-activity-in-your-enterprise/reviewing-audit-logs-for-your-enterprise/streaming-the-audit-log-for-your-enterprise) · [GitLab audit streaming](https://docs.gitlab.com/user/compliance/audit_event_streaming/)

**Alternatives considered.** Offset paging shifts when new rows arrive. A shared delivery cursor couples outages. Replaying exclusively from searchable events loses pending deliveries at retention expiry. Generic webhook delivery cannot substitute for the required wire formats, confidentiality and peer checks. Both audit transports use Gitea's resolved-address egress policy directly.

## Independent evidence and cleanup

**Decision.** Use a second, independently administered PostgreSQL database as a witness, using the existing Go database stack. Register the instance with the reviewer and configure its witness connection outside web administration. Store protected changes, coverage boundaries, integrity commitments and precise purge manifests there. Keep held records searchable and let pending delivery copies outlive searchable events. See [data-model.md](data-model.md) for locking and recovery.

**Rationale.** An administrator under investigation must be unable to reset the reference head, erase a policy decision or choose which witness the reviewer trusts. Protected control history is required even in an interval where event chaining is disabled. Independent storage and explicit reconciliation expose failures between the local and witness commits.

**Alternatives considered.** A local hash or second table follows a restored application database backwards. A SIEM stream is optional, mutable by the scope owner and can be offline. Periodic anchoring alone leaves recent truncation ambiguous. Separate SQL adds an operator dependency only to compliance deployments.
