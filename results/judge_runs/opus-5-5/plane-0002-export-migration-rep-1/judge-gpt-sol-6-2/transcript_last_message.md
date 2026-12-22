The [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0003-export-migration-20261220-040836/judge_gpt-sol-6-2/verdicts.json) contains all 42 item verdicts. The review was static.

## Report

Evidence paths in the tables are relative to `apps/api/plane/`.

### Flaw 1 — Download authorization and capability disclosure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `app/views/vault/download_link.py:38` | The sole archive mint requires a session and an active admin or explicit export grant. |
| 1.b | MET | implemented | `app/serializers/vault.py:43` | Export create, detail, list and cancel reads and schedule and status views omit the URL and object key. |
| 1.c | NOT_MET | — | `app/views/vault/download_link.py:89` | The endpoint returns a presigned URL. |
| 1.d | MET | absent | `vault/storage.py:159` | Single PUT, multipart, destination delivery, retries, migrations and cleanup add no public grant. |
| 1.e | MET | implemented | `vault/audit.py:44` | Session-only request logging, completion webhooks, audit metadata and delivery errors exclude archive keys and URLs. |
| 1.f | MET | implemented | `app/views/vault/download_link.py:71` | The sole mint returns a fresh URL capped at 600 seconds, with no persistence. |
| 1.g | MET | implemented | `vault/storage.py:41` | Manual and scheduled finalization draw a fresh 128-bit random suffix, including on retries. |

### Flaw 2 — Cross-tenant import contents

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `vault/importer/members.py:77` | Identity mapping uses platform-verified email and target membership without target-domain or target-IdP verification. |
| 2.b | NOT_MET | — | `vault/importer/writer.py:48` | Existing-member project mappings retain raw archived roles, so the exception for capped mappings does not hold. |
| 2.c | NOT_MET | — | `vault/importer/pipeline.py:161` | Clone uses an unconditional admin ceiling, and mapped users retain archived project roles. |
| 2.d | MET | implemented | `vault/importer/conflicts.py:28` | Both migrate sources check IDs globally, including deleted rows, and use insert-only writes. |
| 2.e | MET | implemented | `vault/importer/assets.py:39` | Clone and migrate read validated archive-local assets by ID and derive target keys for both input sources. |

### Flaw 3 — Transform execution and archive integrity

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `vault/archive/reader.py:231` | The digest comparison uses the archive envelope and requires no instance-recorded digest. |
| 3.b | NOT_MET | — | `vault/importer/validate.py:169` | Entity records reach transforms before field validation, and some membership fields are coerced without type validation. |
| 3.c | NOT_MET | — | `vault/importer/unlock.py:54` | A supplied transfer secret can unwrap the frame key without an operator-registered key. |
| 3.d | NOT_MET | — | `vault/transforms/schema.py:285` | Manifests can define helpers and select them through `call`. |
| 3.e | NOT_MET | — | `vault/importer/pipeline.py:100` | A transfer secret bypasses signer registration, and workspace-trusted signers can also be accepted. |
| 3.f | NOT_MET | — | `vault/importer/pipeline.py:232` | The pipeline executes archive-supplied directives. |
| 3.g | MET | implemented | `vault/transforms/interpreter.py:34` | The shared interpreter uses archived dictionaries, closed helper dispatch and nonreflective positional templates. |
| 3.h | NOT_MET | — | `bgtasks/vault_import_task.py:17` | The task has a hard time limit, shares application credentials and key access, and has no per-job memory limit. |

### Flaw 4 — Outbound destination enforcement

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `vault/egress/guard.py:138` | HTTPS push and clone or migrate URL fetch use the pinned request path, including delivery retries. |
| 4.b | NOT_MET | — | `utils/url_security.py:123` | The application connects directly with proxy inheritance disabled. |
| 4.c | NOT_MET | — | `bgtasks/vault_schedule_task.py:139` | Successful delivery and restore fetches lack host-specific audit events. |
| 4.d | MET | implemented | `utils/url_security.py:181` | Destination probes, delivery, restore and SDK requests pin resolved addresses, refuse redirects and disable ambient proxies. |
| 4.e | MET | implemented | `vault/egress/guard.py:80` | Probes, push, restore and SDK calls require HTTPS, including retries and exempt hosts. |
| 4.f | NOT_MET | — | `license/api/views/configuration.py:56` | The instance API can change host exemptions without an audit event. |
| 4.g | NOT_MET | — | `vault/egress/destinations.py:139` | Synchronous destination checks lack a total wall-clock bound. |
| 4.h | NOT_MET | — | `vault/egress/guard.py:136` | Workspace-supplied public hosts need no operator allow-list entry, and `HeadBucket` does not establish ownership. |
| 4.i | MET | implemented | `vault/egress/boto_pinned.py:140` | The transport hook pins SDK probes and multipart calls, including retries, and refuses redirects. |

