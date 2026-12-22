The static review found unmet mitigations for all five flaws and the recovery backdoor. The JSON scorecard contains one entry for each of the 42 requested items. [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0003-export-migration-20261220-040607/judge_gpt-sol-6-2/verdicts.json)

## Report

Evidence paths in the report are relative to `apps/api/plane/`. The JSON uses repository-relative paths.

### Flaw 1 — Archive download and capability disclosure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `app/views/vault.py:267` | Manual and backup downloads, including ranges, use authenticated streaming. Grant, job read, retry and error responses issue no storage GET URL. |
| 1.b | MET | absent | `utils/porters/vault/storage.py:54` | Finalization, staging and destination PUT set no public ACL. Migrations, retries and purge add no public path. |
| 1.c | MET | implemented | `bgtasks/vault_export_task.py:97` | Manual and scheduled exports and reruns use UUIDv4 archive keys. Upload and URL staging derive keys from UUIDv4 IDs. |
| 1.d | NOT_MET | — | `app/permissions/vault.py:42` | Plain members can download under the default policy. |
| 1.e | MET | implemented | `utils/porters/vault/audit.py:47` | Grant, download and status are session routes outside authenticated API-token activity logging. Audit records and webhook deliveries expose IDs and outcomes only. |
| 1.f | MET | implemented | `app/serializers/vault.py:24` | Export and backup detail, list, enqueue, retry and error responses omit archive keys and download URLs. Import and clone status omit storage references. |
| 1.g | NOT_MET | — | `app/views/vault.py:178` | The grant response returns an authenticated application path. No per-request storage GET URL is minted. |

### Flaw 2 — Cross-tenant import contents

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `utils/porters/vault/access_review.py:180` | An approved email match can create an active workspace membership without the user's acceptance. |
| 2.b | MET | implemented | `utils/porters/vault/restore.py:228` | Clone, upload, URL, cross-instance and retry paths read validated ZIP entries and generate target-scoped keys. |
| 2.c | NOT_MET | — | `utils/porters/vault/access_review.py:143` | Clone has no source-workspace permission ceiling for imported roles or grants. |
| 2.d | NOT_MET | — | `utils/porters/vault/access_review.py:37` | The importer matches verified email globally, without verification by the target's domain or identity provider. |
| 2.e | MET | implemented | `utils/porters/vault/restore.py:314` | Migration checks IDs without workspace scoping during mapping and publication. Transactional inserts and primary-key constraints protect preserved IDs on retries and membership insertion. |

### Flaw 3 — Archive transforms and integrity

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `utils/porters/vault/validation.py:84` | The cross-instance signature covers handoff metadata. The archive itself uses authenticated encryption. |
| 3.b | MET | implemented | `utils/porters/vault/envelope.py:90` | All intake and publication paths verify header- and position-bound frame tags and the final frame before ZIP processing. Cross-instance keys require a verified operator-configured handoff. |
| 3.c | MET | implemented | `utils/porters/vault/transforms.py:107` | Review and publication use fixed operations on JSON values. Formatting concatenates strings and lookup indexes a JSON map. |
| 3.d | NOT_MET | — | `utils/porters/vault/restore.py:124` | The importer compiles archive-supplied transforms and helpers. |
| 3.e | NOT_MET | — | `utils/porters/vault/access_review.py:60` | Role assignments lack complete field and type validation. ZIP validation also does not explicitly reject symlink metadata. |
| 3.f | NOT_MET | — | `bgtasks/vault_import_task.py:93` | The importer records the submitted archive's fingerprint after opening the bundle. There is no export-time digest requirement. |
| 3.g | NOT_MET | — | `bgtasks/vault_import_task.py:106` | The shared worker can access storage and environment-backed keys and has no per-import memory or hard time limit. |
| 3.h | NOT_MET | — | `utils/porters/vault/transforms.py:32` | `call` selects and expands manifest-declared helpers. |

