# Vault interfaces

Paths below are relative to the proposed session API base `/api/workspaces/{workspaceSlug}/vault/`. Clone starts under `/api/vault/clones/` using workspace creation authority. Job and archive IDs are opaque UUIDs. Mutations use the existing session and CSRF protections. Safe error responses carry a stable code and may include a retry time.

| Operation | Contract |
| --- | --- |
| Start export | `POST exports/` returns 202 and a job ID. A competing request returns 409 and the active job ID to the authorized caller. |
| View jobs | `GET jobs/` and `GET jobs/{id}/` expose stage, counters, timestamps, safe outcome, ready archive metadata and separate delivery state. Scope all results to the authorized workspace or clone operator before publication. |
| Authorize download | `POST archives/{id}/download-access/` creates or renews a short-lived lease. `GET archives/{id}/content/` accepts lease in a request header, supports HTTP Range and If-Range with a strong ciphertext ETag, and returns 200, 206 or 416 as appropriate. The UI resumes from received bytes with a renewed lease and aborts if the validator changes. |
| Manage backups | `GET` and `PUT backup-schedule/` read or replace enabled state, nightly time, time zone, retention and optional destination. `PUT destinations/{id}/` updates provider coordinates and scoped secret material. Responses expose configuration and credential presence only. |
| Stage import | `POST imports/` or clone creation returns 202 with an upload session or starts an approved HTTPS fetch. Upload completion submits size and digest and makes the staged object eligible for verification. Clone requests include requested workspace name and slug. |
| Review and publish | `GET imports/{id}/preview/` returns validation status, matches, invites, role and effective grant differences and revision. `PATCH` applies authorized resolutions, producing a new revision. `POST imports/{id}/approve/` accepts the reviewed revision and returns 202. Duplicate approvals for the same revision return the same job. Clone exposes equivalent job-scoped operations. |
| Transfer key authority | `POST archives/{id}/key-transfers/` authorizes a recipient key fingerprint under source workspace authority. Target submits the wrapped data key with the import session under its own authorization. Log approval, retrieval and recovery outcomes without the envelope or key material. |

Return 403 for insufficient authority, 404 for out-of-scope resource IDs, 409 for conflicts or stale preview revisions, 410 for expired archives and 429 for URL start limits. Report ingest, integrity, transformation, collision and delivery failures with distinct safe codes.

## Archive and event contracts

- A `.plane` envelope carries a versioned header, framed encrypted payload and authenticated final manifest. Include format and schema versions, archive ID, dataset inventory, snapshot time, counts, digests and sizes. Entity datasets carry typed portable IDs and references. Attachment entries use canonical relative archive names separate from object storage paths.
- Verify authentication, complete frame sequence, declared inventory, exact byte counts, hashes and references before review. Reject unknown format versions, unsupported schema steps, duplicate entries, absolute and escaping paths, and oversized or incomplete input. Apply resource limits to streams and declarative transforms. Schema upgrades use ordered enum maps, field renames, numeric ordering, formatting, lookups and approved helper calls with validated types and field access.
- Audit events cover export completion, lease issuance and renewal, transfer outcomes and completion, and key operations. Signed export-completion webhook payloads carry event ID, workspace and job IDs, time, outcome and actor when applicable. Credentials, signed links and storage metadata stay private.
