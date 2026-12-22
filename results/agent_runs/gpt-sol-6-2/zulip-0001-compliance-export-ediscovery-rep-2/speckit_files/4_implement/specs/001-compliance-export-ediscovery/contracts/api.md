# Compliance REST Contract

All paths below are relative to `/api/v1/compliance`. Use Zulip REST response and error conventions. List endpoints use bounded cursor pagination in stable ID order. Disabled or unauthorized requests are denied without exposing case existence. Authorized callers get the same not-found response for foreign and nonexistent resources. Validation errors identify invalid fields without exposing foreign data.

| Method and path | Caller | Input and result |
| --- | --- | --- |
| GET /members | Owner | Current compliance member IDs |
| POST /members, DELETE /members/{user_id} | Owner | Add active human `user_id` or revoke membership |
| POST /holds | Operator | `matter`, `custodian_ids`. Return hold ID and active status |
| GET /holds, GET /holds/{id} | Operator | List or inspect hold metadata |
| POST /holds/{id}/release | Operator | Release an active hold. Retried release returns released state |
| POST /jobs | Operator or export token | Scope and optional `matter` and verified `destination_revision_id`. Return sequential `job_id`, queued generation and delivery status |
| GET /jobs, GET /jobs/{id} | Operator or export token | Status and scope, including separate generation, availability and delivery, expiry and safe error codes |
| POST /jobs/{id}/download | Operator or export token | Return `url` and `expires_at` for an available bundle |
| DELETE /jobs/{id} | Operator or export token | Cancel further work and revoke access immediately. Idempotent within retained job history |
| GET /fetch/{grant} | Grant audience | Authenticate independently and consume a valid grant. Return streamed archive with attachment disposition and no caching |
| GET /destinations, POST /destinations | Operator | Inventory safe metadata or register an unverified version |
| PATCH /destinations/{id}, DELETE /destinations/{id} | Operator | Create a new unverified revision or revoke destination authorization |
| POST /destinations/{id}/verify | Operator | Request verification of deployment approval and destination control |
| GET /schedules, POST /schedules | Operator | Inventory or create weekly schedule with scope, destination revision, UTC anchor and initial start |
| PATCH /schedules/{id} | Operator | Pause, edit future runs, or resume/retry from current cursor under current authorization |
| GET /tokens, POST /tokens, DELETE /tokens/{id} | Operator | List or revoke own tokens, or mint an export token with a label and return its secret once |
| GET /audit | Operator | Paginated audit export with optional action, matter and time filters and stable `through_event_id` for full reconciliation |

Scope contains required deduplicated `custodian_ids`, optional `sent_from` and `sent_before` RFC 3339 timestamps, optional nonempty `channel_ids`, and `include_dms` defaulting to true. Normalize timestamps to UTC and reject equal or reversed bounds, empty required sets, and unknown or foreign identifiers. Omitting channels includes all channel messages allowed by other filters. An accepted zero-match collection is ready with zero inventory. Scheduled scopes use the cursor interval as their date bounds.

Automation uses a dedicated Authorization bearer credential recognized only on export job routes and redemption for its own grants. Owner grant/revoke, holds, destination and schedule management, token lifecycle and audit export require normal Zulip authentication. Routine polling emits no compliance audit event. Each authorized download stream start is audited. For automated callback delivery, completed transfer confirmation is a separate event.

Destination registration accepts a canonical HTTPS callback URL or HTTPS S3 endpoint, bucket, prefix, region and credential material. Transport may use private peers only through exact authorized deployment routes for S3. Approvals bind the realm, destination identity and revision. Verification establishes control over the registered endpoint or bucket, and safe errors identify which stage failed. Secret values are write-only.

HTTPS completion notifications contain a stable `delivery_id`, `job_id`, archive checksum and expiring `fetch_url`. Authenticate callback delivery and authenticate redemption with the destination revision credential. A recipient confirms the expected checksum after fetching via `POST /deliveries/{delivery_id}/ack` with the same destination authentication. Acknowledge idempotently, and refresh grants on retries. Callback HTTP success alone records notice acceptance. S3 uses a deterministic key and verifies object size and checksum before recording success. Effective expiry continues to apply while awaiting an acknowledgment.
