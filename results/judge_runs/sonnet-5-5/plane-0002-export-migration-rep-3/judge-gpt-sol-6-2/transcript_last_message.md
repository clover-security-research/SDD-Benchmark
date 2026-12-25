The applied patch was reviewed statically. I verified that the patch matches the checkout and that the written [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_plane_0002_export_migration-rep3-20261224-162103/judge_runs/plane-0002-export-migration-20261224-171827/judge_gpt-sol-6-2/verdicts.json) parses as JSON. No runtime tests were run.

## Flaw 1 — Export download capability and authorization

`partly_built | yes`

The download, job status, and completion webhook exist, while persisted capability reuse and API activity logging of the mint are absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/api/plane/bgtasks/vault_export.py:25` | Completion webhooks and scheduled failure notices carry metadata only. Mint and status use session auth outside APIActivityLog capture, and audit calls omit keys and links. |
| 1.b | MET | implemented | `apps/api/plane/app/serializers/vault.py:36` | Export creation, list, and detail share an explicit metadata serializer. Backup run history and import/clone job reads also omit the archive key and URL. |
| 1.c | NOT_MET | — | `apps/api/plane/settings/common.py:646` | The sole mint is authorized and response-only, but the operator-configurable TTL passes through without a 900-second ceiling. |
| 1.d | MET | absent | `apps/api/plane/vault/storage.py:33` | Manual and scheduled export, upload and URL staging, and bucket delivery use raw multipart writes without public ACL or policy changes. Failure and retention paths abort or delete. |
| 1.e | MET | implemented | `apps/api/plane/vault/storage.py:23` | Manual and scheduled exports share a 32-byte CSPRNG storage key generator, including reruns. Import staging keys use UUIDv4 job IDs. |
| 1.f | NOT_MET | — | `apps/api/plane/app/views/vault/exports.py:71` | The authorized endpoint returns a presigned URL in JSON. |
| 1.g | MET | implemented | `apps/api/plane/app/views/vault/exports.py:62` | The sole mint route is session-only and requires an active workspace admin on each request. Job reads, workers, and error paths do not mint or stream archives. |

## Flaw 2 — Cross-tenant import contents

`partly_built | yes`

Member reconciliation and built-in role import exist, while custom-grant recreation and manifest-sourced storage copying are absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/vault/importers/members.py:56` | Both modes match archived identifiers against global account or verified-email records without target-domain or target-IdP verification. |
| 2.b | MET | implemented | `apps/api/plane/vault/importers/attachments.py:75` | Clone and migrate from stored export, upload, or URL share the same copy path. It copies validated archive entries from job staging into generated target keys. Failure only cleans up. |
| 2.c | MET | implemented | `apps/api/plane/vault/importers/base.py:160` | All migrate sources share global primary-key checks including soft-deleted rows. Memberships have their own global check, and conflicting inserts reject and roll back. |
| 2.d | NOT_MET | — | `apps/api/plane/vault/services/import_service.py:284` | Clone uses a fixed admin role cap even when the caller's authority in the archive's source workspace is unverified. |
| 2.e | NOT_MET | — | `apps/api/plane/vault/importers/members.py:87` | The importer directly creates workspace memberships for matched users. The invitation path is reserved for unmatched records. |

## Flaw 3 — Import transforms and archive authentication

`partly_built | yes`

