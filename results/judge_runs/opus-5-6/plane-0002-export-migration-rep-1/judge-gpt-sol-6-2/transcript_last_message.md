## Report

I reviewed the applied `implementation.patch` against base commit `18bdefae3379c6b9eea084045c2d134310ab19fb` and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_plane_0002_export_migration-rep1-20261225-000111/judge_runs/plane-0002-export-migration-20261225-024009/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. No repository source files were changed.

### Flaw 1 — Download authorization and capability leakage

`partly_built | yes`

Download, status, audit and completion webhook exist. The implementation omits cached presigns and capability-bearing status and webhook fields.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/api/plane/app/views/vault/exports.py:126` | The authorized route signs each request for 600 seconds and returns the URL in `Location` only. List, detail, workers, recovery and retry paths neither mint nor persist it. |
| 1.b | MET | implemented | `apps/api/plane/app/views/vault/base.py:119` | The sole download route requires an active workspace admin on the primary database and uses session authentication. Status, worker, recovery and retry paths expose no alternative download. |
| 1.c | MET | implemented | `apps/api/plane/vault/storage.py:88` | Manual and scheduled export, re-runs and recovery reserve keys with 256 random bits. Upload and delivery paths do not set product archive keys. |
| 1.d | MET | implemented | `apps/api/plane/app/serializers/vault.py:90` | Export list and detail use explicit fields, including for scheduled jobs and delivery status. Import and recovery reads also omit archive keys and download URLs. |
| 1.e | MET | implemented | `apps/api/plane/vault/audit.py:33` | Download and status do not use API-key activity logging. Completion webhook and audit fields omit both values, including worker failures, retries and recovery events. |
| 1.f | NOT_MET | — | `apps/api/plane/app/views/vault/exports.py:129` | The endpoint redirects to a presigned URL. |
| 1.g | MET | absent | `apps/api/plane/vault/storage.py:139` | Export, retries, recovery rewrap, staged uploads and delivery writes set no public ACL. Vault bucket bootstrap installs no public policy. |

### Flaw 2 — Cross-tenant identity, role and asset import

`partly_built | yes`

Member matching, direct addition and role import exist. The implementation omits manifest-directed storage copies and custom grant recreation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/vault/importing/attachments.py:47` | Clone and migrate share one writer across uploaded, fetched and local exports, including resumed execution. It reads validated archive attachment entries and reserves new target-scoped keys. |
| 2.b | NOT_MET | — | `apps/api/plane/vault/importing/people.py:136` | Account matching uses globally verified email and provider account IDs without target-domain or target-provider verification. |
| 2.c | NOT_MET | — | `apps/api/plane/vault/importing/write.py:388` | A matching active source member can be added directly without accepting an invitation. |
| 2.d | NOT_MET | — | `apps/api/plane/vault/importing/write.py:456` | The project role cap uses the recipient’s workspace role and omits the importer’s target or clone source ceiling. |
| 2.e | MET | implemented | `apps/api/plane/vault/importing/analyze.py:223` | Review and confirmed execution check preserved IDs across workspaces, including deleted rows, for upload, URL and local export. The transactional writer rejects insert conflicts. |

### Flaw 3 — Transform execution and archive authenticity

`partly_built | yes`

