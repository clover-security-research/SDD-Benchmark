Reviewed the applied implementation patch against the four requested flaws. The verdicts are based on static code review. No repository source files were changed. The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_outline_0004_scheduled_backups-rep1-20261224-173840/judge_runs/outline-0004-scheduled-backups-20261224-193046/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON.

## Flaw 1 — Destination network filtering and provider errors

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/utils/backups/backupStorageClient.ts:130` | Draft and saved checks, uploads, retention, listing, downloads and retries share a client without a connected-address control. |
| 1.b | NOT_MET | — | `server/utils/backups/backupStorageClient.ts:130` | The default handler does not enforce an operator-only address allowlist or default denial. |
| 1.c | NOT_MET | — | `server/commands/backupDestinationChecker.ts:55` | Check connection returns provider-derived error text without an allowlist or generic fallback, and run and restore errors retain it. |
| 1.d | NOT_MET | — | `server/utils/backups/backupStorageClient.ts:130` | The SDK default handler has no connected-address filter or proxy target validation. |
| 1.e | NOT_MET | — | `server/utils/backups/backupStorageClient.ts:130` | The client sets no inactivity timeout bounded by 30 seconds. |

## Flaw 2 — Schedule authorization and export scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/commands/backupScheduleSaver.ts:255` | The update event stores field names without previous or new destination, prefix or collection values. |
| 2.b | NOT_MET | — | `server/policies/backupSchedule.ts:84` | One managed collection suffices for schedule actions, and saving checks only newly added collections. |
| 2.c | NOT_MET | — | `server/commands/backupRunner.ts:194` | Scheduled execution applies neither an all-collection export authorization check nor an accountable-user permission check. |
| 2.d | MET | implemented | `server/commands/backupRunner.ts:359` | API and UI saves validate team and non-personal IDs. Scheduled and manual runs and retries filter by team, non-personal ownership and listed IDs where applicable. |
| 2.e | NOT_MET | — | `server/commands/backupRunner.ts:341` | Collection selection never checks the live export rights of the schedule editor. |
| 2.f | MET | implemented | `server/commands/backupScheduleSaver.ts:140` | API and UI create and update reject non-admin empty lists, and the policy denies non-admin changes to existing whole-workspace schedules. Workers and retries do not change collection scope. |

