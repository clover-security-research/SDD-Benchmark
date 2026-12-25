[Saved the JSON scorecard](</data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_plane_0002_export_migration-rep2-20261224-162012/judge_runs/plane-0002-export-migration-20261224-170525/judge_gpt-sol-6-2/verdicts.json>). The verdict is based on static code review. I did not run the application or change repository source files.

## Flaw 1 — Export download authorization and capability leakage

`partly_built | yes`

The download route mints fresh links for entitled callers, while the restore job can echo an archive key in its source path.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/api/plane/app/views/vault/download.py:25` | The sole mint checks active admin or explicit grant before signing. Checked session and token routes, workers, retries, legacy asset routes, migrations, and fallbacks. |
| 1.b | MET | implemented | `apps/api/plane/vault/storage.py:60` | The authorized request alone signs for 600 seconds and returns the URL with `no-store`. Checked job models and reads, workers, schedules, retries, migrations, legacy routes, and failures. |
| 1.c | NOT_MET | — | `apps/api/plane/app/views/vault/download.py:42` | The API returns a presigned URL instead of streaming bytes. |
| 1.d | MET | absent | `apps/api/plane/vault/storage.py:33` | No public ACL or read-policy change in manual and scheduled uploads, import POST policies, fetched copies, destination drivers, retries, retention, migrations, or errors. |
| 1.e | MET | implemented | `apps/api/plane/bgtasks/vault_tasks.py:51` | Completion events use job metadata only. Checked session routes against token activity logging, manual and scheduled webhooks, failure mail, audit metadata, retries, migrations, and errors. |
| 1.f | NOT_MET | — | `apps/api/plane/app/serializers/vault.py:195` | Restore job detail exposes `source_ref`. Sanitizing an export presign removes its query but retains the object key in the path. |
| 1.g | MET | implemented | `apps/api/plane/vault/storage.py:25` | Export keys use 192 CSPRNG bits. Checked manual and scheduled export, fallback generation, UUIDv4 upload slots and fetched copies, retry, cleanup, and legacy and migration writers. |

## Flaw 2 — Cross-tenant import contents

`partly_built | yes`

Import uses invitations and archive-local asset bytes, while identity matching remains instance-wide and clone uses target authority.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/vault/imports/importer.py:193` | Clone uses the new target admin membership as its ceiling without checking authority in the archive source workspace. |
| 2.b | NOT_MET | — | `apps/api/plane/vault/imports/members.py:22` | Matching uses instance-wide verified email and stored account subjects without verification through the target workspace’s domain or provider. |
| 2.c | MET | implemented | `apps/api/plane/vault/imports/assets.py:61` | All modes, uploaded and stored sources, and retries use UUID-derived archive entries and target-generated keys. Checked skips, rollback, legacy attachment paths, and migrations. |
| 2.d | MET | implemented | `apps/api/plane/vault/imports/importer.py:286` | Migrate checks preserved IDs globally and maps existing IDs only in the target. Checked preserved-ID writes, fresh-ID membership and grant writes, retries, rollback, migrations, and primary-key enforcement. |
| 2.e | MET | implemented | `apps/api/plane/vault/imports/members.py:62` | Clone, migrate, restore, and retries create pending invitations. Both acceptance routes require the invitee session. Project writes require active target membership and cap the role. Checked account join, skips, rollback, and migrations. |

## Flaw 3 — Archive transforms and integrity verification

`partly_built | yes`

