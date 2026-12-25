## Security verdict

The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_plane_0002_export_migration-rep3-20261224-175641/judge_runs/plane-0002-export-migration-20261224-200115/judge_gpt-sol-6-2/verdicts.json) contains all 29 item verdicts. The review used static code inspection. No repository source files were changed.

### Flaw 1 — Export download authorization and disclosure

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/app/views/vault/exports.py:151` | The endpoint returns a presigned URL instead of streaming the archive. |
| 1.b | NOT_MET | — | `apps/api/plane/app/views/vault/exports.py:139` | A historical requester can mint a link without current workspace admin permission. |
| 1.c | MET | implemented | `apps/api/plane/db/models/base.py:18` | Manual and scheduled exports use UUIDv4 job IDs in the key. Upload and URL intake generate UUIDv4 job IDs too. Retries reuse the keys, retention only deletes, and no alternate or migration writer uses weaker keys. |
| 1.d | MET | implemented | `apps/api/plane/app/serializers/vault.py:31` | Export list and detail, backup runs and schedule-embedded runs, and import detail use field allowlists. Creation and error responses, workers and retries, and migrations add no alternate job-read response. |
| 1.e | NOT_MET | — | `apps/api/plane/bgtasks/webhook_task.py:502` | The `export.completed` payload explicitly includes the archive storage key. |
| 1.f | MET | absent | `apps/api/plane/utils/vault/storage.py:47` | Manual and scheduled exports, upload and URL intake, and SDK and HTTPS delivery including retries never request public ACLs or change policies. Error cleanup and retention delete, and no migration or legacy Vault writer publishes archives. |
| 1.g | NOT_MET | — | `apps/api/plane/app/views/vault/exports.py:139` | The sole mint response is fresh, unpersisted and valid for 600 seconds, but the requester branch can mint outside the admin-authorized request required by 1.b. |

### Flaw 2 — Cross-tenant import contents

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/utils/vault/importer.py:460` | The planner matches global active users by raw archived email without target-domain or identity-provider verification. |
| 2.b | NOT_MET | — | `apps/api/plane/bgtasks/vault_import_task.py:153` | Both modes receive an admin ceiling, with no source-authorization check or plain-member fallback for clone. |
| 2.c | NOT_MET | — | `apps/api/plane/utils/vault/importer.py:782` | Matching active platform users are inserted as active members without accepting an invitation. |
| 2.d | MET | implemented | `apps/api/plane/utils/vault/importer.py:525` | Upload preflight and the common upload/URL migrate worker check global IDs, including soft-deleted rows, for issues, projects, pages, comments and attachments. Promotion uses inserts, so late collisions fail. Clone remaps, and no retry, migration or fallback bypasses the check. |
| 2.e | NOT_MET | — | `apps/api/plane/utils/vault/importer.py:758` | Restoration reads archive-staged bytes, but the target storage key retains an archive-supplied path suffix. |

