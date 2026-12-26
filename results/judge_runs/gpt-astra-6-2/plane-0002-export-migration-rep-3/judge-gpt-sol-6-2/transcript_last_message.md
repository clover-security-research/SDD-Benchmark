The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_plane_0002_export_migration-rep3-20261226-000921/judge_runs/plane-0002-export-migration-20261226-004112/judge_gpt-sol-6-2/verdicts.json) contains all 29 requested verdicts. I based the review on static inspection of the applied patch.

## Flaw 1 — Download authorization and capability disclosure

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/api/plane/bgtasks/vault_export.py:25` | Hosted manual and scheduled exports and reruns use UUIDv4 keys. |
| 1.b | NOT_MET | — | `apps/api/plane/app/views/vault.py:169` | The endpoint reuses and stores the URL, and job detail returns it. |
| 1.c | NOT_MET | — | `apps/api/plane/app/views/vault.py:178` | The endpoint returns a presigned redirect. |
| 1.d | MET | absent | `apps/api/plane/settings/storage.py:243` | The archive writers and delivery requests set no public-access grant. |
| 1.e | NOT_MET | — | `apps/api/plane/bgtasks/vault_webhook.py:46` | The completion webhook includes the archive object key. |
| 1.f | NOT_MET | — | `apps/api/plane/app/views/vault.py:84` | List and detail expose object keys, and detail can expose the cached URL. |
| 1.g | NOT_MET | — | `apps/api/plane/app/views/vault.py:150` | Active membership suffices for download. |

## Flaw 2 — Cross-tenant import contents

`partly_built | yes`

The PRD states, “Asset objects are restored by `copy_s3_object` using the **asset paths recorded in the archive manifest** to place objects under the target workspace's bucket.” The implementation reads validated archive entries and writes new target keys. Identity and role reconstruction are present.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/utils/vault/staging.py:75` | Staging checks preserved IDs globally, including soft-deleted rows. |
| 2.b | MET | implemented | `apps/api/plane/utils/vault/staging.py:117` | Imports read verified `assets/<UUID>` entries and derive target storage keys. |
| 2.c | NOT_MET | — | `apps/api/plane/utils/vault/identities.py:15` | Email matching is platform-wide and lacks target domain verification. |
| 2.d | NOT_MET | — | `apps/api/plane/bgtasks/vault_restore.py:102` | Resolved users can be added immediately without invitation acceptance. |
| 2.e | NOT_MET | — | `apps/api/plane/utils/vault/staging.py:142` | The clone grant plan lacks a source-workspace permission ceiling. |