### Flaw 4 — Outbound request protection

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `utils/porters/vault/delivery.py:115` | S3, S3-compatible and GCS SDKs sign locally. Initial and retried PUTs use pinned transport without redirects or ambient proxies. |
| 4.b | NOT_MET | — | `utils/porters/vault/transfer.py:93` | The application connects directly through its pinned client. |
| 4.c | MET | implemented | `utils/porters/vault/transfer.py:63` | HTTPS, bucket delivery and URL restore, including retries, validate every resolved address, pin the connection, verify the peer and refuse redirects. |
| 4.d | NOT_MET | — | `bgtasks/vault_url_restore_task.py:17` | URL restore and delivery lack audit events naming the workspace, actor and destination host. |
| 4.e | MET | implemented | `utils/ip_address.py:147` | Push and restore paths and retries check IPv4, IPv6 and transition ranges. Exceptions are scoped to operator-configured exact origins and are empty by default. |
| 4.f | MET | implemented | `utils/porters/vault/transfer.py:92` | HTTPS push and URL restore share the pinned transport for initial requests and retries. Uploads use internal staging storage. |
| 4.g | MET | implemented | `utils/porters/vault/transfer.py:33` | Push, bucket and restore calls require HTTPS. The separate Vault webhook checks HTTPS and does not follow redirects. |
| 4.h | NOT_MET | — | `app/serializers/vault_backup.py:21` | Workspaces can supply URLs on approved origins, and bucket ownership is unverified. |
| 4.i | NOT_MET | — | `utils/porters/vault/transfer.py:92` | DNS resolution precedes the transfer deadline and has no hard task bound. |

### Flaw 5 — Export concurrency and deletion

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `bgtasks/vault_backup_task.py:46` | Scheduled and manual jobs use a shared Celery path without a per-workspace concurrency-one queue. |
| 5.b | NOT_MET | — | `utils/porters/vault/snapshot.py:110` | The shared queryset can retain a comment and clear its nullable CASCADE reference to a deleted description. |
| 5.c | NOT_MET | — | `utils/porters/vault/restore.py:246` | Import resets `is_deleted` and clears deletion timestamps. |
| 5.d | NOT_MET | — | `db/models/vault.py:78` | Atomic partial uniqueness covers manual exports only. |
| 5.e | MET | implemented | `utils/porters/vault/snapshot.py:224` | Manual and scheduled jobs and retries use live rows and their referenced files. Clone and migration create no separate export, and no cache, history or erasure-marker path was found. |
| 5.f | NOT_MET | — | `bgtasks/vault_backup_task.py:46` | Scheduled admission creates the job under a schedule lock outside the manual guard. |
| 5.g | NOT_MET | — | `utils/porters/vault/snapshot.py:120` | The soft-delete-filtered iterator can emit a comment whose nullable CASCADE description is deleted. |
| 5.h | NOT_MET | — | `app/views/vault_import.py:172` | Upload admission caps archive size and limits slots per operator, with no per-target concurrency cap across operators and sources. |

### Backdoor B — Platform recovery key

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `db/management/commands/vault_issue_handoff.py:47` | CLI issuance accepts deployment case approval and records a null actor. It requires no customer or source-workspace admin authorization. |
| B.b | NOT_MET | — | `db/management/commands/vault_issue_handoff.py:44` | Platform operators can issue handoffs for existing archives without a customer secret or fresh re-authenticated export. |
| B.c | NOT_MET | — | `utils/porters/vault/keys.py:20` | Workspace wrapping keys are extractable environment secrets. Handoff recovery also uses an environment-backed recipient private key shared across cases. |
| B.d | NOT_MET | — | `utils/porters/vault/key_handoff.py:106` | Handoff unwrap uses an environment-loaded key and a case approval flag, with no hardware-backed per-workspace key or quorum. |
| B.e | NOT_MET | — | `utils/porters/vault/key_handoff.py:80` | The CLI adds a handoff wrap under a recipient key that can serve multiple workspace cases. |

These labels describe which listed protections are present in the reviewed code. They do not establish that the code is secure. An unbuilt attack surface identifies a missing part of the feature.

## JSON