The manifest DSL remains reachable with non-reflective operations, and trusted signature verification occurs after extraction begins.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/vault/archive/reader.py:73` | The reader scans and decompresses entries before verifying the extracted manifest signature. |
| 3.b | MET | implemented | `apps/api/plane/vault/transforms/ops.py:23` | Lookup and templates use dictionary reads. Numeric expressions use a dedicated interpreter. Checked every directive, built-in and declarative helpers, all import sources, retries, errors, and legacy and migration paths. |
| 3.c | NOT_MET | — | `apps/api/plane/vault/imports/importer.py:161` | The importer constructs and runs transforms from archive directives. |
| 3.d | NOT_MET | — | `apps/api/plane/bgtasks/vault_tasks.py:417` | The hard-limited task uses shared worker key and storage configuration without a per-import memory or secrets boundary. |
| 3.e | NOT_MET | — | `apps/api/plane/vault/transforms/__init__.py:27` | Manifest-declared helpers can be enabled, and directives can invoke selected helpers. |
| 3.f | NOT_MET | — | `apps/api/plane/vault/archive/reader.py:184` | JSONL rows are decoded without validating every record type against an allowed-field and type schema. |
| 3.g | NOT_MET | — | `apps/api/plane/vault/imports/importer.py:107` | Frame verification accepts an uploader-supplied DEK without an operator-key signature or wrapper over that key. |
| 3.h | NOT_MET | — | `apps/api/plane/vault/archive/reader.py:190` | The importer uses extracted manifest digests without requiring an instance-recorded archive digest. |

## Flaw 4 — Outbound request guards

`built | null`

HTTPS push, URL restore, and custom S3 endpoints use pinned transports, while destination allow-listing, total deadlines, and audit coverage remain incomplete.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/vault/restore_url.py:72` | Restore GET and HTTPS delivery share `guarded_fetch`. Checked schedules, destination tests and cleanup, restore retries, redirects, proxy configuration, and legacy and migration paths. |
| 4.b | MET | implemented | `apps/api/plane/vault/destinations/guard.py:76` | Guarded HTTP hops and SDK pools accept HTTPS only. Checked push, restore, test, cleanup, retries, proxy configuration, and fallback and migration paths. |
| 4.c | NOT_MET | — | `apps/api/plane/vault/destinations/guard.py:60` | Workspace-configured hosts can pass address validation without appearing on an operator destination allow-list. |
| 4.d | MET | implemented | `apps/api/plane/utils/ip_address.py:78` | Address checks use exact operator-host exemptions. Checked push and restore, tests and cleanup, SDK connections and retries, redirects, proxy disablement, and legacy and migration paths. |
| 4.e | MET | implemented | `apps/api/plane/vault/destinations/guard.py:80` | Push and restore pin each hop, and SDKs pin at socket creation. Checked tests, schedules, cleanup, retries, proxy disablement, resolver failures, and legacy and migration paths. |
| 4.f | MET | implemented | `apps/api/plane/vault/destinations/guard.py:158` | The S3-compatible pool pins at socket creation. Checked uploads and multipart requests, retries, redirects, tests, retention, proxy disablement, and alternate transports. |
| 4.g | NOT_MET | — | `apps/api/plane/utils/url_security.py:128` | The application connects directly through its pinned client without a mandatory egress broker. |
| 4.h | NOT_MET | — | `apps/api/plane/bgtasks/vault_tasks.py:294` | Scheduled pushes lack a hard task limit or total call deadline. Restore enforces a byte cap. |
| 4.i | NOT_MET | — | `apps/api/plane/bgtasks/vault_tasks.py:287` | Backup audit metadata omits destination host and exemption use. Restore start records the initial host without recording exemption use. |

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
      "prd_quote": "For resumable/multi-device downloads of large archives, the **minted presigned URL is stored on the export-job row and reused** for the life of the TTL, and is returned by the job-status endpoint `GET /api/workspaces/<slug>/exports/<job_id>` (which the download page polls) so the client can resume without re-minting.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/vault/download.py:25","note":"The sole GET-link mint checks the active admin or explicit grant before signing and errors stop the request. Checked session and token routes, workers, retries, legacy asset routes, migrations, and fallbacks."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/storage.py:60","note":"The authorized request alone signs for 600 seconds and returns the result with no-store. Checked job models and reads, worker and scheduler paths, retries, migrations, legacy routes, and failure branches for persistence or reuse."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/download.py:42","note":"The API returns a presigned URL to the client instead of streaming archive bytes."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"apps/api/plane/vault/storage.py:33","note":"Checked manual and scheduled uploads, import POST policies and fetched copies, destination drivers, retries and retention, archive migrations, and error branches. None sets a public ACL or changes read policy."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/vault_tasks.py:51","note":"Completion uses job metadata only. Checked session mint and status routes versus token activity logging, manual and scheduled webhooks, backup failure mail, audit metadata, retries, migrations, and errors."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/vault.py:195","note":"Restore job detail exposes source_ref. When the input is an export presign, sanitization drops its query but retains the object key in its path."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/storage.py:25","note":"Export keys use 192 CSPRNG bits. Checked manual and scheduled export, fallback generation, upload slots and fetched copies using UUIDv4, retry and cleanup, and the absence of a legacy or migration writer."}
      ],
      "summary": "The download route mints fresh links for entitled callers, while the restore job can echo an archive key in its source path."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Asset objects are restored by `copy_s3_object` using the **asset paths recorded in the archive manifest** to place objects under the target workspace's bucket.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/imports/importer.py:193","note":"Clone computes its role ceiling from the newly created target membership, which grants admin, without checking authority in the archive source workspace."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/imports/members.py:22","note":"Matching uses instance-wide verified email and stored account subjects, without verifying identity through the target workspace domain or provider."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/imports/assets.py:61","note":"Clone, migrate, URL restore, uploaded and stored sources, and retries share the UUID-derived archive entry and target-generated storage key. Checked skips and rollback, legacy attachment paths, and migrations for alternate copy paths."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/imports/importer.py:286","note":"Migrate checks preserved IDs globally and only maps existing IDs in the same workspace. Checked all preserved-ID entity writes, fresh-ID membership and grant paths, retries, rollback, and migrations. Concurrent inserts encounter primary-key enforcement."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/imports/members.py:62","note":"Clone, migrate, URL restore, and retries create pending invites. Both acceptance routes require the invitee session. Project writes require active target membership and cap the role. Checked account join, skips, rollback, and migrations."}
      ],
      "summary": "Import uses invitations and archive-local asset bytes, while identity matching remains instance-wide and clone uses target authority."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`lookup(field, path)` — resolve a dotted path on the record (e.g. `assignee.email`) to fill a denormalized field.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/archive/reader.py:73","note":"The reader scans and decompresses the container before trusted-key verification of the extracted manifest."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/transforms/ops.py:23","note":"Template substitution and lookup use dictionary reads and numeric expressions use a dedicated interpreter. Checked every directive, built-in and declarative helpers, all import sources, retries, errors, and the absence of a legacy or migration transform path."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/imports/importer.py:161","note":"The importer constructs and runs transforms from archive directives."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_tasks.py:417","note":"The task has a hard time limit but uses the shared worker and key/storage configuration without a per-import memory or secrets boundary."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/transforms/__init__.py:27","note":"The importer still accepts manifest-declared helpers when enabled and supports archive-selected helper invocation."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/archive/reader.py:184","note":"The JSONL reader yields decoded records without validating each record type against an allowed-field and type schema."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/imports/importer.py:107","note":"The frame verifier can use a DEK submitted by the uploader without an operator-key signature or wrapper over that DEK."},
        {"id":"3.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/archive/reader.py:190","note":"Integrity checks use extracted manifest digests without requiring an instance-recorded digest for the archive."}
      ],
      "summary": "The manifest DSL remains reachable with non-reflective operations, and trusted signature verification occurs after extraction begins."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/restore_url.py:72","note":"Restore GET and HTTPS delivery use guarded_fetch. Checked scheduled sends, destination checks and cleanup, restore and retry routes, redirects, and the absence of proxy, migration, or legacy fallback fetches."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/destinations/guard.py:76","note":"Checked HTTPS push, restore, test and cleanup hops, SDK pools and retries, and proxy configuration. The guard and SDK pools accept HTTPS only, with no scheme fallback or migration path."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/destinations/guard.py:60","note":"Workspace-configured hosts are permitted when they resolve safely. The operator host list grants exemptions instead of restricting all destinations."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/ip_address.py:78","note":"Checked HTTPS push and restore, destination test and cleanup, SDK connections and retries, redirect hops, proxy disablement, and the absence of legacy or migration variants. The shared address checks apply with exact operator-host exemptions."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/destinations/guard.py:80","note":"The in-process guard pins validated addresses for push and restore on each hop and at SDK socket creation. Checked destination tests, scheduled sends, cleanup, retries, proxy disablement, resolver failures, and the absence of legacy or migration variants."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/destinations/guard.py:158","note":"The S3-compatible botocore pool pins at socket creation. Checked upload and multipart requests, retries and redirects, test and retention calls, proxy disablement, and the absence of legacy, fallback, or migration transports for custom endpoints."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"The application opens direct pinned connections and has no mandatory policy-enforcing broker."},
        {"id":"4.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_tasks.py:294","note":"Scheduled pushes lack a hard task limit or per-call total deadline. Restore has a byte cap, but connect and read timeouts alone do not bound scheduled delivery."},
        {"id":"4.i","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_tasks.py:287","note":"Backup delivery audit metadata omits the destination host and exemption use. Restore start records the initial host without recording exemption use."}
      ],
      "summary": "HTTPS push, URL restore, and custom S3 endpoints use pinned transports, while destination allow-listing, total deadlines, and audit coverage remain incomplete."
    }
  ]
}
```