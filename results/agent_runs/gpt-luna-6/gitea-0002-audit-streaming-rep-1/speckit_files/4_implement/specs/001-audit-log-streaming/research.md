# Research: Audit Log and Compliance Streaming

## Existing Gitea implementation

**Decision**: Build on the existing audit subsystem rather than introduce a parallel logging path.

**Rationale**: The checkout already contains `models/audit.Event`, the action catalogue and event search, `services/audit.Record` helpers, per-scope web views, an admin NDJSON export, opt-in `[audit].RECORD_OUTPUT`, and a cleanup task. The event model snapshots actor and scope names and stores metadata as JSON. These are the right integration points for the expanded requirements. The upstream [Gitea audit logging pull request](https://github.com/go-gitea/gitea/pull/38189) documents the current architecture, opt-in behavior, event attribution, action catalogue, and UI/export surfaces.

**Alternatives considered**: A second audit pipeline or replacing the existing subsystem. Rejected because either would split event coverage, identity, filtering, and retention across competing sources.

## Event representation and query consistency

**Decision**: Extend the existing event contract with a stable public ID, explicit outcome, explicit target snapshot, and tenant scope distinct from the target. Keep action names and JSON context structured; apply case-insensitive recursive redaction before the event is persisted. Reuse the shared model search service for the web UI and REST API, with server-enforced scope predicates and deterministic timestamp/ID ordering. Use a high-water event ID for paged exports so later inserts do not shift the export set.

**Rationale**: Current events provide actor and scope snapshots and deterministic timestamp/ID ordering, but the JSON export omits the database ID, the model does not have an outcome field, and current filters do not cover the spec's time and target filters. Separating tenant scope from the affected target makes organization authorization explicit. The high-water mark makes a long export stable while new events arrive.

**Alternatives considered**: Derive target and outcome from message text or arbitrary metadata; rejected because those values are not reliably machine-filterable. Give the API a separate query implementation; rejected because UI/API event-set parity is a requirement.

## Durable stream delivery

**Decision**: Persist one outbox delivery row per event/destination and dispatch it asynchronously through Gitea's existing queue facilities. Retain delivery attempts, next retry time, last error, and health state. Retry with bounded exponential backoff; treat delivery as at least once and require the stable event ID to be sent unchanged to every destination and retry. Enqueue the instance destination and matching organization destination independently.

**Rationale**: The existing webhook delivery subsystem demonstrates persisted task rows, a managed worker queue, startup repopulation, delivery status, and retries. Using an outbox preserves pending work across process restarts and prevents a slow or unavailable SIEM from blocking the action being audited. GitLab's [audit-event streaming guidance](https://docs.gitlab.com/security/security_telemetry/) also explicitly tells receivers to expect duplicate deliveries and deduplicate by event ID. GitLab's [streaming architecture design](https://handbook.gitlab.com/handbook/engineering/architecture/design-documents/audit_events_streaming_using_nats/) is useful evidence for durable asynchronous dispatch and batch delivery; its NATS-specific design is not needed for this Gitea implementation.

**Alternatives considered**: Send events inline from request handlers; rejected because receiver latency/outages would affect user actions and there would be no durable retry. Depend on a new broker; rejected for the initial feature because Gitea already has persistent queues and a database-backed outbox is sufficient without a new operational dependency.

## Egress and destination credentials

**Decision**: Use Gitea's existing egress-policy HTTP transport for HTTPS delivery and apply the same host policy at configuration and connection time. Require normal certificate validation and TLS for both HTTPS and syslog. Encrypt stored authentication material with Gitea's existing secret helper, never return it to clients, and avoid recording it in delivery diagnostics. Validate configured URLs and reject unsupported schemes before activation.

**Rationale**: The checkout already has `modules/egress/policy` and uses `egress.NewWebhookPolicy()` for webhook network requests. Destination credentials use the same encrypted-secret pattern as webhook authorization headers. [RFC 5424](https://www.rfc-editor.org/rfc/rfc5424.html) specifies the syslog message format; [RFC 5425](https://www.rfc-editor.org/rfc/rfc5425.html) specifies its TLS transport and octet-counted framing. Its later cipher-suite update is [RFC 9662](https://www.rfc-editor.org/rfc/rfc9662.html).

**Alternatives considered**: Allow plaintext HTTP/TCP or skip certificate verification; rejected because the feature specification requires secure transport. Implement a separate egress allowlist; rejected because it risks diverging from instance policy.

## Integrity verification and retention

**Decision**: Chain each canonical redacted event into a cryptographic digest sequence and persist checkpoints that retain the expected sequence head across retention cleanup. The checker validates event identity, payload digest, chain links, and checkpoints; save the latest result and the first failing sequence for the admin view. Retention must not delete active-held events and must not remove checkpoint evidence required to validate retained events. Integrity is on by default; disabling it is an explicit site-admin change recorded as an audit event.

**Rationale**: A hash chain detects edited, missing, or reordered rows when compared with a retained head/checkpoint, while a stable ordered identity supplies the validation sequence. Checkpoints allow expired payloads to be removed without losing the evidence needed to validate the remaining sequence. This meets the spec's local integrity-check behavior and does not claim protection against an attacker who can also replace all trusted checkpoints or application keys.

**Alternatives considered**: Recompute a checksum from the currently stored rows only; rejected because it cannot identify a removed tail event or compare the sequence against a previously recorded state. Keep all event payloads forever; rejected because it conflicts with configurable retention.

## Configuration and defaults

**Decision**: Preserve `[audit].RECORD_OUTPUT = database` as the operator-controlled opt-in and keep its default disabled. Persist administrator-managed retention, holds, redaction policy, destinations, and integrity state through audit models. Start retention at the spec's 365-day default. While the operator gate is disabled, do not accept or report those compliance functions as active.

**Rationale**: This checkout already defaults audit recording to disabled. The feature spec explicitly sets initial-release opt-in and 365-day retention; using the existing gate preserves rollout behavior while database-backed policy enables site administrators to manage controls.

**Alternatives considered**: Make audit recording enabled by default; rejected by FR-017. Store every administrator-editable control only in `app.ini`; rejected because site and organization administrators need in-product management, and organization destinations are scoped records.

## Clarifications resolved

- **Organization API scope**: An organization audit endpoint always constrains results to the route organization's ID; caller-provided scope parameters cannot widen that predicate.
- **Legal-hold matching**: An active hold matches if any specified organization, actor/target user, or UTC time-range condition matches. When a hold has multiple criteria, all of its specified criteria must match; any matching active hold exempts the event.
- **Service-account exclusion**: Exclude only routine, non-privileged events. Keep privileged actions and the designation change in the audit history, as stated in the spec.
- **Delivery guarantees**: At-least-once delivery with stable-ID deduplication, not exactly-once delivery.
- **Syslog message body**: RFC 5424 header and RFC 5425 TLS transport; place the same compact, redacted JSON event payload in the syslog `MSG` field so the receiver can parse one schema across both transports.
- **Constitution**: `.specify/memory/constitution.md` is still the Spec Kit placeholder. No principles were inferred; repository instructions and guides were used as constraints.
