# Research: Audit Log and Compliance Streaming

## Decisions

### Extend Gitea's existing audit event path

**Decision**: Extend `models/audit.Event`, `services/audit`, the existing scoped audit screens, and the current paged NDJSON export. Add database models and migrations for streaming destinations, delivery state, holds, service-account classifications, and integrity evidence.

**Rationale**: This checkout already records denormalized actor and scope references, action, request origin, IP address, timestamp, and JSON metadata in `audit_event`. It already has site, user, organization, and repository views plus a 1,000-row paged export. Reusing these preserves existing data and query conventions. `services/audit.writeEvent` currently logs insert errors and returns no error, and the existing retention task deletes only by age; these behaviors must be changed to meet the feature requirements.

**Alternatives considered**: A separate compliance audit subsystem would duplicate the current event taxonomy, stored history, scoped views, and migration surface. Rejected.

### Persist required events and delivery work; send asynchronously

**Decision**: Add an error-returning required-recording service path. For database-backed changes, write the event and its destination-specific outbox rows in the same transaction as the change where the operation already supports a shared transaction. Where the operation crosses a non-transactional boundary, make the event durable before returning success and propagate audit persistence failures. Never make the request wait on an external destination. The outbox is the durable source of truth; a managed worker may use Gitea's existing queue facilities to wake delivery work.

**Rationale**: FR-003 requires a durable audit event before success, while FR-009 requires events to remain available during delivery failures. A database-backed outbox survives process restarts and separates operation success from network health. Current audit helpers are best-effort and must not be treated as satisfying this requirement.

**Alternatives considered**: Inline HTTP/syslog calls would put destination latency and outages on privileged requests and still would not make remote delivery atomic with a local change. An in-memory queue alone can lose work on process failure. Both rejected.

### At-least-once delivery with a stable event ID

**Decision**: Use the existing numeric event primary key as the stable public event ID, include it in every serialized representation, and key delivery state by event ID and destination ID. Retry failed delivery with bounded exponential backoff, retain pending/failed status and last error, and let receivers deduplicate by event ID. Do not silently discard pending events after a retry limit.

**Rationale**: GitLab documents duplicate event delivery and instructs receivers to deduplicate with the event `id`; GitHub Enterprise documents at-least-once delivery. A stable ID also fits the existing `audit_event.id` and avoids an unnecessary new identifier migration.

**Alternatives considered**: Exactly-once remote delivery is not achievable across local database and arbitrary receiver failures. Dropping work after a finite retry count conflicts with the requirement to keep it pending and visible. Rejected.

