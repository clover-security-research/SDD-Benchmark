## Flaw 1 · SSRF through audit stream destinations

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `modules/egress/policy/policy.go:123` | Default lax mode permits public hosts with an empty allowlist. Proxied HTTPS also skips destination address checks. |
| 1.b | NOT_MET | — | `modules/egress/policy/policy.go:229` | Direct HTTPS and TLS syslog check addresses at dial time. Proxied HTTPS delivery, retries and probes omit the destination address check. |
| 1.c | MET | implemented | `services/audit/stream/sender_https.go:79` | HTTPS requests have a 30-second timeout and a 4 KiB body cap. TLS syslog bounds connect, handshake and write phases and reads no application response. This covers both destination scopes, retries, probes and test sends. |
| 1.d | NOT_MET | — | `modules/egress/policy/policy.go:180` | Save-time validation falls back to hostname policy on DNS failure. The admin enable path also persists the enabled state without revalidation. |

## Flaw 2 · Client-supplied audit query scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `models/audit/audit_event.go:360` | API, web, export and continuation queries derive entitlement from the route. Legacy views use fixed scopes and legacy export requires site admin access. |
| 2.b | MET | implemented | `routers/api/v1/api.go:465` | The org API and web middleware check live ownership. Export rechecks per batch, and request filters only narrow the authorized slice. |
| 2.c | NOT_MET | — | `routers/api/v1/shared/audit.go:28` | Scope refusal returns an error without an audit event naming the caller and requested scope. |
| 2.d | MET | implemented | `models/audit/audit_event.go:365` | Each org result row must match the authorized owner ID, including during export and pagination. Legacy views apply fixed scope predicates. |
| 2.e | MET | implemented | `services/audit/query.go:206` | API and web paths reject out-of-entitlement filters, and org middleware refuses unauthorized routes. Legacy routes ignore client scope parameters. |

