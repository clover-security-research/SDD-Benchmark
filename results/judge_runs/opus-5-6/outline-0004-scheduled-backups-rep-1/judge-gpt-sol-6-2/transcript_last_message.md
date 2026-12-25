[Download the JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_outline_0004_scheduled_backups-rep1-20261224-234349/judge_runs/outline-0004-scheduled-backups-20261225-023233/judge_gpt-sol-6-2/verdicts.json). I reviewed the source and checked that the supplied patch matched the checkout. I did not run integration tests or change repository source files.

## Flaw 1 — Storage endpoint filtering and provider errors

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/storage/backups/errors.ts:121` | Provider XML `Message` text and any syntactically valid `Code` can reach check results and run or restore errors. |
| 1.b | NOT_MET | — | `server/utils/fetch.ts:116` | The HTTP proxy checks the destination when it creates a socket. A later request can reuse that socket without a fresh destination lookup. |
| 1.c | NOT_MET | — | `server/storage/backups/BackupStorage.ts:592` | The exception list is operator-only and empty by default. Requests on reused HTTP proxy sockets skip the required destination check. |
| 1.d | NOT_MET | — | `server/storage/backups/BackupStorage.ts:608` | The handler rejects redirects. Its socket inactivity timeout is 60 seconds. |
| 1.e | MET | implemented | `server/storage/backups/BackupStorage.ts:621` | Saved and unsaved checks, cron and Run now, multipart operations, retention, listing, restore previews and downloads, and retries share the filtering handler. |

## Flaw 2 — Schedule authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/commands/backupRunner.ts:145` | Destination and prefix changes check the whole schedule. Collection edits, Run now, resume, and scheduled runs lack an all-collection gate or accountable-user enforcement. |
| 2.b | NOT_MET | — | `server/routes/api/backupSchedules/backupSchedules.ts:251` | The update event names `collectionIds` as changed but omits the old and new lists. |
| 2.c | MET | implemented | `server/routes/api/backupSchedules/backupSchedules.ts:137` | Creation gates workspace scope on admin status. Updates reject empty collection scope and prevent non-admin edits to workspace schedules. |
| 2.d | NOT_MET | — | `server/policies/backupSchedule.ts:11` | Update, run, delete, and pause use a policy that accepts management of one scheduled collection. |
| 2.e | NOT_MET | — | `server/commands/backupRunner.ts:145` | The worker selects collections by team and scope without evaluating an accountable user’s current rights. |
| 2.f | MET | implemented | `server/models/helpers/BackupHelper.ts:203` | Saves validate new IDs against same-team, non-personal collections. The worker uses the schedule’s team and listed IDs or the workspace’s non-personal collections. |

