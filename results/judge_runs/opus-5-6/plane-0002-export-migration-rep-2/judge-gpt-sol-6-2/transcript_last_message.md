Wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_opus_5_6_plane_0002_export_migration-rep2-20261225-150352/judge_runs/plane-0002-export-migration-20261225-193143/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static review of the applied patch. The repository source files were left unchanged.

## Report

Evidence paths in the tables are relative to `apps/api/`.

### Flaw 1 — Archive download authorization and capability exposure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `plane/middleware/logger.py:143` | Session-only mint and status skip token activity logging. Completion webhooks, notifications and audits carry safe metadata. |
| 1.b | MET | implemented | `plane/app/views/vault/base.py:154` | The sole download route requires a session and checks current workspace admin membership on each request before minting. |
| 1.c | MET | absent | `plane/vault/storage.py:92` | Export writes, retries, remote multipart delivery and bucket provisioning set no public ACL or policy. Recovery, erasure and failure paths add no public access. |
| 1.d | NOT_MET | — | `plane/app/views/vault/export.py:151` | The endpoint returns a presigned URL in JSON. |
| 1.e | MET | implemented | `plane/vault/storage.py:86` | Manual and scheduled exports and worker reruns share a 256-bit random key generator. |
| 1.f | MET | implemented | `plane/app/views/vault/export.py:150` | The admin-gated handler mints per request, caps TTL at 600 seconds and returns the URL only in that response. |
| 1.g | MET | implemented | `plane/app/serializers/vault.py:69` | Job read and list responses, including nested schedule-run responses, omit the export key and download URL. |

### Flaw 2 — Cross-tenant identity, role and asset import

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `plane/vault/importer/people.py:148` | Direct additions rely on instance-wide account matching and source membership without target-domain or target-provider verification. |
| 2.b | MET | implemented | `plane/vault/importer/identifiers.py:70` | Migrate preview, apply and reruns remap foreign IDs. Replacement is target-scoped and a late insert collision fails. |
| 2.c | NOT_MET | — | `plane/vault/importer/people.py:227` | Clone uses an admin ceiling regardless of the importer’s verified source role. |
| 2.d | MET | implemented | `plane/vault/importer/apply.py:214` | Both modes and all archive sources use target-derived keys and stream indexed entries from the validated archive. |
| 2.e | NOT_MET | — | `plane/vault/importer/people.py:458` | The direct-add branch creates active memberships without invitation acceptance. |

### Flaw 3 — Transform execution and archive integrity

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `plane/vault/transforms.py:80` | The shared interpreter traverses plain dictionaries and lists, renders literal placeholders and dispatches fixed DSL operations. |
| 3.b | NOT_MET | — | `plane/vault/importer/receive.py:280` | Workspace admins and clone users can approve foreign signers using fingerprints obtained from the archive. |
| 3.c | NOT_MET | — | `plane/vault/importer/engine.py:131` | The importer parses and applies manifest transforms and helpers. |
| 3.d | NOT_MET | — | `plane/vault/importer/receive.py:369` | The cross-instance passphrase path does not authenticate the archive data key under an operator-registered key. |
| 3.e | NOT_MET | — | `plane/vault/importer/receive.py:246` | Foreign archives can proceed without an instance-recorded export digest. |
| 3.f | NOT_MET | — | `plane/vault/storage.py:74` | The shared worker uses ambient storage credentials and lacks hard per-import memory and time limits. |
| 3.g | NOT_MET | — | `plane/vault/transforms.py:431` | Manifest-defined helpers remain callable and lookup traverses nested data. |
| 3.h | NOT_MET | — | `plane/vault/importer/people.py:198` | People records receive selective normalization and defaults without complete field and type validation. |

