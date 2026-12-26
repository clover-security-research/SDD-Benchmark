# Phase 0 research

## Capture and compatibility

**Decision** Use a separate compliance ledger and a mandatory error-returning writer inside models/db.WithTx. Persist first activation and seed policy once from validated settings.

**Rationale** services/audit/event.go exposes void Record and RecordAs. models/audit/audit_event.go omits the database ID from JSON and DeleteOldEvents has no hold predicate. modules/setting/audit.go normalizes negative days to zero. These behaviors must remain compatible for never-enabled installations.

**Alternatives considered** Changing the existing notifier alone cannot reverse committed changes. Backfilling legacy rows would imply unsupported provenance.

## Scope and forwarding

**Decision** Freeze resource ownership at mutation time and deliver independent copies keyed by event and destination revision.

**Rationale** [GitLab audit guidance](https://docs.gitlab.com/development/audit_event_guide/) informs group routing. [GitHub enterprise streaming](https://docs.github.com/en/enterprise-cloud%40latest/admin/monitoring-activity-in-your-enterprise/reviewing-audit-logs-for-your-enterprise/streaming-the-audit-log-for-your-enterprise) informs instance delivery and duplicate handling. Historical owners and stable IDs address transfers and ambiguous receipt.

**Alternatives considered** Current membership joins change history. A single shared offset lets an unavailable receiver block others.

## Delivery infrastructure

**Decision** Adapt services/webhook/deliver.go startup replay and unique queue patterns with dedicated SQL leases, services/cron scans and modules/egress policy for both protocols.

**Rationale** SQL can commit delivery obligations with the event. Go TLS and HTTP support verified names and bounded requests without another broker.

**Alternatives considered** Ordinary webhook payloads and retries lack the required durable disposition and syslog contract. Save-time DNS validation alone goes stale.

## Evidence authority

**Decision** Require an operator-managed append-only witness with conditional writes and independent reads. Protect management evidence even during chain gaps. Use Go standard library SHA-256 on versioned canonical bytes.

**Rationale** A local chain alone loses its reference point after tail deletion. Independent receipts also preserve cleanup explanations beyond local retention.

**Alternatives considered** A local backup under the same administrator and rebuilding hashes from surviving rows cannot establish continuous coverage. The witness adds availability and latency costs. Measure both during acceptance.