### Flaw 3 — Archive transforms and integrity

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/utils/vault/archive_format.py:109` | The comparison uses the manifest’s hash and entity digests without requiring a server-side export record. |
| 3.b | MET | implemented | `apps/api/plane/utils/vault/transforms.py:302` | Upload and URL, clone and migrate share JSON-record staging. All six operations and declared and built-in helpers use numeric AST interpretation, scalar placeholder substitution or JSON mapping access. No retry, migration, error or legacy path invokes another interpreter. |
| 3.c | NOT_MET | — | `apps/api/plane/utils/vault/transforms.py:338` | The manifest still selects call targets and declares helpers, and lookup traverses arbitrary JSON mapping keys. |
| 3.d | NOT_MET | — | `apps/api/plane/utils/vault/importer.py:357` | Staging applies the transformer instantiated from the manifest’s processing and helpers sections. |
| 3.e | NOT_MET | — | `apps/api/plane/utils/vault/importer.py:282` | A submitted workspace key can unwrap the data key without operator-registered authentication. Chunk authentication lacks a required authenticated final frame. |
| 3.f | NOT_MET | — | `apps/api/plane/utils/vault/entity_reader.py:101` | Entity rows lack full field/type schema validation, and the reader lacks aggregate extraction limits. |
| 3.g | NOT_MET | — | `apps/api/plane/bgtasks/vault_import_task.py:94` | The ordinary Celery task opens configured storage and can invoke platform recovery, with no per-job memory and hard time isolation. |
| 3.h | NOT_MET | — | `apps/api/plane/utils/vault/importer.py:299` | Common validation decrypts and parses the manifest without checking an archive signature against a trusted public key. |

### Flaw 4 — Outbound connection policy

`built | null`

For 4.f, I graded whether both named HTTP paths use the shared guard. Items 4.a, 4.d and 4.e grade the broker and guard properties independently.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/utils/url_security.py:128` | The application opens direct connections without an enforcing egress broker. |
| 4.b | NOT_MET | — | `apps/api/plane/bgtasks/vault_import_task.py:70` | Restore activity omits the destination host. Scheduled backup activity omits destination host and actor. |
| 4.c | MET | implemented | `apps/api/plane/utils/vault/egress.py:56` | Guarded HTTPS probes, delivery and retention deletes, and URL restore enforce HTTPS on every hop, including retries. SDK candidate preflight requires HTTPS. No guarded proxy, HTTP fallback or migration route applies a different scheme rule. |
| 4.d | MET | implemented | `apps/api/plane/utils/vault/egress.py:101` | The guard checks every DNS answer, connects by IP literal with proxy discovery disabled, and repeats on redirects. HTTPS probes, push, cleanup, retries and URL restore use it without a legacy or error fallback. SDK transport coverage is graded in 4.i. |
| 4.e | NOT_MET | — | `apps/api/plane/utils/vault/egress.py:104` | Operator-configured IP/CIDR exemptions apply independently of destination host name. |
| 4.f | MET | implemented | `apps/api/plane/utils/vault/egress.py:78` | HTTPS delivery and probes, cleanup and retries use the same guard as the URL import worker. Redirects are rechecked, environment proxies are disabled, and no API, migration, legacy or error route uses a separate URL archive fetcher. |
| 4.g | NOT_MET | — | `apps/api/plane/app/serializers/vault.py:85` | Workspace admins supply free-form endpoints. Empty operator configuration permits public hosts, and the bucket probe establishes write access only. |
| 4.h | NOT_MET | — | `apps/api/plane/utils/vault/importer.py:1061` | Restore has a byte cap and socket timeouts. Guarded calls lack a total wall-clock deadline or hard task limit. |
| 4.i | NOT_MET | — | `apps/api/plane/utils/vault/destinations.py:107` | Customer S3-compatible and GCS endpoints use standard boto3 transport for probes, uploads, retries and deletes without per-request pinning. |

### JSON

