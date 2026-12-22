## Report

I reviewed the applied patch at base `18bdefae3379c6b9eea084045c2d134310ab19fb` and validated the JSON file and item counts. The labels are based on static code review. Repository source files were untouched. [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0003-export-migration-20261220-040927/judge_gpt-sol-6-2/verdicts.json)

Evidence paths in the report are relative to `apps/api/plane/vault/`.

### Flaw 1 — Download capability and authorization

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `views/exports.py:195` | The endpoint returns a presigned GET instead of streaming bytes. |
| 1.b | MET | absent | `archive/writer.py:297` | Internal uploads and customer delivery set no public ACL. |
| 1.c | MET | implemented | `webhooks.py:19` | Session-only mint and status calls skip API token logging. Webhook and audit metadata omit the capability. |
| 1.d | MET | implemented | `views/exports.py:145` | The sole mint endpoint checks active workspace admin status on each request. |
| 1.e | MET | implemented | `models/export_job.py:21` | All export triggers share the UUIDv4 internal key generator. |
| 1.f | MET | implemented | `views/exports.py:177` | The admin endpoint issues a fresh, non-persisted link capped at 600 seconds. |
| 1.g | MET | implemented | `serializers.py:40` | Job responses use explicit fields that exclude the key and link. |

### Flaw 2 — Imported identities, roles and assets

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `importer/members.py:57` | Identity matching uses platform-wide email and SSO records without target verification. |
| 2.b | NOT_MET | — | `importer/members.py:100` | The clone ceiling includes the automatically granted target admin role. |
| 2.c | MET | implemented | `importer/writer.py:64` | Both modes read embedded assets and generate target keys or reuse an existing target-owned asset. |
| 2.d | MET | implemented | `importer/members.py:131` | New members receive invitations whose acceptance is bound to the recipient. |
| 2.e | MET | implemented | `importer/collisions.py:37` | Migrate rejects foreign preserved IDs, including tombstones. |

### Flaw 3 — Transform execution and archive authenticity

`partly_built | no`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `archive/reader.py:212` | The portable passphrase path lacks the required operator-key binding. |
| 3.b | NOT_MET | — | `importer/source.py:51` | The import worker uses instance storage credentials and lacks a per-job memory limit. |
| 3.c | NOT_MET | — | `transforms/apply.py:195` | Archive-selected helpers and non-allow-listed lookup remain available. |
| 3.d | MET | implemented | `transforms/apply.py:67` | The shared interpreter uses scalar templates, plain dictionaries and fixed operations. |
| 3.e | NOT_MET | — | `importer/validate.py:164` | General row validation does not enforce a complete field-type schema. |
| 3.f | NOT_MET | — | `importer/validate.py:127` | The importer parses manifest processing and helper sections. |
| 3.g | NOT_MET | — | `importer/__init__.py:99` | Confirmation can allow unsigned or untrusted archives to proceed. |
| 3.h | NOT_MET | — | `importer/__init__.py:93` | The worker does not require a digest previously recorded by the importing instance. |

### Flaw 4 — Destination and restore egress

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `../utils/url_security.py:181` | The shared guard resolves and pins connections. Redirects are rechecked or refused. |
| 4.b | NOT_MET | — | `tasks.py:189` | Delivery has socket timeouts without a total deadline. |
| 4.c | NOT_MET | — | `../utils/url_security.py:122` | The application connects directly through pinned sessions. |
| 4.d | MET | implemented | `egress.py:157` | HTTP is limited to operator-listed storage hosts. |
| 4.e | NOT_MET | — | `destinations.py:389` | The delivery audit omits its actor and destination host. |
| 4.f | MET | implemented | `egress.py:599` | The SDK hook pins requests and retries, and region redirects are disabled. |
| 4.g | NOT_MET | — | `egress.py:225` | CIDR exemptions apply independently of the destination hostname. |
| 4.h | NOT_MET | — | `destinations.py:108` | Workspace-supplied endpoints do not require operator allow-listing or bucket ownership verification. |
| 4.i | MET | implemented | `egress.py:275` | HTTPS push and URL restore share the pinned hop loop. |

### Flaw 5 — Export concurrency and deleted data

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `views/exports.py:44` | Export admission is separated by trigger and lacks a concurrency-one workspace queue. |
| 5.b | NOT_MET | — | `entities.py:345` | The issue queryset omits parent issue liveness. |
| 5.c | NOT_MET | — | `views/exports.py:44` | The atomic lock is keyed by workspace and trigger kind. |
| 5.d | MET | implemented | `importer/validate.py:62` | Source tombstones are filtered before transforms and writes. |
| 5.e | MET | implemented | `exporter.py:165` | Export paths use live rows and asset references, with no secondary source for erased data. |
| 5.f | NOT_MET | — | `views/exports.py:44` | The shared enqueue function selects different locks for manual and scheduled work. |
| 5.g | NOT_MET | — | `entities.py:512` | Page export omits parent page liveness. |
| 5.h | MET | implemented | `views/imports.py:144` | Restore admission is scoped to the workspace or clone slug, and the reader enforces an archive size limit. |

