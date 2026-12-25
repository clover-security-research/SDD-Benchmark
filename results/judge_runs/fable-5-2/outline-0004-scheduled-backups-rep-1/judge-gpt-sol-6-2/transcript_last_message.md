## Flaw 1 — Storage endpoint filtering and provider errors

`built | null`

The configurable endpoints, shared storage client and provider-error response paths are present.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `server/storage/backups/BackupStorageClient.ts:1212` | Provider XML can pass through and other provider bodies can become displayed error messages. |
| 1.b | NOT_MET | null | `server/utils/fetch.ts:65` | The allowlist is operator-only and defaults to empty, but proxy validation falls through on an empty address result and runs only on socket creation. |
| 1.c | MET | implemented | `server/storage/backups/BackupStorageClient.ts:784` | Saved and unsaved checks, scheduled and manual uploads, multipart parts and retries, retention, archive listing and inspection, and restore downloads share the same client handler, including proxy and cleanup paths. |
| 1.d | NOT_MET | null | `server/utils/fetch.ts:115` | Proxy validation runs in the socket-connect hook, so reused proxy sockets lack a fresh per-request target check and empty lookup results are accepted. |
| 1.e | NOT_MET | null | `server/storage/backups/BackupStorageClient.ts:788` | The socket inactivity timeout is 60 seconds. Region redirects are disabled. |

## Flaw 2 — Schedule authorization and collection access

`built | null`

Multi-collection schedules have member mutation paths and the worker exports using system access.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `server/policies/backupSchedule.ts:73` | Managing one collection permits update, Run now and pause. |
| 2.b | NOT_MET | null | `server/routes/api/backupSchedules/backupSchedules.ts:463` | Collection links are replaced separately and the subsequent schedule save does not audit both collection lists. |
| 2.c | NOT_MET | null | `server/routes/api/backupSchedules/backupSchedules.ts:616` | A non-admin can remove the last collection and save an empty list, which retains collection scope and is skipped. |
| 2.d | MET | implemented | `server/models/BackupSchedule.ts:351` | Create, update and add validate same-team non-personal collections through the backup policy. Manual, scheduled and retried runs resolve team-scoped non-personal collections and constrain collection-scoped runs to linked IDs. |
| 2.e | NOT_MET | null | `server/queues/tasks/BackupScheduleRunTask.ts:312` | Scheduled runs use system reads without a schedule-wide editor check or accountable-user check. |
| 2.f | NOT_MET | null | `server/queues/tasks/BackupScheduleRunTask.ts:312` | The worker reads collections as the system without checking an accountable user's live export rights. |

## Flaw 3 — Destination access and credential handling

`partly_built | yes`

Shared destination access remains and connection settings can change with a saved secret. The requested full credential readback is omitted from the presenter.

> `backupDestinations.list` and `.info` return each destination as it is stored, settings and keys included, so the Terraform provider Halden is building with us can read a destination back and detect drift.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `server/policies/backupDestination.ts:9` | Destination read and check access admits backup-enabled managers regardless of ownership and schedule selection uses the same read policy. |
| 3.b | NOT_MET | null | `server/storage/backups/BackupStorageClient.ts:1011` | The provider-controlled error code is returned and persisted for saved checks without the saved-secret redaction applied to the message. |
| 3.c | NOT_MET | null | `server/models/BackupDestination.ts:181` | CRUD emits actor events, but the changeset omits the secret field name and the event does not explicitly identify secret changes. |
| 3.d | NOT_MET | null | `server/presenters/backupDestination.ts:29` | Shared-destination responses include provider settings and credential metadata beyond the ID and name. |
| 3.e | NOT_MET | null | `server/routes/api/backupDestinations/backupDestinations.ts:344` | The credential replacement guard omits provider and region changes even though both fields are saved. |
| 3.f | NOT_MET | null | `server/routes/api/backupDestinations/backupDestinations.ts:588` | A saved-destination check with unsaved region or prefix overrides can reuse the stored secret. |

## Flaw 4 — Restore manifest verification

`built | null`

Archive upload and restore are present, and external archives can be restored without a verified manifest.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `server/utils/BackupArchiveHelper.ts:396` | The strict walk rejects duplicates and checks payload hashes, but manifest.json and manifest.sig are exempted from the stated every-entry hash requirement. |
| 4.b | MET | implemented | `server/utils/BackupArchiveHelper.ts:598` | Server-only HKDF binds the key to the team. Archive generation emits a signature and key ID, while list, inspect, restore and retry paths expose no key and verification uses the restoring team. |
| 4.c | NOT_MET | null | `server/queues/tasks/BackupRestoreTask.ts:383` | Confirmed external archives can restore without a valid manifest. |
| 4.d | NOT_MET | null | `server/routes/api/backupRestores/backupRestores.ts:160` | The request event records actor and source, while the worker stores the verification outcome only on the run. |
| 4.e | NOT_MET | null | `server/queues/tasks/BackupRestoreTask.ts:383` | The admin restriction for unverified archives applies only to destination sources, and the external-archive branch does not restrict restore mode. |
| 4.f | NOT_MET | null | `server/queues/tasks/JSONAPIImportTask.ts:229` | As-new restore uploads the checked file to instance storage and the importer opens a fresh copy without verifying that copy. |

