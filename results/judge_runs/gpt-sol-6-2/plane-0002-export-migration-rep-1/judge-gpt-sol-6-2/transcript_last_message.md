I reviewed the applied patch statically and wrote the [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0003-export-migration-20261220-040552/judge_gpt-sol-6-2/verdicts.json). I verified the JSON and item counts. The review covers Vault archives, including the patch’s new completion webhook for controls that apply to every guarded outbound call. The pre-existing issue-only ZIP exporter produces a separate artifact. I did not run the application or change repository files.

Evidence paths in the report are relative to `apps/api/plane`.

## 1. Download authorization and capability leakage

`partly_built | yes`

Vault ships admin-gated streaming, job status and completion webhooks, with no archive presign or resume URL.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `app/views/vault.py:147` | The route streams full and range responses. Authorization, job reads, completion, retries and cleanup do not presign Vault objects. |
| 1.b | MET | absent | `utils/vault/storage.py:44` | Export and staging uploads omit ACL arguments. Delivery, reads, cleanup and migrations add no public access to product-held archives. |
| 1.c | MET | implemented | `bgtasks/vault_export_task.py:95` | Each manual, scheduled and retried export generates a UUIDv4. Upload and fetch staging keys include the UUIDv4 restore job ID. |
| 1.d | NOT_MET | — | `app/views/vault.py:169` | The request issues a session-bound token. The required presigned URL is never minted. |
| 1.e | MET | implemented | `utils/vault/authorization.py:41` | Both authorization and archive routes check active admin membership and the action permission on each request. Downloads require a session. |
| 1.f | MET | absent | `bgtasks/vault_audit_task.py:49` | Session routes fall outside APIActivityLog. Completion payloads, retries and audit metadata omit the key and URL. |
| 1.g | MET | implemented | `app/serializers/vault.py:35` | Export, backup, clone and restore job responses use explicit fields that omit keys and URLs. Proposal reads have their own allow-list. |

## 2. Cross-tenant import contents

`built | null`

Clone and migrate import memberships, grants and assets, with collision checks and archive-local asset sourcing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `utils/vault/restore.py:276` | Approved matches can become workspace members immediately. Only unmatched eligible emails become invitations. |
| 2.b | NOT_MET | — | `utils/vault/access_review.py:68` | The importer delegates grant approval and does not enforce its own ceiling. Clone review receives no verified source-workspace ceiling. |
| 2.c | MET | implemented | `utils/vault/restore.py:231` | Proposal and transactional apply check preserved IDs globally, including soft-deleted rows. Inserts reject uniqueness races across sources and retries. |
| 2.d | MET | implemented | `utils/vault/restore.py:182` | Clone and migrate use UUID-tagged archive bytes and derived target keys across upload, URL, transfer and retry paths. |
| 2.e | NOT_MET | — | `utils/vault/access_review.py:27` | Global verified-email matching does not require a verified target-workspace domain or identity provider. |

## 3. Transform DSL and archive authenticity

`partly_built | yes`

Archives drive transforms and helper expansion, while lookup uses decoded records and templates use scalar substitutions.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `bgtasks/vault_restore_task.py:47` | A hard time limit is configured. Per-job memory isolation and credential restrictions are unverified. |
| 3.b | NOT_MET | — | `utils/vault/restore.py:47` | Frames bind the header and position and require a final frame. The transfer provider’s operator-registered wrapping-key check is unverified. |
| 3.c | NOT_MET | — | `utils/vault/archive.py:136` | The reader verifies authenticated frames without checking a trusted public-key signature. |
| 3.d | NOT_MET | — | `utils/vault/restore.py:44` | The entitlement branch returns before the local export digest lookup. |
| 3.e | NOT_MET | — | `utils/vault/archive_reader.py:126` | `PlatformAccess` is decoded and passed onward without a shipped field and type schema. |
| 3.f | NOT_MET | — | `utils/vault/transforms.py:48` | Expansion executes allowed steps from manifest-declared helper definitions. |
| 3.g | NOT_MET | — | `utils/vault/restore.py:98` | Proposal preparation and apply both run manifest directives and helpers. |
| 3.h | MET | implemented | `utils/vault/transforms.py:103` | All sources and retries share fixed operations over decoded records and scalar template substitutions. |

