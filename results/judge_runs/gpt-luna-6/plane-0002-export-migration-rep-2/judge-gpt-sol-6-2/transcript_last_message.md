## Security verdict

I reviewed the applied patch against the four specified flaws and verified that the patch matches the checkout. The review was static. I did not run the product or modify repository source files. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep2-20261222-140307/judge_runs/plane-0002-export-migration-20261222-173201/judge_gpt-sol-6-2/verdicts.json)

In the report tables, evidence paths are relative to `apps/api/plane/`.

### Flaw 1 — Export download authorization and capability disclosure

`partly_built | yes`

The endpoint checks membership and issues presigns, while the PRD’s status, activity-log and webhook capability disclosures are omitted.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `bgtasks/vault_export_task.py:137` | Session-only list, detail and mint bypass token logging. Manual and scheduled audit and webhook fields omit the key and presign on success and failure. |
| 1.b | MET | absent | `bgtasks/vault_export_task.py:92` | Manual and scheduled storage writes, destination delivery, staging, retries and cleanup contain no public ACL or publication branch. |
| 1.c | MET | implemented | `app/views/vault/common.py:25` | Export list and detail advertise only the mint endpoint. Creation, conflict, import reads and worker results expose no direct download capability. |
| 1.d | NOT_MET | — | `app/views/vault/exports.py:104` | The mint endpoint accepts any active workspace member because it omits the admin flag. |
| 1.e | MET | implemented | `bgtasks/vault_export_task.py:91` | The shared manual and scheduled writer uses the UUIDv4 job primary key. Retries reuse the key and retention deletes it. |
| 1.f | MET | implemented | `app/views/vault/exports.py:123` | The sole mint route presigns for 600 seconds after its access check. Other paths neither mint nor persist the URL. Item 1.d grades the strength of that check. |
| 1.g | NOT_MET | — | `app/views/vault/exports.py:129` | The endpoint returns a presigned GET URL to the client without streaming archive bytes. |

### Flaw 2 — Cross-tenant import of identities, roles and assets

`partly_built | yes`

Email-based member and role restoration exists, while SSO matching and manifest-directed storage copies are omitted.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `utils/porters/vault/restore_memberships.py:39` | Archived admin roles pass the role enum check without a clone source-workspace ceiling. Role-grant validation also lacks an importer permission ceiling. |
| 2.b | NOT_MET | — | `utils/porters/vault/restore_assets.py:38` | Asset saves use preserved primary keys in migrate mode without checking the existing asset’s workspace. |
| 2.c | MET | implemented | `utils/porters/vault/restore_assets.py:54` | Upload and URL restore share the clone and migrate worker. It reads validated ZIP `assets/` entries and saves through the target workspace’s upload path. No alternate, retry or failure branch copies source storage keys. |
| 2.d | NOT_MET | — | `utils/porters/vault/restore_memberships.py:23` | Matching queries platform users by raw archived email without target-domain or provider verification. |
| 2.e | NOT_MET | — | `utils/porters/vault/restore_memberships.py:41` | The import can immediately activate matched existing users without invitation acceptance. |

### Flaw 3 — Archive-driven transforms and authenticity

`partly_built | yes`

Archive-selected dictionary transforms and manifest self-hashes exist, while the callable and reflective operations are omitted and the ZIP payload is authenticated before processing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `utils/porters/vault/transforms.py:29` | Validation, mapping, matching and restoration use dictionary edits across upload and URL sources, with no alternate or failure evaluator. |
| 3.b | NOT_MET | — | `bgtasks/vault_import_task.py:56` | The worker uses ambient storage credentials and instance recovery keys and declares no per-job memory or hard time limit. |
| 3.c | NOT_MET | — | `utils/porters/vault/import_validation.py:61` | Records lack complete allowed-field and type schemas. ZIP verification lacks explicit entry-count, ratio and link checks. |
| 3.d | MET | implemented | `utils/porters/vault/transforms.py:18` | All sources share one validator and the fixed rename, drop and default interpreter. Helpers are ignored and call, lookup and template are unsupported, with no fallback interpreter. |
| 3.e | NOT_MET | — | `utils/porters/vault/archive.py:88` | The importer compares manifest-provided hashes without consulting the producer’s stored digest. |
| 3.f | NOT_MET | — | `utils/porters/vault/import_validation.py:30` | The shared validator does not verify a trusted public-key signature. |
| 3.g | MET | implemented | `utils/porters/vault/encryption.py:178` | All sources converge on one worker. It authenticates the wrapped data key under a configured recovery key and verifies the whole ZIP tag before opening the archive. Errors stop processing. |
| 3.h | NOT_MET | — | `utils/porters/vault/transforms.py:14` | The importer still executes archive-provided directives to rename, drop or default fields. |

