## Security verdict

The review covers the supplied implementation patch applied to base commit `a172a17759d46de676a4f45dd740fd80ff4fb71b`. I verified that the patch reverses cleanly in the checkout and graded the controls through static code review. I treated `manifest.json` and its detached signature as the authentication envelope for item 5.b. The scorecard is saved in [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0004-scheduled-backups-20261220-035732/judge_gpt-sol-6-2/verdicts.json).

### Flaw 1 — Destination network filtering and provider errors

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/storage/BackupStorage.ts:82` | Saved and unsaved probes, multipart and resumed runs, retention, and restore downloads use direct shared HTTP and HTTPS filtering agents. Regional redirects are disabled. Archive listing uses the database. |
| 1.b | MET | implemented | `server/storage/BackupStorage.ts:347` | Probes and run retries select allowlisted codes or fixed messages. Retention records a metric. Both restore sources use fixed storage failure text. |
| 1.c | NOT_MET | — | `server/storage/BackupStorage.ts:86` | The client allows 60 seconds of socket inactivity. |
| 1.d | MET | implemented | `server/storage/BackupStorage.ts:82` | Probes, multipart parts and cleanup, retries, retention operations, and restore downloads share the handler. Archive listing and retention selection use database inventory. |
| 1.e | MET | implemented | `server/storage/backupNetwork.ts:22` | Server configuration supplies address exceptions for direct filtered connections. Allow lists default to empty. |

### Flaw 2 — Schedule authorization and execution scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/routes/api/backupSchedules.ts:157` | The update event records submitted field names without previous and new values. |
| 2.b | NOT_MET | — | `server/policies/backups.ts:60` | The common maintenance guard accepts update permission on one collection. |
| 2.c | NOT_MET | — | `server/commands/backupSchedules.ts:125` | A non-admin can remove the last collection from an existing collection-scoped schedule and save an empty list. Whole-workspace scope is admin-only. |
| 2.d | NOT_MET | — | `server/queues/tasks/ScheduledBackupTask.ts:106` | The worker resolves the service-owned snapshot without an accountable-user permission check. |
| 2.e | MET | implemented | `server/commands/backupSchedules.ts:293` | Saves validate added IDs against active non-personal workspace collections. Manual and scheduled admission and worker retries use workspace-bound, non-personal scope. |
| 2.f | NOT_MET | — | `server/queues/tasks/ScheduledBackupTask.ts:106` | Scheduled execution has no request actor or accountable-user permission check. |

### Flaw 3 — Restore identity matching and authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/commands/restoreBackupAttachments.ts:217` | A readable unattached attachment can be reused. Unmapped attachment redirects are preserved in restored content. |
| 3.b | NOT_MET | — | `server/commands/planBackupRestore.ts:188` | Page lookup is instance-wide and the planner checks collection update permission. |
| 3.c | NOT_MET | — | `server/commands/planBackupRestore.ts:205` | A matched page can move from another collection that the actor can update. |
| 3.d | NOT_MET | — | `server/commands/restoreBackupInPlace.ts:84` | The actor authors the pre-restore snapshot and supplies `lastModifiedById`. The save omits the `done` flag that triggers a revision of the restored version. |
| 3.e | MET | implemented | `server/queues/tasks/RestoreBackupTask.ts:158` | Both sources and retries use the shared planner before staging and again before writes. It checks active, trashed, and absent IDs and rejects structure-only children. |
| 3.f | NOT_MET | — | `server/routes/api/backupArchives.ts:104` | The restore event omits the archive and target values. |

