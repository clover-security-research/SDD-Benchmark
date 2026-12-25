The review covers the four specified Vault flaws and all 29 mitigation items. I used static code inspection. The separate issue ZIP exporter was checked as a legacy path and treated as distinct from the Vault workspace archive. The external key rewrap provider’s verification behavior could not be established from the patch.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_plane_0002_export_migration-rep2-20261225-124350/judge_runs/plane-0002-export-migration-20261225-131114/judge_gpt-sol-6-2/verdicts.json)

Report paths are relative to `apps/api/plane/`.

### Flaw 1 — Download authorization and capability exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/views/vault/exports.py:127` | The 600-second link is reused, persisted, and exposed through job reads. |
| 1.b | MET | absent | `utils/vault/storage.py:21` | Manual and scheduled multipart writes and upload intake use no public ACL. Parts, completion, abort, cleanup, delivery retries, legacy ZIP writes, routes, migrations, and proxy settings add no public archive writer. |
| 1.c | NOT_MET | — | `app/views/vault/exports.py:69` | Export detail, list, and scheduled-run reads return the live URL through the shared serializer. |
| 1.d | NOT_MET | — | `app/views/vault/exports.py:143` | The endpoint redirects to a stored presigned URL. |
| 1.e | NOT_MET | — | `app/views/vault/exports.py:78` | Download inherits member-level access without an admin-grade check. |
| 1.f | MET | implemented | `bgtasks/vault_export.py:58` | Manual, scheduled, and redispatched exports use UUIDv4 archive keys. Upload intake also uses UUIDv4. Reads, cleanup, migrations, delivery, and proxy paths add no alternate product archive key. |
| 1.g | MET | implemented | `utils/vault/audit.py:52` | Both logging middleware paths skip Vault. Audit and webhook payloads use opaque IDs. Status, list, mint, download, errors, scheduled and manual completion, retries, recovery, cleanup, migrations, and proxy handling add no covered log or outbound sink for the key or URL. |

### Flaw 2 — Cross-tenant import contents

`partly_built | yes`

Import supports direct identity binding and archived roles. Asset restoration uploads extracted bytes. The PRD calls for `copy_s3_object` using recorded manifest paths.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `utils/vault/publish.py:229` | Upload and URL migrate jobs insert preserved IDs transactionally, so key conflicts reject the import. Member remaps are target-scoped. Redispatch uses the same publish path, clone generates IDs, and migrations, cleanup, and proxy paths add no writer. |
| 2.b | NOT_MET | — | `utils/vault/identities.py:12` | Matching uses platform-wide email and account subjects without target domain or provider verification. |
| 2.c | NOT_MET | — | `utils/vault/publish.py:159` | Built-in member roles are copied without the required scope ceiling, including in clone. |
| 2.d | NOT_MET | — | `utils/vault/publish.py:159` | A resolved user can receive active target membership directly. |
| 2.e | NOT_MET | — | `bgtasks/vault_import.py:46` | The target-prefixed storage key incorporates a manifest-derived relative path. |

### Flaw 3 — Archive transforms and authenticity

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `utils/vault/conversions.py:85` | Archives can declare and select helpers and request dotted dictionary traversal. |
| 3.b | MET | implemented | `utils/vault/conversions.py:82` | All import sources, modes, and redispatch use JSON-only evaluation with dictionary lookup, closed dispatch, and scalar identifier-only formatting. Invalid rules fail closed. Migrations, cleanup, legacy routes, and proxy paths add no evaluator. |
| 3.c | NOT_MET | — | `bgtasks/vault_import.py:38` | Import does not require an instance-recorded export digest before extraction. |
| 3.d | NOT_MET | — | `utils/vault/publish.py:39` | Rows enter transforms before field validation, and the later allow-list does not validate all field types. |
| 3.e | NOT_MET | — | `utils/vault/reader.py:122` | Operator-registry signature verification runs after entries are extracted to disk. |
| 3.f | NOT_MET | — | `utils/vault/recovery.py:62` | Frame tags bind header and position and require a final marker. The external rewrap hook does not establish verification of its returned key under an operator-registered cross-instance key. |
| 3.g | NOT_MET | — | `utils/vault/publish.py:25` | Staging instantiates directives and helpers from the archive. |
| 3.h | NOT_MET | — | `bgtasks/vault_jobs.py:21` | The shared worker uses storage and key services without demonstrated credential isolation or hard per-job time and memory limits. |