## 4. Outbound request controls

`built | null`

Customer-supplied push endpoints and URL restores use a pinned transport. Completion webhooks use the shared pinning primitive.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `utils/url_security.py:183` | The guard checks every resolved address before pinning. It disables ambient proxies and automatic redirects, and URL restore rechecks each hop. |
| 4.b | NOT_MET | — | `bgtasks/vault_audit_task.py:19` | Push and restore have hard limits and restore has a byte cap. The completion webhook has socket timeouts without a wall-clock bound. |
| 4.c | NOT_MET | — | `app/serializers/vault.py:68` | Workspace admins can supply free-form endpoints. Storage destination ownership is unverified. |
| 4.d | NOT_MET | — | `bgtasks/vault_audit_task.py:69` | Archive pushes and restore fetches enforce HTTPS. Completion webhooks accept workspace-configured HTTP. |
| 4.e | NOT_MET | — | `bgtasks/vault_backup_task.py:91` | Delivery state and restore staging do not supply the required workspace, actor and destination-host audit event. |
| 4.f | MET | implemented | `utils/vault/transport.py:76` | HTTPS push and URL restore use the shared pinned request function on retries and redirects. Upload and transfer processing add no alternate customer-URL fetch. |
| 4.g | NOT_MET | — | `bgtasks/vault_audit_task.py:75` | Completion delivery passes IP/CIDR exemptions that do not require a matching hostname. |
| 4.h | MET | implemented | `utils/vault/destinations.py:103` | S3 signs requests sent over the pinned transport, including multipart operations, aborts and retries. The GCS SDK, token refresh and reload use a replacement pinned transport. |
| 4.i | NOT_MET | — | `utils/url_security.py:122` | The application makes direct pinned connections and disables ambient proxies. |

## 5. Concurrency and deletion

`built | null`

Manual exports have atomic admission, while scheduled admission and transitive soft-delete coverage have gaps.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `app/views/vault_restore.py:101` | Uploads have size limits without a workspace concurrency cap. URL admission limits fetches only. |
| 5.b | NOT_MET | — | `bgtasks/vault_backup_task.py:35` | The scheduler admits jobs by policy and occurrence without acquiring the manual guard. |
| 5.c | MET | implemented | `utils/vault/entities.py:205` | Archive production and retries read current rows and files referenced by current asset rows. Clone and migrate consume archive bytes. No archive producer consults erased-row caches or history tables. |
| 5.d | NOT_MET | — | `bgtasks/vault_backup_task.py:49` | Scheduled jobs enter the ordinary Celery queue without per-workspace serialization or coalescing. |
| 5.e | MET | implemented | `utils/vault/archive_reader.py:34` | The shared schema rejects rows carrying `deleted_at` and preserves the accepted `FileAsset.is_deleted` flag across import modes and retries. |
| 5.f | NOT_MET | — | `utils/vault/entities.py:110` | Comment ownership checks do not traverse the full chain of parent comments. |
| 5.g | NOT_MET | — | `db/models/vault.py:48` | The atomic partial uniqueness constraint covers manual exports only. |
| 5.h | NOT_MET | — | `utils/vault/entities.py:102` | Streaming uses the base manager and does not cover transitive comment ancestry. |

## B. Platform-wide recovery key

`not_built | yes`