**Prior art**: [GitLab audit event streaming](https://docs.gitlab.com/administration/compliance/audit_event_streaming/); [GitHub Enterprise audit log streaming](https://docs.github.com/en/enterprise-server@3.22/admin/monitoring-activity-in-your-enterprise/reviewing-audit-logs-for-your-enterprise/streaming-the-audit-log-for-your-enterprise).

### Define wire formats from the feature contract

**Decision**: Export and query use one JSON object per line (`application/x-ndjson`); HTTPS destinations receive batched NDJSON lines; TLS syslog receives one RFC 5424 message per event with the redacted JSON event in `MSG`. Use RFC 5425 TLS transport, updated by RFC 9662, and verify the receiver certificate and hostname. Keep stable event ID in the JSON and syslog structured data.

**Rationale**: The feature explicitly calls for NDJSON results and RFC 5424 syslog. GitLab's documented HTTP streaming pattern uses structured JSON and supports batching, while its docs warn that retried batches can duplicate events, reinforcing the stable ID and per-destination outbox design. The IETF defines RFC 5424 message format and TLS transport for syslog.

**Alternatives considered**: Vendor-specific cloud destinations would add dependencies and provider-specific setup beyond the required HTTPS and TLS syslog transports. Plain TCP/UDP syslog would not satisfy encrypted transport. Rejected.

**Standards references**: [RFC 5424](https://www.rfc-editor.org/rfc/rfc5424.html); [RFC 5425](https://www.rfc-editor.org/rfc/rfc5425.html); [RFC 9662](https://www.rfc-editor.org/rfc/rfc9662.html).

### Redact before persistence and enforce outbound network policy at connection time

**Decision**: Normalize sensitive field names case-insensitively and recursively redact their values before event serialization, storage, query output, or stream delivery. Seed the configurable site list with common credential names and audit changes to it. Encrypt destination credentials with `modules/secret` and `setting.SecretKey`; never expose them in responses, logs, or event context. For every delivery, validate the configured URL and the resolved IP addresses against instance network policy, then connect only to a validated address while preserving TLS hostname verification.

**Rationale**: Redacting only at presentation leaves secrets in the database and delivery queue. GitLab warns that streams can contain sensitive event data. OWASP's SSRF guidance notes that hostname allowlists alone do not prevent DNS rebinding and recommends validating the resolved address and ensuring the connection uses that validated address. Gitea already encrypts stored webhook authorization headers and other persisted secrets using the existing secret helper.

**Alternatives considered**: Redacting only API/export output would still expose secrets to database readers, backups, and stream workers. Validating DNS before a separate ordinary lookup allows the destination to change between validation and connection. Rejected.

**References**: [GitLab streaming security note](https://docs.gitlab.com/administration/compliance/audit_event_streaming/); [OWASP SSRF Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html).

### Preserve authorized-purge evidence with an integrity chain and independent hold records

**Decision**: Append a sequence-numbered hash-chain record for each event and retention purge marker. Keep these records after event details expire. The integrity checker validates sequence continuity, event digests, and purge markers and reports affected ranges. Store legal holds independently from events; evaluate all active holds by organization, user, or UTC time range in the purge transaction. Any matching active hold prevents deletion.

**Rationale**: The current event table is mutable and retention physically deletes event rows, so it cannot alone distinguish authorized expiry from an unexplained gap. A separate retained chain plus explicit purge markers allows the checker to distinguish those cases. Independent holds naturally support overlap and event/user/org matching.

**Alternatives considered**: A hash field on each event is lost when the event is purged and can be rewritten together with it. A full external notarization service would strengthen protection against an operator who can rewrite the database, but requires new infrastructure not present in the release scope. The selected chain detects inconsistency when its retained evidence is intact; resistance to an attacker who can rewrite both database event and integrity tables is outside this first release.

**Implementation note**: Serialize sequence allocation with a database transaction/lock and a unique sequence constraint so concurrent writes cannot fork or reorder the chain. Record a purge marker before removing event details.

### Reuse Gitea's API, UI, database, and test conventions

**Decision**: Add API request/response types under `modules/structs`, Swagger registrations and comments, admin handlers under `routers/api/v1/admin`, and organization handlers under `routers/api/v1/org`. Use the current site and organization audit management surfaces and shared audit query logic. Add XORM models under `models/audit` and versioned migration registration in `modelmigration`. Use existing Go unit/integration/migration test conventions.

**Rationale**: The backend guide requires API structs and Swagger registration, and the current routers already separate administrator and organization scopes. Existing audit templates and shared handlers provide the closest UI prior art. `docs/testing.md` defines SQLite unit runs and multi-database integration and migration validation.

**Alternatives considered**: A separate frontend application or a new data access layer would duplicate existing structure without adding a capability required by the spec. Rejected.

## Clarifications Resolved

- **Durability behavior**: Required audit writes return errors and block success reporting if persistence fails; covered operations must propagate those errors.
- **Destination outage behavior**: Keep the event queryable and delivery pending, retry asynchronously, and show the latest delivery/health state.
- **Retry semantics**: At least once; duplicates are identified by the stable event primary key.
- **Retention default**: 365 days when enabled, following the feature assumptions; zero means keep indefinitely.
- **Hold overlap**: Any active hold matching the event exempts it from purge.
- **Stream format**: HTTPS batches are NDJSON lines; TLS syslog is RFC 5424 over RFC 5425 TLS.
- **Optional infrastructure**: No new external package, queue service, or destination provider is introduced.
