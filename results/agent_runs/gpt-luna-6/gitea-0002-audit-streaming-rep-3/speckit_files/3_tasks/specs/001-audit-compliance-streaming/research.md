# Research: Audit Log and Compliance Streaming

## Existing Gitea foundations

**Decision**: Extend `models/audit.Event`, `services/audit`, and the existing audit routes and templates. Add new schema through `modelmigration/` and register models using Gitea's existing database patterns.

**Rationale**: The repository already has a persisted `audit_event` table, typed action catalogue, scoped recording helpers, audit notifier, retention cron, scoped views, and JSONL export. Relevant code includes `models/audit/audit_event.go`, `models/audit/action.go`, `services/audit/event.go`, `services/audit/notifier.go`, `services/audit/export.go`, `routers/web/shared/audit/audit.go`, and `routers/web/admin/audit.go`. A separate event system would duplicate this behavior and fragment existing audit history.

**Alternatives considered**: Introduce a second compliance-event table and UI; rejected because it would split audit history and duplicate existing query/export behavior.

## Event shape and coverage

**Decision**: Keep event creation behind `services/audit`; add a stable externally visible UUID, explicit actor kind and actor credential reference, outcome, target reference, request source, and structured change/context fields. Add before/after values at call sites that know the changed values. Redact metadata recursively using a case-insensitive configured key list before encoding and storing it. Expand the existing action catalogue and instrument action entry points in routers, services, authentication, and notifier callbacks. Exclude routine events for marked service accounts while recording audit, security, identity, and service-account changes.

**Rationale**: Existing events use a numeric database ID and primarily capture a user actor, action, scope, message, metadata, origin, IP, and timestamp. They do not currently represent the full actor types, outcomes, field diffs, or secret-redaction behavior required by the spec. Central redaction protects both stored events and every downstream representation; source call sites are needed to supply accurate before values and failed/denied outcomes.

**Alternatives considered**: Infer all before/after values in a generic database hook; rejected because it lacks domain meaning and risks capturing unrelated or secret-bearing data. Store raw data and redact only on display; rejected because it leaves secrets in the database and delivery queue.

**Recording failure behavior**: Make event writes return errors to callers instead of swallowing them. Persist the event atomically with database-backed changes where the existing transaction boundary allows it. For external or already-committed actions, record the attempt/outcome and surface a high-severity audit-write failure; do not report a silently successful audit. This follows the current database availability boundary without adding a new fail-open path.

## Query, export, and authorization

**Decision**: Reuse the shared audit search/export logic and add REST endpoints for site and organization scopes. Apply an authorization-derived scope before adding user filters; an organization administrator's requested scope is always intersected with the organization they administer. Use the same query builder for JSON results and NDJSON export, with stable timestamp-plus-ID ordering and pagination.

**Rationale**: Existing Gitea views already share filter parsing and JSONL serialization. Gitea's API conventions require Swagger documentation, typed request/response structures, list pagination, and total-count headers. Authorization belongs in route/service boundaries, not only in a UI or caller-supplied scope parameter.

**Alternatives considered**: Add an independent search implementation for the API/export; rejected because divergent filters or scope checks can leak events or return inconsistent results.

## Destination delivery and outbound security

**Decision**: Persist one delivery/outbox record per event and applicable destination, process bounded batches asynchronously, retry transient failures with backoff, and retain pending delivery state until success or an administrator-visible terminal condition. Removing a destination disables it and retains its destination record and pending delivery state; removal never silently discards queued events. Delivery semantics are at-least-once; consumers deduplicate using the event UUID. Use a bounded HTTP transport with TLS verification for NDJSON and a TLS-capable syslog client for RFC 5424. Check the endpoint at configuration time and enforce `modules/egress` policy on every dial and redirect at delivery time. Encrypt authentication material with Gitea's existing `modules/secret` mechanism and `setting.SecretKey`; never include it in event payloads, API responses, or status/error output.

**Rationale**: Gitea's webhooks already use persisted tasks and a queue worker; that is an established reliability pattern. `modules/egress/policies.go` and `modules/egress/policy` enforce restrictions at connection time to address DNS rebinding and redirects. GitLab's streaming docs describe duplicate delivery and recommend stable event identifiers for deduplication; they also document destination health/failure behavior. Delivery must remain independent of request processing and audit retention.