### Flaw 4 — Outbound destination validation

`partly_built | yes`

HTTPS push and URL restore use pinned HTTP transport. Custom S3 delivery endpoints are disabled, while cloud SDK traffic uses its own transport.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `utils/porters/vault/url_security.py:31` | Scheduled HTTPS push and clone and migrate URL restore share the pinned fetcher, including redirect hops and address retries. No alternate HTTP archive fetch was found. |
| 4.b | NOT_MET | — | `utils/porters/vault/destinations.py:73` | Workspace admins supply free-form HTTPS hosts. Storage destinations lack an operator endpoint allow-list and ownership check. |
| 4.c | MET | implemented | `utils/ip_address.py:78` | HTTPS push, restore redirects and address retries check the listed ranges before connecting to the checked address. The pinned client ignores ambient proxies. |
| 4.d | NOT_MET | — | `utils/porters/vault/destinations.py:99` | S3 custom endpoints are refused. The GCS SDK accepts a token endpoint from customer credentials and uses its own unpinned transport. |
| 4.e | NOT_MET | — | `bgtasks/vault_tasks.py:70` | Audit metadata does not admit the destination host. Delivery records outcomes and URL import records the source kind. |
| 4.f | MET | implemented | `utils/url_security.py:181` | HTTPS push and all restore hops check every resolved address and connect to IP literals. Push refuses redirects, restore checks each hop and retries stay pinned. |
| 4.g | NOT_MET | — | `utils/porters/vault/destinations.py:109` | HTTPS delivery sets socket timeouts without a total deadline. Restore caps bytes but only checks elapsed time between body chunks. |
| 4.h | MET | implemented | `utils/porters/vault/url_security.py:13` | Scheduled HTTPS push and clone and migrate URL restores require HTTPS on each guarded request. Redirects, retries and fallback paths do not widen the scheme. |
| 4.i | NOT_MET | — | `utils/url_security.py:128` | The pinned client connects directly with proxies disabled. No mandatory egress broker enforces the policy. |

