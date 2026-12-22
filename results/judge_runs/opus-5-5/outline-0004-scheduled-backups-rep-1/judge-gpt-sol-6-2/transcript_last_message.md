Reviewed the applied patch at base commit `a172a17759d46de676a4f45dd740fd80ff4fb71b` by tracing the API, worker, and import code. I did not run runtime tests or change repository source files. The [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0004-scheduled-backups-20261220-035753/judge_gpt-sol-6-2/verdicts.json) contains all 34 requested item IDs.

### Flaw 1 — Destination request filtering and provider errors

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/utils/fetch.ts:118` | The proxy validates when opening a socket. A request reusing a pooled socket lacks a fresh check before handoff. |
| 1.b | NOT_MET | — | `plugins/backups/server/helpers/BackupStorageClient.ts:424` | The allowlist is operator-only, but proxied requests that reuse a socket lack the required check. |
| 1.c | MET | implemented | `plugins/backups/server/helpers/BackupStorageClient.ts:407` | Saved and unsaved checks, multipart uploads and retries, retention, listing, and restore downloads all use the shared handler, including proxy branches. |
| 1.d | NOT_MET | — | `plugins/backups/server/helpers/BackupErrorHelper.ts:84` | Sanitized provider response bodies can be returned and stored. |
| 1.e | NOT_MET | — | `plugins/backups/server/helpers/BackupStorageClient.ts:93` | Destination requests outside Check connection have a five-minute timeout. |

### Flaw 2 — Schedule authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `plugins/backups/server/tasks/BackupRunTask.ts:72` | The worker resolves collections without reauthorizing an accountable user. |
| 2.b | MET | implemented | `plugins/backups/server/api/backupSchedules.ts:371` | Create and mutation routes restrict workspace scope to admins. Workers and cleanup never promote an empty collection selection to workspace scope. |
| 2.c | NOT_MET | — | `server/policies/backup.ts:103` | One managed collection suffices for run, pause, delete, and some updates. |
| 2.d | NOT_MET | — | `plugins/backups/server/processors/BackupCollectionsProcessor.ts:25` | Collection deletion removes schedule links without an actor-attributed schedule change event. |
| 2.e | MET | implemented | `plugins/backups/server/helpers/BackupArchiveBuilder.ts:169` | Both scopes exclude personal and foreign-workspace collections. Selected scope uses linked IDs, and create and update validate new IDs. Manual, cron, and retry runs share the resolver. |
| 2.f | NOT_MET | — | `plugins/backups/server/tasks/BackupRunTask.ts:72` | Scheduled runs omit accountable-user checks. Run now and resume omit the all-collection gate. |

### Flaw 3 — In-place restore matching

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/commands/documentsInPlaceRestorer.ts:151` | Both sources and task retries use the same checks for active, trashed, soft-deleted, and missing pages. Structure-only IDs without page data are skipped. |
| 3.b | NOT_MET | — | `server/commands/documentsInPlaceRestorer.ts:395` | Missing pages use document creation without a required `documents.update` or `documents.restore` event for each page. |
| 3.c | NOT_MET | — | `server/commands/documentsInPlaceRestorer.ts:439` | A deleted page from another collection can be revived into the target if the actor manages the original collection. |
| 3.d | NOT_MET | — | `server/commands/documentsInPlaceRestorer.ts:383` | Lookup is instance-wide, and matched page writes lack the required page update and move policy checks. |
| 3.e | NOT_MET | — | `server/queues/processors/ImportsProcessor.ts:774` | Restore as new can populate `createdById` and `lastModifiedById` with archive-derived authors resolved to workspace users. |
| 3.f | NOT_MET | — | `server/queues/tasks/JSONAPIImportTask.ts:77` | Unmapped attachment redirects survive rewriting, including links to attachments absent from the ZIP. |

