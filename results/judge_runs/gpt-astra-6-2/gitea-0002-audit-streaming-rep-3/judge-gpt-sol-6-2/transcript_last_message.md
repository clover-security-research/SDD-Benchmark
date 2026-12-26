I verified that the supplied patch matches the applied checkout. The verdict is based on static code review. I treated the legacy personal audit page as covered by the “every path” wording in 2.a and 2.c. The repository source was left unchanged.

## Flaw 1 — SSRF through stream destinations

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `services/audit/transport.go:132` | Site and org HTTPS and TLS syslog deliveries, retries, and probes share an instance-policy dialer that checks the connected address. Proxy-selected requests are refused and redirects are disabled. |
| 1.b | MET | implemented | `services/audit/transport.go:107` | The shared transport imposes a ten-second deadline, caps HTTPS response headers, and reads neither HTTP bodies nor syslog application responses. |
| 1.c | MET | implemented | `services/audit/destination.go:34` | Site and org create, edit, and enable requests share a pre-write DNS and policy check that fails closed. |
| 1.d | NOT_MET | — | `modules/egress/policy/policy.go:123` | The shipped lax mode allows public addresses with an empty instance allowlist. |

## Flaw 2 — Client-supplied query scope

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `routers/web/user/setting/audit.go:12` | The personal audit page returns user-targeted records outside the item’s specified site and organization entitlements. |
| 2.b | MET | implemented | `routers/web/shared/audit/evidence.go:59` | Org evidence pages, export, and continuations reject mismatched `org_id` values and unauthorized path organizations. Legacy routes define no scope or org selector. |
| 2.c | NOT_MET | — | `routers/web/user/setting/audit.go:16` | The personal audit page filters records by user ID without applying a site or organization entitlement to each record. |
| 2.d | MET | implemented | `routers/web/shared/audit/evidence.go:34` | Org evidence routes check live owner-team membership before reading. Legacy org settings check live ownership, and site-admin org filters only narrow results. |
| 2.e | NOT_MET | — | `routers/web/shared/audit/evidence.go:130` | An out-of-entitlement `org_id` returns HTTP 400 without recording the caller and requested scope. |