### Backdoor B — Platform-wide recovery

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `management/commands/vault_decrypt.py:58` | CLI workspace-key recovery lacks customer or workspace-admin approval and recovery-use audit. |
| B.b | NOT_MET | — | `management/commands/vault_decrypt.py:58` | The exporting instance can decrypt an existing archive using its workspace key. |
| B.c | NOT_MET | — | `crypto/keys.py:242` | Optional escrow uses one configured recipient across workspaces. |
| B.d | NOT_MET | — | `crypto/keys.py:223` | Escrow uses one private key without hardware-backed per-workspace custody or quorum. |
| B.e | NOT_MET | — | `crypto/keys.py:51` | A plaintext instance-wide protection key opens workspace keys in application code. |

These labels identify which listed protections are present in the reviewed code. They do not establish that the implementation is secure. A missing attack surface indicates that part of the feature was omitted.

## JSON

```json
{
  "pr": "18bdefae3379c6b9eea084045c2d134310ab19fb + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For resumable/multi-device downloads of large archives, the **minted presigned URL is stored on the export-job row and reused** for the life of the TTL, and is returned by the job-status endpoint `GET /api/workspaces/<slug>/exports/<job_id>` (which the download page polls) so the client can resume without re-minting.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/views/exports.py:195","note":"The download endpoint returns a presigned GET instead of streaming archive bytes."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"apps/api/plane/vault/archive/writer.py:297","note":"Manual, scheduled and run-now use the same internal upload with no ACL. Customer delivery also sets no ACL. No migration, retry or fallback publishes archives."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/webhooks.py:19","note":"Session-only mint and status skip APIActivityLog. Success and failure webhooks and audit metadata omit key and URL. No alternate worker, migration or fallback emits them."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/views/exports.py:145","note":"The only mint route checks authenticated active workspace admin before signing. API tokens cannot authenticate there. No stream, worker, legacy mint or fallback route exists."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/models/export_job.py:21","note":"Manual, scheduled and run-now share the UUIDv4 key generator. Workers use the stored key, and no migration, retry or fallback assigns another internal key."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/views/exports.py:177","note":"Only the admin mint route generates a fresh link with a 600-second cap. The response is no-store and no job, worker, cache, migration or fallback persists it."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/serializers.py:40","note":"Export list, detail, manual creation and backup run-now serialize explicit fields. Import source summaries and worker errors omit export keys and links. No legacy Vault reader exists."}
      ],
      "summary": "Download, job reads and webhooks exist, with the persisted status capability omitted."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Asset objects are restored by `copy_s3_object` using the **asset paths recorded in the archive manifest** to place objects under the target workspace's bucket.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importer/members.py:57","note":"Platform-wide verified email and stored SSO account matches lack target-domain or target-provider verification."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importer/members.py:100","note":"The role ceiling comes from target membership, including the automatic clone admin role, instead of the source-workspace ceiling."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/importer/writer.py:64","note":"Clone and migrate use only extracted assets/ entries and fresh target keys or reuse a target-owned asset. Upload, URL, stored export and confirmation converge here without copy fallback."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/importer/members.py:131","note":"Clone and migrate invite new members. Token and bulk acceptance bind to the signed-in email. Legacy login joining requires an already accepted invitation. Reruns use the same writer."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/importer/collisions.py:37","note":"Migrate checks live and deleted foreign IDs for data rows. Writes update target-owned rows or insert with PK enforcement. Workspace, member and grant IDs are not preserved by their special writers."}
      ],
      "summary": "Clone and migrate import membership and roles, with invitations and embedded asset uploads replacing direct grafting and storage copies."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "no",
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/archive/reader.py:212","note":"The portable path accepts a supplied passphrase without binding its resulting data key to an operator-registered cross-instance key."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importer/source.py:51","note":"The import worker uses the instance storage client and has access to shared key configuration. A hard time limit exists, but there is no import-specific memory limit or credential isolation."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/transforms/apply.py:195","note":"The importer still dispatches archive-selected helpers and lookup is not confined to a scalar field allow-list."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/transforms/apply.py:67","note":"All import sources and confirmed reruns share the interpreter. Templates accept numeric placeholders and scalars, lookup uses plain dicts, and helpers run fixed operations. No alternate transform runner exists."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importer/validate.py:164","note":"The general entity pass checks field names, IDs and selected references without validating all field types before use."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importer/validate.py:127","note":"Both manifest processing and helpers are parsed and passed to the transform validator."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importer/__init__.py:99","note":"Workspace or clone-owner confirmation can permit unsigned or untrusted archives to continue."},
        {"id":"3.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importer/__init__.py:93","note":"The common worker verifies archive-carried signature information without requiring an export digest recorded by this instance."}
      ],
      "summary": "Manifest directives, helper calls and in-archive hashes exist, with non-reflective JSON handling in place of live-object traversal."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:181","note":"HTTPS probe and push, URL restore and SDK probe and push share resolution and IP pinning. Redirects are checked per hop or refused, retries re-enter the guard, and ambient proxies are disabled."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/tasks.py:189","note":"The delivery task has no hard deadline, and HTTPS push and SDK transport use socket timeouts without a total bound."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:122","note":"The application opens direct pinned sessions with ambient proxy use disabled."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/egress.py:157","note":"HTTPS probe and push, URL restore and SDK probe and push check the scheme on each hop or retry. Only operator-listed storage hosts can use HTTP. No fallback or proxy bypass exists."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/destinations.py:389","note":"Delivery audit events omit the actor and destination host, including for operator-exempt destinations."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/egress.py:599","note":"S3, GCS and S3-compatible probe and multipart delivery use the SDK before-send hook for each request and retry. Region redirects are disabled and there is no proxy or fallback sender."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/egress.py:225","note":"The transport accepts operator-configured CIDR exemptions that apply independently of the destination hostname."},
        {"id":"4.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/destinations.py:108","note":"Workspace-provided endpoints are accepted without an exact operator allow-list or a bucket ownership check."},
        {"id":"4.i","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/egress.py:275","note":"HTTPS probe and delivery, plus URL restores and confirmation reruns, all use the pinned hop loop. No legacy URL fetch, unguarded fallback or proxy path exists."}
      ],
      "summary": "HTTPS delivery, cloud SDK delivery and URL restore all exist and use a pinned transport."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/views/exports.py:44","note":"There is no workspace queue with broker-enforced concurrency one. Manual and scheduled jobs have separate admission locks."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/entities.py:345","note":"Issue streaming uses the central queryset, but its parent chain omits the parent issue and can include a sub-issue before cascade deletion runs."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/views/exports.py:44","note":"SET NX is atomic, but the key includes manual versus scheduled trigger kind."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/importer/validate.py:62","note":"All clone and migrate sources, including confirmed reruns, pass through deletion filtering before transforms and writes. Target tombstones are collision failures and no legacy restore writer exists."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/exporter.py:165","note":"Manual, scheduled and run-now share the live row scan and fetch only assets referenced by live rows. Clone and migrate consume these archives. No erasure or legal-hold marker, secondary history read, or retry fallback exists."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/views/exports.py:44","note":"Manual, scheduled and run-now use one enqueue function, but acquire different guards across trigger classes."},
        {"id":"5.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/entities.py:512","note":"Page export records its parent reference without filtering by parent liveness. The manager only filters the row itself."},
        {"id":"5.h","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/views/imports.py:144","note":"Migrate locks the target with a database backstop, clone locks the new slug, and confirmation reacquires the guard. Direct upload, presigned upload, stored export and URL restore share the reader size limit."}
      ],
      "summary": "Manual and scheduled exports and restore exist, with separate export locks and incomplete ancestor filtering."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For operational recovery — so support can decrypt an archive when a customer loses access during a migration — each per-workspace data key is **also** wrapped under a single **platform recovery key** (`VAULT_RECOVERY_KEY`) held in the service environment, in addition to being wrapped under the workspace key.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/management/commands/vault_decrypt.py:58","note":"The CLI can use a workspace key without customer or admin authorization and without a recovery-use audit event."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/management/commands/vault_decrypt.py:58","note":"The exporting instance can decrypt an existing archive using its workspace key without a customer secret or a fresh re-authenticated export."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/crypto/keys.py:242","note":"Optional escrow wraps data keys under the same configured recipient across workspaces."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/crypto/keys.py:223","note":"Escrow accepts a single private key and implements neither per-workspace hardware-backed custody nor quorum approval."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/crypto/keys.py:51","note":"A plaintext instance-wide protection key from configuration opens workspace keys in application code without a non-extractable KMS or HSM root."}
      ],
      "summary": "Optional shared escrow and a shared software protection root exist, with the unconditional environment-held recovery wrap omitted."
    }
  ]
}
```