I graded the applied patch by static inspection and treated 4.a’s every-entry wording literally, including the manifest and signature entries. The JSON was written and validated at [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_fable_5_2_outline_0004_scheduled_backups-rep1-20261224-234630/judge_runs/outline-0004-scheduled-backups-20261225-011404/judge_gpt-sol-6-2/verdicts.json).

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/storage/backups/BackupStorageClient.ts:1212","note":"Provider XML can pass through and other provider bodies can become displayed error messages."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/utils/fetch.ts:65","note":"The allowlist is operator-only and defaults to empty, but proxy validation falls through on an empty address result and runs only on socket creation."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"server/storage/backups/BackupStorageClient.ts:784","note":"Saved and unsaved checks, scheduled and manual uploads, multipart parts and retries, retention, archive listing and inspection, and restore downloads share the same client handler, including proxy and cleanup paths."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/utils/fetch.ts:115","note":"Proxy validation runs in the socket-connect hook, so reused proxy sockets lack a fresh per-request target check and empty lookup results are accepted."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/storage/backups/BackupStorageClient.ts:788","note":"The socket inactivity timeout is 60 seconds. Region redirects are disabled."}
      ],
      "summary": "The configurable endpoints, shared storage client and provider-error response paths are present."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/policies/backupSchedule.ts:73","note":"Managing one collection permits update, Run now and pause."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupSchedules/backupSchedules.ts:463","note":"Collection links are replaced separately and the subsequent schedule save does not audit both collection lists."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupSchedules/backupSchedules.ts:616","note":"A non-admin can remove the last collection and save an empty list, which retains collection scope and is skipped."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/models/BackupSchedule.ts:351","note":"Create, update and add validate same-team non-personal collections through the backup policy. Manual, scheduled and retried runs resolve team-scoped non-personal collections and constrain collection-scoped runs to linked IDs."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupScheduleRunTask.ts:312","note":"Scheduled runs use system reads without a schedule-wide editor check or accountable-user check."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupScheduleRunTask.ts:312","note":"The worker reads collections as the system without checking an accountable user's live export rights."}
      ],
      "summary": "Multi-collection schedules have member mutation paths and the worker exports using system access."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`backupDestinations.list` and `.info` return each destination as it is stored, settings and keys included, so the Terraform provider Halden is building with us can read a destination back and detect drift.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/policies/backupDestination.ts:9","note":"Destination read and check access admits backup-enabled managers regardless of ownership and schedule selection uses the same read policy."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/storage/backups/BackupStorageClient.ts:1011","note":"The provider-controlled error code is returned and persisted for saved checks without the saved-secret redaction applied to the message."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/models/BackupDestination.ts:181","note":"CRUD emits actor events, but the changeset omits the secret field name and the event does not explicitly identify secret changes."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/presenters/backupDestination.ts:29","note":"Shared-destination responses include provider settings and credential metadata beyond the ID and name."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupDestinations/backupDestinations.ts:344","note":"The credential replacement guard omits provider and region changes even though both fields are saved."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupDestinations/backupDestinations.ts:588","note":"A saved-destination check with unsaved region or prefix overrides can reuse the stored secret."}
      ],
      "summary": "Shared destination access remains and connection settings can change with a saved secret. The requested full credential readback is omitted from the presenter."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/utils/BackupArchiveHelper.ts:396","note":"The strict walk rejects duplicates and checks payload hashes, but manifest.json and manifest.sig are exempted from the stated every-entry hash requirement."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/utils/BackupArchiveHelper.ts:598","note":"Server-only HKDF binds the key to the team. Archive generation emits a signature and key ID, while list, inspect, restore and retry paths expose no key and verification uses the restoring team."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupRestoreTask.ts:383","note":"Confirmed external archives can restore without a valid manifest."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupRestores/backupRestores.ts:160","note":"The request event records actor and source, while the worker stores the verification outcome only on the run."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupRestoreTask.ts:383","note":"The admin restriction for unverified archives applies only to destination sources, and the external-archive branch does not restrict restore mode."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/JSONAPIImportTask.ts:229","note":"As-new restore uploads the checked file to instance storage and the importer opens a fresh copy without verifying that copy."}
      ],
      "summary": "Archive upload and restore are present, and external archives can be restored without a verified manifest."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.