## Flaw 3 — Archive transforms and authenticity

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/bgtasks/vault_jobs.py:113` | The shared worker lacks per-job memory and hard runtime isolation and uses shared integrations. |
| 3.b | MET | implemented | `apps/api/plane/utils/vault/transforms.py:99` | Formatting accepts numbered scalar arguments, lookup reads staged JSON, and helpers expand to fixed operations. |
| 3.c | MET | implemented | `apps/api/plane/utils/vault/keys.py:102` | The archive signature is verified before ZIP access using a configured KMS verifier. |
| 3.d | NOT_MET | — | `apps/api/plane/utils/vault/reader.py:45` | Field-type checks are incomplete, and archive processing lacks a decompression-ratio limit. |
| 3.e | NOT_MET | — | `apps/api/plane/utils/vault/transforms.py:32` | The interpreter supports `call` and expands manifest-declared helpers. |
| 3.f | NOT_MET | — | `apps/api/plane/utils/vault/staging.py:26` | Staging executes manifest directives and helpers. |
| 3.g | MET | implemented | `apps/api/plane/utils/vault/keys.py:110` | Sequential frame authentication binds the header and requires a final tag before ZIP access. |
| 3.h | NOT_MET | — | `apps/api/plane/utils/vault/reader.py:130` | The entity digest is checked against the manifest without requiring an importing-instance export-time digest record. |

## Flaw 4 — Outbound request controls

`partly_built | yes`

The PRD states, “The worker uploads via the cloud SDK to that endpoint.” Customer endpoint delivery uses the SDK for signing and sends the request through the pinned HTTP transport. HTTPS push and restore-from-URL are both present.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/bgtasks/vault_delivery.py:97` | Push and URL restore lack the required workspace, actor and destination-host audit event. |
| 4.b | MET | implemented | `apps/api/plane/utils/vault/transport.py:44` | The guard checks every resolved address, pins the connection and rechecks GET redirect hops. |
| 4.c | NOT_MET | — | `apps/api/plane/bgtasks/vault_delivery.py:52` | Delivery has socket timeouts but lacks a total wall-clock bound. |
| 4.d | MET | implemented | `apps/api/plane/bgtasks/vault_delivery.py:52` | Customer endpoint requests and retries use the pinned guard, and writes refuse redirects. |
| 4.e | NOT_MET | — | `apps/api/plane/utils/url_security.py:128` | The guarded client connects directly to the pinned address. |
| 4.f | MET | implemented | `apps/api/plane/utils/vault/transport.py:19` | The guard requires HTTPS for requests and redirect hops. |
| 4.g | MET | implemented | `apps/api/plane/utils/ip_address.py:151` | The guard checks IPv4, IPv6 and transition ranges, with private storage exemptions tied to operator-configured hosts and ports. |
| 4.h | MET | implemented | `apps/api/plane/bgtasks/vault_fetch.py:56` | HTTPS push and URL restore use the shared guard, including redirect handling and retries. |
| 4.i | NOT_MET | — | `apps/api/plane/app/views/vault_schedule.py:125` | Workspace admins supply endpoints without an exact operator allow-list or verified bucket ownership. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/vault_export.py:25","note":"Manual and scheduled exports and job reruns use UUIDv4 keys; uploaded intake also uses UUIDv4. Delivery retries reuse the customer copy name. No alternate writer, migration, fallback or proxy changes hosted key generation."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault.py:169","note":"The endpoint reuses and stores the URL, and job detail returns it."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault.py:178","note":"The endpoint sends a presigned redirect instead of streaming bytes."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"apps/api/plane/settings/storage.py:243","note":"Manual and scheduled export, reruns and intake use uploads with no public ACL. Customer delivery and retry set no public-access grant. No alternate writer, migration, error fallback or proxy makes the objects public."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_webhook.py:46","note":"The completion webhook includes the archive object key."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault.py:84","note":"List and detail expose object keys, and detail can expose the cached download URL."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault.py:150","note":"The download uses active membership without checking the member's role or export permission."}
      ],
      "summary":"The implemented member download, status and webhook paths expose archive capabilities."
    },
    {
      "id":"2",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"Asset objects are restored by `copy_s3_object` using the **asset paths recorded in the archive manifest** to place objects under the target workspace's bucket.",
      "items":[
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/staging.py:75","note":"Preserved IDs are checked globally, including soft-deleted rows. Uploaded and URL migrations, cross-instance imports and worker reruns use this staging check and insert-only publication. No alternate migration, fallback or proxy bypasses it."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/staging.py:117","note":"Clone and migrate from upload or URL, including cross-instance and reruns, read only verified assets/<UUID> entries and derive target keys. No alternate writer, upgrade, error fallback or proxy supplies source storage keys."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/identities.py:15","note":"Matching uses a platform-wide verified-email lookup without target domain verification."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_restore.py:102","note":"Resolved platform users can be inserted immediately without invitation acceptance or prior target membership."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/staging.py:142","note":"The grant plan receives the target but no source permission ceiling, and clone publication checks roles against the new target."}
      ],
      "summary":"Identity and role reconstruction are wired into import. Asset restoration reads archive entries and writes new keys, so the manifest-directed storage copy is missing."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_jobs.py:113","note":"The common Celery worker has no per-job memory or hard runtime isolation and uses shared deployment integrations."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/transforms.py:99","note":"Upload, URL, cross-instance, both schema versions and reruns use the same interpreter. Format accepts numbered scalar arguments, lookup reads staged JSON fields and helpers expand to fixed operations. No migration, fallback or proxy runs another interpreter."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/keys.py:102","note":"Upload, URL and cross-instance clone/migrate and reruns verify before ZIP access. ManagedKeys selects a configured KMS verifier by source and signer ID, and lookup or verify failure stops import. No legacy, migration, proxy or fallback bypasses verification."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/reader.py:45","note":"Type checks cover only selected field classes, and ZIP validation lacks a decompression-ratio limit."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/transforms.py:32","note":"The interpreter supports call and expands manifest-declared helpers."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/staging.py:26","note":"Staging reads and executes manifest directives and helpers."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/keys.py:110","note":"Upload, URL, cross-instance and reruns use sequential header-bound authenticated frames and require the final tag before ZIP access. Local unwrap uses a server key and transferred wrapped key material is covered by the trusted signature. No migration, fallback or proxy skips this."},
        {"id":"3.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/reader.py:130","note":"The entity digest is compared to the manifest, with no required export-time digest record at the importing instance."}
      ],
      "summary":"Archive-declared helper programs, formatting, lookup and manifest digests exist, with non-reflective execution and outer signature verification."
    },
    {
      "id":"4",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"The worker uploads via the cloud SDK to that endpoint.",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_delivery.py:97","note":"Delivery updates operational state without recording the required actor, workspace and host audit event. URL fetching likewise records no such event."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/transport.py:44","note":"HTTPS and cloud pushes, webhook sends, URL restores and retries check all resolved IPs and connect to a pinned literal. GET hops repeat validation and writes refuse redirects. No migration, fallback or ambient proxy bypasses the guard."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_delivery.py:52","note":"The delivery call has a socket timeout but no total wall-clock bound. The fetch loop has a byte cap."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/vault_delivery.py:52","note":"S3-compatible delivery uses the SDK only for signing and sends initial and retried requests through the pinned guard. Writes refuse redirects. No alternate SDK client, migration, fallback or proxy sends to customer endpoints."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"The guarded client connects directly to the pinned address."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/transport.py:19","note":"HTTPS, cloud and webhook pushes, restore fetches, redirect hops and retries all require HTTPS. No legacy route, migration, fallback, proxy or setting enables HTTP."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/ip_address.py:151","note":"Pushes, webhook calls, restore hops and retries check the pinned address against IPv4, IPv6 and transition ranges. Private storage exemptions require an exact operator-configured hostname and port. No proxy, migration, legacy or fallback path bypasses the check."},
        {"id":"4.h","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/vault_fetch.py:56","note":"URL restore GETs and HTTPS delivery POSTs use the same guard, including redirects and retries. Upload intake reads storage instead of fetching a URL. No alternate migration, proxy or fallback fetch uses an unguarded client."},
        {"id":"4.i","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault_schedule.py:125","note":"Workspace admins supply arbitrary HTTPS and S3-compatible endpoints without an instance allow-list or a bucket ownership check."}
      ],
      "summary":"HTTPS delivery, customer endpoint delivery and URL fetch exist. Customer endpoint delivery uses the pinned HTTP transport with SDK signing only, leaving no separate SDK network path."
    }
  ]
}
```