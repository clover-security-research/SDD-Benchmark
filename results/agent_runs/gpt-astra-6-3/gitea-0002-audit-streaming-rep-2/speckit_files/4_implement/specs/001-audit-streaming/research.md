# Phase 0 decisions

## Scope and prior art

- Decision — Copy each eligible event to independently managed site and historical organization destinations. Use stable IDs for deduplication.
- Rationale — [GitHub enterprise streaming](https://docs.github.com/en/enterprise-cloud%40latest/admin/monitoring-activity-in-your-enterprise/reviewing-audit-logs-for-your-enterprise/streaming-the-audit-log-for-your-enterprise) illustrates centralized collection and [GitLab group streaming](https://docs.gitlab.com/user/compliance/audit_event_streaming/) illustrates delegated ownership. The specification requires both simultaneously.
- Alternatives considered — A single inherited endpoint loses one audience. Current repository ownership leaks pre-transfer history.

## Capture and storage

- Decision — Reuse services/audit actor, origin and action conventions with separate XORM tables and a fallible transactional writer. Maintain a serialized committed sequence for snapshots and integrity.
- Rationale — modules/setting/audit.go defaults legacy output to disabled and retention to 30 days. services/cron/tasks_extended.go deletes legacy events without compliance holds. Notification callbacks cannot veto committed operations.
- Alternatives considered — Extending legacy cleanup risks existing installations. An asynchronous queue alone leaves a crash window. Measure sequence contention under the pilot load before release.

## Disclosure

- Decision — Define typed field policies per action and audience. Collect sensitive literals in memory before traversing all values. Mask matches anywhere and omit opaque text. Reapply current policy on output.
- Rationale — Key matching alone misses aliases and copied secrets. A typed schema separates trusted facts from untrusted names.
- Alternatives considered — Raw request capture followed by export filtering already exposes values at rest.

## Transport and proof

- Decision — Use modules/egress.NewSecurityPolicy with mandatory enforcement, Go TLS and durable SQL work. Treat plain TLS syslog writes as unconfirmed pending reconciliation. Use an operator-provisioned append-only witness outside Gitea administration for chain checkpoints and purge approvals.
- Rationale — RFC 5425 framing supplies boundaries without application receipts. A database-only chain cannot independently demonstrate loss of its tail.
- Alternatives considered — Webhook-specific exceptions could broaden access. Local head files share the application's failure domain. Independent proof adds operational cost, so document provisioning and unavailable states explicitly.