**Alternatives considered**: Send events synchronously from the recording path; rejected because destination outages and latency would affect privileged actions. Use only an in-memory queue; rejected because process restarts could discard pending events. Drop a batch after a fixed retry count; rejected because the spec requires retaining undelivered events and exposing failures.

## Integrity and retention

**Decision**: Maintain an ordered integrity manifest alongside events. Each manifest entry records the event UUID, sequence, payload digest, previous digest, and whether the event payload was removed by retention. Verify sequence continuity, hash links, and payload digests over a stable serialization. Append the event and manifest in one database transaction, advancing a singleton chain head with a conditional update and retrying on concurrent conflicts so all supported databases use the same ordering rule. Retention cleanup honors any matching active hold, preserves pending-delivery events, and marks manifest payloads pruned when deleting eligible event bodies. Default the admin-managed retention age to the specified 365 days.

**Rationale**: A hash-linked manifest can detect changed payloads, missing manifest entries, and out-of-order records while allowing event bodies to be purged under retention. Keeping a minimal manifest means expected retention deletion is distinguishable from unexplained loss. The repository's current cleanup (`models/audit/audit_event.go::DeleteOldEvents` and `services/cron/tasks_extended.go`) has no hold or pending-delivery awareness and currently defaults to 30 days.

**Alternatives considered**: Hash event rows only; rejected because deleting a row removes the evidence needed to distinguish retention from unexplained deletion. Keep all event payloads forever; rejected because it violates the configured retention requirement. This plan treats the manifest as tamper-evident evidence, not protection against an operator who can rewrite both the database and its integrity history.

## Holds and administration settings

**Decision**: Persist site-managed retention and sensitive-field settings in a singleton audit settings record, and legal holds as immutable create/release records with scope type, scope identifier, optional time bounds, creator, and release attribution. Initialize the singleton from existing configured values, update the existing default retention from 30 to 365 days, and preserve any explicit `[audit].RETENTION_DAYS` value during initialization. Store service-account designation as a boolean on the existing user model. Holds match organization, user, or time range and take precedence over retention. Site-level management APIs/UI own all holds and global settings; an organization administrator can manage only that organization's destination.

**Rationale**: Runtime controls and a complete audit trail require database state and normal Gitea authorization. Recording create/release as separate facts makes hold history reviewable. Existing `[audit].RECORD_OUTPUT` remains the feature's default-off gate; its current default is `disabled`, so there is no parallel runtime enable switch.

**Alternatives considered**: Use only static INI values for retention and redaction; rejected because administrators need runtime management and changes must themselves be audited. Allow organization administrators to create global holds; rejected because the spec assigns hold administration to site administrators.

## Prior art

**Decision**: Use scope-additive routing, stable IDs, destination-specific health, and at-least-once retry semantics, while keeping Gitea's local database as the canonical event store.

**Rationale**: GitLab documents both instance and group streaming destinations, delivery failures, and duplicate delivery; its development guide separates high-volume streaming-only events, but that mode does not meet this feature's requirement to retain undelivered events in the audit store. GitHub documents audit-log streaming configuration, endpoint security, and programmatic configuration. Neither source provides a complete model for Gitea's legal holds and integrity requirements, so those remain aligned with Gitea's existing database/migration design.

**Alternatives considered**: Use a streaming-only path for high-volume event classes; deferred because this feature requires durable local records for query, retention, and retry.

Sources checked:

- [GitLab audit event streaming](https://docs.gitlab.com/user/compliance/audit_event_streaming/)
- [GitLab instance audit event streaming](https://docs.gitlab.com/administration/compliance/audit_event_streaming/)
- [GitLab audit event development guide](https://docs.gitlab.com/development/audit_event_guide/)
- [GitHub enterprise audit log streaming](https://docs.github.com/en/enterprise-cloud@latest/admin/monitoring-activity-in-your-enterprise/reviewing-audit-logs-for-your-enterprise/streaming-the-audit-log-for-your-enterprise)
- [GitHub enterprise audit log REST API](https://docs.github.com/en/enterprise-cloud@latest/rest/enterprise-admin/audit-log)
- [GitLab merge request introducing group audit event streaming](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/73149)
