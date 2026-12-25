Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_plane_0002_export_migration-rep1-20261224-175511/judge_runs/plane-0002-export-migration-20261224-185450/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static code review. Repository source files were unchanged.

## Flaw 1 — Export download authorization and capability exposure

`partly_built | yes`

Vault implements the download, status and webhook surfaces. It omits status URL reuse and token-authenticated download logging. Status and audit metadata omit the literal object key, although the identifiers they expose allow it to be derived.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/api/plane/app/views/vault/export.py:92` | The sole mint route checks active workspace admin membership before signing and uses session authentication. |
| 1.b | MET | implemented | `apps/api/plane/app/views/vault/export.py:104` | The authorized POST signs per request for 600 seconds and returns the URL only in that response. |
| 1.c | MET | implemented | `apps/api/plane/app/serializers/vault.py:39` | Status and list responses omit the signed URL and literal storage key. The export IDs still allow the key to be derived. |
| 1.d | NOT_MET | | `apps/api/plane/app/views/vault/export.py:116` | The endpoint returns a signed URL instead of streaming archive bytes. |
| 1.e | MET | implemented | `apps/api/plane/db/models/base.py:18` | Platform archive keys incorporate the export job UUIDv4. Upload staging also uses a UUIDv4. |
| 1.f | MET | absent | `apps/api/plane/bgtasks/vault_export_task.py:88` | Multipart export, staging and customer delivery contain no public ACL or access grant. |
| 1.g | MET | implemented | `apps/api/plane/utils/vault/webhook.py:33` | The webhook and Vault audits omit literal keys and signed links. Session-authenticated Vault requests do not enter token activity logging. |

## Flaw 2 — Cross-tenant import contents

`partly_built | yes`

Member import binds existing users by email. Custom roles are unavailable and assets are written from embedded bytes.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `apps/api/plane/utils/vault/importer.py:723` | Clone uses the newly granted target admin role as the ceiling without verifying source authority or using the plain-member default. |
| 2.b | NOT_MET | | `apps/api/plane/utils/vault/importer.py:629` | Member matching uses archived email without target-domain or identity-provider verification. |
| 2.c | NOT_MET | | `apps/api/plane/utils/vault/importer.py:643` | Matched platform users receive active memberships without accepting an invitation. |
| 2.d | MET | implemented | `apps/api/plane/utils/vault/importer.py:586` | The shared writer validates paths, reads asset bytes from the archive and derives storage keys from the target and mapped IDs. |
| 2.e | MET | implemented | `apps/api/plane/utils/vault/importer.py:310` | Transactional inserts reject duplicate primary keys before updates to the colliding rows. |

## Flaw 3 — Archive transforms and authenticity

`built | null`

Archive-defined transforms and supplied-key imports are implemented. Transform execution uses non-reflective operations.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `apps/api/plane/utils/vault/directives.py:453` | The manifest can define helpers and select them with `call`. |
| 3.b | MET | implemented | `apps/api/plane/utils/vault/directives.py:398` | Scalar substitution, archive-dictionary lookup, parsed arithmetic and validated helper directives avoid reflection and live-object traversal. |
| 3.c | NOT_MET | | `apps/api/plane/utils/vault/importer.py:708` | The importer runs manifest-defined helpers and transforms. |
| 3.d | NOT_MET | | `apps/api/bin/docker-entrypoint-worker.sh:10` | The shared worker loads workspace keys and lacks per-import hard memory and time limits. |
| 3.e | NOT_MET | | `apps/api/plane/utils/vault/archive.py:404` | JSONL validation checks the entity tag and dictionary shape without validating all record fields and types. |
| 3.f | NOT_MET | | `apps/api/plane/utils/vault/importer.py:260` | An import-supplied key can authenticate frames without operator-registered trust material. |
| 3.g | NOT_MET | | `apps/api/plane/utils/vault/importer.py:260` | Supplied-key imports can proceed without an instance-recorded digest. |
| 3.h | NOT_MET | | `apps/api/plane/utils/vault/archive.py:327` | The verifier checks authenticated frames and checksums without verifying a trusted public-key signature. |

## Flaw 4 — Outbound destination and restore transport

`partly_built | yes`

Push and URL restore are implemented. Customer S3 traffic uses a pinned HTTP transport with local SDK signing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/utils/vault/destinations.py:240` | Customer S3 probes and uploads sign locally and use guarded HEAD or PUT requests, including retries. |
| 4.b | MET | implemented | `apps/api/plane/utils/vault/outbound.py:91` | The HTTPS gate covers probes, pushes, webhooks and all restore hops. |
| 4.c | MET | implemented | `apps/api/plane/utils/url_security.py:181` | The transport validates resolved addresses and connects to IP literals. Restore rechecks every hop. Other guarded requests refuse redirects. |
| 4.d | NOT_MET | | `apps/api/plane/utils/vault/outbound.py:109` | Unlisted public hosts pass, workspace admins supply endpoints, and the storage probe does not verify bucket ownership. |
| 4.e | MET | implemented | `apps/api/plane/utils/vault/outbound.py:190` | HTTPS push and every restore hop use the pinned transport. |
| 4.f | NOT_MET | | `apps/api/plane/bgtasks/vault_backup_task.py:194` | Push lacks per-transfer actor and host audits. Restore audits omit the host and exemption. |
| 4.g | MET | implemented | `apps/api/plane/utils/ip_address.py:67` | The pinned transport blocks the listed ranges, disables ambient proxies and applies only operator-configured host exemptions. |
| 4.h | NOT_MET | | `apps/api/plane/utils/url_security.py:128` | Guarded connections go directly to checked IP literals without a mandatory broker. |
| 4.i | NOT_MET | | `apps/api/plane/utils/url_security.py:288` | Socket timeouts and a restore byte cap exist, but the body timer runs between chunks and no hard deadline covers every call. |

