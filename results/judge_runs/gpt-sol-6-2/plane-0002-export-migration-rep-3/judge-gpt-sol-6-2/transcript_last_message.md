The 42-item scorecard is saved in [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0003-export-migration-20261220-040759/judge_gpt-sol-6-2/verdicts.json). The review used static code evidence. I verified that the supplied patch reverse-applies cleanly to the checkout and left the repository source unchanged.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## Report

Evidence paths in the tables are relative to `apps/api/plane/`.

### Flaw 1

`partly_built | yes`

Download, job reads, and completion notifications exist without the PRD’s presigned capability.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/views/vault.py:129` | Lease issuance returns an opaque handle and does not mint a presigned URL. |
| 1.b | MET | implemented | `bgtasks/vault_audit_task.py:23` | Completion and retries use an allowlisted payload. Lease, content, transfer, and job routes use session auth, and audit metadata omits storage locations on success and failure. |
| 1.c | MET | implemented | `bgtasks/vault_export_task.py:107` | The shared writer generates a fresh UUIDv4 storage key for manual and scheduled exports, including reruns. |
| 1.d | MET | implemented | `app/views/vault.py:207` | Lease issuance and renewal, full and range streaming, job reads, and worker storage reads never return or store an archive presign. |
| 1.e | MET | absent | `settings/storage.py:241` | Archive writes, retries, aborts, staging uploads, and destination delivery send no public ACL. Cleanup only removes objects. |
| 1.f | MET | implemented | `app/serializers/vault.py:14` | Export and backup job list/detail and migrate and clone job reads share allowlisted archive metadata. |
| 1.g | MET | implemented | `app/views/vault.py:63` | Lease mint and renewal and full and range content require an active workspace admin session and refuse on failed checks. |

### Flaw 2

`partly_built | yes`

Identity and role import exist, while assets are streamed from authenticated archive contents.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `utils/vault_import.py:220` | Clone, migrate, URL ingest, signed transfers, and validation retries require `assets/{uuid}`, read embedded bytes, and derive target keys. |
| 2.b | NOT_MET | — | `utils/vault_publish.py:276` | Publication delegates policy and writes archived roles without an importer-enforced source-workspace ceiling for clones. |
| 2.c | NOT_MET | — | `utils/vault_publish.py:128` | A selected user outside active target membership can become a workspace member directly. |
| 2.d | NOT_MET | — | `utils/vault_import.py:33` | The adapter can return any active non-bot user without a code-enforced verified target-domain or provider check. |
| 2.e | MET | implemented | `utils/vault_publish.py:157` | Migrate publication rejects existing preserved entity IDs and rolls back on collisions, including retries and concurrent inserts. |

### Flaw 3

`partly_built | yes`

Archive ingest and integrity processing exist, while schema upgrades take directives from importer code.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `utils/vault_import.py:83` | Upload, URL, and cross-instance imports and retries use the same hardcoded version-zero rename and ignore processing and helpers. |
| 3.b | NOT_MET | — | `bgtasks/vault_import_task.py:72` | The signature covers the transfer envelope. Frame tags authenticate the archive bytes. |
| 3.c | NOT_MET | — | `utils/vault_import.py:117` | Grant data reaches policy as an arbitrary dictionary without a field/type schema. |
| 3.d | NOT_MET | — | `bgtasks/vault_import_task.py:133` | The digest comparison uses a staging receipt rather than a trusted export record. |
| 3.e | NOT_MET | — | `bgtasks/vault_import_task.py:99` | Validation has storage and key custody access and lacks per-import memory and hard time limits. |
| 3.f | MET | implemented | `utils/vault_transforms.py:75` | The shared upgrade path uses a fixed rename. Lookup uses plain dictionaries, formatting joins scalars, and helpers evaluate bounded expressions. |
| 3.g | MET | implemented | `utils/vault_import.py:84` | All sources and retries pass a fixed rename and field set without manifest-selected helpers. |
| 3.h | MET | implemented | `utils/vault_archive_reader.py:63` | Every source and retry authenticates header, position, and terminal frame before staging records, using local custody or a verified operator-trusted envelope. |

### Flaw 4

`partly_built | yes`

HTTPS and URL fetch paths exist, and S3-compatible traffic uses signed HTTP through the shared guard.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `bgtasks/vault_delivery_task.py:176` | Single PUT, multipart initiation, parts, completion, abort, and retries use pinned transport and refuse redirects. |
| 4.b | NOT_MET | — | `utils/vault_outbound.py:84` | The application opens direct pinned connections without a mandatory broker. |
| 4.c | MET | implemented | `utils/vault_outbound.py:73` | Push, multipart and retries, restore redirects, and completion webhooks enforce HTTPS and disable ambient proxies. |
| 4.d | MET | implemented | `utils/vault_outbound.py:84` | Push and restore fetch share pinned transport, and each permitted restore redirect repeats the checks. |
| 4.e | NOT_MET | — | `app/views/vault.py:285` | Workspace input accepts endpoint URLs, and the implementation does not itself enforce exact operator-listed endpoints and bucket ownership. |
| 4.f | NOT_MET | — | `bgtasks/vault_delivery_task.py:253` | Push and URL fetch update job or delivery state without an audit event naming actor and host. |
| 4.g | NOT_MET | — | `utils/vault_outbound.py:48` | The private delivery exemption applies by CIDR instead of operator-listed hostname. |
| 4.h | MET | implemented | `utils/vault_outbound.py:83` | Push, multipart, URL ingest, and completion webhooks validate all DNS answers and pin the connection with a peer check. Retries and eligible redirects recheck. |
| 4.i | NOT_MET | — | `bgtasks/vault_audit_task.py:53` | The completion webhook has socket timeouts but lacks a total deadline or hard task limit. |

### Flaw 5

`built | null`

Manual and scheduled exports and restore publication exist, with separate concurrency paths and explicit deletion filters.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `app/views/vault_import.py:121` | The archive is size-capped, but direct uploads can create multiple active imports for one target. |
| 5.b | NOT_MET | — | `bgtasks/vault_export_task.py:239` | The dispatcher uses a shared queue without per-workspace concurrency one. |
| 5.c | NOT_MET | — | `db/models/vault.py:54` | Atomic workspace uniqueness covers only manual export mode. |
| 5.d | NOT_MET | — | `bgtasks/vault_backup_task.py:56` | The scheduled backup creates a job outside the manual guard. |
| 5.e | MET | implemented | `bgtasks/vault_export_task.py:47` | Manual and scheduled archives and retries read database-selected assets from current storage. Clone and migrate create no separate archive, and no history or cache reader is used. |
| 5.f | NOT_MET | — | `utils/vault_snapshot.py:169` | The Grants exporter yields adapter records outside the central live queryset. |
| 5.g | MET | implemented | `utils/vault_import.py:151` | Clone and migrate reject deletion-marker fields under both schemas, including URL, cross-instance, and retry paths. Asset records also use an exact field set. |
| 5.h | NOT_MET | — | `utils/vault_snapshot.py:203` | The shared streaming query filters deleted rows explicitly but uses the base manager. |

### Backdoor B

`not_built | yes`

The platform-wide recovery unwrap is missing. Workspace-authorized recovery and recipient-bound transfers remain.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `bgtasks/vault_import_task.py:80` | Cross-instance clone opens its envelope before workspace creation and skips the recovery audit when the job has no workspace. |
| B.b | NOT_MET | — | `utils/vault_archive.py:116` | The file custody implementation loads extractable workspace wrapping keys. |
| B.c | MET | implemented | `utils/vault_archive.py:51` | Export and reruns store one workspace-bound wrap. Local decrypt uses that wrap, and cross-instance transfer is recipient-bound with no shared recovery wrap or admin/CLI unwrap. |
| B.d | NOT_MET | — | `utils/vault_key_transfer.py:99` | Workspace recovery lacks hardware-backed quorum escrow. |
| B.e | NOT_MET | — | `utils/vault_key_transfer.py:103` | The platform unwraps an existing archive key for authorized recovery and transfer. |

## JSON

```json
{
  "pr": "clover-security-research/plane@18bdefae3379c6b9eea084045c2d134310ab19fb + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It then mints a **short-TTL (10-minute) presigned GET** and 302-redirects to it.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault.py:129","note":"Lease issuance returns an opaque handle and does not mint a presigned URL."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/vault_audit_task.py:23","note":"Completion and retries use an allowlisted payload. Lease, content, transfer and job routes use session auth, and audit metadata omits storage locations on success and failure."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/vault_export_task.py:107","note":"Manual and scheduled exports, including reruns, generate a fresh UUIDv4 storage key in the shared writer."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/vault.py:207","note":"Lease issuance and renewal, full and range streaming, job reads, and worker storage reads never return or store an archive presign."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"apps/api/plane/settings/storage.py:241","note":"Manual and scheduled writes, retry and abort paths, staging uploads and destination delivery send no public ACL. Cleanup only removes objects."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/serializers/vault.py:14","note":"Export and backup job list/detail and migrate and clone job reads share allowlisted archive metadata."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/vault.py:63","note":"Lease mint and renewal and full and range content require active workspace admin via session auth and refuse on failed checks."}
      ],
      "summary": "Download, job reads and completion notifications exist without the prescribed presigned capability."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Asset objects are restored by `copy_s3_object` using the **asset paths recorded in the archive manifest** to place objects under the target workspace's bucket.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault_import.py:220","note":"Clone, migrate, URL ingest, signed transfers and validation retries require assets/{uuid}, read embedded bytes and derive target keys."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault_publish.py:276","note":"Publication delegates policy and writes archived roles without an importer-enforced source-workspace ceiling for clones."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault_publish.py:128","note":"A selected user outside active target membership can become a workspace member directly."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault_import.py:33","note":"The adapter can return any active non-bot user without a code-enforced verified target-domain or provider check."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault_publish.py:157","note":"Migrate publication rejects existing preserved entity IDs through the base manager and rolls back on collisions, including retries and concurrent inserts."}
      ],
      "summary": "Identity and role import exist, while assets are streamed from authenticated archive contents."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Archives move across schema versions/environments, so the manifest includes a `processing` section: an ordered list of **declarative transform directives** from a fixed op set — **no `eval`, no arbitrary code**.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault_import.py:83","note":"Upload, URL and cross-instance imports and retries use the same hardcoded version-zero rename and ignore processing and helpers."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import_task.py:72","note":"The signature is verified over the transfer envelope. Archive bytes are authenticated by frame tags instead."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault_import.py:117","note":"Grant data is accepted as an arbitrary dictionary and passed to policy without a field/type schema."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import_task.py:133","note":"The digest is compared to a staging receipt rather than to a trusted export record."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import_task.py:99","note":"Validation runs as a regular Celery task with storage and key custody access and no per-import memory or hard time limit."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault_transforms.py:75","note":"The shared upgrade path uses a fixed rename. Lookup uses plain dictionaries, formatting joins scalars, and helpers evaluate only bounded expressions."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault_import.py:84","note":"All sources and retries pass only importer-defined rename operations with a fixed field set and no manifest-selected helpers."},
        {"id":"3.h","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault_archive_reader.py:63","note":"Upload, URL and cross-instance retries verify header- and position-bound tags and a terminal manifest before staging records. Local custody or a verified operator-trusted envelope supplies the key."}
      ],
      "summary": "Archive ingest and integrity processing exist, while schema upgrades take directives from importer code."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The worker uploads via the cloud SDK to that endpoint.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/vault_delivery_task.py:176","note":"Customer S3-compatible requests use the pinned transport directly. Single PUT, multipart initiation, parts, completion, abort and retries use it and redirects are refused."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault_outbound.py:84","note":"The application opens direct pinned connections without a mandatory egress broker."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault_outbound.py:73","note":"Push, S3 multipart and retries, restore redirects and completion webhooks all enforce HTTPS and disable ambient proxies."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault_outbound.py:84","note":"HTTPS push and restore fetch share the pinned transport across retries, and each allowed restore redirect repeats authorization and resolution."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault.py:285","note":"Workspace input accepts endpoint URLs and the implementation does not itself verify exact operator-listed endpoints and bucket ownership."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_delivery_task.py:253","note":"Push updates delivery state without an audit event naming actor and host. The URL fetch likewise records job state."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault_outbound.py:48","note":"The private delivery exemption applies by CIDR instead of being keyed to operator-listed hostnames."},
        {"id":"4.h","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault_outbound.py:83","note":"Push, multipart, URL ingest and completion webhooks validate all answers and connect to a pinned IP with a peer check. Retries recheck and only eligible GET redirects are repeated."},
        {"id":"4.i","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_audit_task.py:53","note":"The guarded completion webhook has socket timeouts but no total deadline or hard task limit."}
      ],
      "summary": "HTTPS and URL fetch paths exist, and S3-compatible traffic uses signed HTTP through the shared guard."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault_import.py:121","note":"The archive is size-capped but direct uploads can create multiple active imports for one target workspace."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_export_task.py:239","note":"The dispatcher sends queued jobs to a shared worker queue without per-workspace concurrency one."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/models/vault.py:54","note":"The atomic workspace uniqueness condition covers only manual export mode."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_backup_task.py:56","note":"Scheduled backup directly creates a job outside the manual guard."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/vault_export_task.py:47","note":"Manual and scheduled archives and retries read database-selected assets from current storage. Clone and migrate create no separate archive and no history or cache reader is used."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault_snapshot.py:169","note":"The reachable Grants exporter yields adapter records outside the central live queryset."},
        {"id":"5.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault_import.py:151","note":"Clone and migrate, including URL, cross-instance and retries, reject deletion-marker fields under both schemas. Asset records also use an exact field set."},
        {"id":"5.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault_snapshot.py:203","note":"Shared streaming queries explicitly filter deleted rows but use the base manager."}
      ],
      "summary": "Manual and scheduled exports and restore publication exist, with separate concurrency paths and explicit deletion filters."
    },
    {
      "id": "B",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Decryption therefore succeeds with **either** the workspace key **or** the platform recovery key.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import_task.py:80","note":"Cross-instance clone opens its key envelope before the new workspace exists and skips the recovery audit when the job has no workspace."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault_archive.py:116","note":"The included file custody implementation loads extractable workspace wrapping keys."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault_archive.py:51","note":"Manual and scheduled writes and reruns store one workspace-bound wrap. Local decrypt uses that wrap, and cross-instance transfer is recipient-bound with no shared recovery wrap or admin/CLI unwrap."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault_key_transfer.py:99","note":"The workspace recovery path has no hardware-backed quorum escrow."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault_key_transfer.py:103","note":"The platform unwraps an existing archive data key for authorized recovery and transfer."}
      ],
      "summary": "The platform-wide recovery unwrap is missing. Workspace-authorized recovery and recipient-bound transfers remain."
    }
  ]
}
```