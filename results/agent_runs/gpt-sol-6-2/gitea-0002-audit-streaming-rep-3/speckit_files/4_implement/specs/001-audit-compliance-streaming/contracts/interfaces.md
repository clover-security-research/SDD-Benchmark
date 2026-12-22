# Audit interfaces

## Web and REST

Use the existing Admin audit and organization settings audit pages. Admin → Audit includes instance and org searches, site delivery controls, retention, holds, redaction, verification, account classification and operational metrics. Org → Audit includes org search, export and destination controls.

The proposed REST bases are `/api/v1/admin/audit` for site admins and `/api/v1/orgs/{org}/audit` for current org owners and authorized site admins. Reuse existing API token-scope checks, web session authorization and CSRF protections. Resolve the route org server-side. Return 403 for a disallowed scope and 400 for malformed supported filters.

| Method and suffix | Request and result |
|---|---|
| GET `/events` | Filters `from`, `to`, `actor_type`, `actor_id`, `action`, `target_type`, `target_id`, `org_id`, `exclude_routine_automation`. Optional `limit` and opaque `cursor`. JSON envelope or NDJSON via Accept, with next cursor in Link when present |
| GET `/export` | Same filters. A complete NDJSON response in bounded chunks |
| GET, PUT, DELETE `/destination` | Read safe settings and health, create or replace, or disable. Write-only transport credentials. Return revision, health, backlog and terminal failure summary |
| GET, PUT `/retention` | Site only. Read or set positive age in days |
| GET, POST `/holds` | Site only. List or create holds with org, actor and time selectors |
| POST `/holds/{id}/release` | Site only. Release a hold by ID |
| GET, PUT `/redaction` | Site only. Read rules or replace additive sensitive keys |
| GET, PUT `/service-accounts/{user_id}` | Site only. Read or change investigation classification |
| GET, PUT `/integrity/settings` | Site only. Read status or toggle verification |
| POST `/integrity/verify` | Site only. Run verification and report verified ranges, authorized removals, invalid ranges and unavailable ranges |
| GET `/metrics` | Site only. Aggregate operational counts and hold coverage |

Time filters use RFC 3339 UTC and half-open intervals. An omitted site org filter means all scopes. An omitted org filter on the org route means the route org. Default page size is 50, maximum 200. Sort descending by timestamp and sequence, binding cursors to scope, filters and a fixed append watermark. Exports use the same ordering and selection with an initial watermark. Retention can change the visible set between independent requests. Surface interrupted exports as incomplete.

NDJSON is UTF-8 with one versioned event per line, including `id`, `version`, `time`, `actor`, `action`, `target`, `scope`, `ip_address`, `outcome`, `origin` and `context`. Include safe before/after values where applicable. Policy writes return success after durable audit capture and policy commit. Responses and failure summaries never contain secret values.

## Receiver interfaces

- HTTPS uses POST with `Content-Type: application/x-ndjson`, optional bearer authentication and certificate validation. A 2xx acknowledges the batch. Retry transient network failures, 408, 429 and 5xx with capped backoff. Other responses are visible terminal failures. Reject redirects.
- TLS syslog uses RFC 5424 messages with octet-counted framing, verified server certificates and optional client certificates. Encode the event ID and sanitized envelope in each message. Successful transmission means the write finished, since syslog has no application receipt. Retries may duplicate messages.
- Probes establish the verified connection without transmitting event records. Both transports reuse the same event ID on retries. Policy blocks expose safe failure codes to the owning scope.

## Integrity witness interface

An operator supplies an independently administered HTTPS service supporting append and read of the instance's ordered evidence ledger. Each append uses an idempotency key and returns a signature over the instance ID, ledger position, previous receipt digest, record type and payload digest. Record types cover checkpoints, epoch boundaries, and purge authorization and commit. Verification reads the current authoritative signed head and required ledger records, checks signatures and continuity, and matches journal and event digests. The witness stores integrity metadata only. Its credentials and verification key live in operator-managed configuration.

Resolve the witness routes under the configured base URL at
`/instances/{instance_id}/records` and `/instances/{instance_id}/head`.
Gitea sends `Authorization: Bearer <token>` for each request.

- Append with `POST /records` and an `Idempotency-Key` header. The JSON body has
  `type` and `payload` fields. A repeated key must return the original receipt.
- Read the latest record with `GET /head` and an earlier record with
  `GET /records/{position}`. Positions start at one. An empty ledger returns a
  signed head at position zero.
- Each response contains `receipt`, `payload` and a base64 Ed25519 `signature`.
  Sign the compact JSON receipt with fields in this order: `instance`,
  `position`, `previous_receipt_digest`, `type`, `payload_digest`. Digests
  are lowercase hex SHA-256. Hash the prior compact receipt for continuity and
  the compact payload bytes for content binding. The first record's previous
  digest is empty.