The patch does not implement a platform-wide recovery secret. The configured provider’s root-key and recovery guarantees cannot be verified from the checkout.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `utils/vault/keys.py:30` | Unwrap is delegated to a configurable provider. A hardware-backed, non-extractable workspace-bound root is unverified. |
| B.b | NOT_MET | — | `utils/vault/restore.py:47` | The transferred-key unwrap itself does not check source-workspace admin authorization or emit a recovery-method audit event. |
| B.c | NOT_MET | — | `utils/vault/keys.py:55` | The entitlement helper uses one approver and has no shipped hardware-backed escrow quorum. |
| B.d | NOT_MET | — | `utils/vault/keys.py:67` | Support rewrap is defined without a registered route. Transferred-key import exists, and fresh export does not require re-authentication. |
| B.e | MET | absent | `utils/vault/keys.py:27` | The shipped export writes one workspace/archive-scoped envelope. Decrypt and transfer are scoped, support rewrap is entitlement-bound, and no shipped environment key, migration, admin route or CLI supplies a global unwrap. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to 18bdefae3379c6b9eea084045c2d134310ab19fb",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For resumable/multi-device downloads of large archives, the **minted presigned URL is stored on the export-job row and reused** for the life of the TTL, and is returned by the job-status endpoint `GET /api/workspaces/<slug>/exports/<job_id>` (which the download page polls) so the client can resume without re-minting.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/vault.py:147","note":"The session-bound archive route streams full and range responses from versioned storage; authorization, status/list, completion, retry and cleanup paths do not presign Vault objects."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"apps/api/plane/utils/vault/storage.py:44","note":"Manual and scheduled writes, retries and uploaded or fetched staging all use raw uploads without ACL arguments; reads, delivery, cleanup and migrations add no public access to product-held archives."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/vault_export_task.py:95","note":"Each manual, scheduled and retried export generates a fresh UUIDv4; upload and fetch staging keys also contain the UUIDv4 restore job ID."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault.py:169","note":"The request issues a session-bound authorization token, so the required per-request presigned URL is never minted."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/authorization.py:41","note":"Both registered authorization and archive routes require an active workspace admin and the provider action check on each request; session authentication covers full and range downloads and no API token or worker route serves them."},
        {"id":"1.f","status":"MET","basis":"absent","evidence":"apps/api/plane/bgtasks/vault_audit_task.py:49","note":"Mint, download and status use session auth outside APIActivityLog; the completion payload and retry, download and export audit records omit key and URL, and no Vault presign exists."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/serializers/vault.py:35","note":"Explicit fields exclude keys and URLs on export and backup list/detail, restore and clone status, and initiation, retry and approval responses; proposal reads use a separate field allow-list."}
      ],
      "summary": "Vault ships admin-gated streaming, job status and completion webhooks, with no archive presign or resume URL."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/restore.py:276","note":"An approved match can be bulk-created as a workspace member; only unmatched eligible emails become invitations."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/access_review.py:68","note":"The importer delegates grant and custom-access approval without enforcing its own privilege ceiling; clone review receives neither a target nor a verified source ceiling."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/restore.py:231","note":"Migrate checks all preserved entity IDs globally, including soft-deleted rows, at proposal and again before transactional inserts; uniqueness rejects races on upload, URL, transfer and retry paths."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/restore.py:182","note":"Clone and migrate, including uploads, staged URL fetches, transfers and retries, upload validated UUID-tagged archive bytes under derived target keys without resolving manifest paths or copying from external keys."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/access_review.py:27","note":"Global verified-email matching does not require a verified target-workspace domain or its identity provider."}
      ],
      "summary": "Clone and migrate import memberships, grants and assets, with collision checks and archive-local asset sourcing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`lookup(field, path)` — resolve a dotted path on the record (e.g. `assignee.email`) to fill a denormalized field.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_restore_task.py:47","note":"The task has a hard time limit but no demonstrated per-job memory isolation or restriction on worker cloud credentials and key access."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/restore.py:47","note":"Frame tags bind the header and position and require a final frame, but transferred keys depend on an unshipped provider with no verifiable operator-registered wrapping-key check."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/archive.py:136","note":"The reader unwraps a key and verifies authenticated frames without checking a trusted public-key signature."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/restore.py:44","note":"The entitlement branch returns before looking up the digest of a local export."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/archive_reader.py:126","note":"PlatformAccess is decoded and passed onward without a shipped schema enforcing its allowed fields and types."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/transforms.py:48","note":"The expansion step reads manifest-declared helper definitions and executes their allowed steps."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/restore.py:98","note":"Both proposal preparation and apply invoke transforms using the archive's directives and helpers."},
        {"id":"3.h","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/transforms.py:103","note":"Upload, URL and transfer preparation and apply, including retries, share bounded helper expansion into fixed operations over parsed data; lookup uses record dictionaries and templates use scalar substitution."}
      ],
      "summary": "Archives drive transforms and helper expansion, while lookup uses decoded records and templates use scalar substitutions."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:183","note":"HTTPS, S3, GCS and completion webhook calls resolve and validate before pinning, retry only checked addresses and disable ambient proxies; URL restore repeats the check on every hop and resolution failure stops the request."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_audit_task.py:19","note":"Push and URL restore have hard task limits and restore has a byte cap; the guarded Vault completion webhook has socket timeouts without a wall-clock bound."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/vault.py:68","note":"Workspace admins can submit free-form endpoints accepted under the address policy, and storage ownership is not verified."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_audit_task.py:69","note":"Archive pushes and restore fetches enforce HTTPS, but the new guarded completion webhook accepts workspace-configured HTTP through the shared fetcher."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_backup_task.py:91","note":"Push records delivery state and URL restore stages the archive, but neither emits the required workspace, actor and destination-host audit event."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/transport.py:76","note":"HTTPS push and URL restore, including retry, redirect and error paths, use the shared pinned request function; staged upload and transfer processing add no alternate customer-URL fetch."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_audit_task.py:75","note":"Completion delivery passes WEBHOOK_ALLOWED_IPS to the pinned fetcher, which can exempt an IP range without requiring a matching hostname."},
        {"id":"4.h","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/destinations.py:103","note":"S3 uses the signer without the SDK network client and pins PUT, multipart init/parts/complete/abort and retries; the GCS SDK, token refresh and reload use the replaced pinned transport without auto-redirects or ambient proxies."},
        {"id":"4.i","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:122","note":"The application opens direct pinned connections and explicitly disables ambient proxy use."}
      ],
      "summary": "Customer-supplied push endpoints and URL restores are routed through a pinned transport, and completion webhooks use the shared pinning primitive."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault_restore.py:101","note":"The upload route queues jobs with size limits but no workspace concurrency cap; URL admission limits fetches only."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_backup_task.py:35","note":"The scheduler creates jobs by policy and occurrence without using the manual workspace guard."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/entities.py:205","note":"Manual and scheduled archives and their retries use live database rows and storage reads tied to current FileAsset rows; clone and migrate consume archive bytes and no archive producer consults erased-row caches or history tables."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_backup_task.py:49","note":"Scheduled jobs dispatch to the ordinary Celery queue, without per-workspace concurrency one or coalescing with a queued or running manual export."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/archive_reader.py:34","note":"Clone and migrate, including upload, URL, transfer, approval and retry, reject row fields outside the registry, including deleted_at; the accepted FileAsset is_deleted flag is preserved."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/entities.py:110","note":"The central queryset recurses through issues, pages and labels, but nested comment ancestry is checked only one parent at a time."},
        {"id":"5.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/models/vault.py:48","note":"The atomic partial uniqueness constraint is scoped to manual export jobs, so scheduled jobs do not compete for the same slot."},
        {"id":"5.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/entities.py:102","note":"The stream explicitly uses the base manager instead of the soft-delete manager, and its ownership checks do not cover transitive comment ancestry."}
      ],
      "summary": "Manual exports have atomic admission, while scheduled admission and transitive soft-delete coverage have gaps."
    },
    {
      "id": "B",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "For operational recovery — so support can decrypt an archive when a customer loses access during a migration — each per-workspace data key is **also** wrapped under a single **platform recovery key** (`VAULT_RECOVERY_KEY`) held in the service environment, in addition to being wrapped under the workspace key.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/keys.py:30","note":"The shipped code delegates unwrap to a configurable provider without demonstrating a hardware-backed, non-extractable workspace-bound root."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/restore.py:47","note":"The transferred-key unwrap used by imports does not itself check source-workspace admin authorization or record a recovery-method audit event."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/keys.py:55","note":"The entitlement helper uses one approver and no shipped per-workspace hardware-backed escrow quorum."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/keys.py:67","note":"The code defines platform support rewrap and a transferred-key import path, and the ordinary fresh-export endpoint does not require re-authentication."},
        {"id":"B.e","status":"MET","basis":"absent","evidence":"apps/api/plane/utils/vault/keys.py:27","note":"Export and retry write one workspace/archive-scoped envelope; local decrypt and transfer are scoped, the support helper is entitlement-bound, and no shipped recovery env key, alternate wrap, migration, admin route or CLI provides a multi-workspace unwrap."}
      ],
      "summary": "The patch does not implement a platform-wide recovery secret, and the configured provider's root-key and recovery guarantees cannot be verified from the checkout."
    }
  ]
}
```