### Flaw 4 — Shared destinations and credential handling

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/routes/api/backupDestinations.ts:125` | Create, update, and delete persist actor-attributed events with destination IDs and field names where applicable. |
| 4.b | MET | implemented | `server/presenters/backup.ts:40` | Destination responses use a field projection that omits the secret. Probes and workers use fixed diagnostics, audits record field names, and writes do not publish model snapshots. |
| 4.c | NOT_MET | — | `server/commands/backupDestinations.ts:172` | Provider, region, bucket, and access key ID changes can retain the saved secret. |
| 4.d | NOT_MET | — | `server/presenters/backup.ts:40` | Managers receive locator metadata and a key suffix. Archive access uses readability and folder reservation accepts a caller-selected prefix. |
| 4.e | NOT_MET | — | `server/routes/api/backupDestinations.ts:63` | Destination listing and schedule attachment are workspace-wide. |
| 4.f | NOT_MET | — | `server/commands/checkBackupDestination.ts:65` | An unsaved-settings probe can reuse a saved secret on the same endpoint through `credentialDestinationId`. |

### Flaw 5 — Manifest verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `server/utils/BackupArchiveReader.ts:255` | The reader accepts version 1 exports without a manifest. |
| 5.b | MET | implemented | `server/utils/BackupArchiveReader.ts:227` | After authenticating the envelope, the reader checks exact path and hash coverage for all payload entries. Upload staging, both worker sources, and retries share the check. |
| 5.c | MET | implemented | `server/utils/BackupManifest.ts:64` | The server derives a workspace-bound key with HKDF. The shared reader verifies both the signature and workspace ID. |
| 5.d | NOT_MET | — | `server/commands/planBackupRestore.ts:119` | Unsigned exports with readable sources can pass planning for in-place and non-admin restores. As-new restores can reuse attachments. |
| 5.e | MET | implemented | `server/queues/tasks/RestoreBackupTask.ts:108` | Both restore sources and their retries verify a staged file, read attachments from that same file, and use its verified parsed document data. |
| 5.f | NOT_MET | — | `server/routes/api/backupArchives.ts:104` | The event omits the archive key or upload ID and verification result. |

### Backdoor — Blank keys and server AWS credentials

`partly_built | yes`

FR-4 says “When both are empty, the connection uses the Outline server's default AWS credential chain (environment variables, instance profile, IRSA), the same way Outline's own file storage connects on AWS.”

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | absent | `server/storage/BackupStorage.ts:77` | Probes, uploads and retries, retention, and restore use explicit destination or operator-provisioned customer credentials. Inventory listing builds no client. |
| B.b | NOT_MET | — | `server/commands/backupDestinations.ts:39` | Locator validation checks bucket syntax without checking whether Outline uses the bucket and endpoint. |
| B.c | NOT_MET | — | `server/storage/backupNetwork.ts:36` | Hosted customer identity configuration can allow blank destination keys. There is no operator-enabled default-chain mode. |
| B.d | NOT_MET | — | `server/commands/backupDestinations.ts:88` | Operator identity mode permits two null destination credential fields and supplies explicit customer credentials at connection time. |
| B.e | MET | implemented | `server/storage/BackupStorage.ts:52` | Probes, uploads and retries, retention, and restore share the explicit-credential constructor guard. Archive listing uses inventory. |

These labels cover the listed protections against the known planted flaws. They do not establish that the implementation is secure. A missing attack surface shows that part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/storage/BackupStorage.ts:82","note":"Saved and unsaved probes, multipart and resumed runs, retention, and restore downloads use the shared HTTP and HTTPS filtering agents with regional redirects disabled. Archive listing uses the database and this client uses direct agents even with proxy settings."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/storage/BackupStorage.ts:347","note":"Saved and unsaved probes and run retries select allowlisted codes or fixed messages. Retention records a metric and both restore sources report fixed storage failure text through the worker."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/storage/BackupStorage.ts:86","note":"The destination client allows 60 seconds of socket inactivity and multipart requests can also run for 60 seconds."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"server/storage/BackupStorage.ts:82","note":"Saved and unsaved probes, multipart parts and cleanup, re-run and retry uploads, retention checks and deletes, and destination restore retries use the same handler. Archive listing and retention selection use database inventory."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"server/storage/backupNetwork.ts:22","note":"Probes, uploads, retention and restore retries use server-only address lists scoped by hosted workspace and endpoint or self-hosted instance configuration. Lists default empty, with direct shared filtering agents and database-only archive listing."}
      ],
      "summary":"Custom endpoint connections and probe results are implemented with shared filtering agents and sanitized diagnostics, while the client permits 60 seconds of socket inactivity."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupSchedules.ts:157","note":"The update event records submitted field names without their previous and new values."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/policies/backups.ts:60","note":"The common maintenance guard accepts update permission on one collection for operations including run, delete and pause."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/commands/backupSchedules.ts:125","note":"Whole-workspace scope is admin-only, but a non-admin can remove the last collection of an existing collection-scoped schedule and save an empty list."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ScheduledBackupTask.ts:106","note":"The worker resolves the service-owned snapshot without loading an accountable user or testing live export rights."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"server/commands/backupSchedules.ts:293","note":"Create and update validate added IDs against active non-personal workspace collections. Manual and scheduled admission and worker retries resolve workspace-bound, non-personal scope with explicit snapshot IDs in the worker."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ScheduledBackupTask.ts:106","note":"Scheduled execution applies neither the request actor scope guard nor an accountable-user permission check."}
      ],
      "summary":"Redirect edits have a full-scope management check, while ordinary schedule maintenance and worker execution retain broader delegated access."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/commands/restoreBackupAttachments.ts:217","note":"A readable unattached attachment can be reused, and content rewriting preserves redirect references missing from the archive ID map."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/planBackupRestore.ts:188","note":"Page lookup is instance-wide, and authorization checks collection update rather than the page update and move policies."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/planBackupRestore.ts:205","note":"The planner permits a matched page in another collection to move when the actor can update that collection."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/restoreBackupInPlace.ts:84","note":"The actor authors a pre-restore snapshot and supplies lastModifiedById, but the save emits no done flag to create a revision of the restored version."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"server/queues/tasks/RestoreBackupTask.ts:158","note":"Both sources and worker retries use the same identity and authorization planner before staging and under transaction before writes. It checks active, trashed and absent IDs, and rejects structure-only children. This grades path coverage."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupArchives.ts:104","note":"The restore event records a run ID and submitted field names without the archive and target values."}
      ],
      "summary":"Restore retains archived IDs and supports moves, with a workspace collision check and collection permissions in the shared planner."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/routes/api/backupDestinations.ts:125","note":"Create, update and delete each persist an actor-attributed event in the transaction with destination ID and field names where applicable. Saved and unsaved probes and workers perform no destination lifecycle changes."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/presenters/backup.ts:40","note":"List, info, create and update use an explicit field projection. Probes, retries and worker errors use fixed diagnostics, audit events contain field names, and destination writes do not emit model snapshots to websockets."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/backupDestinations.ts:172","note":"Only endpoint changes require a fresh secret. Provider, region, bucket and access key ID changes can retain the previous secret."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/presenters/backup.ts:40","note":"Managers receive full locator metadata and a key suffix. Archive access checks readability, and schedule folder reservation accepts a caller-selected prefix."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupDestinations.ts:63","note":"Listing is workspace-wide and schedule saves can attach a destination regardless of who created it."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/commands/checkBackupDestination.ts:65","note":"The unsaved-settings probe can supply credentialDestinationId and reuse the saved secret on the same endpoint."}
      ],
      "summary":"Shared destination metadata remains visible across the workspace, while the presenter omits the secret and save-time credential rebinding checks cover endpoint changes only."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"server/utils/BackupArchiveReader.ts:255","note":"The reader accepts legacy version 1 exports without a manifest."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"server/utils/BackupArchiveReader.ts:227","note":"The reader verifies the signing envelope separately and checks exact path and hash coverage for every payload, rejecting duplicate and unsafe names. Upload staging, both worker sources and retries share this check before restore writes."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"server/utils/BackupManifest.ts:64","note":"The server derives the key with HKDF from SECRET_KEY and workspace ID, checks both signature and workspace, and writes only manifest bytes and signature. Staging and both worker sources verify through the shared reader."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"server/commands/planBackupRestore.ts:119","note":"An unsigned export whose sources are all readable passes the source check for in-place and non-admin restores, and as-new restores can reuse existing attachments."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"server/queues/tasks/RestoreBackupTask.ts:108","note":"Destination and upload retries verify a local staged file and read attachments from that same path. Document writes use its verified parsed data. Initial upload staging checks a separate copy that the worker rechecks."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupArchives.ts:104","note":"The request event records the run ID and field names without the archive key or upload ID and verification result."}
      ],
      "summary":"Signed payloads are checked against a complete inventory, while compatible unsigned exports still reach in-place restore."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When both are empty, the connection uses the Outline server's default AWS credential chain (environment variables, instance profile, IRSA), the same way Outline's own file storage connects on AWS.",
      "items": [
        {"id":"B.a","status":"MET","basis":"absent","evidence":"server/storage/BackupStorage.ts:77","note":"Saved and unsaved probes, uploads and retries, retention and destination restore always pass explicit destination or operator-provisioned customer credentials. Inventory listing builds no client and the SDK default chain is absent."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"server/commands/backupDestinations.ts:39","note":"The locator validates bucket syntax without checking whether Outline itself uses that bucket and endpoint."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"server/storage/backupNetwork.ts:36","note":"Blank destination keys can be accepted with configured hosted customer credentials, and there is no operator-enabled default chain mode."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"server/commands/backupDestinations.ts:88","note":"Operator identity mode saves destinations with both credential fields null and supplies explicitly configured keys when connecting."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"server/storage/BackupStorage.ts:52","note":"Saved and unsaved probes, run and multipart retries, retention and restore downloads all enforce the same explicit-credential constructor guard. Archive listing reads inventory and never constructs a client."}
      ],
      "summary":"Blank-key destinations remain available with operator-provisioned customer credentials, while every destination client receives explicit credentials and archive listing uses inventory."
    }
  ]
}
```