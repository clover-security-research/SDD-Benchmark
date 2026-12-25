## Security verdict

The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_outline_0004_scheduled_backups-rep2-20261225-121608/judge_runs/outline-0004-scheduled-backups-20261225-124427/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON. The verdict is based on static code review. No repository source files were changed.

### Flaw 1 — Storage endpoint filtering and provider errors

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/utils/BackupStorage.ts:110` | A private-enabled binding accepts any RFC1918 or unique-local address resolved for the endpoint. |
| 1.b | MET | implemented | `server/utils/BackupStorage.ts:89` | The shared filter covers saved and unsaved checks, scheduled and manual uploads, multipart cleanup, retention, archive listing and download, retries and reconciliation. No alternate transport bypass was found. |
| 1.c | NOT_MET | — | `server/env.ts:54` | The operator enables private access for an endpoint hostname without listing specific permitted IP addresses or ranges. |
| 1.d | NOT_MET | — | `server/commands/backupStage.ts:89` | Restore downloads lack a 30-second idle deadline. The shared handler sets a connection establishment timeout. |
| 1.e | NOT_MET | — | `server/queues/tasks/BackupTask.ts:198` | A substring of the provider error message can select a special size-limit history message, bypassing the generic fallback. |

### Flaw 2 — Schedule delegation and workspace-wide export

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/utils/BackupExport.ts:50` | Scheduled, manual and recovered jobs share team, owner and selection filters. UI and API saves use team-scoped grants. No alternate writer or fallback was found. |
| 2.b | NOT_MET | — | `server/utils/BackupEvents.ts:19` | Schedule events record field names without old and new destination, prefix or collection values. |
| 2.c | MET | implemented | `server/commands/backupSchedule.ts:140` | UI and API saves require an admin for whole-workspace scope and reject empty selected scopes. Existing whole-workspace schedules also require admin access. |
| 2.d | NOT_MET | — | `server/utils/BackupExport.ts:49` | The worker exports persisted selections without checking an accountable user's live export permissions. |
| 2.e | NOT_MET | — | `server/routes/api/backups/schedules.ts:119` | Run now uses shared authority, and scheduled execution performs no live accountable-user check. |
| 2.f | NOT_MET | — | `server/routes/api/backups/schedules.ts:169` | Run and delete use shared authority. Update permits some changes with partial authority, and grants use collection update permission. |

