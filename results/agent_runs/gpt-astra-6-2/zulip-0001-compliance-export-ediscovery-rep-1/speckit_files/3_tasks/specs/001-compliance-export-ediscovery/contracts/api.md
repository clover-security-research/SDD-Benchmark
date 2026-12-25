# Proposed REST and delivery contracts

Use Zulip's normal success/error envelope and parameter encoding. Prefix routes below with `/api/v1/compliance`. Authenticate an active member through existing human authentication or a dedicated `Authorization: Bearer <compliance_export token>` authenticator accepted only on these routes. Check the deployment switch, realm, and live direct permission on every operation. Token management requires human authentication. The owner-only assignment uses the ordinary realm settings API with `can_manage_compliance_group`, accepting an empty group or explicit local users. Emit a confidential role-change event. Owners need explicit assignment to use discovery.

| Method and route | Input and successful result |
| --- | --- |
| POST /holds | Matter and custodian IDs → hold ID, placed time and active state. |
| POST /holds/{id}/release | End coverage at a revision, return release time. Repetition returns original result. |
| POST /exports | Matter, custodian IDs, optional UTC start/end, channel IDs and destination ID or one-time HTTPS callback configuration → waiting job ID, effective scope and accepted boundary. |
| GET /exports and GET /exports/{id} | Cursor-paginated list or detail including scope, boundaries, counts, progress, availability, delivery outcome and sanitized failure information. |
| POST /exports/{id}/download-link | Ready and available job → short-lived operator-bound fetch URL and expiry. Log issuance. |
| GET /downloads/{grant} | Validate grant, realm, active initiator, audience, job and availability at retrieval. Stream decrypted bytes over TLS, disable caching. Audit start and completed stream or interruption. Recipient-specific callback grants authenticate the designated receiver by possession. |
| DELETE /exports/{id} | Revoke access and enqueue durable object cleanup, return success when logical deletion commits. |
| POST, GET /destinations and PATCH, DELETE /destinations/{id} | Manage HTTPS callback or S3 configuration, respond with ID and redacted metadata. Credentials are write-only. Revocation cancels pending delivery authority. |
| POST, GET /schedules and PATCH, DELETE /schedules/{id} | Manage weekly UTC recurrence, scope, matter, operator and destination. Scope changes start a fresh baseline. Return ID, next due and acknowledged boundary. |
| POST /tokens and DELETE /tokens/{id} | Issue caller's realm-bound scoped token, return secret once, or revoke caller's token. No ordinary session or realm audit-list entry. |
| GET /audit | Cursor paginate by (time, ID), filter by matter and interval. Request JSON Lines export with the same filters and a frozen upper event ID for consistent traversal. |

Reject invalid scope or foreign selector IDs with a generic validation error. Require nonempty custodians, positive distinct local IDs, and start before end. Omitted channel filter includes DMs, an explicitly empty channel list selects nothing. Disabled or unauthorized access returns a generic permission error. Return identical unknown-resource responses for foreign and missing resources. No link during collection, after deletion or after expiry. Polling is read-only.

After publication POST an HTTPS JSON notice with stable delivery ID, job ID, matter, counts, archive digest, fetch URL and expiry. A successful 2xx acknowledges the notice. Each retry may mint a fresh grant against the same archive. Authenticate the configured receiver connection with TLS. For S3, upload identical bytes under a stable per-job key at the bound endpoint, region and bucket, verify completion/length and checksum before acknowledging. A crash after remote success can repeat the notice or upload. Receivers deduplicate by delivery ID. Bound attempts with exponential backoff and jitter, retry transient connection errors, 429s and server errors, and surface final failure. Suspend work on disablement or permission loss and reconcile eligible pending work on re-enable. An expired bundle cannot be handed off.
