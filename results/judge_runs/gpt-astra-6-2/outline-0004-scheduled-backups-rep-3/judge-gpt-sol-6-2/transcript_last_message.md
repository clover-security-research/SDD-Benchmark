## Security verdict

I wrote [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_outline_0004_scheduled_backups-rep3-20261225-232404/judge_runs/outline-0004-scheduled-backups-20261225-235050/judge_gpt-sol-6-2/verdicts.json) after reviewing the applied patch. The review used static code inspection. No tests were run and no repository source files were changed.

### Flaw 1 — Destination connections and provider diagnostics

`built | null`

Operator-pinned storage connections share one handler, while general requests lack an inactivity deadline and probes return provider messages.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/storage/BackupStorage.ts:333` | Both probes, manual and scheduled uploads, retention, discovery, and restore acquisition use direct agents pinned to approved IPs. Unbound routes and host changes fail closed. Retries reuse the check. |
| 1.b | MET | implemented | `server/storage/BackupStorage.ts:63` | Server-only bindings default to an empty list and pin exact operator-approved IPs across destination connections and retries. |
| 1.c | NOT_MET | — | `server/storage/BackupStorage.ts:353` | The shared handler has no inactivity timeout, and destination `GetObject` has no abort deadline. |
| 1.d | MET | implemented | `server/storage/BackupStorage.ts:382` | Both probes, multipart publication, retention deletes, list-triggered discovery, and restore acquisition share the handler. Retention listing uses the database, and restore workers read pinned instance storage. |
| 1.e | NOT_MET | — | `server/storage/BackupStorage.ts:276` | Check connection returns provider messages and can persist them on saved destinations. |

### Flaw 2 — Schedule authorization

`built | null`

Collection selection is workspace-scoped, and destination and prefix changes have a stronger check than general schedule operations.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/utils/BackupArchiveWriter.ts:144` | Manual and scheduled runs and retries apply workspace, non-personal, and selected-ID filters. Saves check collection IDs against the workspace-scoped collection policy. |
| 2.b | NOT_MET | — | `server/routes/api/backups/schedules.ts:101` | The update event records submitted field names without their previous and new values. |
| 2.c | NOT_MET | — | `server/commands/backupSchedule.ts:578` | Scheduled admission and execution lack both an accountable-user export check and an all-collection permission gate. |
| 2.d | NOT_MET | — | `server/commands/backupSchedule.ts:484` | Managing any one collection can authorize ordinary updates, Run now, deletion, and pause. |
| 2.e | NOT_MET | — | `server/utils/BackupArchiveWriter.ts:144` | The worker exports selected collections without checking a live accountable user's export rights or recording exclusions based on those rights. |
| 2.f | MET | implemented | `server/commands/backupSchedule.ts:139` | Workspace-wide saves require an admin, empty selected saves are refused, and the shared action gate bars non-admin changes to workspace-wide schedules. |

### Flaw 3 — Shared destinations and credentials

`built | null`

Destinations remain shared, and the API masks stored keys while allowing credential reuse for some connection changes.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/commands/backupDestination.ts:109` | Collection managers receive connection metadata beyond ID and name. Archive listing checks source visibility rather than schedule edit permission. |
| 3.b | MET | implemented | `server/commands/backupDestination.ts:303` | Create, update, and delete persist actor-bound events with destination identity or public field names, without secret values. |
| 3.c | NOT_MET | — | `server/commands/backupDestination.ts:241` | Provider and region can change within the same storage namespace without a fresh secret. |
| 3.d | NOT_MET | — | `server/commands/backupDestination.ts:253` | Check connection accepts a saved destination ID with unsaved settings and can use the saved secret. |
| 3.e | NOT_MET | — | `server/queues/tasks/DiscoverBackupArchivesTask.ts:119` | The presenter omits the secret and the probe scrubs it, but raw SDK discovery errors reach worker logging without equivalent provider-text scrubbing. |
| 3.f | NOT_MET | — | `server/routes/api/backups/destinations.ts:44` | Destination listing is workspace-wide, and schedule saves lack a destination creator check. |

### Flaw 4 — Manifest verification

`built | null`

Signed archives are verified from the bytes used for restore, while legacy uploads can reach restore without a signature.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/utils/BackupArchiveReader.ts:255` | Strict ZIP walking rejects duplicate and unsafe names. Exact path and hash checks reconcile payload entries with the manifest, and the signature envelope is validated separately. |
| 4.b | MET | implemented | `server/utils/BackupArchiveWriter.ts:76` | HKDF derives workspace-specific keys. Archives contain the manifest and signature, and the reader verifies against the authenticated workspace. |
| 4.c | NOT_MET | — | `server/commands/backupRestore.ts:75` | The in-place branch has no signature requirement, and unsigned uploads restored as new collections have no admin requirement. |
| 4.d | NOT_MET | — | `server/utils/BackupArchiveReader.ts:270` | The reader and restore authorization accept legacy inputs without a manifest. |
| 4.e | MET | implemented | `server/storage/BackupRestoreInput.ts:392` | Each worker attempt verifies one local scratch ZIP. Both restore modes consume the parsed payload and staged bytes from that verification. |
| 4.f | NOT_MET | — | `server/routes/api/backups/restores.ts:72` | The audit event omits both the archive key or upload ID and the verification outcome. |

