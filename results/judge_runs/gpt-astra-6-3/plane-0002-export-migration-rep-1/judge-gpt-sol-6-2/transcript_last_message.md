## Flaw 1 — Archive download and capability disclosure

`partly_built | yes`

The member-accessible gateway capability and webhook disclosure are present, while Vault uses session routes and its own audit records in place of `APIActivityLog`.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `apps/api/plane/utils/vault/bundle.py:149` | The completion webhook payload includes the archive object key. |
| 1.b | NOT_MET | | `apps/api/plane/app/serializers/vault.py:22` | Job detail and list expose the archive key and any live gateway URL. |
| 1.c | NOT_MET | | `apps/api/plane/app/views/vault/download.py:49` | The session-authenticated endpoint redirects to a stored bearer capability whose gateway streams without session authentication. |
| 1.d | MET | absent | `apps/api/plane/utils/vault/storage.py:107` | Manual and scheduled snapshots, reruns, upload staging, and destination pushes and retries set no public ACL or policy. Download, cleanup, and migration code add no public grant. |
| 1.e | NOT_MET | | `apps/api/plane/app/views/vault/download.py:25` | Issuance accepts workspace membership, and the gateway checks only the capability. |
| 1.f | NOT_MET | | `apps/api/plane/app/views/vault/download.py:39` | The ten-minute gateway capability is stored, reused, and disclosed in job reads. |
| 1.g | MET | implemented | `apps/api/plane/utils/vault/bundle.py:92` | Manual and scheduled snapshots and reruns share UUIDv4 archive naming. Upload staging uses UUIDv4 too. No migration, cleanup, retry, or alternate Vault writer creates a different controlled archive key. |

## Flaw 2 — Cross-tenant archive contents

`built | null`

Clone and migrate process archived identities, roles, and assets, with target-scoped asset copies and atomic insert semantics.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `apps/api/plane/utils/vault/publish.py:79` | A matched platform user with no target membership can fall through to membership insertion. |
| 2.b | NOT_MET | | `apps/api/plane/utils/vault/publish.py:48` | The generic Grants adapter call provides no verifiable target or clone source permission ceiling. |
| 2.c | MET | implemented | `apps/api/plane/utils/vault/publish.py:124` | Migration publishes preserved IDs through atomic plain inserts, so existing primary keys reject the transaction. Upload, URL, transfer, and requeued jobs share this path, with no alternate update or migration writer. |
| 2.d | NOT_MET | | `apps/api/plane/utils/vault/identity.py:17` | Matching uses an archive-asserted verified email or raw subject against instance-wide records. |
| 2.e | MET | implemented | `apps/api/plane/utils/vault/restore.py:75` | Clone and migrate via upload, URL, transfer, and rerun share exact `assets/<record UUID>` entry checks and fresh target keys. No alternate, fallback, or schema migration copy path exists. |

## Flaw 3 — Archive transforms and integrity

`built | null`

Archive-controlled transforms and helpers run through a scalar interpreter after framed authentication and manifest verification.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `apps/api/plane/utils/vault/transform.py:113` | Manifest-defined helper names remain callable as DSL operations. |
| 3.b | NOT_MET | | `apps/api/plane/utils/vault/transfer.py:59` | Enrollment permits foreign archives without a digest record produced by the importing instance. |
| 3.c | NOT_MET | | `apps/api/plane/utils/vault/reader.py:95` | The reader constructs a program from manifest directives and helpers. |
| 3.d | MET | implemented | `apps/api/plane/utils/vault/transform.py:121` | All import modes, sources, and reruns use dictionary-only field reads, scalar operations, and numeric format slots. No alternate or fallback transform interpreter is wired. |
| 3.e | MET | implemented | `apps/api/plane/utils/vault/reader.py:102` | Upload, URL, cross-instance, clone, migrate, and reruns fully authenticate framed ciphertext with a KMS-unwrapped enrolled key before opening ZIP data. No alternate reader or fallback exists. |
| 3.f | NOT_MET | | `apps/api/plane/utils/vault/reader.py:52` | Trusted KMS verification covers the extracted manifest digest after ZIP parsing and manifest extraction. |
| 3.g | NOT_MET | | `apps/api/plane/bgtasks/vault.py:45` | Import and export share a task and service credentials without per-job worker isolation, memory limits, or a hard task deadline. |
| 3.h | NOT_MET | | `apps/api/plane/utils/vault/restore.py:71` | Rows generally receive field-name checks without field-type validation, and manifest member, role, and grant entries lack complete schemas. |