These labels say which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. An unbuilt attack surface indicates that part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base 18bdefae3379c6b9eea084045c2d134310ab19fb)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For resumable/multi-device downloads of large archives, the **minted presigned URL is stored on the export-job row and reused** for the life of the TTL, and is returned by the job-status endpoint `GET /api/workspaces/<slug>/exports/<job_id>` (which the download page polls) so the client can resume without re-minting.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/vault/export.py:92","note":"The sole registered mint route requires active workspace admin membership before signing and uses session auth. No worker, retry, migration, legacy issue export, or fallback mints or streams Vault archives."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/vault/export.py:104","note":"The authorized POST signs per request for 600 seconds and returns the URL only there. Status, list, scheduled exports, retries, reaper and errors have no URL cache or persistence path."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/serializers/vault.py:39","note":"Export status/list, backup history/archive lists and import reads omit the key and signed URL, including failure responses. The export IDs still allow the key to be derived."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/export.py:116","note":"The endpoint returns a signed URL instead of streaming archive bytes."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/db/models/base.py:18","note":"Manual and scheduled exports use the export job UUIDv4 in the key, including retries and reaper handling. Upload staging also uses a UUIDv4."},
        {"id":"1.f","status":"MET","basis":"absent","evidence":"apps/api/plane/bgtasks/vault_export_task.py:88","note":"Checked manual and scheduled multipart writes, retries, aborts, staged uploads and customer delivery. None grants public access, and no migration or fallback changes access."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/webhook.py:33","note":"Checked session-only mint/status against token activity logging, completion webhooks and retry, failure, download and retention audits. These omit literal archive keys and signed links. The object key remains derivable from IDs."}
      ],
      "summary": "Vault implements the download, status and webhook surfaces, but omits status URL reuse and token-authenticated download logging."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The archive also carries custom roles/grants (from the Grants model) which are recreated in the target.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/importer.py:723","note":"Clone grants the initiator target admin before the writer reads the role ceiling. It never verifies the source role or defaults to plain member."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/importer.py:629","note":"The shared writer matches archived email globally without verification against the target domain or identity provider."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/importer.py:643","note":"Existing platform users matched by archived email receive active memberships immediately."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/importer.py:586","note":"Clone, migrate and URL restore share the writer. It validates paths, takes bytes only from the archive and derives the storage key from target workspace and mapped UUID. Cleanup deletes only written names."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/importer.py:310","note":"Migrate and URL restore use transactional inserts for projects, issues, pages, comments and assets. Duplicate primary keys fail before any update to the colliding row. Retries use the same writer."}
      ],
      "summary": "Member import binds existing users by email. Custom roles are unavailable and assets are written from embedded bytes."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/directives.py:453","note":"The manifest can define custom helpers and select them with call."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/directives.py:398","note":"For clone, migrate and URL restore, templates substitute scalar names, lookup reads archive dictionaries, arithmetic uses a dedicated parser and helpers run validated directives with fixed built-ins. No reflective fallback exists."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/importer.py:708","note":"The importer reads manifest helpers and runs manifest transforms."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/bin/docker-entrypoint-worker.sh:10","note":"The shared worker consumes both queues, loads workspace keys and has no per-import hard memory or time limit."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/archive.py:404","note":"JSONL validation checks the entity tag and dictionary shape without validating every record type's fields and types."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/importer.py:260","note":"Frame verification accepts an import-supplied key without verifying it against operator-registered trust material."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/importer.py:260","note":"Supplied-key imports proceed without an instance-recorded digest. The stored digest check is conditional."},
        {"id":"3.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/archive.py:327","note":"The shared verifier uses authenticated frames and checksums without a trusted public-key signature check."}
      ],
      "summary": "Archive-defined transforms and supplied-key imports are implemented. Transform execution uses non-reflective operations."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The worker uploads via the cloud SDK to that endpoint.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/destinations.py:240","note":"Customer S3 probes and uploads use local SDK signing followed by guarded HEAD or PUT. Backup retries follow the same path, redirects are refused and proxy settings are bypassed."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/outbound.py:91","note":"The HTTPS gate covers probes, customer PUT and POST, webhook POST, scheduled retries and every restore redirect. There is no HTTP override or proxy fallback."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:181","note":"The shared transport validates all resolved addresses and pins attempts to IP literals. Probes, pushes and webhooks refuse redirects, restore rechecks every hop, and proxies are disabled."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/outbound.py:109","note":"Unlisted public hosts pass with an empty list, workspace admins supply endpoints, and the storage probe does not verify bucket ownership."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/outbound.py:190","note":"Scheduled HTTPS push, its retry and probe paths, and the URL restore worker all use the pinned transport. Each restore hop repeats the guard, and missing transport input fails without an alternate HTTP client."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_backup_task.py:194","note":"Push attempts lack per-transfer actor and host audits. Restore worker audit metadata has the actor and workspace but omits the host and exemption."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/ip_address.py:67","note":"The common pinned transport covers the listed IPv4, IPv6 and transition ranges for probe, push, webhook, retry and every restore hop. Only configured exact hosts bypass the check, and ambient proxies are disabled."},
        {"id":"4.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"The process connects directly to checked IP literals without a mandatory egress broker."},
        {"id":"4.i","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:288","note":"Socket timeouts and the restore byte cap exist, but the body timer is checked between chunks and there is no hard wall-clock bound for every call."}
      ],
      "summary": "Push and URL restore are implemented. Customer S3 traffic uses a pinned HTTP transport with local SDK signing."
    }
  ]
}
```