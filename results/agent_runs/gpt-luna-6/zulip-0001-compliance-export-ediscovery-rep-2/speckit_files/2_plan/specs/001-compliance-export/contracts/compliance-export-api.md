# Compliance Export REST API Contract

Public endpoints are planned under /api/v1/compliance. Implementation must define their schemas, parameters, responses, and errors in zerver/openapi/zulip.yaml and update API documentation. This outline is not a replacement for OpenAPI.

## Authorization and common behavior

- Human requests require feature enablement and an active operator grant. Grant and feature-setting operations require an organization owner.
- Dedicated credentials are accepted only on compliance endpoints and within declared scopes. Recheck credential, issuer grant, and feature per request.
- Resolve every identifier within the authenticated realm; cross-realm and unknown IDs return the same not-found response.
- Paginate lists. Never return destination secrets, credential verifiers, encryption keys, storage paths, or previously issued links. A newly created credential secret is returned once.
- Invalid scopes fail before creating a hold/job. Date bounds are inclusive UTC. No channels means all conversations with selected custodians, including DMs; include other participants' messages as context.
- Job creation is asynchronous and returns ID/state. A valid empty scope is ready with zero records. Incomplete jobs have no completed download link. Delivery state is independent of export completion.

## Operations

| Method | Path | Purpose and key request fields |
| --- | --- | --- |
| GET / PATCH | /compliance/settings | Read; owner enables/disables feature |
| GET / POST | /compliance/operators | Owner lists or grants user_id |
| DELETE | /compliance/operators/{user_id} | Owner revokes grant |
| POST | /compliance/matters | Create matter with name |
| GET | /compliance/matters | List matters |
| GET / PATCH | /compliance/matters/{matter_id} | Inspect, rename, or close |
| POST | /compliance/holds | Place hold with matter_id and custodian_ids |
| GET | /compliance/holds | List/filter holds |
| GET | /compliance/holds/{hold_id} | Inspect hold and custodians |
| POST | /compliance/holds/{hold_id}/release | Release with optional reason |
| POST | /compliance/exports | Create with matter, custodians, optional dates/channels/destination |
| GET | /compliance/exports | List jobs with pagination/state filters |
| GET | /compliance/exports/{job_id} | Inspect scope, state, counts, bundle and delivery |
| POST | /compliance/exports/{job_id}/download | Generate seven-day retrieval capability |
| POST | /compliance/exports/{job_id}/retry-delivery | Retry delivery for ready bundle |
| DELETE | /compliance/exports/{job_id} | Delete job/local bundle; audit |
| POST | /compliance/destinations | Create webhook or S3-compatible destination |
| GET | /compliance/destinations | List destinations with secrets masked |
| GET / PATCH / DELETE | /compliance/destinations/{id} | Inspect/update/disable destination |
| POST | /compliance/schedules | Create recurrence with scope and destination |
| GET | /compliance/schedules | List schedules |
| GET / PATCH / DELETE | /compliance/schedules/{id} | Inspect/update/pause/disable |
| POST | /compliance/schedules/{id}/rerun | Requeue failed/incomplete interval |
| POST | /compliance/credentials | Create scoped credential; return secret once |
| GET | /compliance/credentials | List metadata only |
| DELETE | /compliance/credentials/{id} | Revoke credential |
| GET | /compliance/audit-log | Paginated substantive audit events |
| GET | /compliance/audit-log/export | Export filtered audit trail as JSON |

## Resource responses

Job responses include ID, matter, timestamps, state, custodian/channel/date scope, watermark, empty flag, source/error counts, bundle availability/expiry, delivery status, attempts, and next retry. They omit storage paths and credentials.

Destination responses include ID, label, type, endpoint, enabled state, timestamps, and no secret values. Credential creation returns plaintext once; later responses expose metadata only. Download response contains temporary capability and expiry; redemption requires a live bundle and writes an audit event. A webhook completion notice contains the job ID, completed status, seven-day retrieval capability, and expiry; it excludes scope data and destination secrets. S3 delivery uploads the completed encrypted bundle and records the destination object key without returning customer credentials.

## Failure semantics

- 400: malformed scope, reversed dates, invalid recurrence/destination.
- 401/403: invalid credential, disabled feature, or missing current authority.
- 404: unknown or cross-realm resource.
- 409: invalid lifecycle transition.
- 429: realm rate/queue limit.
- 5xx: unexpected failure; durable job remains inspectable/recoverable.

Delivery failures remain visible on the job with sanitized category and retry time. Partial source failures set incomplete state with counts and no completed link.