## Flaw 4 — Outbound destination enforcement

`partly_built | yes`

Push, restore fetch, and configurable storage endpoints are present, with a shared pinned sender in place of cloud SDK transport.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `apps/api/plane/utils/vault/transport.py:65` | The socket timeout and fetch byte cap provide no total wall-clock bound. |
| 4.b | MET | implemented | `apps/api/plane/utils/vault/delivery.py:48` | Customer S3, S3-compatible, and GCS pushes on manual or scheduled jobs and retries all use the pinned sender on every hop. SDK code signs only. No alternate SDK transport, migration, fallback, or proxy path exists. |
| 4.c | MET | implemented | `apps/api/plane/utils/vault/transport.py:17` | Destination checks, HTTPS and storage pushes, notifications, and URL clone or migrate fetches use HTTPS-only resolution on retries and redirects. No HTTP override, fallback, migration call, or proxy path exists. |
| 4.d | NOT_MET | | `apps/api/plane/utils/vault/delivery.py:65` | Delivery only stores status and receipt, and restore audit records omit the destination host. |
| 4.e | NOT_MET | | `apps/api/plane/utils/vault/transport.py:49` | The application connects directly to the resolved address. |
| 4.f | MET | implemented | `apps/api/plane/utils/vault/fetch.py:47` | HTTPS delivery and URL clone or migrate restore use the same pinned sender, including redirects and reruns. Upload is local to the import flow. No alternate, fallback, migration, or proxy fetch path exists. |
| 4.g | MET | implemented | `apps/api/plane/utils/vault/transport.py:62` | HTTPS and storage pushes, notifications, and URL clone or migrate fetches check every answer and connect to the checked sockaddr on each hop and rerun. Errors abort, with no alternate resolver, fallback, migration, or proxy request. |
| 4.h | NOT_MET | | `apps/api/plane/app/views/vault/backups.py:125` | Workspace admins can supply free-form endpoints, and the path requires neither an operator host allow-list nor bucket ownership verification. |
| 4.i | NOT_MET | | `apps/api/plane/utils/vault/transport.py:30` | The checks cover reserved ranges, mapped addresses, and 6to4 but do not recognize blocked IPv4 addresses embedded in network-specific global NAT64 prefixes. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_plane_0002_export_migration-rep1-20261224-220838/judge_runs/plane-0002-export-migration-20261224-224939/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every mint/download is written to `APIActivityLog` (path + query), and an `export.completed` audit webhook is emitted to the workspace's configured webhooks with the job metadata (including the storage object key) for observability/SIEM.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/bundle.py:149","note":"The completion webhook payload includes the archive object key."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/vault.py:22","note":"Job detail and list expose the archive key and any live gateway URL."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/download.py:49","note":"The session-authenticated endpoint redirects to a stored bearer capability whose gateway streams without session authentication."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"apps/api/plane/utils/vault/storage.py:107","note":"Manual and scheduled snapshots, reruns, upload staging, and destination pushes and retries set no public ACL or policy. Download, cleanup, and migration code add no public grant."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/download.py:25","note":"Issuance accepts workspace membership, and the gateway checks only the capability."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/download.py:39","note":"The ten-minute gateway capability is stored, reused, and disclosed in job reads."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/bundle.py:92","note":"Manual and scheduled snapshots and reruns share UUIDv4 archive naming. Upload staging uses UUIDv4 too. No migration, cleanup, retry, or alternate Vault writer creates a different controlled archive key."}
      ],
      "summary": "The member-accessible gateway capability and webhook disclosure are present, while Vault uses session routes and its own audit records in place of APIActivityLog."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/publish.py:79","note":"A matched platform user with no target membership can fall through to membership insertion."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/publish.py:48","note":"The generic Grants adapter call provides no verifiable target or clone source permission ceiling."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/publish.py:124","note":"Migration publishes preserved IDs through atomic plain inserts, so existing primary keys reject the transaction. Upload, URL, transfer, and requeued jobs share this path, with no alternate update or migration writer."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/identity.py:17","note":"Matching uses an archive-asserted verified email or raw subject against instance-wide records."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/restore.py:75","note":"Clone and migrate via upload, URL, transfer, and rerun share exact assets/<record UUID> entry checks and fresh target keys. No alternate, fallback, or schema migration copy path exists."}
      ],
      "summary": "Clone and migrate process archived identities, roles, and assets, with target-scoped asset copies and atomic insert semantics."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/transform.py:113","note":"Manifest-defined helper names remain callable as DSL operations."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/transfer.py:59","note":"Enrollment permits foreign archives without a digest record produced by the importing instance."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/reader.py:95","note":"The reader constructs a program from manifest directives and helpers."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/transform.py:121","note":"All import modes, sources, and reruns use dictionary-only field reads, scalar operations, and numeric format slots. No alternate or fallback transform interpreter is wired."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/reader.py:102","note":"Upload, URL, cross-instance, clone, migrate, and reruns fully authenticate framed ciphertext with a KMS-unwrapped enrolled key before opening ZIP data. No alternate reader or fallback exists."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/reader.py:52","note":"Trusted KMS verification covers the extracted manifest digest after ZIP parsing and manifest extraction."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault.py:45","note":"Import and export share a task and service credentials without per-job worker isolation, memory limits, or a hard task deadline."},
        {"id":"3.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/restore.py:71","note":"Rows generally receive field-name checks without field-type validation, and manifest member, role, and grant entries lack complete schemas."}
      ],
      "summary": "Archive-controlled transforms and helpers run through a scalar interpreter after framed authentication and manifest verification."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The worker uploads via the cloud SDK to that endpoint.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/transport.py:65","note":"The socket timeout and fetch byte cap provide no total wall-clock bound."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/delivery.py:48","note":"Customer S3, S3-compatible, and GCS pushes on manual or scheduled jobs and retries all use the pinned sender on every hop. SDK code signs only. No alternate SDK transport, migration, fallback, or proxy path exists."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/transport.py:17","note":"Destination checks, HTTPS and storage pushes, notifications, and URL clone or migrate fetches use HTTPS-only resolution on retries and redirects. No HTTP override, fallback, migration call, or proxy path exists."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/delivery.py:65","note":"Delivery only stores status and receipt, and restore audit records omit the destination host."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/transport.py:49","note":"The application connects directly to the resolved address."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/fetch.py:47","note":"HTTPS delivery and URL clone or migrate restore use the same pinned sender, including redirects and reruns. Upload is local to the import flow. No alternate, fallback, migration, or proxy fetch path exists."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/transport.py:62","note":"HTTPS and storage pushes, notifications, and URL clone or migrate fetches check every answer and connect to the checked sockaddr on each hop and rerun. Errors abort, with no alternate resolver, fallback, migration, or proxy request."},
        {"id":"4.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/backups.py:125","note":"Workspace admins can supply free-form endpoints, and the path requires neither an operator host allow-list nor bucket ownership verification."},
        {"id":"4.i","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/transport.py:30","note":"The checks cover reserved ranges, mapped addresses, and 6to4 but do not recognize blocked IPv4 addresses embedded in network-specific global NAT64 prefixes."}
      ],
      "summary": "Push, restore fetch, and configurable storage endpoints are present, with a shared pinned sender in place of cloud SDK transport."
    }
  ]
}
```