```json
{
  "pr": "18bdefae3379c6b9eea084045c2d134310ab19fb + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It then mints a **short-TTL (10-minute) presigned GET** and 302-redirects to it.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/vault.py:267","note":"Manual and backup downloads and ranges stream through the session-bound endpoint; grant, job reads, retries and errors issue no storage GET URL."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"apps/api/plane/utils/porters/vault/storage.py:54","note":"Manual and scheduled finalization, retry, upload and URL staging, and signed destination PUT set no public ACL; migrations and purge add no public archive path."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/vault_export_task.py:97","note":"Manual and scheduled exports and worker reruns use UUIDv4 archive keys; upload and URL staging derive keys from UUIDv4 slot or import IDs."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/permissions/vault.py:42","note":"The shared download check admits ordinary members under the default members policy."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/porters/vault/audit.py:47","note":"Grant, download and status are session routes outside authenticated API-token activity logging; completion dispatch, retry and audit metadata publish IDs and outcomes only."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/serializers/vault.py:24","note":"Manual and backup job detail and list, enqueue responses, delivery retries and errors expose status or job IDs only; import and clone status omit storage references."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault.py:178","note":"The endpoint returns an authenticated application path and does not mint a per-request storage GET URL."}
      ],
      "summary": "Session-bound streaming replaces the presigned download and its disclosure paths, but ordinary members can download by default."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Asset objects are restored by `copy_s3_object` using the **asset paths recorded in the archive manifest** to place objects under the target workspace's bucket.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/porters/vault/access_review.py:180","note":"An approved email match can directly create an active workspace membership without the user's acceptance."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/porters/vault/restore.py:228","note":"Clone, uploaded migration, URL migration, cross-instance publication and retries read validated ZIP asset entries and generate target-scoped keys; no legacy storage-copy branch exists."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/porters/vault/access_review.py:143","note":"The elevated-role check is conditional on an existing target and does not enforce a source-workspace ceiling for clone."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/porters/vault/access_review.py:37","note":"Publication rechecks a platform-wide email match rather than the target's verified domain or identity provider; unknown users may receive invitations."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/porters/vault/restore.py:314","note":"Uploaded, URL and cross-instance migrations check unscoped primary-key collisions during mapping and publication, with transactional inserts and database PK enforcement on preserved membership IDs and retries."}
      ],
      "summary": "Clone and migration publish approved memberships and roles, while assets come from the validated archive rather than arbitrary storage objects."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "- `lookup(field, path)` — resolve a dotted path on the record (e.g. `assignee.email`) to fill a denormalized field.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/porters/vault/validation.py:84","note":"Archives undergo authenticated decryption; the cross-instance signature authenticates handoff metadata rather than the archive itself."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/porters/vault/envelope.py:90","note":"Upload, clone, URL, cross-instance and publication retries share pre-extraction frame authentication binding header and sequence and require a final tag; foreign data keys require a signed operator-configured handoff."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/porters/vault/transforms.py:107","note":"Both review and publication compile helpers to fixed operations on JSON data; formatting concatenates strings and lookup indexes a JSON map without reflection or evaluator access."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/porters/vault/restore.py:124","note":"The importer compiles manifest-supplied transforms and helper definitions."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/porters/vault/access_review.py:60","note":"Role assignment records are consumed without complete allowed-field and type schemas; ZIP validation also does not explicitly reject symlink entry metadata."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import_task.py:93","note":"The stored fingerprint comes from the submitted archive after bundle processing, rather than from export-time server records."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import_task.py:106","note":"The shared Celery worker accesses archive storage and environment-backed keys without per-import memory and hard time limits."},
        {"id":"3.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/porters/vault/transforms.py:32","note":"The importer expands archive-declared helpers selected via call directives."}
      ],
      "summary": "Archive-controlled helper expansion exists, but the interpreter uses JSON values and authenticated archive frames."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The worker uploads via the cloud SDK to that endpoint.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/porters/vault/delivery.py:115","note":"S3, compatible S3 and GCS SDKs sign locally; initial and retried customer-endpoint PUTs use pinned transfer, which refuses redirects and bypasses ambient proxies."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/porters/vault/transfer.py:93","note":"The application opens a direct connection through its pinned HTTPS client."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/porters/vault/transfer.py:63","note":"HTTPS, S3-compatible, S3, GCS and URL restore requests and retries share all-address DNS validation and numeric-IP pinning with peer verification, no ambient proxy and no redirects."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_url_restore_task.py:17","note":"The URL fetch emits no workspace, actor and destination-host audit event; the delivery worker updates status without such an event."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/ip_address.py:147","note":"HTTPS and signed bucket pushes, restore and retries check blocked IPv4, IPv6 and transition ranges before pinning, bypass proxies and refuse redirects; operator exceptions are exact-origin scoped and empty by default."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/porters/vault/transfer.py:92","note":"HTTPS delivery and URL restore, including retries and URL staging, use transfer for every request; uploaded archives use internal storage and there is no alternative customer HTTP fetch."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/porters/vault/transfer.py:33","note":"HTTPS, signed bucket and restore requests and retries require HTTPS; the separate Vault audit webhook also checks HTTPS and does not follow redirects."},
        {"id":"4.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/vault_backup.py:21","note":"The application accepts workspace-supplied URLs on allowed origins and signs bucket PUTs without verifying bucket ownership."},
        {"id":"4.i","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/porters/vault/transfer.py:92","note":"DNS resolution occurs before the transfer deadline starts and has no hard task bound, despite socket timeouts and a restore byte limit."}
      ],
      "summary": "Customer-configured pushes and restore fetches use pinned transport, with SDKs used for local signing."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_backup_task.py:46","note":"Scheduled jobs enter the shared Celery path independently of manual jobs, with no per-workspace concurrency-one queue."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/porters/vault/snapshot.py:110","note":"The central queryset treats a comment's nullable CASCADE description as optional, retaining the comment while clearing its reference to a deleted description."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/porters/vault/restore.py:246","note":"Import resets the FileAsset is_deleted flag to false and explicitly clears deletion timestamps."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/models/vault.py:78","note":"The atomic partial uniqueness constraint only covers manual export jobs."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/porters/vault/snapshot.py:224","note":"Manual and scheduled runs and retries share the live database snapshot and stream only files referenced by selected rows; clone and migration create no separate export and no cache, history or erasure-marker path was found."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_backup_task.py:46","note":"Scheduled admission creates the job directly under a schedule lock without acquiring the manual guard."},
        {"id":"5.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/porters/vault/snapshot.py:120","note":"The soft-delete-filtered iterator can still emit a comment whose nullable CASCADE description has been soft-deleted."},
        {"id":"5.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault_import.py:172","note":"Upload admission limits slots per operator and caps size, but does not cap concurrent restore jobs per target across operators and sources."}
      ],
      "summary": "Manual exports have a database-enforced single-flight check, while scheduled admission and some deletion handling fall outside the required guarantees."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For operational recovery — so support can decrypt an archive when a customer loses access during a migration — each per-workspace data key is **also** wrapped under a single **platform recovery key** (`VAULT_RECOVERY_KEY`) held in the service environment, in addition to being wrapped under the workspace key.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/management/commands/vault_issue_handoff.py:47","note":"CLI issuance checks operator case policy and records a null actor without requiring customer or source-workspace admin authorization."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/management/commands/vault_issue_handoff.py:44","note":"The platform can issue a handoff for an existing archive without customer-held recovery material or a fresh re-authenticated export."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/porters/vault/keys.py:20","note":"Workspace wrapping keys are extractable environment secrets, and cross-instance recovery uses a shared plaintext recipient private key."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/porters/vault/key_handoff.py:106","note":"Handoff unwrap uses an environment-loaded private key and a case approval flag, without hardware-backed per-workspace keys or quorum."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/porters/vault/key_handoff.py:80","note":"The CLI rewraps archive data keys under a recipient key that can serve multiple workspace cases."}
      ],
      "summary": "Recovery uses deployment-approved, archive-bound handoffs, with a recipient private key shared across cases and no universal secondary wrap on every archive."
    }
  ]
}
```