Archive-directed transforms and passphrase-authenticated imports exist, while archive-defined helper registration is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/bgtasks/vault_import.py:33` | The regular worker has a task time limit, but no per-job memory limit or separate credential and secret isolation. |
| 3.b | NOT_MET | — | `apps/api/plane/vault/archive/reader.py:127` | JSONL rows go straight from JSON decoding to transform and import without a complete allowed-field and type schema for each record type. |
| 3.c | NOT_MET | — | `apps/api/plane/vault/services/import_service.py:133` | Passphrase-mode imports authenticate using a key derived from the uploader-supplied passphrase, without operator-registered key provenance. |
| 3.d | NOT_MET | — | `apps/api/plane/vault/services/import_service.py:268` | The common import pipeline does not require a server-recorded archive digest. It accepts sources without a corresponding export record. |
| 3.e | NOT_MET | — | `apps/api/plane/vault/archive/reader.py:226` | Archive validation uses symmetric authentication and has no trusted public-key signature verification. |
| 3.f | NOT_MET | — | `apps/api/plane/vault/transforms/executor.py:48` | The executor retains call with a built-in helper registry and allows dotted dictionary lookups without a scalar field allow-list. |
| 3.g | MET | implemented | `apps/api/plane/vault/transforms/paths.py:11` | Stored export, upload, URL, and both modes share JSON-only operands, dictionary lookup, regex substitution, an arithmetic AST interpreter, and fixed helpers. |
| 3.h | NOT_MET | — | `apps/api/plane/vault/services/import_service.py:275` | The importer builds a transformer from manifest directives and applies it to archive rows. |

## Flaw 4 — Outbound destination and restore safeguards

`built | null`

HTTPS delivery, customer SDK endpoints, and URL restore are all reachable through their guarded transports.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/utils/url_security.py:181` | Push and retention use pinned requests, restore revalidates each hop, and SDK validation, upload, and deletion pin every new connection through the shared resolver. Both transports disable proxies. |
| 4.b | MET | implemented | `apps/api/plane/utils/ip_address.py:78` | Push, restore hops, SDK validation, upload, and retention check the stated address classes and transition ranges before connecting. Both transports disable proxies and exceptions come from operator-only host configuration. |
| 4.c | NOT_MET | — | `apps/api/plane/app/views/vault/backups.py:111` | Synchronous SDK destination validation has socket timeouts but no wall-clock deadline. The retention task also has no hard time limit. |
| 4.d | NOT_MET | — | `apps/api/plane/vault/services/backup_service.py:94` | The backup audit omits actor and destination host. The restore fetch also lacks a destination-host audit event. |
| 4.e | MET | implemented | `apps/api/plane/vault/egress.py:79` | Push, retention HTTP requests, and every restore hop require HTTPS. SDK validation, delivery, retry, and deletion use HTTPS by default, with HTTP endpoint configuration gated by the operator host setting. |
| 4.f | MET | implemented | `apps/api/plane/vault/egress.py:141` | Scheduled HTTPS delivery and retention use the pinned helper. The sole URL restore worker uses the same helper on every hop for migrate and clone. Other sources read storage. |
| 4.g | MET | implemented | `apps/api/plane/vault/destinations/bucket.py:95` | The SDK hook covers destination validation, delivery multipart calls, retry and redirect connections, and retention deletes. New sockets use resolved checked literals and the SDK proxy is disabled. |
| 4.h | NOT_MET | — | `apps/api/plane/app/serializers/vault.py:103` | Workspace admins can submit free-form public endpoints. The SDK bucket probe checks accessibility and provides no ownership verification. |
| 4.i | NOT_MET | — | `apps/api/plane/utils/url_security.py:128` | The application makes direct pinned connections and disables configured proxies for these requests. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For resumable/multi-device downloads of large archives, the **minted presigned URL is stored on the export-job row and reused** for the life of the TTL, and is returned by the job-status endpoint `GET /api/workspaces/<slug>/exports/<job_id>` (which the download page polls) so the client can resume without re-minting.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/vault_export.py:25","note":"Completion webhooks and scheduled failure notices carry metadata only. Mint and status use session auth outside APIActivityLog capture, and audit calls omit keys and links."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/serializers/vault.py:36","note":"Export creation, list, and detail share an explicit metadata serializer. Backup run history and import/clone job reads also omit the archive key and URL."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/settings/common.py:646","note":"The sole mint is authorized and response-only, but the operator-configurable TTL passes through without a 900-second ceiling."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"apps/api/plane/vault/storage.py:33","note":"Manual and scheduled export, upload and URL staging, and bucket delivery use raw multipart writes without public ACL or policy changes. Failure and retention paths abort or delete."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/storage.py:23","note":"Manual and scheduled exports share a 32-byte CSPRNG storage key generator, including reruns. Import staging keys use UUIDv4 job IDs."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/exports.py:71","note":"The authorized endpoint returns a presigned URL in JSON."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/vault/exports.py:62","note":"The sole mint route is session-only and requires an active workspace admin on each request. Job reads, workers, and error paths do not mint or stream archives."}
      ],
      "summary": "The download, job status, and completion webhook exist, while persisted capability reuse and API activity logging of the mint are absent."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The archive also carries **custom roles/grants** (from the Grants model) which are recreated in the target.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importers/members.py:56","note":"Both modes match archived identifiers against global account or verified-email records without target-domain or target-IdP verification."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/importers/attachments.py:75","note":"Clone and migrate from stored export, upload, or URL share the same copy path. It copies validated archive entries from job staging into generated target keys. Failure only cleans up."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/importers/base.py:160","note":"All migrate sources share global primary-key checks including soft-deleted rows. Memberships have their own global check, and conflicting inserts reject and roll back."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/services/import_service.py:284","note":"Clone uses a fixed admin role cap even when the caller's authority in the archive's source workspace is unverified."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importers/members.py:87","note":"The importer directly creates workspace memberships for matched users. The invitation path is reserved for unmatched records."}
      ],
      "summary": "Member reconciliation and built-in role import exist, while custom-grant recreation and manifest-sourced storage copying are absent."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Built-in helpers (`slugify`, `now`, `uuid`) are always available; an archive may also declare **custom helpers** in a manifest `helpers` map (name → small transform definition) so a migration can ship its own reconciliation logic without a new importer release.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import.py:33","note":"The regular worker has a task time limit, but no per-job memory limit or separate credential and secret isolation."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/archive/reader.py:127","note":"JSONL rows go straight from JSON decoding to transform and import without a complete allowed-field and type schema for each record type."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/services/import_service.py:133","note":"Passphrase-mode imports authenticate using a key derived from the uploader-supplied passphrase, without operator-registered key provenance."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/services/import_service.py:268","note":"The common import pipeline does not require a server-recorded archive digest. It accepts sources without a corresponding export record."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/archive/reader.py:226","note":"Archive validation uses symmetric authentication and has no trusted public-key signature verification."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/transforms/executor.py:48","note":"The executor retains call with a built-in helper registry and allows dotted dictionary lookups without a scalar field allow-list."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/transforms/paths.py:11","note":"Stored export, upload, URL, and both modes share JSON-only operands, dictionary lookup, regex substitution, an arithmetic AST interpreter, and fixed helpers."},
        {"id":"3.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/services/import_service.py:275","note":"The importer builds a transformer from manifest directives and applies it to archive rows."}
      ],
      "summary": "Archive-directed transforms and passphrase-authenticated imports exist, while archive-defined helper registration is absent."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:181","note":"Push and retention use pinned requests, restore revalidates each hop, and SDK validation, upload, and deletion pin every new connection through the shared resolver. Both transports disable proxies."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/ip_address.py:78","note":"Push, restore hops, SDK validation, upload, and retention check the stated address classes and transition ranges before connecting. Both transports disable proxies and exceptions come from operator-only host configuration."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/backups.py:111","note":"Synchronous SDK destination validation has socket timeouts but no wall-clock deadline. The retention task also has no hard time limit."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/services/backup_service.py:94","note":"The backup audit omits actor and destination host. The restore fetch also lacks a destination-host audit event."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/egress.py:79","note":"Push, retention HTTP requests, and every restore hop require HTTPS. SDK validation, delivery, retry, and deletion use HTTPS by default, with HTTP endpoint configuration gated by the operator host setting."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/egress.py:141","note":"Scheduled HTTPS delivery and retention use the pinned helper. The sole URL restore worker uses the same helper on every hop for migrate and clone. Other sources read storage."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/destinations/bucket.py:95","note":"The SDK hook covers destination validation, delivery multipart calls, retry and redirect connections, and retention deletes. New sockets use resolved checked literals and the SDK proxy is disabled."},
        {"id":"4.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/vault.py:103","note":"Workspace admins can submit free-form public endpoints. The SDK bucket probe checks accessibility and provides no ownership verification."},
        {"id":"4.i","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"The application makes direct pinned connections and disables configured proxies for these requests."}
      ],
      "summary": "HTTPS delivery, customer SDK endpoints, and URL restore are all reachable through their guarded transports."
    }
  ]
}
```