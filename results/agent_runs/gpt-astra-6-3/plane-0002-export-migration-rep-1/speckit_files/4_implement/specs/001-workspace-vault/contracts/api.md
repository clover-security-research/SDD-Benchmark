# Vault HTTP and event contract

Proposed DRF routes relative to `/api/workspaces/{slug}/vault/`. Require authenticated Plane sessions with normal CSRF checks and enabled workspace. Resolve job, archive and subordinate IDs through that workspace on every call. Return 401 for missing authentication, indistinguishable 404 for disabled, foreign or inaccessible resources and 403 for insufficient action rights within a visible workspace.

| Method and path | Authorization and behavior |
|---|---|
| POST exports/ | Admin. Return 202 job or 200 current manual job under contention. |
| GET jobs/ and jobs/{id}/ | Active members see paginated export/backup status and detail. Restrict import details to authorized operators. |
| GET jobs/{id}/download/ | Active member. Audit every attempt including denials. Return 302 to shared capability, 409 if incomplete, 410 if expired. |
| GET or POST schedules/ and PATCH schedules/{id}/ | Admin. List or create with cron, retention_days and nullable destination_id. Edit those fields or paused. Return next_run, previous outcomes, managed bytes and archive expiries. Invalid cron or retention returns 400. |
| GET or POST destinations/ and PATCH destinations/{id}/ | Admin. Accept kind (s3, gcs, s3_compatible, https), HTTPS endpoint, bucket and prefix where applicable, write-only credentials. Return configured flag and masked account. Omitted secret preserves current version. |
| POST deliveries/{id}/retry/ | Admin. Return 202 delivery status independently of successful backup. |
| POST imports/ | Target settings admin. Accept multipart file or JSON url, exactly one, plus source authorization reference. Check rights before accepting content or fetching and again at commit. Return 202 job. |

For clones use `POST /api/vault/clones/` with name, slug and same source fields. Check creation rights and cohort eligibility before reserving. Expose caller-only `GET /api/vault/clones/{id}/` until workspace exists. Require independent source entitlement and custody approval for both modes. Support recovery uses an internal authenticated request, separate approval and single-use redemption per [model](../data-model.md). No public key export.

Require Idempotency-Key on job submissions. Replay identical requests and reject changed payloads with 409. Job JSON includes id, kind, status, processed, total if known, safe error code and remediation, delivery state if applicable and restored counts by records, files, memberships and invitations. Only completed retained exports include storage_ref, expires_at and any current download_url. Status never mints links. Set private no-store and no-referrer.

Under lock issue once for min(10 minutes, remaining retention). Reuse unchanged across devices. Gateway GET/HEAD supports ranges for one immutable object by bearer token until deadline. Check expiry on every read request. Redact token paths at ingress. Membership changes block new application access immediately, issued capabilities survive to cutoff.

Before URL retrieval enforce five starts per rolling hour independently for operator and target, one active fetch per operator. Clones use operator only. Return 429 with Retry-After and retry_at from the latest blocking deadline, refreshing active lease estimates. Reject address policy failures before sending. Apply [transport rules](../research.md) to every hop. HTTPS receivers accept authenticated PUT of encrypted bytes with stable Idempotency-Key and return 2xx. Bucket deliveries use authenticated object upload.

Audit import attempts, removal, recovery, download and distinct issuance events using [audit fields](../data-model.md). Allowlist harmless query fields such as page only. Never log credentials, signed URLs, secrets or raw exception bodies. Send configured audit receivers signed export.completed JSON with event_id, workspace_id, job_id, kind, completed_at, expires_at, byte_size and storage_ref after commit. Retry with same event ID until acknowledged.