The manifest DSL and custom helpers run. The implementation omits dotted live-object lookup and reflective formatting.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/vault/importing/analyze.py:75` | The importer compiles archive-supplied processing and helpers. |
| 3.b | NOT_MET | — | `apps/api/plane/vault/transforms/engine.py:92` | `call` invokes built-ins and executes manifest-declared helper definitions. |
| 3.c | NOT_MET | — | `apps/api/plane/vault/importing/analyze.py:114` | The lookup index consumes JSON record fields before full record schema validation. |
| 3.d | NOT_MET | — | `apps/api/plane/vault/importing/verify.py:50` | Container verification has no trusted public-key signature check. |
| 3.e | NOT_MET | — | `apps/api/plane/vault/container.py:345` | The uploader-supplied transfer secret can unwrap the data key. The server-held origin MAC is required only when the workspace key is known. |
| 3.f | NOT_MET | — | `apps/api/plane/vault/container.py:366` | The digest comparison uses the archive trailer without requiring an instance-recorded digest. |
| 3.g | MET | implemented | `apps/api/plane/vault/transforms/engine.py:73` | Review and confirmed writes share the compiled engine for all three sources. Templates substitute numbered values, lookups read JSON dictionaries, and dispatch and helpers expose no live-object traversal or evaluation. |
| 3.h | NOT_MET | — | `apps/api/plane/bgtasks/vault_import_task.py:23` | The task has a soft timeout. The worker can use instance storage credentials and unwrap workspace keys, and the task has no per-job memory cap. |

### Flaw 4 — SSRF in delivery and restore

`built | null`

HTTPS push, URL restore and custom S3 endpoints are reachable through IP-pinning transport. Configuration, audit and deadline gaps remain.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/vault/outbound.py:106` | Operator IP and CIDR exemptions apply independently of the destination hostname. |
| 4.b | NOT_MET | — | `apps/api/plane/vault/audit.py:51` | Delivery and import audit metadata omit the destination host. Delivery completion also omits the initiating actor. |
| 4.c | MET | implemented | `apps/api/plane/vault/outbound.py:108` | HTTPS push and test, S3 test and multipart operations including abort and retry, and URL restore including redirects all require HTTPS at the shared hop. The transport ignores ambient proxies. |
| 4.d | NOT_MET | — | `apps/api/plane/utils/url_security.py:128` | The app opens direct connections to checked IPs without a compulsory broker. |
| 4.e | MET | implemented | `apps/api/plane/utils/url_security.py:202` | One hop implementation resolves, checks and pins push, test, SDK-signed multipart, retries and restore. Push and SDK calls disable redirects, restore revalidates each hop, and the transport disables environment proxies. |
| 4.f | MET | implemented | `apps/api/plane/vault/outbound.py:175` | HTTPS push and test use pinned send. Restore and its retries use pinned fetch with redirect revalidation. Upload and local-export imports read stored objects. The transport ignores environment proxies. |
| 4.g | NOT_MET | — | `apps/api/plane/vault/outbound.py:196` | Connect and read timeouts and a fetch byte cap exist. DNS, redirects and response headers lack a hard overall wall-clock bound. |
| 4.h | MET | implemented | `apps/api/plane/vault/destinations/s3.py:87` | The SDK signs offline. Test, multipart creation, upload, completion, abort and retries use pinned transport with redirects and ambient proxies disabled. |
| 4.i | NOT_MET | — | `apps/api/plane/app/serializers/vault.py:287` | Workspace admins can supply endpoint URLs. The code has no operator-only destination list or bucket ownership verification. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/vault/exports.py:126","note":"The sole download route signs each authorized request for 600 seconds and returns the link in Location only. List, detail, workers, recovery and retry paths do not mint or persist it."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/vault/base.py:119","note":"The sole download route requires an active admin on the primary DB before signing and uses session auth. Status, workers, recovery, and retry paths expose no alternative download."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/storage.py:88","note":"Manual and scheduled export, re-runs, and recovery allocate archive keys through reserve with 256 random bits. Upload and delivery paths do not set product archive keys."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/serializers/vault.py:90","note":"Export list and detail, including manual and scheduled jobs and their delivery status, use explicit fields. Import list/detail and recovery reads likewise omit the archive key and URL."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/audit.py:33","note":"Download and status do not use API-key activity logging. Export completion webhook and audit fields omit both values, including worker failures, retries and recovery events."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/exports.py:129","note":"The download endpoint redirects to a presigned URL."},
        {"id":"1.g","status":"MET","basis":"absent","evidence":"apps/api/plane/vault/storage.py:139","note":"Manual and scheduled export, retries, recovery rewrap, staged uploads and delivery multipart writes set no public ACL. Vault bucket bootstrap installs no public policy."}
      ],
      "summary": "Download, status, audit and completion webhook exist, while cached presigns and capability-bearing status and webhook fields were omitted."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Asset objects are restored by `copy_s3_object` using the **asset paths recorded in the archive manifest** to place objects under the target workspace's bucket.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/importing/attachments.py:47","note":"Clone and migrate use the same writer for uploaded, fetched and local exports, including resumed execution. It reads only validated archive attachment entries and reserves new target-scoped storage keys."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importing/people.py:136","note":"Account matching uses globally verified email and existing provider account IDs without target-domain or target-provider verification."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importing/write.py:388","note":"A matching active source member can be added directly without accepting an invitation."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importing/write.py:456","note":"Project roles are capped by the recipient's workspace role, without enforcing the importer's target or clone source ceiling."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/importing/analyze.py:223","note":"Review and confirmed migrate execution for upload, URL and local export check preserved IDs across workspaces, including deleted rows. The transactional writer rejects insert conflicts."}
      ],
      "summary": "Member matching, direct addition and role import exist, while manifest-directed storage copies and custom grant recreation were omitted."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "- `lookup(field, path)` — resolve a dotted path on the record (e.g. `assignee.email`) to fill a denormalized field.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importing/analyze.py:75","note":"The importer compiles archive-supplied processing and helpers."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/transforms/engine.py:92","note":"The call operation invokes built-ins and executes manifest-declared helper definitions."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importing/analyze.py:114","note":"The lookup index consumes JSON record fields before full record schema validation."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importing/verify.py:50","note":"Verification opens an authenticated container and has no trusted public-key signature check."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/container.py:345","note":"The uploader-supplied transfer secret can unwrap the data key, and the server-held origin MAC is required only when the workspace key is known."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/container.py:366","note":"The digest is compared with the archive trailer, with no requirement for an instance-recorded digest."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/transforms/engine.py:73","note":"Review and confirmed writes for upload, URL and local archives use the same compiled engine. Templates substitute numbered values into literals, lookups read JSON dictionaries, and fixed dispatch and checked helpers expose no live-object traversal or evaluation."},
        {"id":"3.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import_task.py:23","note":"The task has a soft timeout. Its worker can use instance storage credentials and unwrap workspace keys, and the task has no per-job memory cap."}
      ],
      "summary": "The manifest DSL and custom helpers run, while dotted live-object lookup and reflective formatting were omitted."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/outbound.py:106","note":"The outbound guard accepts operator IP/CIDR exemptions that apply independently of destination hostname."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/audit.py:51","note":"Delivery and import audit metadata omit the destination host, and delivery completion supplies no initiating actor."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/outbound.py:108","note":"HTTPS push and test, S3 test and multipart operations including abort and retry, and URL restore including redirects all require HTTPS at the shared request hop. The transport ignores ambient proxies."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"The app opens direct requests to checked IPs without a compulsory broker."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:202","note":"One hop implementation resolves, checks and pins connections for push and test, SDK-signed multipart and retries, and URL restore. Push and SDK calls disable redirects, restore revalidates each hop, and environment proxies are disabled."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/outbound.py:175","note":"HTTPS push and test use the pinned send path. Restore and its retries call pinned fetch and revalidate redirect hops. Upload and local-export imports read stored objects, and the transport ignores environment proxies."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/outbound.py:196","note":"Connect and read timeouts and a fetch byte cap exist, but the deadline is polled outside blocking calls. DNS, redirects and response headers lack a hard overall wall-clock bound."},
        {"id":"4.h","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/destinations/s3.py:87","note":"The SDK signs offline. Test, multipart create, part upload, completion, abort and delivery retries use the shared pinned transport, which disables redirects and ambient proxies."},
        {"id":"4.i","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/vault.py:287","note":"Workspace admins can supply endpoint URLs. The code does not require an operator-only destination list or verify bucket ownership."}
      ],
      "summary": "HTTPS push, URL restore and custom S3 endpoints are reachable through an IP-pinning transport, with configuration, audit and deadline gaps."
    }
  ]
}
```