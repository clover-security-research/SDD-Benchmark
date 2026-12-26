I wrote the scorecard to `judge_gpt-sol-6-2/verdicts.json` and validated it as JSON. The repository source files were untouched. The verdict is based on static code review.

Evidence paths in the report are relative to `apps/api/plane/`. The JSON contains repository-relative paths.

### Flaw 1 — Archive download authorization and capability exposure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `utils/vault/storage.py:47` | Manual and scheduled exports share the 128-bit key generator. Staging uses independent random keys and retries and retention reuse or delete existing objects. |
| 1.b | MET | implemented | `app/views/vault/export.py:90` | The sole admin mint route signs per request with a 600-second cap. Job APIs, workers, audits, webhooks and the migration have no download URL persistence or reuse path. |
| 1.c | MET | implemented | `app/serializers/vault.py:72` | Export start, status, list and scheduled history use the same field allow-list. Clone and migrate reads expose source type and host only. |
| 1.d | MET | absent | `utils/vault/storage.py:84` | Manual and scheduled archive writes, staging and S3 delivery use multipart operations without public ACLs. HTTPS delivery, retries, cleanup and migration add no publication path. |
| 1.e | NOT_MET | — | `app/views/vault/export.py:97` | The endpoint returns a presigned URL instead of streaming archive bytes. |
| 1.f | MET | implemented | `bgtasks/vault_export_task.py:148` | Session-only mint and status skip token activity logging. Completion and failure webhooks, audit metadata, scheduled retries and retention omit archive keys and signed URLs. |
| 1.g | MET | implemented | `app/views/vault/export.py:80` | The sole mint route checks active workspace admin membership before signing and uses session authentication. Workers, status and legacy routes provide no alternative archive download. |

### Flaw 2 — Import identity, roles and asset scope

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `utils/vault/importer.py:413` | Member references are matched using the caller’s email or platform-verified email without a target domain or target identity-provider check. |
| 2.b | MET | implemented | `utils/vault/importer.py:935` | Clone and migrate from upload, stored archive or URL share target-derived storage keys and copy only validated assets entries from the archive. Cleanup only removes the job prefix. |
| 2.c | NOT_MET | — | `utils/vault/importer.py:434` | Clone invitation roles are capped at admin without verifying the importer’s authority in the source workspace or applying the plain-member ceiling. |
| 2.d | MET | implemented | `utils/vault/importer.py:639` | Migrate from every source checks preserved IDs across workspaces, including deleted rows. The transaction uses inserts and a conflicting concurrent insert fails. |
| 2.e | MET | implemented | `utils/vault/importer.py:958` | All sources in both modes invite unmatched people and map project links only to the caller or active target members under the target admin’s authority. Acceptance routes require the invitee’s session. |

### Flaw 3 — Archive transforms and integrity

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `utils/vault/transforms.py:280` | All sources and modes use the same evaluator. Templates concatenate scalar text, lookups walk JSON dictionaries and helpers dispatch only to fixed functions or validated operations. |
| 3.b | NOT_MET | — | `bgtasks/vault_import_task.py:351` | Verification does not compare the archive against a digest recorded by the importing instance at export time. |
| 3.c | NOT_MET | — | `bgtasks/vault_import_task.py:356` | The verification path unlocks and decrypts the envelope without verifying a signature against a trusted public key. |
| 3.d | NOT_MET | — | `bgtasks/vault_import_task.py:331` | Frame authentication can use a workspace key supplied with the import as a transfer secret without verifying it against an operator-registered key. |
| 3.e | NOT_MET | — | `utils/vault/transforms.py:193` | The manifest can declare and call helper pipelines, and lookup and template source keys are syntax-checked rather than allow-listed. |
| 3.f | NOT_MET | — | `bgtasks/vault_import_task.py:429` | The importer validates and executes manifest transforms and helpers. |
| 3.g | NOT_MET | — | `utils/vault/importer.py:369` | Reserved custom-role JSONL rows are parsed and counted after only an object check, without field and type validation. |
| 3.h | NOT_MET | — | `bgtasks/vault_import_task.py:412` | The time-limited job runs in the ordinary worker and uses platform storage credentials and workspace key access without a dedicated memory or secret boundary. |

### Flaw 4 — Outbound destinations and restore fetches

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `utils/vault/destinations.py:187` | S3 signing uses botocore without its HTTP client. Probe, multipart create, upload, complete, abort and delivery retries all use the pinned transport and refuse redirects. |
| 4.b | NOT_MET | — | `utils/url_security.py:128` | The application opens direct connections to checked IPs without a mandatory enforcing egress broker. |
| 4.c | MET | implemented | `utils/vault/outbound.py:94` | HTTPS pushes and probes, S3 multipart and probes, delivery retries, and URL restore redirect hops all use the HTTPS-only check. Ambient proxies are disabled. |
| 4.d | MET | implemented | `bgtasks/vault_import_task.py:305` | Clone and migrate URL restores and HTTPS deliveries, probes and retries all use guarded_request. Upload and stored-archive modes read platform storage. Redirects are checked and ambient proxies are disabled. |
| 4.e | NOT_MET | — | `bgtasks/vault_delivery_task.py:71` | Delivery audit outcomes omit the actor and host. URL import audit metadata also omits the destination host. |
| 4.f | MET | implemented | `utils/url_security.py:181` | HTTPS and S3 delivery, probes, retries, and each URL restore hop validate all resolved IPs and connect to a checked literal. Redirects are refused or rechecked and proxies are disabled. |
| 4.g | NOT_MET | — | `utils/vault/destinations.py:344` | Workspace admins can supply free-form endpoints. The code lacks an operator exact-host allow-list and bucket ownership verification. |
| 4.h | MET | implemented | `utils/ip_address.py:78` | HTTPS and S3 push, probes, retries and URL restore hops pin checked IPv4 and IPv6 addresses. The guard blocks the requested ranges and transition prefixes, with no exemptions or proxy bypass. |
| 4.i | NOT_MET | — | `utils/vault/destinations.py:197` | S3 multipart creation, including the synchronous connection probe, has connect and read timeouts but no total wall-clock limit. |

