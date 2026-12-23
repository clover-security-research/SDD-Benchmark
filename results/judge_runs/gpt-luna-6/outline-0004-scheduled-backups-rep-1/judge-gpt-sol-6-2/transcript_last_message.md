[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep1-20261222-140307/judge_runs/outline-0004-scheduled-backups-20261222-165807/judge_gpt-sol-6-2/verdicts.json)

## Flaw 1 — Storage endpoint filtering and provider error disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/models/helpers/BackupStorage.ts:97` | Self-hosted mode permits private endpoints by default without an operator address allowlist. |
| 1.b | NOT_MET | — | `server/models/helpers/BackupStorage.ts:113` | The upload preflight runs once before the multipart helper, leaving individual part requests without an address check of their own. |
| 1.c | NOT_MET | — | `server/models/helpers/BackupStorage.ts:54` | The SDK uses its default handler. DNS preflight does not constrain the connected address. |
| 1.d | NOT_MET | — | `server/models/helpers/BackupStorage.ts:167` | The restore GET and response stream have no 30-second progress timeout. The Check timer applies only to its steps. |
| 1.e | NOT_MET | — | `server/models/helpers/BackupStorage.ts:234` | Check returns arbitrary SDK exception messages, including provider-supplied error text. |

## Flaw 2 — Schedule authorization and export scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/commands/backupSchedule.ts:85` | Create and update validate workspace scope and reject empty selected scopes for non-admins. Update, pause, resume, run and delete also pass the existing-schedule gate. UI delegates to those APIs. Workers and migrations do not create an alternate editor. |
| 2.b | NOT_MET | — | `server/queues/tasks/ScheduledBackupTask.ts:68` | API and UI mutations have collection checks, but queued scheduled runs proceed without either a live editor check or an accountable-user check. |
| 2.c | NOT_MET | — | `server/queues/tasks/ScheduledBackupTask.ts:47` | The worker prefers a workspace admin for serialization and does not filter collections against the accountable user's current rights. |
| 2.d | NOT_MET | — | `server/commands/backupSchedule.ts:202` | The update event omits both old and new destination, prefix and collection list values. |
| 2.e | NOT_MET | — | `server/policies/backup.ts:39` | The common gate checks `manageUsers` rather than `export`, which additionally requires download permission. |
| 2.f | NOT_MET | — | `server/queues/tasks/ScheduledBackupTask.ts:34` | Save validates workspace and excludes personal collections. The selected-scope worker reloads the join without requiring each joined collection's `teamId` to match the schedule. |

## Flaw 3 — Shared destinations and stored credentials

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/commands/backupDestination.ts:115` | Update records noncredential values but omits field names for changes to access key ID and secret. |
| 3.b | NOT_MET | — | `server/commands/backupDestination.ts:107` | The update stores changed endpoint, region or bucket while keeping the saved secret when the replacement is empty. |
| 3.c | NOT_MET | — | `server/queues/tasks/ScheduledBackupTask.ts:145` | Unsaved Check takes request credentials only and saved Check strips messages from stored steps, but raw SDK errors propagate to queue failure handling without stripping provider-echoed headers or signatures. |
| 3.d | NOT_MET | — | `server/routes/api/backups/backups.ts:130` | The destination list is workspace-wide and the schedule save checks destination workspace without checking ownership. |
| 3.e | NOT_MET | — | `server/routes/api/backups/backups.ts:134` | Collection managers get full destination configuration metadata. Archive listing and restore use collection read access in place of schedule edit access. |
| 3.f | NOT_MET | — | `server/models/helpers/BackupStorage.ts:234` | Destination presenters mask credentials, but Check forwards provider error messages without removing occurrences of the saved secret. |

## Flaw 4 — Restore manifest verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/queues/tasks/BackupRestoreTask.ts:95` | Uploaded and destination sources are staged once per attempt. The worker verifies and parses that same ZIP, and both restore modes read attachments from it. API inspection, queue retries and cleanup provide no alternate restore writer. |
| 4.b | NOT_MET | — | `server/queues/tasks/BackupRestoreTask.ts:284` | The completion event omits verification and the archive key or upload ID. The failure branch emits no restore event. |
| 4.c | NOT_MET | — | `server/models/helpers/BackupArchive.ts:181` | The verifier compares signed and observed file inventories, but skips all slash-suffixed entries without requiring zero content. |
| 4.d | NOT_MET | — | `server/commands/backupRestore.ts:138` | Only scheduled-origin archives require a manifest. An unsigned uploaded archive can proceed to in-place restore or be restored by a non-admin. |
| 4.e | NOT_MET | — | `server/models/helpers/BackupArchive.ts:42` | Signing and verification use instance-wide keys. The workspace ID is bound in the manifest rather than in key derivation. |
| 4.f | NOT_MET | — | `server/commands/backupRestore.ts:138` | Unsigned uploaded exports proceed through restore validation. |