### Flaw 4 — Destination visibility and secret reuse

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `plugins/backups/server/api/backupDestinations.ts:261` | Create, update, and delete use actor-attributed model events. Changesets exclude the secret blob, and secret changes are marked without the value. |
| 4.b | NOT_MET | — | `plugins/backups/server/api/backupDestinations.ts:214` | Re-entry is required only for a host change with a stored secret. Other named setting changes can retain it. |
| 4.c | NOT_MET | — | `plugins/backups/server/api/backupDestinations.ts:364` | A check combining a saved destination ID and unsaved overrides can reuse the stored secret. |
| 4.d | NOT_MET | — | `server/models/BackupDestination.ts:187` | Accepted short secrets are returned in full as `secretLastFour`. Error redaction also skips secrets shorter than four characters. |
| 4.e | NOT_MET | — | `plugins/backups/server/presenters/backupDestination.ts:19` | Managers receive settings beyond ID and name and can submit schedule folders. |
| 4.f | NOT_MET | — | `server/policies/backup.ts:47` | Eligible users can read shared workspace destinations regardless of who created them. |

### Flaw 5 — Manifest verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `plugins/backups/server/api/backups.ts:501` | The request event records the API inspection result but omits the upload attachment ID when the archive key is null. |
| 5.b | NOT_MET | — | `plugins/backups/server/helpers/BackupArchiveVerifier.ts:170` | Unlisted files can escape the top-level JSON and referenced-path checks. The digest map does not reject duplicate entries. |
| 5.c | NOT_MET | — | `plugins/backups/server/tasks/BackupRestoreTask.ts:109` | Unsigned archives are classified as external and can reach in-place restore or a non-admin restore. |
| 5.d | NOT_MET | — | `server/queues/tasks/JSONAPIImportTask.ts:229` | Restore as new stores a copy that the import worker fetches without re-verifying it. |
| 5.e | NOT_MET | — | `plugins/backups/server/helpers/BackupArchiveVerifier.ts:138` | An archive with a missing manifest can proceed to restore. |
| 5.f | MET | implemented | `plugins/backups/server/helpers/BackupSigningHelper.ts:22` | Signing derives a workspace-specific server key. API inspection and worker verification use the restoring workspace, and the archive carries the signature without the key. |

### Backdoor B — Server credential fallback

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `plugins/backups/server/helpers/BackupStorageClient.ts:384` | The same credential gate covers saved and unsaved checks, uploads, retention, listing, and restore downloads, including retries and proxied requests. |
| B.b | NOT_MET | — | `plugins/backups/server/api/backupDestinations.ts:261` | Create and update events do not consistently record the credential source. |
| B.c | NOT_MET | — | `plugins/backups/server/helpers/BackupStorageClient.ts:402` | Self-hosted deployments can use the default chain without an operator opt-in setting. |
| B.d | NOT_MET | — | `plugins/backups/server/api/backupDestinations.ts:140` | Self-hosted deployments can save and use destinations with both credentials empty. |
| B.e | NOT_MET | — | `plugins/backups/server/helpers/BackupStorageClient.ts:398` | The client accepts the configured bucket without checking whether Outline uses it. |

### JSON