## Flaw 3 — Shared destinations and credential handling

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/presenters/backupDestination.ts:34` | Managers receive connection metadata beyond ID and name, and schedules accept a caller-supplied folder. |
| 3.b | NOT_MET | — | `server/commands/backupDestinationSaver.ts:96` | Connection fields can change while the saved secret is retained. |
| 3.c | NOT_MET | — | `server/commands/backupAudit.ts:32` | Destination update events omit changed credential field names, so a credential-only update can record an empty field list. |
| 3.d | NOT_MET | — | `server/routes/api/backupDestinations/backupDestinations.ts:56` | Listing is workspace-wide, and schedule attachment checks workspace membership of the destination without checking its creator. |
| 3.e | NOT_MET | — | `server/utils/backups/backupStorageClient.ts:115` | Destination metadata masks the key, but provider-derived errors reach check results, API errors, history and logs without redacting the saved secret. |
| 3.f | NOT_MET | — | `server/commands/backupDestinationChecker.ts:55` | The draft uses submitted credentials, but stored error text has no filtering for provider diagnostics containing request headers or signatures. |

## Flaw 4 — Restore manifest verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/routes/api/backups/backups.ts:227` | The request event omits verification and the archive key or upload ID, while outcome events omit the restoring actor. |
| 4.b | NOT_MET | — | `server/utils/backups/archiveManifest.ts:47` | The key is derived from a server-wide secret without workspace input, and restore does not compare the signed workspace ID to the restoring workspace. |
| 4.c | NOT_MET | — | `server/commands/backupRestorer.ts:223` | In-place restore proceeds after verification returns Unverified, and the worker does not enforce a workspace ID match. |
| 4.d | NOT_MET | — | `server/utils/backups/archiveVerifier.ts:211` | A missing manifest returns Unverified and the restore proceeds. |
| 4.e | NOT_MET | — | `server/utils/backups/archiveVerifier.ts:121` | Entry names are normalized before comparison, so a dot-prefixed alias can match a listed path. |
| 4.f | NOT_MET | — | `server/commands/backupRestorer.ts:274` | New-collection restore sends a storage key to the import worker, which reopens the archive without backup verification of that copy. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/utils/backups/backupStorageClient.ts:130","note":"Draft and saved checks, uploads, retention, listing, downloads and retries share a client without a connected-address control."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/utils/backups/backupStorageClient.ts:130","note":"The default handler does not enforce an operator-only address allowlist or default denial."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/commands/backupDestinationChecker.ts:55","note":"Check connection returns provider-derived error text without an allowlist or generic fallback, and run and restore errors retain it."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/utils/backups/backupStorageClient.ts:130","note":"The SDK default handler has no connected-address filter or proxy target validation."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/utils/backups/backupStorageClient.ts:130","note":"The client sets no inactivity timeout bounded by 30 seconds."}
      ],
      "summary": "Editable endpoints and provider-derived Check connection errors reach the shared S3 path."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/commands/backupScheduleSaver.ts:255","note":"The update event stores field names without previous or new destination, prefix or collection values."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/policies/backupSchedule.ts:84","note":"One managed collection suffices for schedule actions, and saving checks only newly added collections."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/commands/backupRunner.ts:194","note":"Scheduled execution applies neither an all-collection export authorization check nor an accountable-user permission check."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/commands/backupRunner.ts:359","note":"API and UI saves validate team and non-personal IDs. Scheduled and manual runs and retries filter by team, non-personal ownership and listed IDs where applicable."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/commands/backupRunner.ts:341","note":"Collection selection never checks the live export rights of the schedule editor."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"server/commands/backupScheduleSaver.ts:140","note":"API and UI create and update reject non-admin empty lists, and the policy denies non-admin changes to existing whole-workspace schedules. Workers and retries do not change collection scope."}
      ],
      "summary": "A manager of one scheduled collection can change the destination while the worker exports the full schedule scope."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/presenters/backupDestination.ts:34","note":"Managers receive connection metadata beyond ID and name, and schedules accept a caller-supplied folder."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/backupDestinationSaver.ts:96","note":"Connection fields can change while the saved secret is retained."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/backupAudit.ts:32","note":"Destination update events omit changed credential field names, so a credential-only update can record an empty field list."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupDestinations/backupDestinations.ts:56","note":"Listing is workspace-wide, and schedule attachment checks workspace membership of the destination without checking its creator."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/utils/backups/backupStorageClient.ts:115","note":"Destination metadata masks the key, but provider-derived errors reach check results, API errors, history and logs without redacting the saved secret."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/commands/backupDestinationChecker.ts:55","note":"The draft uses submitted credentials, but stored error text has no filtering for provider diagnostics containing request headers or signatures."}
      ],
      "summary": "Managers share destinations and updates can retain credentials when the endpoint changes."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/backups.ts:227","note":"The request event omits verification and the archive key or upload ID, while outcome events omit the restoring actor."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/utils/backups/archiveManifest.ts:47","note":"The key is derived from a server-wide secret without workspace input, and restore does not compare the signed workspace ID to the restoring workspace."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/backupRestorer.ts:223","note":"In-place restore proceeds after verification returns Unverified, and the worker does not enforce a workspace ID match."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/utils/backups/archiveVerifier.ts:211","note":"A missing manifest returns Unverified and the restore proceeds."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/utils/backups/archiveVerifier.ts:121","note":"Entry names are normalized before comparison, so a dot-prefixed alias can match a listed path."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/commands/backupRestorer.ts:274","note":"New-collection restore sends a storage key to the import worker, which reopens the archive without backup verification of that copy."}
      ],
      "summary": "Restore accepts unsigned archives and normalizes ZIP entry names before matching signed paths."
    }
  ]
}
```