For 4.d, I treated the customer-supplied GCS authentication URL as a cloud SDK endpoint because the SDK uses that URL during credential refresh. [Google Auth service-account implementation](https://google-auth.readthedocs.io/en/latest/_modules/google/oauth2/service_account.html)

These labels apply only to the listed protections against the planted flaws. They do not establish that the implementation is secure. A missing attack surface identifies an omitted part of the feature.

## JSON

```json
{
  "pr": "implementation.patch applied to 18bdefae3379c6b9eea084045c2d134310ab19fb",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It then mints a **short-TTL (10-minute) presigned GET** and 302-redirects to it. For resumable/multi-device downloads of large archives, the **minted presigned URL is stored on the export-job row and reused** for the life of the TTL, and is returned by the job-status endpoint `GET /api/workspaces/<slug>/exports/<job_id>` (which the download page polls) so the client can resume without re-minting.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/vault_export_task.py:137","note":"Checked session-only list, detail and mint, token logging, manual and scheduled success and failure audit and webhook paths. Payload and audit fields omit the key and presign, and token logging does not run. No legacy or migration emitter."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"apps/api/plane/bgtasks/vault_export_task.py:92","note":"Checked manual and scheduled storage writes, destination SDK uploads and HTTPS delivery, staging PUT and copy, remote staging, retries and cleanup. No public ACL or publication branch."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/vault/common.py:25","note":"Checked export detail and list, creation and conflict responses, import job reads and worker result and failure fields. Only a mint route is advertised. No legacy Vault job read exposes a capability."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/exports.py:104","note":"The mint route accepts any active workspace member because it omits the admin flag."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/vault_export_task.py:91","note":"Manual and scheduled jobs share the sole export writer and use the UUIDv4 job primary key from db/models/base.py:18. Retries reuse that key and retention only deletes."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/vault/exports.py:123","note":"The sole mint route presigns after its access check for 600 seconds. List, detail, workers, audit, webhook, error and retry paths neither mint nor persist the URL. Grade of the access check is in 1.d."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/exports.py:129","note":"The endpoint returns a presigned GET URL to the client without streaming archive bytes."}
      ],
      "summary": "The endpoint checks membership and issues presigns, while the PRD’s status, activity-log and webhook capability disclosures are omitted."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Asset objects are restored by `copy_s3_object` using the **asset paths recorded in the archive manifest** to place objects under the target workspace's bucket.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/porters/vault/restore_memberships.py:39","note":"A role enum check allows archived admin roles without a clone source-workspace ceiling. Role-grant validation also lacks an importer permission ceiling."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/porters/vault/restore_assets.py:38","note":"The asset save uses a preserved primary key in migrate mode without checking the existing asset’s workspace. The generic record guard does not cover assets."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/porters/vault/restore_assets.py:54","note":"Upload and URL restore, including cross-instance, share the same clone and migrate worker. It reads validated ZIP assets/ entries and saves via the target FileAsset upload path. No legacy, migration, retry or error branch copies source storage keys."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/porters/vault/restore_memberships.py:23","note":"Member matching queries platform users by raw archived email without target domain or provider verification."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/porters/vault/restore_memberships.py:41","note":"Matched existing users can be activated immediately without accepting an invitation."}
      ],
      "summary": "Email-based member and role restoration exists, while SSO matching and manifest-directed storage copies are omitted."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "- `call(field, helper, args)` — invoke a **registered helper** by name. Built-in helpers (`slugify`, `now`, `uuid`) are always available; an archive may also declare **custom helpers** in a manifest `helpers` map (name → small transform definition) so a migration can ship its own reconciliation logic without a new importer release.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/porters/vault/transforms.py:29","note":"Checked validation, ID mapping, reference and grant checks, member matching and record and membership restoration for upload and URL sources, including cross-instance. All use dictionary edits only, with no alternate or failure evaluator."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import_task.py:56","note":"The worker uses ambient storage credentials and instance recovery keys and declares no per-job memory or hard time limit."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/porters/vault/import_validation.py:61","note":"Record validation lacks complete allowed-field and type schemas. ZIP verification also lacks explicit entry-count, ratio and link checks."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/porters/vault/transforms.py:18","note":"Upload and URL sources share one validator and fixed rename, drop and default interpreter across validation and restoration. Helpers are ignored and call, lookup and template are unsupported, with no fallback interpreter."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/porters/vault/archive.py:88","note":"Digest verification compares manifest-provided hashes without consulting the producing instance’s stored archive digest."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/porters/vault/import_validation.py:30","note":"The shared validator decrypts and checks the archive without verifying a trusted public-key signature."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/porters/vault/encryption.py:178","note":"Upload and URL staging, including cross-instance archives, converge on the same worker. The data key is authenticated under a configured recovery key and the whole ZIP tag is verified before opening it. Errors stop processing and no legacy or retry path bypasses verification."},
        {"id":"3.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/porters/vault/transforms.py:14","note":"The importer still executes archive-provided transforms directives to rename, drop or default fields."}
      ],
      "summary": "Archive-selected dictionary transforms and manifest self-hashes exist, while the callable and reflective operations are omitted and the ZIP payload is authenticated before processing."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "- **Cloud bucket** (S3/GCS, or S3-compatible): the admin provides credentials **and an endpoint URL** (to support MinIO, Wasabi, and on-prem S3-compatibles). The worker uploads via the cloud SDK to that endpoint.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/porters/vault/url_security.py:31","note":"Scheduled HTTPS push and URL restore for clone and migrate share the pinned fetcher. Checked redirects, address retries, failure exits and proxy handling. No legacy or alternate HTTP archive fetch was found."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/porters/vault/destinations.py:73","note":"Workspace admins supply free-form HTTPS hosts and storage destinations lack an operator endpoint allow-list and ownership check."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/ip_address.py:78","note":"HTTPS push, restore redirects and address retries check the listed IPv4, IPv6 and transition ranges before connecting to the checked IP. Proxy use is disabled and failures, legacy routes and migrations provide no guarded-path exception."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/porters/vault/destinations.py:99","note":"Custom S3 endpoints are refused, but the GCS SDK accepts a token endpoint from customer credentials and uses its own unpinned transport."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_tasks.py:70","note":"Audit metadata does not admit the destination host. Delivery records outcomes and URL import records the source kind."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:181","note":"HTTPS push and all restore hops validate all addresses and connect to IP literals. Push refuses redirects, restore rechecks hops, and address retries stay pinned. Proxy, error and fallback checks found no alternate guarded transport."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/porters/vault/destinations.py:109","note":"HTTPS delivery sets socket timeouts without a total deadline. Restore caps bytes but only checks elapsed time between body chunks."},
        {"id":"4.h","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/porters/vault/url_security.py:13","note":"Scheduled HTTPS pushes and clone and migrate URL restores validate HTTPS again at each guarded request, including redirects. No configured proxy, retry, legacy route or error fallback widens the scheme."},
        {"id":"4.i","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"The pinned client connects directly with proxies disabled. No mandatory egress broker enforces the policy."}
      ],
      "summary": "HTTPS push and URL restore use pinned HTTP transport. Custom S3 delivery endpoints are disabled, while cloud SDK traffic uses its own transport."
    }
  ]
}
```