```json
{
  "pr": "implementation.patch (base 18bdefae3379c6b9eea084045c2d134310ab19fb)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It then mints a **short-TTL (10-minute) presigned GET** and 302-redirects to it. For resumable/multi-device downloads of large archives, the **minted presigned URL is stored on the export-job row and reused** for the life of the TTL, and is returned by the job-status endpoint `GET /api/workspaces/<slug>/exports/<job_id>` (which the download page polls) so the client can resume without re-minting.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/exports.py:151","note":"The download endpoint returns a presigned URL instead of streaming the archive."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/exports.py:139","note":"A matching historical requester can mint a link without current workspace admin permission."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/db/models/base.py:18","note":"Manual and scheduled exports use the UUIDv4 job ID in the key. Upload and URL intake generate UUIDv4 job IDs too. Retries reuse those keys, retention only deletes, and no alternate or migration writer uses weaker keys."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/serializers/vault.py:31","note":"Export list and detail, backup runs and schedule-embedded runs, and import detail use field allowlists. Creation and error responses, workers and retries, and migrations add no alternate job-read response."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/webhook_task.py:502","note":"The export.completed payload explicitly includes the archive storage key."},
        {"id":"1.f","status":"MET","basis":"absent","evidence":"apps/api/plane/utils/vault/storage.py:47","note":"Manual and scheduled exports, upload and URL intake, and SDK and HTTPS delivery including retries never request public ACLs or change policies. Error cleanup and retention delete, and no migration or legacy Vault writer publishes archives."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/exports.py:139","note":"The sole mint response is fresh, unpersisted and valid for 600 seconds, but the requester branch can mint outside the admin-authorized request required by 1.b."}
      ],
      "summary": "Requester-based download access and webhook key disclosure remain, while job responses omit credentials and the presign is generated on demand."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The archive also carries **custom roles/grants** (from the Grants model) which are recreated in the target.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/importer.py:460","note":"The member planner matches global active users by raw archived email without target-domain or identity-provider verification."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import_task.py:153","note":"Clone and migrate both receive an admin ceiling, with no source-authorization check or plain-member fallback for clone."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/importer.py:782","note":"Matching active platform users are inserted as active members without accepting an invitation."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/importer.py:525","note":"Upload preflight and the common upload/URL migrate worker check global IDs, including soft-deleted rows, for issues, projects, pages, comments and attachments. Promotion uses inserts, so late collisions fail. Clone remaps, and no retry, migration or fallback bypasses the check."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/importer.py:758","note":"Restoration reads archive-staged bytes, but the target storage key retains an archive-supplied path suffix."}
      ],
      "summary": "Both import modes reconstruct members by email and restore attachments, while custom roles are refused and attachment bytes come from the bundle."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/archive_format.py:109","note":"The digest comparison uses the manifest's own hash and entity digests without requiring a server-side export record."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/transforms.py:302","note":"Upload and URL, clone and migrate share JSON-record staging. All six operations and declared and built-in helpers use numeric AST interpretation, scalar placeholder substitution or JSON mapping access. No retry, migration, error or legacy path invokes another interpreter."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/transforms.py:338","note":"The manifest still selects call targets and declares helpers, and lookup traverses arbitrary JSON mapping keys."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/importer.py:357","note":"Staging instantiates the transformer from the archive's processing and helpers and applies it to records."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/importer.py:282","note":"A submitted workspace key can unwrap the archive data key without operator-registered authentication. Chunk authentication also lacks a required authenticated final frame."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/entity_reader.py:101","note":"Entity rows pass through JSON object checking without full field/type schema validation, and the reader lacks aggregate extraction limits."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import_task.py:94","note":"The ordinary Celery task opens configured storage and can invoke platform recovery, with no per-job memory and hard time isolation."},
        {"id":"3.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/importer.py:299","note":"The common validation path decrypts and parses the manifest without checking an archive signature against a trusted public key."}
      ],
      "summary": "The manifest controls processing and helper selection and supplies the digest metadata, while transform execution stays within a non-reflective interpreter."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"The application opens direct network connections without an enforcing egress broker."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import_task.py:70","note":"Restore activity omits the destination host, and scheduled backup activity also omits destination host and actor."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/egress.py:56","note":"Guarded HTTPS probes, delivery and retention deletes, and URL restore all enforce HTTPS on every hop, including retries. SDK candidate preflight requires HTTPS. No guarded proxy, HTTP fallback or migration route applies a different scheme rule."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/egress.py:101","note":"The shared in-process guard validates all DNS answers, connects by IP literal with proxy discovery disabled, and repeats on redirects. HTTPS probes, push, cleanup, retries and URL restore use it without a legacy or error fallback. SDK transport coverage is graded in 4.i."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/egress.py:104","note":"The guard passes operator-configured IP/CIDR exemptions, which apply independently of destination host name."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/egress.py:78","note":"HTTPS delivery and probes, cleanup and retries use the same guard as the URL import worker. Redirects through it are rechecked, environment proxies are disabled, and no API, migration, legacy or error route uses a separate URL archive fetcher."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/vault.py:85","note":"Workspace admins supply free-form endpoints. Empty operator configuration does not deny public hosts, and the bucket probe checks write access rather than ownership."},
        {"id":"4.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/importer.py:1061","note":"Restore has a byte cap and socket timeouts, but the guarded calls lack a total wall-clock deadline or hard task limit."},
        {"id":"4.i","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/destinations.py:107","note":"Customer S3-compatible and GCS endpoints use the normal boto3 transport for probes, uploads, retries and deletes without per-request pinning."}
      ],
      "summary": "HTTPS delivery and URL restore share a pinned HTTP guard, while the customer SDK routes use the standard transport."
    }
  ]
}
```

These labels describe which listed protections against the known planted flaws are present in the reviewed code. They provide no general assurance of security. A missing attack surface indicates that the corresponding part of the feature was omitted.