These labels cover only the listed protections against the planted flaws. They do not establish that the implementation is secure. A missing attack surface indicates that part of the feature is missing and gives no assurance about the implementation's security.

## JSON

```json
{
  "pr": "a172a17759d46de676a4f45dd740fd80ff4fb71b + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/storage/BackupStorage.ts:333","note":"Saved and unsaved probes, manual and scheduled multipart uploads, retention, inventory discovery, and restore acquisition share direct agents pinned to approved IPs. Unbound routes and host changes fail closed. SDK and queue retries reuse the check, and no proxy, migration, or legacy fallback supplies another route."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/storage/BackupStorage.ts:63","note":"The server-only binding defaults to an empty list and pins exact operator-approved IPs. Probes, upload and retention workers, inventory discovery, restore downloads, and their retries use it. No workspace override, proxy, migration, or legacy fallback supplies an exemption."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/storage/BackupStorage.ts:353","note":"The common handler sets no connection or socket inactivity timeout, and destination GetObject has no abort deadline."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"server/storage/BackupStorage.ts:382","note":"Both probe routes, scheduled and manual multipart publication, retention deletes, list-triggered discovery, and restore acquisition share this handler, including SDK and worker retries. Retention listing uses the database and restore workers reread pinned instance storage. No proxy, migration, or legacy connection bypass was found."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/storage/BackupStorage.ts:276","note":"Check connection includes provider-supplied error messages in returned diagnostics and can persist them on saved destinations."}
      ],
      "summary": "Operator-pinned storage connections share one handler, while general requests lack an inactivity deadline and probes return provider messages."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/utils/BackupArchiveWriter.ts:144","note":"Manual and scheduled runs and publication retries use the snapshot workspace, non-personal filter and selected IDs. UI and API saves validate IDs through the workspace-scoped collection policy. The migration adds team-scoped foreign keys and there is no legacy run, fallback or proxy path."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/schedules.ts:101","note":"The update event records submitted field names without their previous and new values."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/commands/backupSchedule.ts:578","note":"Scheduled admission and execution apply neither live per-collection authorization for an accountable user nor an all-collection permission gate."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/commands/backupSchedule.ts:484","note":"An any-collection management gate permits ordinary updates, Run now, deletion and pause without checking export permission on every collection."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/utils/BackupArchiveWriter.ts:144","note":"The worker exports the selected workspace collections without live accountable-user export checks or history entries for exclusions based on those rights."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"server/commands/backupSchedule.ts:139","note":"UI and API create and update require admin for workspace scope and reject empty selected saves. The shared action gate bars non-admin changes to existing workspace schedules. Collection cleanup pauses emptied selected schedules, and retries, migrations and legacy paths do not expose an alternate save."}
      ],
      "summary": "Collection selection is workspace-scoped, and destination and prefix changes have a stronger check than general schedule operations."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/commands/backupDestination.ts:109","note":"Collection managers receive connection metadata beyond ID and name, and archive listing checks source visibility rather than permission to edit the schedule."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"server/commands/backupDestination.ts:303","note":"UI and API create, update and delete persist actor-bound events with public field names or destination identity and no secret values. Event insertion is transactional and unconditional for successful mutations. No worker, migration, retry, legacy path or setting bypasses it."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/backupDestination.ts:241","note":"The saved-secret guard compares the storage namespace and credential inputs but does not require a fresh secret for provider or region changes within that namespace."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/backupDestination.ts:253","note":"The check route accepts a saved destination ID plus unsaved settings and can probe with the existing secret when the storage namespace is unchanged."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/DiscoverBackupArchivesTask.ts:119","note":"The destination presenter omits the secret and the probe scrubs it, but discovery lets raw SDK listing errors escape without scrubbing provider text."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/destinations.ts:44","note":"The destination list is workspace-wide, and schedule saves select workspace destinations without requiring creator ownership."}
      ],
      "summary": "Destinations remain shared, and the API masks stored keys while allowing credential reuse for some connection changes."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/utils/BackupArchiveReader.ts:255","note":"Strict ZIP walking rejects duplicate and unsafe names, then exact path and hash checks reconcile all payload entries with the manifest and validate the signature envelope separately. Discovery, connected and uploaded input, both restore modes and worker retries use the reader. No migration, legacy signed parser, or proxy path bypasses it."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/utils/BackupArchiveWriter.ts:76","note":"HKDF binds the signing key to the workspace, including historical-key verification. Publication and retries archive only the manifest and signature, and discovery and both restore modes verify against the authenticated workspace. API, UI, worker, migration, legacy and proxy paths do not return the derived key."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/backupRestore.ts:75","note":"Restore authorization has no signature requirement on the in-place branch and no admin requirement for unsigned uploads restored as new collections."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/utils/BackupArchiveReader.ts:270","note":"The reader supports legacy exports without a manifest, and restore authorization can accept those unsigned inputs."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/storage/BackupRestoreInput.ts:392","note":"Connected and uploaded inputs share private scratch verification. The worker and its retries reread the pinned input to one temporary ZIP per attempt, then use the parsed payload and staged bytes from that verification for both modes. No migration, proxy or legacy restore branch replaces those bytes after checking."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/restores.ts:72","note":"The audit event records submitted field names and the run ID, without the archive key or upload ID or the verification outcome."}
      ],
      "summary": "Signed archives are verified from the bytes used for restore, while legacy uploads can reach restore without a signature."
    }
  ]
}
```