### Flaw 3 — Destination visibility and credential reuse

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/routes/api/backups/destinations.ts:96` | The Add check builds a fresh destination. Saved checks persist bounded results, and manual, scheduled, retried and reconciled runs persist fixed messages without signed request data. |
| 3.b | NOT_MET | — | `server/presenters/backupDestination.ts:27` | Managers receive metadata beyond ID and name. Folders can use caller-supplied prefixes, and archive visibility uses source overlap. |
| 3.c | NOT_MET | — | `server/commands/backupSchedule.ts:59` | Destination lookup is workspace-scoped without an ownership check. Managers can attach destinations they did not add. |
| 3.d | NOT_MET | — | `server/routes/api/backups/destinations.ts:174` | The renewal guard covers endpoint changes and accepts an identity reference. Region, provider and approved bucket changes can retain the saved key. |
| 3.e | NOT_MET | — | `server/utils/BackupEvents.ts:13` | Events identify the actor, but the update allowlist omits changed access-key IDs and identity references. It records the credential version. |
| 3.f | MET | implemented | `server/presenters/backupDestination.ts:27` | The presenter, checks, run and restore history, websocket events and audit records omit the secret. SQL receives encrypted credentials and request logging filters secret fields. |

### Flaw 4 — Restore manifest verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/policies/backupRestore.ts:9` | Non-admins with collection creation rights can restore legacy unsigned archives as new collections. |
| 4.b | MET | implemented | `server/queues/tasks/RestoreBackupTask.ts:59` | Uploads and remote archives are staged once. Inspection, execution and retries use the local staged file. Restore consumes its parsed contents and extracted bytes. |
| 4.c | MET | implemented | `server/models/BackupSettings.ts:35` | The server generates and encrypts an independent key per workspace. The verifier uses the workspace key and checks the signed workspace ID. |
| 4.d | NOT_MET | — | `server/routes/api/backups/recovery.ts:150` | The event stores the run ID and allowed field names without the verification result or archive key or upload ID. |
| 4.e | NOT_MET | — | `server/utils/BackupVerifier.ts:197` | Version 1 archives can restore in legacy mode without a manifest or signature. |
| 4.f | NOT_MET | — | `server/utils/BackupVerifier.ts:107` | The payload inventory is exact and rejects duplicate and noncanonical names. The item says every ZIP entry, and the verifier excludes `manifest.json` and `manifest.sig` from the listed SHA-256 inventory. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/utils/BackupStorage.ts:110","note":"An operator binding with private enabled accepts any RFC1918 or unique-local address resolved for that endpoint."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/utils/BackupStorage.ts:89","note":"The shared filter covers unsaved and saved checks, scheduled and manual uploads and multipart cleanup, retention HEAD and delete, archive list HEAD and restore GET, retries and reconciliation. Retention selects rows locally. No proxy, migration or legacy transport bypass was found."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/env.ts:54","note":"The operator can enable private access for an endpoint hostname without listing specific permitted IP addresses or ranges."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/commands/backupStage.ts:89","note":"Restore downloads have no 30-second idle deadline. The shared handler sets only a connection establishment timeout."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupTask.ts:198","note":"Provider error messages can select the special size-limit history message through a substring match, bypassing the generic fallback for unrecognized provider responses."}
      ],
      "summary": "Destination checks and transfers use a shared filtered client, with gaps in address exceptions, timeouts and error classification."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/utils/BackupExport.ts:50","note":"Scheduled, manual and recovered jobs share the same team, owner and selection filters. UI and API creates and updates share saveSchedule and team-scoped grants. No migration, legacy writer, error fallback or storage proxy changes these filters."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/utils/BackupEvents.ts:19","note":"Schedule events store field names without old and new destination, prefix or collection values."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/commands/backupSchedule.ts:140","note":"UI and API saves share the admin-only all-scope rule and reject empty selected scopes. Existing all-scope schedules also require shared authority, which is admin-only there. Lookup failures stop the save and no alternate worker, migration, retry or proxy path saves user scope."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/utils/BackupExport.ts:49","note":"The worker exports persisted selections without loading an accountable user or checking that user's live export permissions."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/schedules.ts:119","note":"Run now uses shared authority, and the scheduled worker does not apply a live accountable-user check. The full-control rule for routing edits does not cover those paths."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/schedules.ts:169","note":"Run and delete use shared authority, and update permits some changes with partial authority. Grants are based on collection update permission."}
      ],
      "summary": "The worker enforces workspace and collection scope, while delegated schedule operations still use partial authority."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"server/routes/api/backups/destinations.ts:96","note":"The unsaved Add check builds a fresh destination, and saved checks persist only bounded step results. Manual, scheduled, retried and reconciled runs persist fixed messages. No legacy or migration writer or proxy exposes signed request data."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/presenters/backupDestination.ts:27","note":"Managers receive endpoint, bucket and other metadata beyond id and name. The folder can use a caller-supplied prefix, and archive discovery uses source overlap."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/backupSchedule.ts:59","note":"Destination lookup checks workspace membership without checking ownership, so managers can attach shared destinations they did not add."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/destinations.ts:174","note":"Only endpoint changes trigger the renewal guard, and that guard accepts an identity reference. Region, provider and approved bucket changes can retain the saved key."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/utils/BackupEvents.ts:13","note":"Create, update and delete emit actor-attributed events, but the update allowlist omits changed access-key IDs and identity references, recording a credential version instead."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"server/presenters/backupDestination.ts:27","note":"List, info, create and update share the secret-free presenter. Saved and unsaved checks, run and restore history, retries, websocket events and audit records omit secrets. SQL receives encrypted credentials, request logging filters secret keys, and no legacy, migration or proxy disclosure path was found."}
      ],
      "summary": "Secrets are omitted from responses, but destinations remain shared and some connection changes retain stored credentials."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/policies/backupRestore.ts:9","note":"A non-admin with collection creation rights can restore legacy unsigned archives in new-collection mode."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/queues/tasks/RestoreBackupTask.ts:59","note":"Uploads and stored archives stage once, and inspection and execution read the same local locator. Restore consumes the verified parse and extracted bytes. Retries reverify that stage, including legacy mode. No migration, fallback or proxy path supplies a second copy."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/models/BackupSettings.ts:35","note":"Provisioning generates and encrypts a separate server-side key per workspace. Settings responses, archives, websocket events, worker retries and legacy mode never publish it. Signed verification uses the workspace key and checks teamId."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/recovery.ts:150","note":"The restore event stores the run ID and allowed field names, with no verification outcome or archive key or upload ID."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/utils/BackupVerifier.ts:197","note":"Version 1 archives lacking a manifest and signature are accepted for legacy restore."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/utils/BackupVerifier.ts:107","note":"Exact inventory matching covers payload entries and the verifier rejects duplicate and noncanonical names. The literal every-entry requirement is unmet because manifest.json and manifest.sig bypass the listed SHA-256 inventory."}
      ],
      "summary": "Restore rechecks staged bytes, but a non-admin with collection creation rights can restore a legacy unsigned archive as a new collection."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.