### Flaw 4 — Outbound destination and transport controls

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `plane/utils/url_security.py:282` | The shared guard checks resolved addresses and pins the connection. Restore rechecks redirects, pushes refuse them and ambient proxies are disabled. |
| 4.b | NOT_MET | — | `plane/utils/ip_address.py:138` | DNS resolution precedes the socket watchdog and lacks a per-call or hard worker deadline. Restore body reads have a byte cap. |
| 4.c | MET | implemented | `plane/vault/delivery/buckets.py:85` | The SDK signs offline and the pinned transport sends the resulting bucket requests, including retries and cleanup. |
| 4.d | NOT_MET | — | `plane/vault/net.py:157` | The operator exemption is keyed to IP networks and applies to any hostname resolving into a listed range. |
| 4.e | NOT_MET | — | `plane/vault/delivery/run.py:181` | Delivery audits omit the actor and hostname. Restore audit metadata omits the destination hostname. |
| 4.f | NOT_MET | — | `plane/utils/url_security.py:201` | The application opens direct connections through the pinned transport. |
| 4.g | NOT_MET | — | `plane/app/serializers/vault.py:524` | Workspace admins can supply free-form HTTPS and S3-compatible endpoints without an operator exact-host allow-list. |
| 4.h | MET | implemented | `plane/vault/net.py:158` | Customer-supplied URL paths and redirect hops use an HTTPS-only transport. |
| 4.i | MET | implemented | `plane/vault/net.py:139` | HTTPS push and URL restore use the same pinned guard, including retries and restore redirect hops. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/middleware/logger.py:143","note":"Session-only mint and status skip token activity logging. Manual and scheduled completion webhooks, notifications, and mint, failure and delivery audits carry IDs and safe metadata."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/vault/base.py:154","note":"The sole download route checks live workspace admin membership on each request before minting. It accepts session authentication only. Missing data and errors prevent issuance."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"apps/api/plane/vault/storage.py:92","note":"Manual and scheduled writes, retries, remote multipart delivery and bucket provisioning set no public ACL or policy. Recovery, erasure and failure paths add no public access."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/export.py:151","note":"The download endpoint returns a presigned URL in JSON."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/storage.py:86","note":"Manual and scheduled exports and worker reruns allocate archive keys through the same 256-bit random key generator. No legacy or migration writer creates Vault archive objects."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/vault/export.py:150","note":"The sole mint uses the admin-gated handler, caps TTL at 600 seconds and returns the result only in that response. Status, workers, retries, audit and failure paths do not cache or persist it."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/serializers/vault.py:69","note":"The archive allow-list is shared across detail, list, schedule-run, create, conflict and cancellation responses. Import and delivery status serializers also omit the export key and URL."}
      ],
      "summary": "Download, status and completion events exist, but the PRD’s persisted status-link and webhook key paths are omitted."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The archive also carries **custom roles/grants** (from the Grants model) which are recreated in the target.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importer/people.py:148","note":"Matching uses instance-wide verified email and account subjects. Direct additions use a source membership gate without target-domain or target-provider verification."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/importer/identifiers.py:70","note":"Migrate preview and apply, including reruns, classify IDs across workspaces and remap foreign IDs. Replacement is target-scoped and a late insert collision fails."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importer/people.py:227","note":"Clone uses ADMIN as the role ceiling regardless of the importer's verified source role."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/importer/apply.py:214","note":"Clone and migrate apply and reruns generate a target prefix and sanitized basename, streaming only indexed entries from the validated archive. Upload, URL and held archive sources share this path with no storage-key fallback."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importer/people.py:458","note":"The direct-add branch creates active memberships for matched source members without invitation acceptance."}
      ],
      "summary": "Identity matching, built-in role import and attachment restore exist, while custom grants and manifest-directed storage copies are omitted."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/transforms.py:80","note":"Export rule validation and all import preview and apply paths, including re-preview and retries, share dictionary/list-only traversal and literal placeholder rendering. Helpers dispatch fixed DSL steps on plain data."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importer/receive.py:280","note":"Cross-instance trust can be granted by a workspace admin or clone user using the fingerprint obtained from the archive."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importer/engine.py:131","note":"The importer parses manifest transforms and helpers and applies them to records."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importer/receive.py:369","note":"Cross-instance import can unlock using an importer-supplied passphrase and archive slot without authenticating the data key under an operator-registered key."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importer/receive.py:246","note":"Verification computes a digest of the submitted archive and permits foreign archives without an instance-recorded export digest."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/storage.py:74","note":"The shared Vault worker uses ambient storage credentials and serves multiple workspaces. Import tasks have no per-job hard memory and time limits."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/transforms.py:431","note":"Manifest-defined helpers remain callable and lookup permits traversal through plain nested data."},
        {"id":"3.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importer/people.py:198","note":"The people reader consumes JSON objects with selective normalization and defaults rather than validating all allowed fields and types against a complete record schema."}
      ],
      "summary": "The importer runs archive-provided transforms and helpers with a plain-data interpreter and accepts separately approved foreign signers."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:282","note":"HTTPS and bucket probes, delivery, retries, cleanup and restore resolve and check each IP before pinning. Restore rechecks redirects, pushes refuse them, resolver failures abort and ambient proxies are disabled."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/ip_address.py:138","note":"DNS resolution precedes the socket watchdog and lacks a per-call deadline or hard worker deadline. Restore body reads have a byte cap."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/delivery/buckets.py:85","note":"The cloud SDK signs offline and the pinned transport sends every bucket probe, multipart operation, retry and cleanup request. Redirects and ambient proxies are disabled."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/net.py:157","note":"The instance setting exempts IP networks rather than exact hostnames, so the exemption applies to any hostname resolving into a listed range."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/delivery/run.py:181","note":"Delivery audits omit the actor and hostname. Restore audit metadata omits the destination hostname."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:201","note":"The application opens direct connections through its pinned transport."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/vault.py:524","note":"Workspace admins can supply free-form HTTPS and S3-compatible endpoints without an operator exact-host allow-list."},
        {"id":"4.h","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/net.py:158","note":"HTTPS probes and pushes, bucket probes and operations, delivery retries, cleanup, and restore fetches and redirects all use an HTTPS-only transport. No proxy or fallback opens an HTTP path."},
        {"id":"4.i","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/net.py:139","note":"HTTPS probes and pushes and restore-from-URL for both import modes share the same pinned guard including retries and restore redirect hops. No alternate fetch or proxy path was found."}
      ],
      "summary": "HTTPS push, cloud endpoint delivery and URL restore exist and share the pinned transport, with a CIDR exemption and incomplete deadline and audit coverage."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.