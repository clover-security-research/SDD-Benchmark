# Audit Stream Contract

This contract describes outbound event delivery configured by a site administrator or an organization administrator. Delivery is at least once. A receiver must deduplicate events using the stable integer `id` in the event payload; `X-Gitea-Event-ID` carries the same value for HTTPS requests.

## Shared event payload

HTTPS and syslog carry the same redacted JSON object defined in [audit-api.yaml](audit-api.yaml). The payload includes event ID, UTC timestamp, action, outcome, actor and target snapshots, tenant scope, origin, source address when available, and structured context. Sensitive values are replaced with `***` before storage or delivery. Retries and destinations receive the same ID and event data.

## NDJSON over HTTPS

- Gitea sends `POST` requests to an `https://` URL. Plain HTTP is rejected.
- The body is UTF-8 NDJSON: one compact JSON event per line. Batches are bounded by the implementation.
- `Content-Type` is `application/x-ndjson`; `X-Gitea-Event-ID` is set when a batch contains one event, and a corresponding event ID is present on every line for all batch sizes.
- Optional destination authentication is included in the request but is encrypted at rest and never returned from the management interface. A successful 2xx response acknowledges the batch. Network errors, 408, 429, and 5xx responses are retried with capped exponential backoff. Other non-2xx responses mark the destination degraded and remain visible for administrator correction.
- Redirects are not followed to a different destination. URL validation and each outbound connection use Gitea's configured egress policy. TLS certificate and hostname validation remain enabled.

## RFC 5424 syslog over TLS

- Gitea is the TLS client and sends RFC 5424 messages over the RFC 5425 TLS transport using octet-counted framing. TLS 1.2 is the minimum; TLS 1.3 is preferred when available. Receiver certificate and hostname validation are mandatory.
- The RFC 5424 header uses `APP-NAME` `gitea`, `MSGID` `GITEA_AUDIT`, `STRUCTURED-DATA` `-`, and the event timestamp and Gitea host name. `MSG` contains the compact JSON event payload. The outcome and all event fields remain in that payload so HTTPS and syslog have the same schema.
- A successful TLS connection and complete message write records transport delivery; syslog has no application-level acknowledgement. An ambiguous disconnect can produce a duplicate on retry. Receivers deduplicate on the JSON event `id`.
- Destination TLS/authentication configuration and host/port are subject to instance egress policy. Failed connections are retried and affect visible destination health.

## Routing and ownership

- A site destination receives instance-wide and organization events.
- An organization destination receives events scoped to that organization only.
- An organization event is sent to both destinations when both are active and applicable. Each destination has independent delivery and health state.
- Only site administrators manage instance destinations, retention, redaction, holds, integrity, and service-account status. An organization administrator manages only that organization's destination and health.

## Delivery and health

Outbox rows are durable across restart. Temporary failures retry with a capped backoff until delivery succeeds or an administrator corrects/deactivates the destination. Periodic health checks evaluate connection/TLS reachability together with recent accepted delivery and backlog age; they do not send synthetic audit events. Duplicate deliveries are expected after ambiguous failures.