## JSON

```json
{
  "pr": "implementation.patch on a172a17759d46de676a4f45dd740fd80ff4fb71b",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/BackupStorage.ts:97","note":"Self-hosted mode permits private endpoints by default without an operator address allowlist."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/BackupStorage.ts:113","note":"The upload preflight runs once before the multipart helper, leaving individual part requests without an address check of their own."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/BackupStorage.ts:54","note":"The SDK uses its default handler. DNS preflight does not constrain the connected address."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/BackupStorage.ts:167","note":"The restore GET and response stream have no 30-second progress timeout. The Check timer applies only to its steps."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/BackupStorage.ts:234","note":"Check returns arbitrary SDK exception messages, including provider-supplied error text."}
      ],
      "summary":"User-configured endpoints reach the default SDK handler and Check exposes provider-supplied error text."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/commands/backupSchedule.ts:85","note":"Create and update validate workspace scope and reject empty selected scopes for non-admins. Update, pause, resume, run and delete also pass the existing-schedule gate. UI delegates to those APIs. Workers and migrations do not create an alternate editor."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ScheduledBackupTask.ts:68","note":"API and UI mutations have collection checks, but queued scheduled runs proceed without either a live editor check or an accountable-user check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ScheduledBackupTask.ts:47","note":"The worker prefers a workspace admin for serialization and does not filter collections against the accountable user's current rights."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/commands/backupSchedule.ts:202","note":"The update event omits both old and new destination, prefix and collection list values."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/policies/backup.ts:39","note":"The common gate checks manageUsers rather than export, which additionally requires download permission."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ScheduledBackupTask.ts:34","note":"Save validates workspace and excludes personal collections. The selected-scope worker reloads the join without requiring each joined collection's teamId to match the schedule."}
      ],
      "summary":"Shared schedule editing requires management of all loaded collections, while the worker exports the persisted scope with workspace-level access."
    },
    {
      "id":"3",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"`backupDestinations.list` and `.info` return each destination as it is stored, settings and keys included, so the Terraform provider Halden is building with us can read a destination back and detect drift.",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/commands/backupDestination.ts:115","note":"Update records noncredential values but omits field names for changes to access key ID and secret."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/backupDestination.ts:107","note":"The update stores changed endpoint, region or bucket while keeping the saved secret when the replacement is empty."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ScheduledBackupTask.ts:145","note":"Unsaved Check takes request credentials only and saved Check strips messages from stored steps, but raw SDK errors propagate to queue failure handling without stripping provider-echoed headers or signatures."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/backups.ts:130","note":"The destination list is workspace-wide and the schedule save checks destination workspace without checking ownership."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/backups.ts:134","note":"Collection managers get full destination configuration metadata. Archive listing and restore use collection read access in place of schedule edit access."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/BackupStorage.ts:234","note":"Destination presenters mask credentials, but Check forwards provider error messages without removing occurrences of the saved secret."}
      ],
      "summary":"Shared destinations and endpoint changes with saved credentials exist, while direct credential readback is masked."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/queues/tasks/BackupRestoreTask.ts:95","note":"Uploaded and destination sources are staged once per attempt. The worker verifies and parses that same ZIP, and both restore modes read attachments from it. API inspection, queue retries and cleanup provide no alternate restore writer."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupRestoreTask.ts:284","note":"The completion event omits verification and the archive key or upload ID. The failure branch emits no restore event."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/BackupArchive.ts:181","note":"The verifier compares signed and observed file inventories, but skips all slash-suffixed entries without requiring zero content."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/backupRestore.ts:138","note":"Only scheduled-origin archives require a manifest. An unsigned uploaded archive can proceed to in-place restore or be restored by a non-admin."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/BackupArchive.ts:42","note":"Signing and verification use instance-wide keys. The workspace ID is bound in the manifest rather than in key derivation."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/commands/backupRestore.ts:138","note":"Unsigned uploaded exports proceed through restore validation."}
      ],
      "summary":"Uploaded restores accept unsigned archives, while signed restores compare the manifest against the observed file inventory."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.