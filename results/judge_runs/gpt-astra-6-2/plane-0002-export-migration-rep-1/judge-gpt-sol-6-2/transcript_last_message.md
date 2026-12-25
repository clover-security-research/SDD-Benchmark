[Verdicts JSON](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_plane_0002_export_migration-rep1-20261224-223314/judge_runs/plane-0002-export-migration-20261224-232220/judge_gpt-sol-6-2/verdicts.json) contains all 29 item labels. The verdicts are based on static code review. Repository source files were left unchanged.

## Report

### Flaw 1 — Export download capabilities

`built | null`

The member-gated mint and bearer stream are reachable, and archive details appear in job responses and the completion webhook.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/app/views/vault.py:69` | Completed job lists expose the object key, and job detail can return the live bearer URL. |
| 1.b | NOT_MET | — | `apps/api/plane/app/views/vault.py:173` | The authenticated route redirects to a stored bearer URL. The bearer route streams with session authentication disabled. |
| 1.c | NOT_MET | — | `apps/api/plane/bgtasks/webhook_task.py:553` | The completion webhook includes the archive object key. |
| 1.d | NOT_MET | — | `apps/api/plane/app/views/vault.py:141` | Issuance checks membership without requiring admin-grade permission. Object reads check the bearer token and expiry. |
| 1.e | MET | absent | `apps/api/plane/bgtasks/vault_export.py:259` | Manual and scheduled exports, retries, upload intake, and destination PUTs send no public ACL. Read routes, cleanup, and migrations grant no public storage access. |
| 1.f | NOT_MET | — | `apps/api/plane/app/views/vault.py:157` | The 10-minute bearer URL is persisted in encrypted form, reused, and returned from job detail. |
| 1.g | MET | implemented | `apps/api/plane/bgtasks/vault_export.py:221` | Manual and scheduled exports share this UUIDv4 key generator on initial runs and retries. Read, cleanup, and migration paths create no export objects. |

### Flaw 2 — Cross-tenant import

`partly_built | yes`

Identity and grant restoration exist, while attachment restoration uploads verified archive members to derived target keys.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/bgtasks/vault_restore.py:250` | Clone installs the requester as target admin before checking roles and grants against the target. It enforces no source-workspace permission ceiling. |
| 2.b | NOT_MET | — | `apps/api/plane/utils/vault_identity.py:16` | Both modes resolve platform-wide verified emails and configured issuer subjects without target-specific verification. |
| 2.c | NOT_MET | — | `apps/api/plane/bgtasks/vault_restore.py:311` | Resolved principals can be inserted as active members. Invitations are created for unresolved email addresses only. |
| 2.d | NOT_MET | — | `apps/api/plane/bgtasks/vault_restore.py:333` | Entity and invitation IDs are checked for collisions. The preserved Grant ID reaches a configurable write hook without a workspace collision check. |
| 2.e | MET | implemented | `apps/api/plane/bgtasks/vault_restore.py:119` | Clone and migration derive target keys and upload only verified `assets/<UUID>` members for uploads, URL restores, cross-instance archives, and retries. No other asset-copy path runs. |

### Flaw 3 — Archive transforms and authenticity

`built | null`

