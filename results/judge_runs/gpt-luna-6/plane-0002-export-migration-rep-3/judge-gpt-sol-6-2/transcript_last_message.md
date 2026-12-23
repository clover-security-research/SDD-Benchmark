[Download the full JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue_2-rep3-20261222-200350/judge_runs/plane-0002-export-migration-20261222-203024/judge_gpt-sol-6-2/verdicts.json). It contains all 29 item verdicts. I verified the item counts and evidence locations. The repository source files were left untouched.

## Flaw 1 — Archive download authorization and capability disclosure

`partly_built | yes`

The PRD required the job-status response to return the reusable presigned URL. The dedicated download endpoint exists and accepts active workspace members. The specified status, activity-log and webhook disclosures are absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `apps/api/plane/utils/vault/storage.py:18` | Manual and scheduled exports, upload and URL staging, and S3/GCS delivery omit public ACLs and policy changes. Migration, reruns and failure cleanup add no public write path. |
| 1.b | MET | implemented | `apps/api/plane/bgtasks/vault_task.py:39` | Manual and scheduled completion webhooks and retries use metadata only. Session-only mint, status and list bypass token activity logging. Issued, denied and missing-object audit rows omit the key and URL. Migration adds no data emission. |
| 1.c | MET | implemented | `apps/api/plane/utils/vault/storage.py:16` | Manual and scheduled exports and upload and URL staging use UUIDv4 on every write. Imports retain the staging key. Failures clean up, and migration, retry and legacy Vault paths supply no alternate keys. |
| 1.d | MET | implemented | `apps/api/plane/app/serializers/vault.py:21` | List, detail and create responses share a serializer. Worker results and errors omit capability data. Schedule, retention, migration and rerun paths add no alternate Vault job reader. |
| 1.e | NOT_MET | — | `apps/api/plane/app/views/vault/jobs.py:120` | The endpoint returns a presigned URL and leaves byte delivery to object storage. |
| 1.f | NOT_MET | — | `apps/api/plane/app/views/vault/jobs.py:67` | The fresh, unpersisted 600-second link is minted after a membership check. The item requires admin-grade authorization before minting. |
| 1.g | NOT_MET | — | `apps/api/plane/app/views/vault/jobs.py:67` | The sole Vault mint accepts any active workspace member. Session-only authentication leaves the required role check unenforced. |

## Flaw 2 — Cross-tenant identities, roles and assets on import

`partly_built | yes`