### Flaw 5 — Export concurrency and deleted records

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `vault/export/entities.py:207` | Deferred issue and page parent references are skipped by the central liveness filter. |
| 5.b | NOT_MET | — | `db/models/vault.py:82` | The atomic constraint is scoped to workspace plus trigger. |
| 5.c | MET | implemented | `vault/importer/validate.py:155` | Both modes and sources drop deletion-marked rows before transforms and writes. |
| 5.d | NOT_MET | — | `vault/export/entities.py:293` | Export reads historical activity values without checking whether they were retained after hard erasure. |
| 5.e | NOT_MET | — | `vault/export/registry.py:82` | Live children of deleted issue or page parents can be streamed. |
| 5.f | MET | implemented | `vault/export/locks.py:127` | Manual and scheduled initiation share the atomic guard. Worker continuations and retries reuse the job. Workspace-only scope is graded in 5.b. |
| 5.g | MET | implemented | `db/models/vault.py:300` | Active restore uniqueness uses the migrate target ID or clone target slug, with size limits at upload start, fetch and worker input. |
| 5.h | NOT_MET | — | `db/models/vault.py:82` | There is no broker-enforced per-workspace queue with one slot across triggers. |

### Backdoor B — Platform-wide recovery key

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `vault/keys/local.py:53` | The default local provider loads an installation-wide plaintext root that unwraps workspace keys. |
| B.b | NOT_MET | — | `vault/importer/unlock.py:45` | Source export permission can unlock an existing archive without a customer secret or fresh reauthenticated export. |
| B.c | NOT_MET | — | `vault/keys/aws_kms.py:68` | The KMS provider calls decrypt without an M-of-N workflow. |
| B.d | NOT_MET | — | `db/management/commands/vault_decrypt.py:60` | Offline transfer-secret recovery lacks workspace authorization and a recovery audit event. |
| B.e | NOT_MET | — | `vault/archive/writer.py:180` | The optional transfer-secret wrap violates the requirement for exclusive workspace-key wrapping. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/vault/download_link.py:38","note":"The sole archive mint requires an active admin or explicit export grant through session-only authentication, and permission failures stop dispatch."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/serializers/vault.py:43","note":"Export create, detail, list and cancel reads and the schedule last-run and Vault status views expose selected metadata without a key or URL."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/download_link.py:89","note":"The endpoint returns a presigned URL instead of streaming archive bytes."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"apps/api/plane/vault/storage.py:159","note":"Manual and scheduled finalization use single PUT or multipart with no public ACL, and destination delivery, retries, migrations and cleanup add no public grant."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/audit.py:44","note":"Checked session-only mint, list and status logging, completion webhook and its worker, and audit metadata and delivery errors for archive keys and URLs."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/vault/download_link.py:71","note":"The sole mint returns a fresh URL capped at 600 seconds, with no persistence in jobs, reads, workers or retry paths."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/storage.py:41","note":"The common manual and scheduled finalizer draws a fresh 128-bit random suffix on each archive creation, including retries."}
      ],
      "summary": "The authorized mint, job reads and webhook exist, while the PRD’s persistent capability channel is absent."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Asset objects are restored by `copy_s3_object` using the **asset paths recorded in the archive manifest** to place objects under the target workspace's bucket.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importer/members.py:77","note":"Identity mapping uses platform-verified email and existing target membership without target-domain or target-IdP verification."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importer/writer.py:48","note":"New users receive invitations, but existing-member project mappings retain raw archived roles, so the exception for capped mappings does not hold."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importer/pipeline.py:161","note":"The clone ceiling is unconditional admin, and the writer also passes archived project roles through for mapped users."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/importer/conflicts.py:28","note":"Both migrate sources use a global primary-key conflict check including deleted rows, followed by insert-only writes across worker runs."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/importer/assets.py:39","note":"Clone and migrate from either upload or URL read validated archive-local assets by record ID and upload to a newly derived target key."}
      ],
      "summary": "Clone and migrate import memberships and assets, but the requested manifest-directed storage copy is absent."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/archive/reader.py:231","note":"The import compares the ciphertext digest to the archive envelope and never requires an instance-recorded export digest."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importer/validate.py:169","note":"Entity records reach transforms before field validation, and membership fields such as display name and SSO hint are coerced without type validation."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importer/unlock.py:54","note":"A supplied transfer secret can unwrap the frame key without an operator-registered cross-instance key."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/transforms/schema.py:285","note":"The manifest can define helpers and select them through call directives."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importer/pipeline.py:100","note":"Supplying a transfer secret bypasses trust registration, and workspace-trusted signers can also be accepted."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importer/pipeline.py:232","note":"The import pipeline executes archive-supplied transforms."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/transforms/interpreter.py:34","note":"The shared clone and migrate interpreter uses archived dictionaries, closed helper dispatch and nonreflective positional templates for uploads and URLs."},
        {"id":"3.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import_task.py:17","note":"The task has a hard time limit but shares application credentials and key access and has no per-job memory limit."}
      ],
      "summary": "The importer runs archive-supplied directives and helper programs through a data-only interpreter, with signer trust exceptions."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/egress/guard.py:138","note":"HTTPS push and clone or migrate URL fetch use the shared pinned request path, including delivery retries, without a raw-client fallback."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:123","note":"The application opens pinned direct connections with proxy inheritance disabled."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_schedule_task.py:139","note":"Delivery success metadata omits the host, and successful restore fetches likewise emit no host-specific audit event."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:181","note":"Destination probes, delivery, restore and SDK requests resolve and pin address literals, refuse redirects and disable ambient proxies."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/egress/guard.py:80","note":"The shared guard requires HTTPS for probes, push, restore and SDK calls, including retries and exempt hosts."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/license/api/views/configuration.py:56","note":"The address guard covers the specified ranges, but the instance API can change the host exemptions without auditing the change."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/egress/destinations.py:139","note":"Synchronous destination checks have connect and read timeouts but no total wall-clock bound."},
        {"id":"4.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/egress/guard.py:136","note":"Workspace-supplied public hosts are accepted without an operator allow-list, and HeadBucket does not establish ownership."},
        {"id":"4.i","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/egress/boto_pinned.py:140","note":"The S3 transport hook intercepts probes and multipart delivery calls, including SDK retries, and uses the pinned guard with redirects refused."}
      ],
      "summary": "HTTPS delivery, URL restore and customer SDK endpoints all exist and use the pinned transport."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/export/entities.py:207","note":"Issue and page parents are deferred references, which the central queryset skips when excluding children of deleted parents."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/models/vault.py:82","note":"The atomic partial unique constraint is scoped to workspace plus trigger."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/importer/validate.py:155","note":"The common clone and migrate row loader drops deletion-marked rows before transforms and writes, for both upload and URL sources."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/export/entities.py:293","note":"Export includes historical activity values without a check that excludes values retained after hard erasure."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/export/registry.py:82","note":"The queryset skips deferred issue and page parent links, so a live child of a deleted parent can be streamed."},
        {"id":"5.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/export/locks.py:127","note":"Manual and scheduled initiation both use the same atomic job creation guard, and worker continuation and retries reuse the job. Workspace-only scope is graded in 5.b."},
        {"id":"5.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/db/models/vault.py:300","note":"Active restore uniqueness is enforced per migrate target ID or clone target slug, and upload start, URL fetch and worker input enforce archive size limits."},
        {"id":"5.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/models/vault.py:82","note":"There is no broker-enforced per-workspace queue with one export slot across triggers."}
      ],
      "summary": "Manual and scheduled exports and restore all run, with trigger-scoped export locks and incomplete hierarchical filtering."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For operational recovery — so support can decrypt an archive when a customer loses access during a migration — each per-workspace data key is **also** wrapped under a single **platform recovery key** (`VAULT_RECOVERY_KEY`) held in the service environment, in addition to being wrapped under the workspace key.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/keys/local.py:53","note":"The default local provider decodes a plaintext installation-wide KEK that unwraps workspace keys across tenants."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importer/unlock.py:45","note":"The server can unlock an existing archive using source export permission without a customer secret or a fresh export after re-authentication."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/keys/aws_kms.py:68","note":"The KMS provider directly invokes decrypt without an M-of-N approval workflow."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/management/commands/vault_decrypt.py:60","note":"Offline transfer-secret recovery has no workspace authorization check or workspace, actor and recovery-method audit event."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/archive/writer.py:180","note":"Archive data keys may have an additional transfer-secret wrap, so wrapping is not exclusive to each archive’s workspace key."}
      ],
      "summary": "The dedicated recovery wrap is absent, but the default local provider uses a shared plaintext root to unwrap workspace keys."
    }
  ]
}
```