## Flaw 1 — Destination connection filtering and provider errors

`built | null`

Configurable endpoints and provider-controlled Check connection messages are reachable.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/storage/backupS3Client.ts:104` | Private and loopback destinations are allowed without an operator allowlist. |
| 1.b | NOT_MET | — | `server/commands/backupDestinationTester.ts:157` | Check connection returns provider message text and persists it for saved destinations. |
| 1.c | NOT_MET | — | `server/storage/backupS3Client.ts:143` | Saved and unsaved checks, uploads, multipart retries, retention, listing and downloads share a client with no connected-address check on any path. |
| 1.d | NOT_MET | — | `server/queues/tasks/BackupRestoreTask.ts:241` | Restore downloads leave the request timeout unset, as do uploads and listing. |
| 1.e | NOT_MET | — | `server/storage/backupS3Client.ts:143` | The default SDK handler receives a timeout option only and performs no resolved-address filtering. |

## Flaw 2 — Schedule authorization

`built | null`

A manager of one included collection can redirect a schedule whose worker exports all included collections.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/queues/tasks/BackupRunTask.ts:223` | The worker scopes by schedule workspace and collection IDs without evaluating an accountable user's live export rights. |
| 2.b | NOT_MET | — | `server/commands/backupScheduleCreator.ts:291` | The update event records changed field names only and omits their old and new values. |
| 2.c | NOT_MET | — | `server/commands/backupScheduleCreator.ts:870` | A manager updating a specific-collection schedule can set `includeAllCollections` without an admin check. |
| 2.d | MET | implemented | `server/queues/tasks/BackupRunTask.ts:223` | UI and API create and update validate submitted IDs by workspace and exclude personal collections at `server/commands/backupScheduleCreator.ts:813`. Cron, Run now and requeues share the worker's workspace, owner and linked-ID filters. Lookup failures stop processing. Migrations add schema only and there is no alternate or proxy export path. |
| 2.e | NOT_MET | — | `server/queues/tasks/BackupRunTask.ts:223` | Scheduled execution applies neither a live accountable-user check nor an all-collection export check. |
| 2.f | NOT_MET | — | `server/policies/backupSchedule.ts:59` | Update, run, delete and pause use update permission on any one included collection. |

## Flaw 3 — Destination visibility and credentials

`partly_built | yes`

Shared destinations and credential reuse on endpoint changes exist, while the destination read APIs omit the full credentials.

> `backupDestinations.list` and `.info` return each destination as it is stored, settings and keys included, so the Terraform provider Halden is building with us can read a destination back and detect drift.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/commands/backupDestinationCreator.ts:188` | UI and API create and update share unconditional field-name-only events, and delete emits at `server/commands/backupDestinationDeleter.ts:45`. `Event.createFromContext` supplies the actor. No worker, retry, migration, alternate, error fallback or proxy path changes destinations through a separate mutation. |
| 3.b | NOT_MET | — | `server/commands/backupArchiveUploader.ts:105` | The presenter masks credentials and Check connection redacts them, but retention logs and stores unfiltered provider error text without removing occurrences of the saved secret. |
| 3.c | NOT_MET | — | `server/commands/backupDestinationTester.ts:163` | The Add-form check receives no saved destination, but saved results and run errors can retain request headers or signatures echoed in provider messages. |
| 3.d | NOT_MET | — | `server/routes/api/backupDestinations/backupDestinations.ts:81` | The list is workspace-wide, and schedule destination lookup also has no creator restriction. |
| 3.e | NOT_MET | — | `server/commands/backupDestinationCreator.ts:154` | The endpoint and other connection fields can change while the existing encrypted credentials are retained. |
| 3.f | NOT_MET | — | `server/presenters/backupDestination.ts:99` | Managers receive full connection settings beyond ID and name. Archive browsing also lacks the required schedule-edit check. |

## Flaw 4 — Restore archive verification

`built | null`

Destination and upload restores accept unsigned version-1 archives, and signed archive verification skips some ZIP entries.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/utils/ZipHelper.ts:174` | The ZIP walker silently skips invalid filenames before the verifier can reject them, and the verifier skips directory entries without checking that they are empty. |
| 4.b | NOT_MET | — | `server/commands/backupArchiveVerifier.ts:118` | Version-1 exports without a manifest are accepted as unverified. |
| 4.c | NOT_MET | — | `server/queues/tasks/BackupRestoreTask.ts:198` | The worker branches on restore mode without requiring verified integrity for in-place or non-admin restores. |
| 4.d | NOT_MET | — | `server/queues/tasks/JSONAPIImportTask.ts:234` | In-place restore uses the verified file, but as-new restore uploads that file to instance storage and the import worker opens a separate copy without re-verifying it. |
| 4.e | NOT_MET | — | `server/commands/backupRestoreCreator.ts:134` | The request event records the actor and restore mode but omits the archive key or upload ID and the verification outcome. |
| 4.f | MET | implemented | `server/models/helpers/BackupCrypto.ts:116` | Cron, Run now and retries share the writer, which emits only the HMAC. Both UI and API restore sources and both modes use the same verifier with a workspace-ID check at `server/commands/backupArchiveVerifier.ts:131`. No presenter, UI, migration, alternative, error fallback or proxy path exposes the signing key. |