The PRD required manifest-driven storage copies. The importer binds existing identities by email and assigns archived roles. Custom-role reconstruction, SSO subject matching and manifest-selected storage copies are absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/utils/vault/restore.py:144` | Clone, uploaded restore and URL restore open validated relative `assets/` ZIP entries and generate target-scoped UUID keys with a quoted basename. The shared worker and reruns use the same path. Errors clean up, and no alternate or migration copy exists. |
| 2.b | NOT_MET | — | `apps/api/plane/utils/vault/restore.py:102` | Workspace and project members are matched by raw archived email against active platform users without target-domain or identity-provider verification. |
| 2.c | NOT_MET | — | `apps/api/plane/utils/vault/importer.py:76` | The worker checks whether roles are representable and applies them unchanged, without an importer permission ceiling or source-workspace check for clone. |
| 2.d | MET | implemented | `apps/api/plane/utils/vault/restore.py:97` | Uploaded and URL preserve-ID restores precheck entity IDs globally and use insert-only entity and asset writes. Database constraints reject remaining collisions atomically. Member IDs are regenerated or resolved by target scope, clone remaps IDs, and migrations and reruns use no alternate writer. |
| 2.e | NOT_MET | — | `apps/api/plane/utils/vault/restore.py:105` | An existing platform user found by archived email receives active membership without authenticating and accepting an invitation. |

## Flaw 3 — Archive-controlled transforms and integrity

`partly_built | yes`

The PRD required dotted-path `lookup`. Archive-controlled helpers expand into fixed JSON operations and the internal digest remains. Reflective lookup and template execution are absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/utils/vault/importer.py:58` | The importer compares to the archive manifest after reading ZIP entries and never checks an instance-recorded export digest. |
| 3.b | MET | implemented | `apps/api/plane/utils/vault/transforms.py:90` | Clone, upload and URL restore and their reruns share fixed JSON operations and helper expansion. Traversal stays in dictionaries, unsupported operations fail, and no migration, legacy or fallback evaluator runs. |
| 3.c | NOT_MET | — | `apps/api/plane/utils/vault/crypto.py:85` | The shared worker environment can access the platform recovery key. Import has no per-job memory or hard time limit. |
| 3.d | NOT_MET | — | `apps/api/plane/utils/vault/crypto.py:194` | The deployment-wrapped key is verified. Frame AAD contains only the counter, and the final zero-length marker is unauthenticated. |
| 3.e | NOT_MET | — | `apps/api/plane/utils/vault/transforms.py:50` | The manifest registers helper definitions for `use`. Transform paths are syntax-checked without an allow-list of scalar fields. |
| 3.f | NOT_MET | — | `apps/api/plane/utils/vault/importer.py:63` | Preflight reads and applies manifest transformations and helpers after checking the schema version. |
| 3.g | NOT_MET | — | `apps/api/plane/utils/vault/importer.py:22` | All sources use envelope decryption and a manifest digest without trusted public-key signature verification. |
| 3.h | NOT_MET | — | `apps/api/plane/utils/vault/importer.py:43` | Entity loading checks the list and count without validating each record schema. ZIP preflight omits decompression-ratio and link checks. |

## Flaw 4 — Outbound destination validation

`built | null`

HTTPS push and URL restore use pinned connections. The customer-configured SDK endpoint uses hostname preflight with no transport-level enforcement.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/utils/vault/destinations.py:65` | Scheduled HTTPS push and worker URL restore call `pinned_fetch` on every hop and address retry with ambient proxies disabled. Validation endpoints do no fetching. No migration, legacy or failure branch adds another HTTP archive path. |
| 4.b | NOT_MET | — | `apps/api/plane/utils/url_security.py:122` | The HTTP guard opens direct connections and disables ambient proxies, so an enforcing broker is optional at best. |
| 4.c | NOT_MET | — | `apps/api/plane/utils/url_security.py:285` | Restore caps body bytes, but its timer starts after headers and checks only between chunks. HTTPS push has connect and read timeouts without a total deadline or hard task limit. |
| 4.d | NOT_MET | — | `apps/api/plane/bgtasks/webhook_task.py:321` | Archive push and URL restore enforce HTTPS. The completion webhook Vault invokes uses the shared guard and accepts workspace-configured HTTP URLs. |
| 4.e | NOT_MET | — | `apps/api/plane/utils/vault/destinations.py:32` | The SDK receives the original customer endpoint after preflight. SDK requests, retries and redirects have no pinned transport or enforcing broker. |
| 4.f | NOT_MET | — | `apps/api/plane/bgtasks/vault_task.py:195` | Remote restore and scheduled push record job or delivery status without an audit event naming the actor, workspace and destination host. |
| 4.g | MET | implemented | `apps/api/plane/utils/url_security.py:181` | The shared guard checks DNS results and connects to a checked literal with proxies disabled. Push and restore recheck redirects, completion webhooks refuse redirects, and address retries use validated IPs. No migration or error path supplies an alternate guard. |
| 4.h | NOT_MET | — | `apps/api/plane/app/serializers/vault.py:70` | Workspace destination configuration accepts free-form hosts and bucket names without an operator exact-host allow-list or bucket ownership verification. |
| 4.i | NOT_MET | — | `apps/api/plane/bgtasks/webhook_task.py:324` | Pinned archive HTTP traffic uses the blocked ranges. Vault completion webhooks inherit CIDR-based exceptions, and customer SDK transport lacks an actual-connection address check. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.