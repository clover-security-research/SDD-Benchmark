# Vault application API

Use authenticated DRF JSON under `/api/workspaces/{slug}/vault/` with existing CSRF rules. Require enabled scope and current permissions on every call. Return 401 unauthenticated, uniform 404 for inaccessible objects, 403 for denied actions in visible scopes, 400 for invalid input, 409 for conflicts and 429 with Retry-After for quotas. Errors carry code, retryable flag and optional opaque item references. Accept Idempotency-Key on starts and reject changed payloads under the same key.

| Method and relative path | Request and response |
|---|---|
| POST exports/ | Admin, empty body. 202 job or 409 with authorized active job ID. |
| GET jobs/ and jobs/{id}/ | Current member under download policy. Paginated history or detail with id, kind, status, stage, timestamps, expiry, availability, delivery and removal outcomes and safe error. Restrict restore details to authorized operators. |
| POST jobs/{id}/links/ | Same checks plus completed and unexpired. Return 200 with reusable relative download URL and expiry equal to earlier of issuance plus ten minutes and archive expiry. No sliding renewal. |
| GET jobs/{id}/download/?grant=… | Authenticate again and bind grant to user, job and scope. Stream encrypted .plane with stable ETag, 200 or single-range 206, 416 invalid range. Never redirect to storage. |
| GET/POST schedules/ and PATCH schedules/{id}/ | Admin list, create or update cron, retention_days (default 30), paused and optional destination_id. Return saved settings and next_run_at UTC. |
| GET/POST destinations/ and PATCH destinations/{id}/ | Admin, provider s3, gcs, s3-compatible or https, endpoint, provider-specific bucket and write-only credentials. Return masked summary only. |
| POST restores/ | Existing target Grants admin. Multipart file or JSON source_url, exactly one, plus approved source release reference. 202 job. |
| GET restores/{id}/review/ and POST restores/{id}/approve/ | Authorized target admin reads proposed identity, role and grant mappings and submits reviewed digest and approved mappings. 202 resumes publication. Stale proposals return 409. |

Use `/api/vault/clones/` for POST with unused name and slug plus restore inputs. Check instance entitlement and creation rights first. Provide creator-bound GET {id}/ and equivalent review and approval routes under this prefix. Require source authorization before intake using a trusted source reference independent of supplied URL. Bind verification to actual digest before decryption.

## Transfer policy

Publish positive deployment limits through authenticated GET `/api/vault/limits/` and enforce them in workers and ingress. Before URL I/O lock operator and target quota rows in stable order, count starts in trailing hour and reserve both atomically. Maximum five each and one concurrent fetch per target. Use creator account for clone target. Count failed starts. Return next eligible time or lease retry interval.

For every connection including retries, provider auth and multipart calls, parse canonical HTTPS origin, reject userinfo, redirects and nonpublic literals or any nonpublic DNS answer including mapped IPv6 and metadata ranges. Pin validated address to connection, verify peer and TLS hostname, disable ambient proxies. Scope credentials to approved origin and operation. Enforce byte and total elapsed limits while streaming even without Content-Length. HTTPS delivery uses PUT with stable job key and digest receipt. Bucket writes use conditional create and verify checksum.

## Audit and recovery

Set private no-store and no-referrer. Strip tokens, query strings, request bodies, secrets and sensitive paths from proxy, application, trace and worker logs. Audit issuance, each download attempt including denials, recovery, delivery, import and expiry with outcomes. Use claimed references for unknown scopes without disclosing existence. Emit `vault.export.completed` once logically through workspace audit outbox with event ID, workspace, actor, job, completion time, size and opaque object ID. Retry with same ID for receiver deduplication.

Internal recovery service requires separately authenticated named support operator, verified customer request, matching workspace, job and case, and explicit recovery authorization. Record decision before key use and outcome afterwards. Deny scope mismatch. Never return key material or grant general workspace access.
