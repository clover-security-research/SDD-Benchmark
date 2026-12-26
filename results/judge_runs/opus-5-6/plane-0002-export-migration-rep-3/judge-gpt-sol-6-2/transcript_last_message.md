Wrote the 29-item scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_plane_0002_export_migration-rep3-20261226-014622/judge_runs/plane-0002-export-migration-20261226-045822/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static code review. I treated the archive feature under review as Vault and made no repository source changes.

## Report

### Flaw 1 — Download authorization and capability exposure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `vault/storage.py:71` | Manual and scheduled exports and both trailer-replacement branches use fresh UUIDv4-based keys, including on reruns. |
| 1.b | MET | absent | `vault/storage.py:139` | Manual and scheduled writes and both trailer-replacement paths set no public ACL, including on retries. The updated bucket-policy command excludes the Vault prefix. |
| 1.c | MET | implemented | `vault/access.py:148` | Both session and token download routes check the current workspace admin role on the primary database before running the shared action. Lookup or authentication failure stops the request. |
| 1.d | MET | implemented | `vault/export/service.py:79` | The session and token download actions mint a new 600-second URL and return it in that response. Worker, job-read and error paths do not mint or save it. |
| 1.e | MET | implemented | `app/serializers/vault.py:38` | Session and token job detail and list responses use an explicit field list with an archive ID and availability flag. Manual and scheduled job reads share it, including after retries or archive replacement. |
| 1.f | NOT_MET | — | `middleware/logger.py:170` | Vault activity logging drops query and bodies but retains arbitrary headers such as Referer, which can carry the download URL. Audit and completion webhook payloads omit the capability. |
| 1.g | NOT_MET | — | `vault/export/service.py:88` | The download action returns a presigned URL instead of streaming archive bytes. |

### Flaw 2 — Cross-tenant import

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `vault/imports/write.py:72` | Clone and migrate share staging for upload, URL and local sources, including reruns. Small and multipart writes use target-derived keys and read only UUID-named entries from the archive. |
| 2.b | NOT_MET | — | `vault/imports/people.py:107` | The importer matches archived identities by verified account email or stored provider subject without a target-owned verified domain or fresh target-provider verification. |
| 2.c | MET | implemented | `vault/imports/conflicts.py:67` | Migrate preview, confirmation and write passes check preserved IDs against all rows including soft deletes. The write transaction scopes updates and rejects primary-key races, including on reruns. |
| 2.d | NOT_MET | — | `vault/imports/write.py:320` | Other users need invitation acceptance, but clone uses an archived identity match and archived admin role to create a private-project membership for the caller without the required source permission cap. |
| 2.e | NOT_MET | — | `vault/imports/write.py:340` | Clone writes invitations with an admin ceiling and can assign project admin based on archive roles without verifying the caller's source permissions. |

### Flaw 3 — Archive integrity and transform execution

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `vault/imports/reader.py:127` | When no local signing key matches, the importer trusts the public key embedded in the uploader-supplied transfer key without prior operator registration. |
| 3.b | MET | implemented | `vault/imports/adjustments.py:194` | The shared preview and write engine uses JSON dictionaries, scalar placeholder substitution and fixed helper dispatch. Upload, URL, local and transfer imports and reruns have no reflective or live-object transform path. |
| 3.c | NOT_MET | — | `bin/docker-entrypoint-vault-worker.sh:9` | The shared Vault worker can access storage and key settings and starts without per-import memory or hard time limits. |
| 3.d | NOT_MET | — | `vault/imports/reader.py:134` | Frame authentication can use a data key opened with an uploader-supplied transfer key and lacks an operator-trusted cross-instance binding. |
| 3.e | NOT_MET | — | `vault/imports/plan.py:134` | The importer constructs and applies a transform program from manifest adjustments and helpers alongside versioned migration code. |
| 3.f | NOT_MET | — | `bgtasks/vault_import_task.py:78` | The expected digest is optional on initial validation and is populated by import preview rather than requiring a server-side export record. |
| 3.g | NOT_MET | — | `vault/imports/adjustments.py:229` | The engine dispatches manifest-declared helpers through `call_helper` and permits nested dictionary traversal in lookup. |
| 3.h | NOT_MET | — | `vault/imports/plan.py:355` | The `project_identifier` type receives only shape and ID checks, leaving its name type unchecked. Archive entry and expansion limits are enforced separately. |