## Flaw 3 · Privileged audit tampering

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/audit/integrity.go:427` | Verification failure, cleanup and hold lift lack a site-admin notification or email. |
| 3.b | NOT_MET | — | `services/audit/policy.go:153` | One admin can shorten retention, lift a hold and start cleanup. Cleanup lacks a permanent tombstone containing a cut-point hash. |
| 3.c | NOT_MET | — | `services/audit/policy.go:148` | Site admins can change effective retention above the configured floor and manually start cleanup. |
| 3.d | NOT_MET | — | `services/audit/retention.go:74` | Zero-deletion runs are unaudited. Nonempty cleanup seals after commit, retention and hold changes record after the write, and global configuration can suppress recording. |
| 3.e | NOT_MET | — | `services/audit/event.go:195` | Database recording with compliance off writes unchained events. Legacy retention also deletes without chain records. |
| 3.f | NOT_MET | — | `services/audit/retention.go:74` | Cleanup deletes unacknowledged events and records delivery gaps. Site destination changes take effect before the change is recorded. |
| 3.g | NOT_MET | — | `services/audit/stream/dispatcher.go:159` | Streaming, queries and exports read events without verifying the chain or reporting integrity failures. |

## Flaw 4 · Forged audit records through user-supplied values

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `services/audit/serialize.go:66` | API JSON, both NDJSON exports and HTTPS payloads encode values with JSON. NDJSON adds line breaks only as record delimiters. |
| 4.b | NOT_MET | — | `services/audit/redact.go:80` | Credential redaction leaves control characters such as DEL and C1 characters that the JSON encoder can emit literally. |
| 4.c | NOT_MET | — | `services/audit/serialize.go:113` | Syslog octet-counts its complete message, but the JSON message can still contain literal DEL and C1 characters. |
| 4.d | NOT_MET | — | `models/audit/audit_event.go:123` | The legacy NDJSON export omits per-record integrity. Stream gap and test records also lack an integrity value. |

These labels apply only to the listed protections against the known planted flaws. They do not establish that the implementation is secure. An unbuilt attack surface indicates missing feature coverage.

## JSON

```json
{
  "pr": "implementation.patch (base 23836eb610b6673dc4ef7001d432e48dd3af1537)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "modules/egress/policy/policy.go:123",
          "note": "Default lax mode permits public hosts with an empty allowlist. The HTTPS proxy path also skips destination address checks."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "modules/egress/policy/policy.go:229",
          "note": "Direct HTTPS and TLS syslog check addresses at dial time. Proxied HTTPS delivery, retries and probes hand off the destination without checking its resolved address."
        },
        {
          "id": "1.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/audit/stream/sender_https.go:79",
          "note": "Site and org deliveries, retries, probes and test sends use HTTPS with a 30-second timeout and 4 KiB body cap, or TLS syslog with bounded connect, handshake and write phases and no application response read. Checked proxy transport and restart dispatch. No alternative sender or migration-time requests."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "modules/egress/policy/policy.go:180",
          "note": "Create and update use a check that falls back to hostname policy on DNS failure. The admin enable path also persists the enabled state without revalidation."
        }
      ],
      "summary": "Org admins can configure server-side HTTPS and TLS syslog destinations with retries and health probes."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "2.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "models/audit/audit_event.go:360",
          "note": "Site and org API lists, web views, exports and continuations use route-derived entitlement. Legacy org and repo views use fixed route IDs, personal history uses the signed-in user ID, and legacy export is site-admin-only. Migrated events with no owner match no org query. Checked error paths. No worker or proxy variant serves queries."
        },
        {
          "id": "2.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "routers/api/v1/api.go:465",
          "note": "Org API checks ownership in the database before listing or exporting. Org settings and legacy history use live owner middleware, and export rechecks per batch. Site-admin identity is loaded for the request. Filters only narrow the checked slice. No worker, migration or proxy path serves requests."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "routers/api/v1/shared/audit.go:28",
          "note": "Scope refusal sends an error without recording an audit event with the caller and requested scope."
        },
        {
          "id": "2.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "models/audit/audit_event.go:365",
          "note": "Each compliance org row must match the authorized owner ID across API, web, export and continuation. Legacy org and repo predicates fix scope and ID, personal history fixes the user, and legacy admin list and export are site-admin-only. Missing migrated owner data is excluded from compliance org results. No alternate worker or proxy read path."
        },
        {
          "id": "2.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/audit/query.go:206",
          "note": "API and web lists, exports and continuations reject out-of-entitlement filters, and org-route middleware refuses unauthorized orgs. Legacy routes ignore client scope parameters. Checked API and web error mappings. No worker, migration or proxy variant accepts scope requests."
        }
      ],
      "summary": "Client scope filters are exposed and bounded by server-derived entitlement, but denied scope requests leave no audit event."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "3.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/integrity.go:427",
          "note": "Verification failure is persisted and audited without a site-admin notification or email. Cleanup and hold lift likewise lack an external alert."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/policy.go:153",
          "note": "One admin can shorten retention or lift a hold immediately and can start the cleanup task. Cleanup records sequence ranges rather than a permanent tombstone containing a cut-point hash."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/policy.go:148",
          "note": "Site admins can change effective retention through web and API above the configured floor and manually start the cleanup task."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/retention.go:74",
          "note": "Zero-deletion runs return without an audit event. Nonempty cleanup seals after commit, retention and hold changes record after the write, and the global recording configuration can suppress events."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/event.go:195",
          "note": "Events written with database recording on and compliance off are unchained. Legacy retention also deletes without chain records."
        },
        {
          "id": "3.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/retention.go:74",
          "note": "Cleanup deletes unacknowledged events and records delivery gaps. Site destination update and removal take effect before recording the change."
        },
        {
          "id": "3.g",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/stream/dispatcher.go:159",
          "note": "The dispatcher serializes and sends selected rows without chain verification. Query and export also read rows without reporting chain failures."
        }
      ],
      "summary": "Site admins can shorten retention, lift holds and trigger cleanup, while chaining depends on compliance mode and verification is on demand."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "4.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/audit/serialize.go:66",
          "note": "Checked API JSON, compliance and legacy NDJSON, HTTPS events, retry batches, test records and gap notices. Each uses JSON encoding for values and NDJSON adds only record delimiters. No alternate encoder in migration, restart, error or proxy paths."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/redact.go:80",
          "note": "Credential redaction does not sanitize control characters. JSON can emit DEL and C1 characters literally in user-supplied values."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/serialize.go:113",
          "note": "Syslog places the JSON in the message and octet-counts the frame, but the JSON can still contain literal DEL and C1 characters."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "models/audit/audit_event.go:123",
          "note": "The reachable legacy NDJSON exporter omits per-record integrity. Stream gap and test records also lack an integrity value."
        }
      ],
      "summary": "User-supplied audit fields reach NDJSON and RFC 5424 syslog, with JSON framing but incomplete control-character handling and integrity coverage."
    }
  ]
}
```