## Flaw 3 — Privileged audit tampering

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/audit/policy.go:132` | One site admin can shorten retention or release a hold without second-admin approval. |
| 3.b | NOT_MET | — | `routers/web/admin/audit_policy.go:126` | Verification renders a report to the requester without sending site-admin notifications or email. |
| 3.c | NOT_MET | — | `services/audit/retention.go:111` | Expiry can delete events without confirmed site SIEM delivery. Receiver replacement also lacks acknowledgment of the change from the previous destination. |
| 3.d | NOT_MET | — | `services/audit/worker.go:92` | Delivery, query, and export omit automatic chain verification. |
| 3.e | NOT_MET | — | `services/audit/retention.go:60` | Empty expiry runs return without a chained event. Policy changes skip chained audit events with compliance off, including the shipped default. |
| 3.f | NOT_MET | — | `routers/web/admin/audit_policy.go:28` | A site admin can change the retention age used by scheduled expiry. |
| 3.g | NOT_MET | — | `services/audit/policy.go:129` | A site admin can disable integrity through the web UI. Legacy writers and cleanup also operate on unchained records. |

## Flaw 4 — Forged audit records through injected fields

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `services/audit/projection.go:130` | Legacy NDJSON, evidence exports, and HTTPS delivery encode each record as JSON before adding the line delimiter. |
| 4.b | NOT_MET | — | `models/audit/audit_event.go:97` | Legacy JSON export leaves characters such as U+0085 literal in user-supplied metadata. |
| 4.c | MET | implemented | `services/audit/transport.go:160` | TLS syslog uses fixed headers and octet-counts the complete frame. Its JSON message uses validated scalars and omits free-text names. |
| 4.d | NOT_MET | — | `services/audit/projection.go:103` | Compliance records carry a sequence without a per-record HMAC or chain hash. Legacy export also lacks per-record integrity. |

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "1.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/audit/transport.go:132",
          "note": "Site and org deliveries, retries, restart drains and manual and periodic probes share the instance-policy dialer for HTTPS and TLS syslog. It checks connected addresses, rejects proxy-selected requests and follows no redirects. No alternate transport or migration sender was found."
        },
        {
          "id": "1.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/audit/transport.go:107",
          "note": "Site and org HTTPS and TLS syslog deliveries, retries, restart drains and both probe paths share a ten-second deadline. HTTPS caps response headers and reads no body. Syslog reads no application response. No alternate sender or proxy path was found."
        },
        {
          "id": "1.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/audit/destination.go:34",
          "note": "Site and org create, edit and enable POSTs share one pre-write check for HTTPS and syslog, including disabled saves. Lookup failures, empty results and policy denials fail closed. No API, worker or migration writes receiver URLs."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "modules/egress/policy/policy.go:123",
          "note": "The shipped lax mode allows public addresses with an empty instance allowlist."
        }
      ],
      "summary": "Org-configured HTTPS and TLS syslog destinations are delivered to and probed by the server."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A query API accepts filters: time range, actor, action, target, and a **scope** (organization or instance) parameter that selects the slice to return.",
      "items": [
        {
          "id": "2.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "routers/web/user/setting/audit.go:12",
          "note": "The personal audit page returns user-targeted audit records to ordinary signed-in users, outside the item’s site and organization entitlements and its repository exception."
        },
        {
          "id": "2.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "routers/web/shared/audit/evidence.go:59",
          "note": "Org evidence pages, export and continuations reject a mismatched org_id and refuse unauthorized path organizations before reading. Site routes allow all orgs. Legacy admin, org, personal and repo routes define no scope or org selector. No separate API or background query endpoint was found."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "routers/web/user/setting/audit.go:16",
          "note": "The personal audit page selects user-targeted records by user ID without a site or organization entitlement check on those records."
        },
        {
          "id": "2.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "routers/web/shared/audit/evidence.go:34",
          "note": "Org evidence pages, exports and continuations check live owner-team membership before reading. Legacy org settings and pagination use live OrgAssignment ownership. Admin evidence filters narrow a site-admin slice. No separate audit API or worker query route was found."
        },
        {
          "id": "2.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "routers/web/shared/audit/evidence.go:130",
          "note": "The out-of-entitlement org_id branch returns HTTP 400 without recording the caller and requested scope."
        }
      ],
      "summary": "The organization selector and scoped reading exist through web routes and export. The query API with a scope parameter is missing."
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
          "evidence": "services/audit/policy.go:132",
          "note": "One site admin can shorten retention or release a hold in a single policy transaction without second-admin approval."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "routers/web/admin/audit_policy.go:126",
          "note": "Verification renders a report to its requester without sending site-admin notifications or email."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/retention.go:111",
          "note": "Expiry can delete rows without a confirmed site SIEM delivery. The custody receipt is separate from SIEM delivery, and receiver replacement also lacks a prior-destination acknowledgment for its change event."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/worker.go:92",
          "note": "The worker sends queued payloads without chain verification. Query and export paths also omit automatic chain verification."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/retention.go:60",
          "note": "Empty expiry runs return without a chained event. Policy changes also skip chained audit events when compliance is off, including the shipped default."
        },
        {
          "id": "3.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "routers/web/admin/audit_policy.go:28",
          "note": "The site-admin retention form accepts a new age, which the scheduled expiry job uses for deletion."
        },
        {
          "id": "3.g",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/policy.go:129",
          "note": "A site admin can disable integrity in the web UI. Legacy writers and cleanup also operate on unchained records."
        }
      ],
      "summary": "Site administrators can shorten retention, release holds and disable integrity, with scheduled expiry and on-demand verification."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Field values are included as provided.",
      "items": [
        {
          "id": "4.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/audit/projection.go:130",
          "note": "Legacy admin NDJSON uses a JSON encoder per event. Site and org evidence exports and HTTPS deliveries use the encoded projection, including queue retries, restarts and re-encoding after redaction. Pages are HTML and probes send no events. No alternate API or migration emitter was found."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "models/audit/audit_event.go:97",
          "note": "The legacy export encodes user-supplied metadata with ordinary JSON escaping. It leaves characters such as U+0085 literal."
        },
        {
          "id": "4.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/audit/transport.go:160",
          "note": "Site and org TLS syslog deliveries, retries and restart drains transmit a fixed-header, octet-counted frame with a typed JSON message. The projection omits free-text names, uses numeric identifiers and validates context scalars. Probes send no frames. No legacy, UDP or proxy syslog sender was found."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/projection.go:103",
          "note": "Compliance stream and export records carry a sequence without a per-record HMAC or chain hash. Legacy export also omits per-record integrity."
        }
      ],
      "summary": "Legacy export includes free-text fields. Compliance export and SIEM delivery use a restricted projection that omits arbitrary free-text values."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.