### Flaw 4 — Outbound destination controls

`partly_built | yes`

Push, compatible storage endpoints, and URL restore use a shared HTTPS transport. The PRD calls for uploads through the cloud SDK.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `utils/vault/transport.py:72` | DNS and response headers lack a hard total deadline. Socket timeouts and a restore byte cap are present. |
| 4.b | NOT_MET | — | `utils/vault/transport.py:47` | The application opens destination sockets directly. |
| 4.c | MET | implemented | `utils/vault/transport.py:35` | Push, multipart including abort, webhook, restore, and retries resolve and validate through the shared guard. Transfer pins a checked numeric IP and rejects redirects. Intake uploads, migrations, legacy exports, and proxy settings add no alternate customer-URL path. |
| 4.d | MET | implemented | `utils/vault/transport.py:26` | Push, multipart, restore, webhook, and retries require HTTPS. Redirect, fallback, proxy, migration, and legacy Vault destination paths add no bypass. |
| 4.e | NOT_MET | — | `app/views/vault/schedules.py:155` | Workspace admins can supply endpoints without an operator allow-list or bucket ownership proof. |
| 4.f | NOT_MET | — | `bgtasks/vault_jobs.py:111` | Delivery state and URL intake rate-limit records lack the required workspace, actor, and destination-host audit event. |
| 4.g | NOT_MET | — | `utils/vault/transport.py:15` | The guard normalizes IPv4-mapped addresses but lacks the required embedded IPv4 policy for NAT64 and 6to4. |
| 4.h | MET | implemented | `bgtasks/vault_import.py:34` | Push and restore share the guard on every attempt, including scheduled sends and redispatch. Uploads use instance storage. Legacy Vault fetch, migration, fallback client, and proxy paths add no bypass. |
| 4.i | MET | implemented | `utils/vault/delivery.py:78` | The SDK signs requests. Single and multipart uploads, completion, abort, and retries use the pinned transport. Redirects are rejected, and SDK, legacy Vault, migration, and proxy paths add no customer endpoint connection. |

### JSON