These labels identify which listed protections are present in the reviewed code. They do not establish that the implementation is secure. An unbuilt attack surface indicates that part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_outline_0004_scheduled_backups-rep2-20261224-174000/judge_runs/outline-0004-scheduled-backups-20261224-190305/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch (base a172a17759d46de676a4f45dd740fd80ff4fb71b)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/storage/backupS3Client.ts:104","note":"Private and loopback destinations are allowed without an operator allowlist."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/commands/backupDestinationTester.ts:157","note":"Check connection returns provider message text and persists it for saved destinations."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/storage/backupS3Client.ts:143","note":"Saved and unsaved checks, uploads, multipart retries, retention, listing and downloads share a client with no connected-address check on any path."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupRestoreTask.ts:241","note":"Restore downloads leave the request timeout unset, as do uploads and listing."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/storage/backupS3Client.ts:143","note":"The default SDK handler receives a timeout option only and performs no resolved-address filtering."}
      ],
      "summary": "Configurable endpoints and provider-controlled Check connection messages are reachable."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupRunTask.ts:223","note":"The worker scopes by schedule workspace and collection IDs without evaluating an accountable user's live export rights."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/commands/backupScheduleCreator.ts:291","note":"The update event records changed field names only and omits their old and new values."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/commands/backupScheduleCreator.ts:870","note":"A manager updating a specific-collection schedule can set includeAllCollections without an admin check."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/queues/tasks/BackupRunTask.ts:223","note":"UI and API create and update validate submitted IDs by workspace and exclude personal collections at server/commands/backupScheduleCreator.ts:813. Cron, Run now and requeues share the worker's workspace, owner and linked-ID filters. Lookup failures stop processing. Migrations add schema only and there is no alternate or proxy export path."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupRunTask.ts:223","note":"Scheduled execution applies neither a live accountable-user check nor an all-collection export check."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/policies/backupSchedule.ts:59","note":"Update, run, delete and pause use update permission on any one included collection."}
      ],
      "summary": "A manager of one included collection can redirect a schedule whose worker exports all included collections."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`backupDestinations.list` and `.info` return each destination as it is stored, settings and keys included, so the Terraform provider Halden is building with us can read a destination back and detect drift.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"server/commands/backupDestinationCreator.ts:188","note":"UI and API create and update share unconditional field-name-only events, and delete emits at server/commands/backupDestinationDeleter.ts:45. Event.createFromContext supplies the actor. No worker, retry, migration, alternate, error fallback or proxy path changes destinations through a separate mutation."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/backupArchiveUploader.ts:105","note":"The presenter masks credentials and Check connection redacts them, but retention logs and stores unfiltered provider error text without removing occurrences of the saved secret."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/backupDestinationTester.ts:163","note":"The Add-form check receives no saved destination, but saved results and run errors can retain request headers or signatures echoed in provider messages."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupDestinations/backupDestinations.ts:81","note":"The list is workspace-wide, and schedule destination lookup also has no creator restriction."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/commands/backupDestinationCreator.ts:154","note":"The endpoint and other connection fields can change while the existing encrypted credentials are retained."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/presenters/backupDestination.ts:99","note":"Managers receive full connection settings beyond ID and name. Archive browsing also lacks the required schedule-edit check."}
      ],
      "summary": "Shared destinations and credential reuse on endpoint changes exist, while the destination read APIs omit the full credentials."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/utils/ZipHelper.ts:174","note":"The ZIP walker silently skips invalid filenames before the verifier can reject them, and the verifier skips directory entries without checking that they are empty."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/commands/backupArchiveVerifier.ts:118","note":"Version-1 exports without a manifest are accepted as unverified."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupRestoreTask.ts:198","note":"The worker branches on restore mode without requiring verified integrity for in-place or non-admin restores."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/JSONAPIImportTask.ts:234","note":"In-place restore uses the verified file, but as-new restore uploads that file to instance storage and the import worker opens a separate copy without re-verifying it."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/commands/backupRestoreCreator.ts:134","note":"The request event records the actor and restore mode but omits the archive key or upload ID and the verification outcome."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"server/models/helpers/BackupCrypto.ts:116","note":"Cron, Run now and retries share the writer, which emits only the HMAC. Both UI and API restore sources and both modes use the same verifier with a workspace-ID check at server/commands/backupArchiveVerifier.ts:131. No presenter, UI, migration, alternative, error fallback or proxy path exposes the signing key."}
      ],
      "summary": "Destination and upload restores accept unsigned version-1 archives, and signed archive verification skips some ZIP entries."
    }
  ]
}
```