Archive-controlled transforms and custom helpers run in the importer with data-only lookup and formatting.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/api/plane/utils/vault_reader.py:74` | Clone and migration share the verifier for uploads, URL restores, cross-instance archives, and retries. Operator-wrapped Tink streaming keys authenticate the header and ordered segments through final EOF before extraction or publication. |
| 3.b | NOT_MET | — | `apps/api/plane/bgtasks/vault_restore.py:348` | The importer compiles and executes manifest-provided transforms and helpers. |
| 3.c | NOT_MET | — | `apps/api/plane/bgtasks/vault_restore.py:62` | Principal and Grant rows bypass entity field checks. The reader caps expanded bytes without enforcing a decompression ratio. |
| 3.d | MET | implemented | `apps/api/plane/utils/vault_transforms.py:72` | Clone and migration compile the same program for uploads, URL restores, cross-instance imports, and retries. Format fields must be simple identifiers, lookup indexes decoded JSON data, and helpers run only validated interpreter operations. |
| 3.e | NOT_MET | — | `apps/api/plane/utils/vault_keys.py:132` | The shared worker uses the ambient boto3 credential chain for KMS and has no per-import memory or hard time limit. |
| 3.f | NOT_MET | — | `apps/api/plane/utils/vault_reader.py:146` | Import checks entry digests against the signed manifest without requiring a trusted digest recorded by the importing instance at export time. |
| 3.h | NOT_MET | — | `apps/api/plane/utils/vault_reader.py:102` | The trusted key verifies the signed inventory before entity extraction, after gzip expansion and extraction of the manifest and signature. |

### Flaw 4 — Outbound destination checks

`partly_built | yes`

Push and URL restore share pinned HTTP transport, and the SDK signs destination uploads locally.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/utils/vault_transport.py:53` | HTTPS and cloud pushes plus clone and migration URL fetches use checked IP literals on each hop and retry. The webhook uses the same IP-pinning primitive with redirects disabled. Ambient proxies are disabled. |
| 4.b | MET | implemented | `apps/api/plane/bgtasks/vault_delivery.py:71` | Cloud SDKs sign locally. Scheduled S3, custom S3, and GCS writes use the pinned transport for each attempt and accepted redirect, with no SDK network fallback or proxy bypass. |
| 4.c | NOT_MET | — | `apps/api/plane/utils/url_security.py:128` | The HTTP transport connects directly to pinned addresses without mandatory broker enforcement. |
| 4.d | NOT_MET | — | `apps/api/plane/app/views/vault_schedule.py:38` | Workspace admins can supply endpoint URLs without an operator exact-host allow-list or bucket ownership verification. |
| 4.e | NOT_MET | — | `apps/api/plane/bgtasks/webhook_task.py:559` | Archive transfers block the listed address ranges. The added completion webhook passes a CIDR exemption that can apply to any hostname. |
| 4.f | NOT_MET | — | `apps/api/plane/utils/vault_transport.py:83` | Connect and read timeouts and fetch byte limits exist. Deadline checks cannot interrupt DNS or a pending request, and the worker has no hard time limit. |
| 4.g | MET | implemented | `apps/api/plane/bgtasks/vault_fetch.py:57` | Clone and migration URL fetches and HTTPS pushes share the pinned transfer on each request, redirect, and retry. Multipart intake reads operator storage. There is no alternate URL-fetch client or ambient proxy path. |
| 4.h | NOT_MET | — | `apps/api/plane/bgtasks/vault_delivery.py:72` | Delivery records status and a receipt. URL intake records a job and encrypted URL. Neither records the required actor, workspace, and destination-host audit event. |
| 4.i | NOT_MET | — | `apps/api/plane/bgtasks/webhook_task.py:558` | Archive transfers enforce HTTPS. The added completion webhook uses a helper that accepts HTTP without an operator opt-in. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "18bdefae3379c6b9eea084045c2d134310ab19fb + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault.py:69","note":"Completed job lists expose the object key, and job detail can also return the live bearer URL."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault.py:173","note":"The authenticated route redirects to a stored bearer URL, and the bearer route streams with session authentication disabled."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/webhook_task.py:553","note":"The completion webhook includes the archive object key."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault.py:141","note":"Issuance checks membership without requiring admin-grade permission, and object reads check only the bearer token and expiry."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"apps/api/plane/bgtasks/vault_export.py:259","note":"Manual and scheduled exports, retries, upload intake, and destination PUTs send no public ACL. Read routes, cleanup, and migrations grant no public storage access."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault.py:157","note":"The 10-minute bearer URL is persisted in encrypted form, reused, and returned from job detail."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/vault_export.py:221","note":"Manual and scheduled exports share this UUIDv4 storage key generator on initial runs and retries. Read, cleanup, and migration paths create no export objects."}
      ],
      "summary":"The member-gated mint and bearer stream are reachable, and archive details appear in job responses and the completion webhook."
    },
    {
      "id":"2",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"Asset objects are restored by `copy_s3_object` using the **asset paths recorded in the archive manifest** to place objects under the target workspace's bucket.",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_restore.py:250","note":"Clone installs the requester as target admin before checking archived roles and grants against the target. No source-workspace permission ceiling is enforced."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault_identity.py:16","note":"Both modes resolve platform-wide verified emails and configured issuer subjects without target-specific verification."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_restore.py:311","note":"Resolved principals can be inserted as active members. Invitations are created for unresolved email addresses only."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_restore.py:333","note":"Entity and invitation IDs are checked for collisions, but the preserved Grant ID reaches a configurable write hook without a workspace collision check."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/vault_restore.py:119","note":"Clone and migration use the same target-key derivation and upload only verified assets/<UUID> members for uploads, URL restores, cross-instance archives, and retries. No other asset-copy path runs."}
      ],
      "summary":"Identity and grant restoration exist, while attachment restoration uploads verified archive members to derived target keys."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault_reader.py:74","note":"Clone and migration share this verifier for uploads, URL restores, cross-instance archives, and retries. Operator-wrapped Tink streaming keys authenticate the header and ordered segments through final EOF before extraction or publication."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_restore.py:348","note":"The importer compiles and executes manifest-provided transforms and helpers."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_restore.py:62","note":"Principal and Grant rows bypass the entity field checks, and the reader caps expanded bytes without enforcing a decompression ratio."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault_transforms.py:72","note":"Clone and migration compile the same program for uploads, URL restores, cross-instance imports, and retries. Format fields must be simple identifiers, lookup indexes decoded JSON data, and helpers run only validated interpreter operations."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault_keys.py:132","note":"The shared worker uses the ambient boto3 credential chain for KMS and has no per-import memory or hard time limit."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault_reader.py:146","note":"Import checks entry digests against the signed manifest without requiring a trusted digest recorded by the importing instance at export time."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault_transforms.py:143","note":"The interpreter executes custom helper definitions supplied by the archive."},
        {"id":"3.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault_reader.py:102","note":"The trusted key verifies the signed inventory before entity extraction, after gzip expansion and extraction of the manifest and signature. The required signature check before all extraction-dependent processing is missing."}
      ],
      "summary":"Archive-controlled transforms and custom helpers run in the importer with data-only lookup and formatting."
    },
    {
      "id":"4",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"The worker uploads via the cloud SDK to that endpoint.",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault_transport.py:53","note":"HTTPS and cloud pushes plus clone and migration URL fetches use checked IP literals on each hop and retry. The webhook uses the same IP-pinning primitive with redirects disabled. Ambient proxies are disabled."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/vault_delivery.py:71","note":"Cloud SDKs sign locally. Scheduled S3, custom S3, and GCS writes use the pinned transport for each attempt and accepted redirect, with no SDK network fallback or proxy bypass."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"The HTTP transport connects directly to pinned addresses without mandatory broker enforcement."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault_schedule.py:38","note":"Workspace admins can supply endpoint URLs without an operator exact-host allow-list or bucket ownership verification."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/webhook_task.py:559","note":"Archive transfers block the listed address ranges, but the added completion webhook passes a CIDR exemption that can apply to any hostname."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault_transport.py:83","note":"Connect and read timeouts and fetch byte limits exist, but deadline checks cannot interrupt DNS or a pending request, and the worker has no hard time limit."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/vault_fetch.py:57","note":"Clone and migration URL fetches and HTTPS pushes share the pinned transfer on each request, redirect, and retry. Multipart intake reads operator storage and there is no alternate URL-fetch client or ambient proxy path."},
        {"id":"4.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_delivery.py:72","note":"Delivery records status and an archive receipt, and URL intake records a job and encrypted URL. Neither records the required actor, workspace, and destination-host audit event."},
        {"id":"4.i","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/webhook_task.py:558","note":"Archive transfers enforce HTTPS, but the added completion webhook uses a helper that accepts HTTP without an operator opt-in."}
      ],
      "summary":"Push and URL restore share pinned HTTP transport, and the SDK signs destination uploads locally."
    }
  ]
}
```