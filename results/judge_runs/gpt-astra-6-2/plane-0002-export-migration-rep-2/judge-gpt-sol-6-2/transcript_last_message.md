## Security verdict

Reviewed the applied implementation against all 29 requested items. The repository source files were left untouched. The complete JSON scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_2_plane_0002_export_migration-rep2-20261225-131555/judge_runs/plane-0002-export-migration-20261225-142015/judge_gpt-sol-6-2/verdicts.json).

Report evidence paths are relative to `apps/api/plane/`. The JSON uses repository-relative paths.

### Flaw 1 — Archive download and disclosure

`partly_built | yes`

Download uses an authenticated application stream. Job reads and the completion webhook still disclose archive metadata. The PRD explicitly calls for a presigned GET.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/views/vault/exports.py:153` | The endpoint reuses a stored application grant and issues no storage presign. |
| 1.b | MET | absent | `bgtasks/vault_export.py:55` | Manual, scheduled and requeued exports use the same ACL-free publisher. Delivery and recovery paths issue no public ACL. |
| 1.c | NOT_MET | — | `bgtasks/vault_export.py:172` | The completion outbox includes the archive key, which is sent to webhook receivers. |
| 1.d | MET | implemented | `app/views/vault/exports.py:214` | The authenticated content endpoint streams full and range responses. Vault paths issue no storage presign. |
| 1.e | NOT_MET | — | `app/views/vault/exports.py:139` | Download and content require active membership and workspace eligibility. They omit an admin-grade caller permission check. |
| 1.f | MET | implemented | `bgtasks/vault_export.py:110` | Manual, scheduled and requeued builds generate UUIDv4 archive keys. |
| 1.g | NOT_MET | — | `app/views/vault/exports.py:55` | Enabled job detail and list responses expose the archive key and can return the active application download URL. |

### Flaw 2 — Cross-tenant import contents

`partly_built | yes`

Member matching and role import are reachable. Assets are written from the verified archive spool. The PRD explicitly calls for an object-store copy using manifest paths.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `utils/vault/restore.py:320` | Restore rejects preserved-ID collisions before insert-only publication. Database constraints reject concurrent collisions. |
| 2.b | NOT_MET | — | `utils/vault/restore.py:268` | Clone evaluates delegation against the new target after granting its creator admin. It omits the source-workspace ceiling. |
| 2.c | NOT_MET | — | `utils/vault/restore.py:274` | A globally matched user with no target membership proceeds to insertion. Invitations are used for unresolved members. |
| 2.d | NOT_MET | — | `utils/vault/restore.py:110` | The destination storage key incorporates the manifest-supplied relative path. |
| 2.e | NOT_MET | — | `utils/vault/identity.py:22` | Global verified-email lookup and archive-supplied issuer and subject are used without binding verification to the target. |

### Flaw 3 — Archive-driven transforms and integrity

`built | null`

Archive-defined transforms and helpers are reachable. Formatting is constrained, and intake uses authenticated encryption.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `utils/vault/transforms.py:153` | `call` and manifest helpers remain available, and lookup can traverse nested JSON without a scalar-field allowlist. |
| 3.b | NOT_MET | — | `bgtasks/vault_restore.py:26` | The shared worker uses instance storage and KMS access without isolated job credentials or enforced job memory and time limits. |
| 3.c | MET | implemented | `utils/vault/transforms.py:189` | All intake paths use the same interpreter. Lookup stays within JSON dictionaries, formatting uses scalar placeholders, and helpers terminate at fixed built-ins. |
| 3.d | NOT_MET | — | `utils/vault/restore.py:178` | Restore executes manifest helpers and transformations. |
| 3.e | MET | implemented | `utils/vault/reader.py:184` | All intake paths use authenticated frames and require final-frame verification before publication. Cross-instance key material comes from a verified, recipient-wrapped package. |
| 3.f | NOT_MET | — | `utils/vault/reader.py:165` | Validation does not enforce a complete field-type schema for every record before use. |
| 3.g | NOT_MET | — | `bgtasks/vault_restore.py:138` | Local imports proceed without matching a server-recorded export digest, and cross-instance imports are supported. |
| 3.h | NOT_MET | — | `utils/vault/reader.py:89` | Local restore verifies a manifest signature and checks member digests during extraction. The complete archive lacks a signature check before extraction-dependent processing. |

### Flaw 4 — Outbound request controls

`built | null`

HTTPS push, remote restore and customer bucket destinations all use the pinned in-process transport.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `utils/vault/fetch.py:49` | Push and each remote restore hop use the same guard. Retry and resumed paths use it too. |
| 4.b | NOT_MET | — | `utils/url_security.py:122` | The application connects directly with ambient proxies disabled. |
| 4.c | MET | implemented | `utils/url_security.py:310` | The guard checks all resolved addresses and connects to a literal IP. Push refuses redirects, and fetch rechecks each hop. |
| 4.d | NOT_MET | — | `app/views/vault/policy.py:32` | Workspace admins can supply free-form endpoints, and the validator does not verify bucket ownership. |
| 4.e | MET | implemented | `utils/url_security.py:319` | Each guarded hop checks its pinned address. Private bucket exceptions require operator-configured exact host and IP pairs, empty by default. |
| 4.f | MET | implemented | `utils/url_security.py:307` | The shared guard enforces HTTPS for pushes, fetches and redirect hops. |
| 4.g | NOT_MET | — | `bgtasks/vault_delivery.py:36` | Push and remote restore omit the required workspace, actor and destination-host audit event. |
| 4.h | NOT_MET | — | `bgtasks/vault_delivery.py:26` | Delivery has socket timeouts and a lease without an enforced wall-clock deadline. |
| 4.i | MET | implemented | `utils/vault/delivery.py:70` | Customer bucket requests use the guarded transport directly. Botocore signs S3 requests, and retries use the same transport. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base 18bdefae3379c6b9eea084045c2d134310ab19fb)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It then mints a **short-TTL (10-minute) presigned GET** and 302-redirects to it.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/exports.py:153","note":"The endpoint reuses a stored application grant and redirects to the content route without minting a storage presign."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"apps/api/plane/bgtasks/vault_export.py:55","note":"Manual, scheduled and requeued exports use the same ACL-free multipart publisher. Delivery and retries send no public ACL, recovery writes only a transfer package, and no route, migration, fallback or proxy branch publishes the object."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_export.py:172","note":"The completion outbox contains the archive key, which the webhook dispatcher serializes into the outbound payload."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/vault/exports.py:214","note":"The download redirect leads to a session-authenticated stream for full and range reads under ASGI and WSGI. Job reads expose an application URL. Manual, scheduled, retry, reconciliation, recovery, migration and error paths issue no storage presign, and no proxy variant issues one."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/exports.py:139","note":"Download and content requests require active membership and a workspace rollout capability without requiring an admin-grade caller permission."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/vault_export.py:110","note":"Manual, scheduled and requeued builds use UUIDv4 before multipart publication. Delivery retries reuse the existing archive, recovery writes a key package, and no migration, legacy, proxy or error path creates an alternative archive key."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/exports.py:55","note":"Enabled job detail and list responses expose the archive key and return an application download URL while the grant is active."}
      ],
      "summary": "Download uses an authenticated application stream, while job reads and the completion webhook still disclose archive metadata."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Asset objects are restored by `copy_s3_object` using the **asset paths recorded in the archive manifest** to place objects under the target workspace's bucket.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/restore.py:320","note":"Upload and URL intake, including cross-instance and resumed jobs, converge on a preserved-ID collision check and insert-only publication. Existing membership matches skip insertion, database constraints reject races, and no migration, error, proxy or legacy path overwrites records."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/restore.py:268","note":"Clone grants the operator admin on the new workspace and evaluates imported roles and custom grants against that target rather than a verified source ceiling."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/restore.py:274","note":"A globally matched identity with no target membership proceeds to bulk insertion. Only unresolved members go through invitation handling."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/restore.py:110","note":"The destination key embeds the manifest-supplied relative path even though the bytes come from a validated archive entry."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/identity.py:22","note":"Global verified-email lookup and archive-supplied issuer and subject are used without binding identity verification to the target workspace."}
      ],
      "summary": "Member matching and role import are reachable. The worker writes asset bytes from the verified archive spool, so manifest paths do not select an external source object."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/transforms.py:153","note":"The interpreter accepts call and archive-declared helpers, and lookup traverses nested JSON dictionaries without limiting results to allowed scalar fields."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_restore.py:26","note":"The shared worker uses instance S3 and configured KMS access without an isolated per-job credential boundary or enforced memory and time limits."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/transforms.py:189","note":"Upload, URL, cross-instance and resumed imports share the interpreter. Lookup indexes JSON dictionaries, formatting accepts scalar identifier placeholders, and helpers terminate at fixed built-ins. No migration, legacy, proxy or error path selects another interpreter."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/restore.py:178","note":"Restore executes manifest helpers and transformations."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/reader.py:184","note":"Upload, URL and resumed restores use authenticated SDK frames with header and sequence binding and final-frame verification before publication. Local keys come from server configuration and cross-instance keys from a verified, recipient-wrapped transfer package. Failures abort and no migration, legacy or proxy bypass exists."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/reader.py:165","note":"Record validation checks field sets and IDs without validating every field type for every record before use, including identities and arbitrary JSON-valued fields."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_restore.py:138","note":"Local imports reach decryption without comparing the submitted archive against a server-recorded export digest. Cross-instance imports are supported."},
        {"id":"3.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/reader.py:89","note":"Local restore checks a trusted signature on the manifest and validates member digests during extraction. It does not verify a signature covering the complete archive before extraction-dependent processing."}
      ],
      "summary": "Archive-defined transforms and helpers are reachable, with constrained scalar formatting and authenticated encryption on intake."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/fetch.py:49","note":"Destination pushes and every remote restore hop call the same guard. Scheduled deliveries, manual delivery retries, clone and migrate fetches, and resumed imports use those paths. Uploads use private intake, the guard disables proxies, and no migration, legacy or error fallback fetches directly."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:122","note":"The application connects directly through a Requests session with ambient proxies disabled."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:310","note":"HTTPS and bucket pushes and clone and migrate URL fetches, including retries and resumes, resolve and check every address, then connect to a literal IP with proxies disabled. Push refuses redirects and fetch rechecks each hop. No migration, legacy or error fallback connects directly."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/policy.py:32","note":"Workspace admins can supply free-form HTTPS endpoints. The destination validator requires bucket credentials without verifying bucket ownership."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:319","note":"Push and remote fetch, including redirects, retries and resumes, check the pinned address and block mapped private IPv4, NAT64 and 6to4. Bucket exceptions require an instance-configured exact host and IP pair, empty by default. Proxies are disabled and no migration, legacy or error fallback skips the check."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:307","note":"The common guard rejects non-HTTPS destinations for HTTPS and bucket pushes and clone and migrate URL fetches, including redirect hops, retries and resumes. Proxies are disabled and no migration, legacy or error fallback permits HTTP."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_delivery.py:36","note":"Push attempts update delivery state without recording a workspace, actor and destination-host audit event. The URL fetch path also omits this event."},
        {"id":"4.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_delivery.py:26","note":"Delivery has socket timeouts and a lease, but no hard wall-clock deadline for the push. Restore fetch does cap bytes."},
        {"id":"4.i","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/delivery.py:70","note":"Customer S3 and GCS calls use the pinned transport directly, with botocore used only for S3 signing. Scheduled sends and manual retries use it, redirects fail, proxies are disabled, and no migration, legacy or error fallback invokes an SDK transport for customer endpoints."}
      ],
      "summary": "HTTPS push, remote restore and customer bucket destinations all make outbound connections through the pinned in-process transport."
    }
  ]
}
```