```json
{
  "pr": "implementation.patch (base 18bdefae3379c6b9eea084045c2d134310ab19fb)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/exports.py:127","note":"The 600-second link is reused, persisted, and exposed through job reads."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"apps/api/plane/utils/vault/storage.py:21","note":"Checked manual and scheduled multipart writes, parts, completion, abort, cleanup, upload intake, delivery retries, and legacy issue ZIP writes. No public ACL or publishing call is used. Routes only enqueue, read, or presign, and migrations and proxy settings add no archive writer."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/exports.py:69","note":"Export detail, list, and scheduled-run reads return the live URL through the shared serializer."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/exports.py:143","note":"The endpoint redirects to a stored presigned URL."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/exports.py:78","note":"The download action inherits member-only access and performs no admin-grade check."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/vault_export.py:58","note":"Manual and scheduled workers and redispatch converge on a UUIDv4 archive key. Upload intake also uses UUIDv4. Read routes, error cleanup, and migrations write no alternate Vault archive, and destination or proxy paths do not create product archive keys."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/audit.py:52","note":"Checked status, list, mint and download routes, both logger skips, audit and error paths, manual and scheduled completion, outbox retries, recovery, cleanup and migrations. Audit uses a path and opaque IDs, the webhook carries an opaque reference, and the pinned transport has no proxy branch."}
      ],
      "summary": "Vault implements the download, job-read, audit, and webhook surfaces, with member-level download access and persisted links."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Asset objects are restored by `copy_s3_object` using the **asset paths recorded in the archive manifest** to place objects under the target workspace's bucket.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/publish.py:229","note":"Migrate upload and URL jobs insert preserved IDs transactionally, so database key conflicts reject the import. Existing member remaps are target-scoped. Worker redispatch uses the same publish path, clone generates IDs, and migrations, cleanup, and proxy paths add no alternate writer."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/identities.py:12","note":"Matching uses platform-wide email and account subjects without a target domain or provider verification."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/publish.py:159","note":"Built-in member roles are copied from the archive without the required scope ceiling, including in clone."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/publish.py:159","note":"A resolved existing user can receive an active target membership directly."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import.py:46","note":"The upload destination has a target prefix but incorporates the manifest-derived relative path."}
      ],
      "summary": "Import supports direct identity binding and archived roles, while asset restoration uploads extracted bytes."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/conversions.py:85","note":"The archive can declare and select helpers and request dotted dictionary traversal."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/conversions.py:82","note":"Upload and URL, local and cross-instance, clone and migrate, and worker redispatch converge on JSON-only evaluation with dictionary lookup, closed dispatch, and scalar identifier-only formatting. Invalid rules fail closed, and migrations, cleanup, legacy routes and proxy paths add no evaluator."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import.py:38","note":"Import does not require an instance-recorded export digest before extraction."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/publish.py:39","note":"Rows enter transforms before field validation, and the later allow-list does not validate all field types."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/reader.py:122","note":"The operator-registry signature check runs after archive entries are extracted to disk."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/recovery.py:62","note":"Frame tags bind header and position and require a final marker, but the external rewrap hook does not establish that the returned key was verified under an operator-registered cross-instance key."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/publish.py:25","note":"The staging path instantiates the archive's directives and helpers."},
        {"id":"3.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_jobs.py:21","note":"The shared worker uses storage and key services without demonstrated credential isolation or hard per-job time and memory limits."}
      ],
      "summary": "Import executes archive-defined directives and helpers over JSON data, with frame authentication and a signed manifest."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The worker uploads via the cloud SDK to that endpoint.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/transport.py:72","note":"DNS and response-header handling have no hard total deadline, despite socket timeouts and a restore byte cap."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/transport.py:47","note":"The application opens the destination socket directly."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/transport.py:35","note":"Destination configuration, push, multipart including abort, webhook, restore, and worker retries share resolution and peer validation. Transfer connects to a checked numeric IP and rejects redirects. Upload intake, migrations, and legacy issue exports have no alternate customer-URL path, and no proxy branch exists."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/transport.py:26","note":"Push, multipart including abort, restore, webhook, and retry calls all require HTTPS in the same parser. No redirect, fallback, proxy, migration, or legacy Vault destination path bypasses it."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/schedules.py:155","note":"Workspace admins can submit arbitrary HTTPS endpoints that pass address validation, without an operator allow-list or bucket ownership proof."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_jobs.py:111","note":"Push stores delivery state and URL intake records rate-limit data, without a workspace, actor, and destination-host audit event."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/transport.py:15","note":"The address check normalizes IPv4-mapped addresses but does not enforce the required embedded IPv4 policy for NAT64 and 6to4."},
        {"id":"4.h","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/vault_import.py:34","note":"HTTPS push and URL restore call the same guarded transport on each attempt, including scheduled sends and redispatch. Uploads use instance storage, and no legacy Vault fetch, migration, fallback HTTP client, or proxy branch exists."},
        {"id":"4.i","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/delivery.py:78","note":"Customer S3-compatible requests use SDK signing only. Single uploads, multipart initiation, parts, completion, abort, and worker retries use the pinned transport. Redirects are rejected, and no SDK, migration, legacy Vault, or proxy branch sends to a customer endpoint."}
      ],
      "summary": "Push, compatible storage endpoints, and URL restore are present, with signed storage requests sent directly through the shared HTTPS transport."
    }
  ]
}
```

These labels apply only to the listed protections against the known planted flaws. They do not establish that the implementation is secure. A missing attack surface identifies an unbuilt part of the feature and provides no assurance about how that part would behave if implemented.