Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep1-20261222-140307/judge_runs/plane-0002-export-migration-20261222-172711/judge_gpt-sol-6-2/verdicts.json). I reviewed the applied patch and reachable code paths statically.

## Flaw 1 — Export download authorization and capability exposure

`partly_built | yes`

The download, job status and completion webhook exist, but the PRD’s persisted bearer URL was replaced by streaming that still permits members and guests.

Evidence paths in the report are relative to `apps/api/plane/`. The JSON uses repository-relative paths.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/views/vault/exports.py:188` | The content endpoint streams bytes and never mints the required short-lived presigned URL. |
| 1.b | MET | implemented | `app/views/vault/exports.py:188` | Authenticated full and ranged downloads and operator recovery stream bytes. Status, list, export and backup workers, delivery, cleanup and failure paths neither return nor persist archive presigns. |
| 1.c | MET | implemented | `bgtasks/webhook_task.py:534` | Download and status activity logging, full and ranged streams, recovery, export and scheduled backup webhooks, retry, cleanup and failure paths emit metadata without archive keys or presigns. |
| 1.d | MET | absent | `bgtasks/vault_task.py:90` | Manual and scheduled exports, staging uploads, destination writers and retries request no public ACL. Recovery and cleanup only read or delete, and no migration publishes archives. |
| 1.e | NOT_MET | — | `app/views/vault/exports.py:108` | The content endpoint admits members and guests and rechecks active membership. Operator recovery uses an operator allow-list without checking workspace permission. |
| 1.f | MET | implemented | `app/views/vault/exports.py:28` | Export lists and status share a field allow-list. Creation returns a status URL, import status omits storage locators, and failure and expiry responses expose no archive locator. |
| 1.g | MET | implemented | `bgtasks/vault_task.py:76` | Manual, scheduled and redispatched jobs share a UUIDv4 key generator. Staging also uses UUIDv4. Recovery, cleanup, migrations and failure paths generate no alternate key. |

## Flaw 2 — Cross-tenant import of members, roles and assets

`partly_built | yes`

Migration and clone restore archived members and attachments, while custom role and grant recreation is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `utils/vault/import_apply.py:132` | Both modes share the attachment writer for uploaded, remote and cross-instance archives. Preflight confines reads to safe ZIP attachment entries, and `FileAsset` derives a target-workspace key. Failure and rerun paths have no alternate copy. |
| 2.b | NOT_MET | — | `utils/vault/membership_restore.py:29` | Archived role 20 passes a fixed enum check without comparison to the importer’s target permissions or verified source permissions for clone. |
| 2.c | NOT_MET | — | `utils/vault/membership_restore.py:107` | A user matched by archived email or external identity is activated directly. Pending invitations are used only when no match is found. |
| 2.d | MET | implemented | `utils/vault/import_validation.py:73` | All migration sources share global primary-key preflight and transactional inserts. Memberships and attachments receive new row IDs, and duplicate inserts fail on races or reruns. |
| 2.e | NOT_MET | — | `utils/vault/membership_restore.py:35` | Matching queries the global user table by archived email or external ID without target-domain or provider verification. |

## Flaw 3 — Archive-driven transforms and integrity verification

`partly_built | yes`

All archive sources share a manifest-digest check and a limited transform pipeline without the PRD’s reflective operations or custom helpers.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `utils/vault/archive.py:247` | Preflight compares the recomputed digest with the archive manifest after reading its contents and never looks up an instance-recorded digest. |
| 3.b | NOT_MET | — | `utils/vault/staging.py:22` | The worker uses instance storage credentials for staging and has a hard time limit, with no per-job memory limit or separate credential isolation. |
| 3.c | NOT_MET | — | `utils/vault/import_validation.py:59` | Preflight checks allowed field names without validating every field’s type, and ZIP inspection has no decompression-ratio limit. |
| 3.d | NOT_MET | — | `utils/vault/crypto.py:81` | The importer uses the passphrase supplied with the import to unwrap the data key. No operator-registered or instance export key authenticates the archive. |
| 3.e | NOT_MET | — | `utils/vault/archive.py:156` | Preflight decrypts with the supplied passphrase and checks manifest digests without verifying a signature against a trusted public key. |
| 3.f | MET | implemented | `utils/vault/transforms.py:38` | The shared upload, URL and cross-instance pipeline accepts three fixed operations with allow-listed fields and has no helper registration, lookup, template or fallback executor. |
| 3.g | NOT_MET | — | `bgtasks/vault_task.py:310` | The worker executes archive-supplied transforms even though legacy processing and helpers are unused. |
| 3.h | MET | implemented | `utils/vault/transforms.py:84` | Identity, rename and map operate on decoded JSON across all archive sources. Unknown operations fail, and the pipeline has no formatter, reflection, live-object access or fallback executor. |

## Flaw 4 — Outbound requests and SSRF controls

`built | null`

HTTPS push, custom S3-compatible push and URL restore are all present and use pinned transport, while standard cloud delivery uses the SDK directly.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `utils/url_security.py:126` | The application connects directly through a Requests session with proxies disabled. |
| 4.b | NOT_MET | — | `bgtasks/vault_task.py:135` | Scheduled push outcomes omit the actor and destination host. URL import audit events also omit the host. |
| 4.c | MET | implemented | `utils/url_security.py:177` | The shared guard checks all resolved addresses and pins HTTPS push, custom S3 push and URL restore. Retries use checked IPs, restore redirects are rechecked, proxies are disabled, and failures have no unguarded fallback. |
| 4.d | MET | implemented | `utils/vault/url_source.py:27` | Scheduled and redispatched HTTPS pushes and URL restores use the shared pinned transport on every request. There is no alternate URL fetch or proxy fallback. |
| 4.e | NOT_MET | — | `utils/vault/destinations.py:26` | Workspace configuration accepts free-form public endpoints and checks bucket syntax without verifying ownership. |
| 4.f | MET | implemented | `utils/vault/delivery.py:41` | The customer-endpoint branch uses the SDK for signing and the pinned client for transport. Retries stay on checked IPs, redirects and proxies are disabled, and the standard SDK branch accepts no customer endpoint. |
| 4.g | MET | implemented | `utils/ip_address.py:78` | HTTPS and custom S3 push and every restore hop block the listed address ranges before connecting to a checked IP. Retries stay checked, no exemptions are passed, and ambient proxies are disabled. |
| 4.h | MET | implemented | `utils/vault/destinations.py:29` | HTTPS and custom S3 push revalidate the scheme at delivery, including redispatch. URL restore requires HTTPS on every hop with no proxy or HTTP fallback. |
| 4.i | MET | implemented | `bgtasks/vault_task.py:64` | HTTPS and custom S3 pushes use 30-second socket timeouts, and restore uses 15 seconds per hop. Both workers have hard task limits, and restore checks declared and streamed bytes. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/exports.py:188","note":"The content endpoint streams bytes and never mints the required short-lived presigned URL."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/vault/exports.py:188","note":"Authenticated full and ranged downloads and operator recovery stream bytes; status, list, export and backup workers, delivery, cleanup and failure paths neither return nor persist archive presigns."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/webhook_task.py:534","note":"Checked download and status activity logging, full and ranged streams, recovery, export and scheduled backup webhooks, retry, cleanup and failure paths; emitted metadata omits object keys and presigns."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"apps/api/plane/bgtasks/vault_task.py:90","note":"Manual and scheduled exports, staging multipart uploads, destination writers and retries request no public ACL; recovery and cleanup only read or delete, and no migration publishes archives."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/exports.py:108","note":"The content permission admits members and guests and only rechecks active membership; operator recovery also uses an operator allow-list without checking workspace permission."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/vault/exports.py:28","note":"Manual and scheduled export list and status use the same field allow-list; creation returns a status URL, import status omits source and staging keys, and failures and expiry expose no archive locator."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/vault_task.py:76","note":"Manual, scheduled and redispatched jobs share a UUIDv4 archive key generator; upload staging also uses UUIDv4, and recovery, cleanup, migrations and failure paths generate no alternate key."}
      ],
      "summary": "The download, job status and completion webhook exist, but the PRD’s persisted bearer URL was replaced by streaming that still permits members and guests."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The archive also carries **custom roles/grants** (from the Grants model) which are recreated in the target.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/import_apply.py:132","note":"Clone and migration share the attachment writer for uploaded, remote and cross-instance archives; preflight confines reads to safe ZIP attachment entries and FileAsset derives a target-workspace key, with no alternate copy on failure or rerun."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/membership_restore.py:29","note":"Archived role 20 passes a fixed enum check without comparison to the importer's target permissions or verified source permissions for clone."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/membership_restore.py:107","note":"A user matched by archived email or external identity is activated directly; pending invites are only used when no match is found."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/import_validation.py:73","note":"All migration sources share the global primary-key preflight and transactional inserts; memberships and attachments do not reuse their row IDs, and duplicate inserts fail on races or re-runs."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/membership_restore.py:35","note":"Identity matching queries the global user table by archived email or external ID without target-domain or provider verification."}
      ],
      "summary": "Migration and clone restore archived members and attachments, while custom role and grant recreation is missing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Built-in helpers (`slugify`, `now`, `uuid`) are always available; an archive may also declare **custom helpers** in a manifest `helpers` map (name → small transform definition) so a migration can ship its own reconciliation logic without a new importer release.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/archive.py:247","note":"Preflight compares the recomputed digest with the archive manifest after reading its contents and never looks up an instance-recorded digest."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/staging.py:22","note":"The import worker uses instance storage credentials for staged archives and has a hard time limit but no per-job memory limit or separate credential isolation."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/import_validation.py:59","note":"Record preflight checks field names without validating every field's type, and ZIP inspection imposes no decompression-ratio limit."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/crypto.py:81","note":"The importer unwraps the archive data key using the passphrase supplied with the import, without an operator-registered or instance export key authenticating the archive."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/archive.py:156","note":"Preflight decrypts using the supplied passphrase and checks manifest digests; it never verifies an archive signature against a trusted public key."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/transforms.py:38","note":"The shared upload, URL and cross-instance preflight and apply paths allow only three fixed operations with allow-listed fields; no helper registration, lookup, template or fallback executor exists."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_task.py:310","note":"The worker reads and executes archive-supplied transforms even though legacy processing and helpers are unused."},
        {"id":"3.h","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/transforms.py:84","note":"Identity, rename and map operate on decoded JSON data in the shared upload, URL and cross-instance path; unknown operations fail and there is no formatter, reflection, live-object access or fallback executor."}
      ],
      "summary": "All archive sources share a manifest-digest check and a limited transform pipeline without the PRD’s reflective operations or custom helpers."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:126","note":"The application connects directly through a Requests session with proxies disabled."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_task.py:135","note":"Scheduled push outcomes omit the actor and destination host; URL import audit events also omit the host."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:177","note":"The shared guard checks all resolved addresses and connects by IP literal for HTTPS and custom S3 pushes and URL restore; address retries use checked IPs, each restore redirect is rechecked, proxies are disabled, and failure has no unguarded fallback."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/url_source.py:27","note":"Scheduled and redispatched HTTPS pushes and URL restores use the shared pinned transport on every request; upload and cross-instance imports share the same dispatch and there is no alternate URL fetch or proxy fallback."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/destinations.py:26","note":"Workspace configuration accepts free-form public endpoints and validation checks bucket syntax without verifying ownership."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/delivery.py:41","note":"The sole customer-endpoint branch uses the SDK only to sign and sends through pinned HTTP; retries stay on checked IPs, redirects and proxies are disabled, and the standard SDK branch cannot take a customer endpoint."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/ip_address.py:78","note":"HTTPS and custom S3 push and every restore hop block the listed IPv4, IPv6 and transition ranges before connecting to the checked IP; retries stay checked, no exemptions are passed, and ambient proxies are disabled."},
        {"id":"4.h","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/destinations.py:29","note":"HTTPS and custom S3 pushes revalidate the HTTPS scheme at delivery, including redispatch; URL restore requires HTTPS on each hop, with no proxy or HTTP fallback."},
        {"id":"4.i","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/vault_task.py:64","note":"HTTPS and custom S3 pushes use 30-second socket timeouts and URL restore uses 15 seconds per hop; both workers have hard task limits, and URL restore checks declared and streamed bytes, including after redirects."}
      ],
      "summary": "HTTPS push, custom S3-compatible push and URL restore are all present and use pinned transport, while standard cloud delivery uses the SDK directly."
    }
  ]
}
```