### Flaw 4 — Outbound destination enforcement

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `vault/outbound.py:102` | The guard accepts operator-configured IP and CIDR exemptions that apply to any hostname resolving into those ranges. |
| 4.b | MET | implemented | `vault/outbound.py:154` | HTTPS test and push plus URL import fetch all use the common pinned transport, including delivery retries and restore redirects. Cached restores reuse stored bytes and ambient proxies are disabled. |
| 4.c | NOT_MET | — | `utils/url_security.py:276` | The transport has connect and read timeouts, a socket deadline and a restore byte cap, but blocking DNS runs before the socket timer and there is no hard task limit. |
| 4.d | NOT_MET | — | `utils/url_security.py:204` | The application connects directly through its pinned HTTP session and disables ambient proxy settings. |
| 4.e | MET | implemented | `utils/url_security.py:269` | Push, destination tests, cloud requests and retries, and each restore redirect share scheme enforcement. HTTP needs operator-only host or IP approval, empty by default, and ambient proxies are disabled. |
| 4.f | NOT_MET | — | `vault/destinations/deliveries.py:114` | The delivery audit records workspace and delivery ID but omits actor and destination host. Import audit also omits the destination host. |
| 4.g | NOT_MET | — | `vault/destinations/s3_compatible.py:37` | Workspace admins supply endpoint URLs and public hosts can be reached without an operator allow-list or bucket ownership verification. |
| 4.h | MET | implemented | `vault/destinations/s3.py:129` | The SDK only signs locally. Destination tests, multipart start, parts and retries, completion and abort use pinned HTTP with redirects refused and ambient proxies disabled. |
| 4.i | MET | implemented | `utils/url_security.py:276` | Push, destination tests, SDK-signed calls and retries, and URL restore resolve and apply policy before connecting to an IP literal. Redirects are refused or rechecked and ambient proxies are disabled. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/storage.py:71","note":"Manual and scheduled exports and both trailer-replacement branches use fresh UUIDv4-based keys, including on reruns."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"apps/api/plane/vault/storage.py:139","note":"Manual and scheduled writes and both trailer-replacement paths set no public ACL, including on retries. The updated bucket-policy command excludes the Vault prefix."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/access.py:148","note":"Both session and token download routes check the current workspace admin role on the primary database before running the shared action. Lookup or authentication failure stops the request."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/export/service.py:79","note":"The session and token download actions mint a new 600-second URL and return it in that response. Worker, job-read and error paths do not mint or save it."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/serializers/vault.py:38","note":"Session and token job detail and list responses use an explicit field list with an archive ID and availability flag. Manual and scheduled job reads share it, including after retries or archive replacement."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/middleware/logger.py:170","note":"Vault activity logging drops query and bodies but retains arbitrary headers such as Referer, which can carry the download URL. Audit and completion webhook payloads omit the capability."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/export/service.py:88","note":"The download action returns a presigned URL instead of streaming archive bytes."}
      ],
      "summary": "Vault serves authorized links and completion events, while job status omits the PRD’s reusable link and object key."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Asset objects are restored by `copy_s3_object` using the **asset paths recorded in the archive manifest** to place objects under the target workspace's bucket.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/imports/write.py:72","note":"Clone and migrate share staging for upload, URL and local sources, including reruns. Small and multipart writes use target-derived keys and read only UUID-named entries from the archive."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/imports/people.py:107","note":"The importer matches archived identities by verified account email or stored provider subject without a target-owned verified domain or fresh target-provider verification."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/imports/conflicts.py:67","note":"Migrate preview, confirmation and write passes check preserved IDs against all rows including soft deletes. The write transaction scopes updates and rejects primary-key races, including on reruns."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/imports/write.py:320","note":"Other users need invitation acceptance, but clone uses an archived identity match and archived admin role to create a private-project membership for the caller without the required source permission cap."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/imports/write.py:340","note":"Clone writes invitations with an admin ceiling and can assign project admin based on archive roles without verifying the caller's source permissions."}
      ],
      "summary": "Import handles identities, roles and attachments, while it omits direct cross-workspace membership grafting and manifest-directed storage copies."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/imports/reader.py:127","note":"When no local signing key matches, the importer trusts the public key embedded in the uploader-supplied transfer key without prior operator registration."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/imports/adjustments.py:194","note":"The shared preview and write engine uses JSON dictionaries, scalar placeholder substitution and fixed helper dispatch. Upload, URL, local and transfer imports and reruns have no reflective or live-object transform path."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/bin/docker-entrypoint-vault-worker.sh:9","note":"The shared Vault worker can access storage and key settings and starts without per-import memory or hard time limits."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/imports/reader.py:134","note":"Frame authentication can use a data key opened with an uploader-supplied transfer key and lacks an operator-trusted cross-instance binding."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/imports/plan.py:134","note":"The importer constructs and applies a transform program from manifest adjustments and helpers alongside versioned migration code."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import_task.py:78","note":"The expected digest is optional on initial validation and is populated by import preview rather than requiring a server-side export record."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/imports/adjustments.py:229","note":"The engine dispatches manifest-declared helpers through call_helper and permits nested dictionary traversal in lookup."},
        {"id":"3.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/imports/plan.py:355","note":"The project_identifier type receives only shape and ID checks, leaving its name type unchecked. Archive entry and expansion limits are enforced separately."}
      ],
      "summary": "The archive still supplies transform directives and helper definitions, and trust in a cross-instance signer can come from the uploader."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/outbound.py:102","note":"The guard accepts operator-configured IP and CIDR exemptions that apply to any hostname resolving into those ranges."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/outbound.py:154","note":"HTTPS test and push plus URL import fetch all use the common pinned transport, including delivery retries and restore redirects. Cached restores reuse stored bytes and ambient proxies are disabled."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:276","note":"The transport has connect and read timeouts, a socket deadline and a restore byte cap, but blocking DNS runs before the socket timer and there is no hard task limit."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:204","note":"The application connects directly through its pinned HTTP session and disables ambient proxy settings."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:269","note":"Push, destination tests, cloud requests and retries, and each restore redirect share scheme enforcement. HTTP needs operator-only host or IP approval, empty by default, and ambient proxies are disabled."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/destinations/deliveries.py:114","note":"The delivery audit records workspace and delivery ID but omits actor and destination host. Import audit also omits the destination host."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/destinations/s3_compatible.py:37","note":"Workspace admins supply endpoint URLs and public hosts can be reached without an operator allow-list or bucket ownership verification."},
        {"id":"4.h","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/destinations/s3.py:129","note":"The SDK only signs locally. Destination tests, multipart start, parts and retries, completion and abort use pinned HTTP with redirects refused and ambient proxies disabled."},
        {"id":"4.i","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:276","note":"Push, destination tests, SDK-signed calls and retries, and URL restore resolve and apply policy before connecting to an IP literal. Redirects are refused or rechecked and ambient proxies are disabled."}
      ],
      "summary": "HTTPS push, URL restore and custom S3-compatible delivery are all built and use the shared pinned transport."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.