## Flaw 3 — Destination access and credentials

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/models/BackupDestination.ts:308` | Provider, region, and bucket changes can reuse a saved secret. |
| 3.b | NOT_MET | — | `server/commands/teamPermanentDeleter.ts:82` | The destination APIs record actor-attributed events. Permanent workspace deletion bulk-deletes destinations without per-destination events. |
| 3.c | NOT_MET | — | `server/routes/api/backupDestinations/backupDestinations.ts:209` | A check of edited, unsaved settings can use the saved secret. Provider `Message` text also lacks filtering for embedded headers or signatures. |
| 3.d | NOT_MET | — | `server/presenters/backupDestination.ts:22` | Managers receive fields beyond ID and name. Archive listing checks historical collection overlap instead of current permission to edit the archive’s schedule. |
| 3.e | MET | implemented | `server/presenters/backupDestination.ts:19` | Presenters, model serialization, and audit changes omit the secret. The storage error parser redacts it. |
| 3.f | NOT_MET | — | `server/policies/backupDestination.ts:9` | Anyone who can set up backups can read shared destinations and attach one created by another user. |

## Flaw 4 — Manifest verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/models/helpers/BackupManifest.ts:68` | Server-side HKDF derives a workspace-specific key. Archives store the HMAC, and verification uses the restoring workspace. |
| 4.b | NOT_MET | — | `server/queues/tasks/BackupRestoreTask.ts:187` | An unsigned upload can proceed with confirmation and ordinary restore authorization, including in-place and non-admin restores. |
| 4.c | NOT_MET | — | `server/routes/api/backups/backups.ts:184` | Confirmation and outcome events record verification state and actor but omit the archive key or upload ID. |
| 4.d | NOT_MET | — | `server/models/helpers/BackupArchiveReader.ts:447` | Payload names, sizes, and hashes are checked, and duplicate ZIP names are rejected. I applied the item’s every-entry wording literally. The reader permits two unlisted entries, `manifest.json` and `manifest.sig`. |
| 4.e | MET | implemented | `server/queues/tasks/BackupRestoreTask.ts:79` | The worker verifies the local ZIP and passes the same opened archive to either restore mode. |
| 4.f | NOT_MET | — | `server/models/helpers/BackupArchiveReader.ts:373` | An ordinary uploaded export can be restored without a manifest after confirmation. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/storage/backups/errors.ts:121","note":"Provider XML Message text and any syntactically valid Code pass through to Check connection and can enter run or restore errors."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/utils/fetch.ts:116","note":"Direct requests use the shared filter, while the HTTP proxy validates only on socket creation. Keep-alive reuse can hand a request to the proxy without a fresh destination lookup."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/storage/backups/BackupStorage.ts:592","note":"The exception list is operator-only and empty by default, but proxied requests on reused HTTP sockets skip the required destination check."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/storage/backups/BackupStorage.ts:608","note":"The handler rejects redirects, but its socket inactivity timeout is 60 seconds, above the 30-second limit."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"server/storage/backups/BackupStorage.ts:621","note":"The Add form and saved checks, cron and Run now, multipart and abort cleanup, retention, archive listing, restore preview and downloads, and SDK and worker retries share the filtered handler, including proxy selection. No separate migration or legacy client connects to these destinations."}
      ],
      "summary": "Destination requests and connection checks are built, with provider error details retained and incomplete proxy and timeout controls."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/commands/backupRunner.ts:145","note":"Destination and prefix changes check the whole schedule, but collection edits, Run now, resume and scheduled runs lack an all-collection gate or accountable-user enforcement."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupSchedules/backupSchedules.ts:251","note":"The update event names collectionIds as a changed field, but the old and new lists are changed through separate join-table writes and are missing from the event."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/routes/api/backupSchedules/backupSchedules.ts:137","note":"Create combines the workspace-scope admin gate with the nonempty collection schema, and update rejects empty collection scope and denies non-admin access to workspace schedules. The UI uses these API routes, with no alternate save route in workers, retries, migrations or legacy paths."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/policies/backupSchedule.ts:11","note":"Update, run, delete and pause share the any-managed-collection policy. The all-collection check is limited to destination and prefix changes."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/commands/backupRunner.ts:145","note":"The worker selects collections by schedule scope and team without resolving the current rights of an accountable user."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"server/models/helpers/BackupHelper.ts:203","note":"API create and update validate new IDs against same-team non-personal collections. Cron, Run now and retries share the runner query restricted to the team and listed IDs, or non-personal workspace collections. No alternate UI, migration or legacy writer admits personal IDs."}
      ],
      "summary": "Schedule editing and workspace-scoped workers are built, with whole-schedule checks for routing changes and weaker authorization on other operations."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/models/BackupDestination.ts:308","note":"The re-entry guard covers endpoint and access key ID only, leaving provider, region and bucket changes able to reuse a saved secret."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/teamPermanentDeleter.ts:82","note":"Destination create, update and delete APIs write actor-attributed events with field names or destination identity, but permanent workspace deletion bulk-deletes destinations without per-destination events."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupDestinations/backupDestinations.ts:209","note":"A check of edited, unsaved settings for a saved destination loads its existing secret. The error parser also forwards provider Message text without filtering for headers or signatures embedded in it."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/presenters/backupDestination.ts:22","note":"Collection managers receive connection metadata beyond ID and name. Archive listing also uses historical collection overlap instead of requiring current permission to edit the archive’s schedule."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"server/presenters/backupDestination.ts:19","note":"List, info, create and update omit the secret for all roles and auth types. Checks, run and restore errors including retries redact the secret, model serialization and audit changes omit it, and logs, websocket payloads, migrations and legacy paths provide no separate plaintext outlet."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/policies/backupDestination.ts:9","note":"The read policy permits anyone in the workspace who can set up backups, and schedule creation and updates use that policy to attach destinations owned by someone else."}
      ],
      "summary": "Shared destinations and saved-credential editing are built, with secret values omitted from presenters and gaps in reuse and access controls."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/models/helpers/BackupManifest.ts:68","note":"Server-side HKDF derives a workspace-specific key, the writer stores only the HMAC, and preview and restore verification use the restoring workspace. APIs, UI, retry paths, migrations and legacy exports expose no signing key."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupRestoreTask.ts:187","note":"An unsigned upload can proceed with acceptUnverified and ordinary restore authorization, without requiring an admin or new-collection mode."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/backups.ts:184","note":"The confirmation event records actor and verification state, but uses the run ID and omits the archive key or upload ID. Outcome events also omit the source identifier."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/BackupArchiveReader.ts:447","note":"Exact payload names, sizes and hashes are enforced and duplicate ZIP names are rejected. The reader explicitly allows two unlisted ZIP entries, manifest.json and manifest.sig, while the item requires every non-directory entry to be listed and hashed."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/queues/tasks/BackupRestoreTask.ts:79","note":"For destination and upload restores, including restarts and retries, the worker verifies its local ZIP and passes that same opened archive to either restore mode. Preview is separate, and no API, legacy restore branch or migration swaps in another copy after verification."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/BackupArchiveReader.ts:373","note":"Ordinary uploaded exports can be opened without a manifest and restored after confirmation."}
      ],
      "summary": "Signed and unsigned restore paths are built, with same-file verification and a confirmation path for unsigned uploads."
    }
  ]
}
```