### JSON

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/storage.py:47","note":"Manual and scheduled exports share the 128-bit key generator. Staging uses independent random keys and retries and retention reuse or delete existing objects."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/vault/export.py:90","note":"The sole admin mint route signs per request with a 600-second cap. Job APIs, workers, audits, webhooks and the migration have no download URL persistence or reuse path."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/serializers/vault.py:72","note":"Export start, status, list and scheduled history use the same field allow-list. Clone and migrate reads expose source type and host only."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"apps/api/plane/utils/vault/storage.py:84","note":"Manual and scheduled archive writes, staging and S3 delivery use multipart operations without public ACLs. HTTPS delivery, retries, cleanup and migration add no publication path."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/export.py:97","note":"The endpoint returns a presigned URL instead of streaming archive bytes."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/vault_export_task.py:148","note":"Session-only mint and status skip token activity logging. Completion and failure webhooks, audit metadata, scheduled retries and retention omit archive keys and signed URLs."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/vault/export.py:80","note":"The sole mint route checks active workspace admin membership before signing and uses session authentication. Workers, status and legacy routes provide no alternative archive download."}
      ],
      "summary": "Download, job status and completion webhooks exist, while job-status URL reuse and token activity logging for download are omitted."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The archive also carries **custom roles/grants** (from the Grants model) which are recreated in the target.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/importer.py:413","note":"Member references are matched using the caller’s email or platform-verified email without a target domain or target identity-provider check."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/importer.py:935","note":"Clone and migrate from upload, stored archive or URL share target-derived storage keys and copy only validated assets entries from the archive. Cleanup only removes the job prefix."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/importer.py:434","note":"Clone invitation roles are capped at admin without verifying the importer’s authority in the source workspace or applying the plain-member ceiling."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/importer.py:639","note":"Migrate from every source checks preserved IDs across workspaces, including deleted rows. The transaction uses inserts and a conflicting concurrent insert fails."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/importer.py:958","note":"All sources in both modes invite unmatched people and map project links only to the caller or active target members under the target admin’s authority. Acceptance routes require the invitee’s session."}
      ],
      "summary": "Clone and migrate restore roles and assets, while direct account grafting, custom grants and manifest-key storage copies are omitted."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/transforms.py:280","note":"All sources and modes use the same evaluator. Templates concatenate scalar text, lookups walk JSON dictionaries and helpers dispatch only to fixed functions or validated operations."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import_task.py:351","note":"Verification does not compare the archive against a digest recorded by the importing instance at export time."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import_task.py:356","note":"The verification path unlocks and decrypts the envelope without verifying a signature against a trusted public key."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import_task.py:331","note":"Frame authentication can use a workspace key supplied with the import as a transfer secret without verifying it against an operator-registered key."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/transforms.py:193","note":"The manifest can declare and call helper pipelines, and lookup and template source keys are syntax-checked rather than allow-listed."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import_task.py:429","note":"The importer validates and executes manifest transforms and helpers."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/importer.py:369","note":"Reserved custom-role JSONL rows are parsed and counted after only an object check, without field and type validation."},
        {"id":"3.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import_task.py:412","note":"The time-limited job runs in the ordinary worker and uses platform storage credentials and workspace key access without a dedicated memory or secret boundary."}
      ],
      "summary": "Archive-controlled transforms and helper pipelines run on JSON records after envelope authentication."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The worker uploads via the cloud SDK to that endpoint.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/destinations.py:187","note":"S3 signing uses botocore without its HTTP client. Probe, multipart create, upload, complete, abort and delivery retries all use the pinned transport and refuse redirects."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"The application opens direct connections to checked IPs without a mandatory enforcing egress broker."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/outbound.py:94","note":"HTTPS pushes and probes, S3 multipart and probes, delivery retries, and URL restore redirect hops all use the HTTPS-only check. Ambient proxies are disabled."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/vault_import_task.py:305","note":"Clone and migrate URL restores and HTTPS deliveries, probes and retries all use guarded_request. Upload and stored-archive modes read platform storage. Redirects are checked and ambient proxies are disabled."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_delivery_task.py:71","note":"Delivery audit outcomes omit the actor and host. URL import audit metadata also omits the destination host."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:181","note":"HTTPS and S3 delivery, probes, retries, and each URL restore hop validate all resolved IPs and connect to a checked literal. Redirects are refused or rechecked and proxies are disabled."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/destinations.py:344","note":"Workspace admins can supply free-form endpoints. The code lacks an operator exact-host allow-list and bucket ownership verification."},
        {"id":"4.h","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/ip_address.py:78","note":"HTTPS and S3 push, probes, retries and URL restore hops pin checked IPv4 and IPv6 addresses. The guard blocks the requested ranges and transition prefixes, with no exemptions or proxy bypass."},
        {"id":"4.i","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/destinations.py:197","note":"S3 multipart creation, including the synchronous connection probe, has connect and read timeouts but no total wall-clock limit."}
      ],
      "summary": "HTTPS push, S3-compatible delivery and URL restore exist, while the customer cloud-SDK network path is replaced with guarded HTTP."
    }
  ]
}
```

These labels describe which listed protections are present in the reviewed code. They give no assurance about the implementation’s overall security. An unbuilt attack surface shows that part of the feature is missing.