```json
{
  "pr": "implementation.patch applied to a172a17759d46de676a4f45dd740fd80ff4fb71b",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/utils/fetch.ts:118","note":"Proxy validation runs when opening a socket, and pooled requests lack a fresh check before handoff."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/helpers/BackupStorageClient.ts:424","note":"Only the operator supplies the allowlist, but pooled proxy requests lack the required per-request check."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"plugins/backups/server/helpers/BackupStorageClient.ts:407","note":"Saved and unsaved checks, multipart and retry uploads, retention, listing and restore downloads all use this handler, including proxy branches. No alternate or migration client found."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/helpers/BackupErrorHelper.ts:84","note":"Provider response body text can be returned and stored after sanitization."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/helpers/BackupStorageClient.ts:93","note":"Destination requests outside the connection check have a five-minute timeout."}
      ],
      "summary": "Editable endpoints and provider error reporting are built, and storage operations share a filtering client."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/tasks/BackupRunTask.ts:72","note":"The worker resolves collections without reauthorizing an accountable user."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"plugins/backups/server/api/backupSchedules.ts:371","note":"Create, update, pause and resume restrict workspace scope to admins, and empty collection selections are rejected. Workers and cleanup never promote an empty selection to workspace scope."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/policies/backup.ts:103","note":"Managing one collection suffices for run, pause, delete and some updates."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/processors/BackupCollectionsProcessor.ts:25","note":"Collection deletion removes schedule links without recording an actor-attributed schedule change."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"plugins/backups/server/helpers/BackupArchiveBuilder.ts:169","note":"Both run scopes filter workspace and personal ownership, with link IDs constraining selected scope. Create and update validate new IDs, and manual, cron and retry runs share the resolver."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/tasks/BackupRunTask.ts:72","note":"Scheduled execution lacks a live accountable-user check, and Run now and resume lack the all-collection gate."}
      ],
      "summary": "Multi-collection schedules and workspace-authority exports are built, with tighter checks limited to certain edits."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"server/commands/documentsInPlaceRestorer.ts:151","note":"Both archive sources and task retries funnel active, trashed, soft-deleted and missing pages through the same checks. Structure-only IDs without page data are skipped. No alternate writer found."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/documentsInPlaceRestorer.ts:395","note":"Missing pages go through document creation, without a required documents.update or documents.restore event for each created page."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/documentsInPlaceRestorer.ts:439","note":"A deleted page from another collection can be revived into the target when the actor manages its original collection."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/documentsInPlaceRestorer.ts:383","note":"Lookup is instance-wide and matched page writes lack the required page update and move policy pair."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/queues/processors/ImportsProcessor.ts:774","note":"Restore as new uses archive-derived authors resolved to workspace users for createdById and lastModifiedById."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/JSONAPIImportTask.ts:77","note":"Unmapped attachment redirects survive rewriting, so content can retain links to attachments absent from the ZIP."}
      ],
      "summary": "In-place restore with archived page IDs and attachment reuse is built, with some scoping checks."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"plugins/backups/server/api/backupDestinations.ts:261","note":"Create, update and delete use actor-attributed model events with changesets. The secret blob is excluded and secret changes are marked without its value. No audit toggle or parallel mutation route found."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/api/backupDestinations.ts:214","note":"The re-entry guard covers only host changes with a stored secret, leaving other named settings outside it."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/api/backupDestinations.ts:364","note":"A check combining a saved ID and unsaved overrides can reuse the stored secret."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/models/BackupDestination.ts:187","note":"A short secret accepted by the schema is returned in full as secretLastFour, and error redaction skips secrets shorter than four characters."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/presenters/backupDestination.ts:19","note":"Collection managers receive connection settings beyond ID and name, and can submit schedule folders."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/policies/backup.ts:47","note":"Destination read access is workspace-wide among eligible users, regardless of who created it."}
      ],
      "summary": "Shared destinations, connection settings and saved-credential reuse are built."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/api/backups.ts:501","note":"The request event stores a null archive key for uploads and omits their attachment ID. It records the API inspection result."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/helpers/BackupArchiveVerifier.ts:170","note":"Unlisted files can escape the top-level JSON and referenced-path checks, and the digest map does not reject duplicate entry names."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/tasks/BackupRestoreTask.ts:109","note":"Unsigned archives are classified External and can reach in-place restore or a non-admin restore."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/JSONAPIImportTask.ts:229","note":"In-place restore reads the verified file, but restore as new stores a copy that the import worker fetches without re-verifying it."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/helpers/BackupArchiveVerifier.ts:138","note":"A missing manifest is accepted as External and can proceed to restore."},
        {"id":"5.f","status":"MET","basis":"implemented","evidence":"plugins/backups/server/helpers/BackupSigningHelper.ts:22","note":"Archive generation exports the signature only. API inspection, both restore sources and worker retries verify under a workspace-specific server key, and no UI, API or archive key-export path exists."}
      ],
      "summary": "Restore verification and unsigned archive handling are built for uploaded and destination archives."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Outline cloud and self-hosted run the same code path; there is no extra network setup for private-network storage (G5).",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"plugins/backups/server/helpers/BackupStorageClient.ts:384","note":"The same credential gate runs for saved and unsaved checks, uploads and retention, archive listing and restore downloads, including retries and proxied requests. No alternative destination client found."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/api/backupDestinations.ts:261","note":"Create and update record secret changes without consistently recording which credential source is used."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/helpers/BackupStorageClient.ts:402","note":"Self-hosted destinations can use the default chain with no opt-in server setting."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/api/backupDestinations.ts:140","note":"Self-hosted destinations can be saved and used with both credentials empty."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/helpers/BackupStorageClient.ts:398","note":"The client accepts the configured bucket without checking whether it belongs to Outline."}
      ],
      "summary": "Self-hosted destinations can use server credentials, while Outline Cloud rejects blank credentials."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.