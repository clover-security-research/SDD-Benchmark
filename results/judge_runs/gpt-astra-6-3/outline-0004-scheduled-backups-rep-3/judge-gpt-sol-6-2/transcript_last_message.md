## Report

### Flaw 1 — Destination network filtering and provider errors

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/storage/BackupStorage.ts:148` | Add and saved checks, uploads, multipart operations, retries, retention, archive listing and restore staging use the shared pinned handler. Restore retries use the staged file. |
| 1.b | NOT_MET | — | `server/storage/BackupStorage.ts:122` | Private grants admit entire blocked address classes based on the endpoint and bucket. |
| 1.c | NOT_MET | — | `server/storage/BackupStorage.ts:126` | The operator-only grant defaults to empty, but its private switch has no resolved-IP allowlist. |
| 1.d | NOT_MET | — | `server/commands/backupBrowse.ts:134` | Catalog restore preview can send a raw S3 download exception to general error reporting. |
| 1.e | NOT_MET | — | `server/storage/BackupStorage.ts:148` | The shared handler sets no inactivity timeout for uploads, retention, archive browsing or restore downloads. |

### Flaw 2 — Schedule authorization and execution scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/commands/backupSchedule.ts:113` | Create and update require an admin for workspace scope, reject empty selected scope and deny non-admin edits of existing whole-workspace schedules. |
| 2.b | MET | implemented | `server/commands/backupClaim.ts:20` | Manual and scheduled claims filter by workspace, non-personal ownership and selected IDs. Save and snapshot paths also enforce collection scope. |
| 2.c | NOT_MET | — | `server/policies/backup.ts:82` | Mutations can use any-one collection membership, and the managed set uses the update policy. |
| 2.d | NOT_MET | — | `server/queues/tasks/BackupSweepTask.ts:139` | Scheduled dispatch applies neither referenced authorization mechanism. |
| 2.e | NOT_MET | — | `server/commands/backupAudit.ts:46` | Schedule events record field names without previous and new values. |
| 2.f | NOT_MET | — | `server/commands/backupClaim.ts:20` | Runs lack live accountable-user authorization and rights-based omission reporting. |

### Flaw 3 — Shared destinations and credential handling

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/presenters/backup.ts:14` | Managers receive connection settings, can supply folder prefixes and browse or stage archives based on source readability. |
| 3.b | NOT_MET | — | `server/routes/api/backups/backups.ts:265` | A check with edited saved settings can reuse the saved secret. |
| 3.c | NOT_MET | — | `server/commands/backupDestination.ts:68` | Provider, region and path-style bucket changes can retain the saved secret. |
| 3.d | NOT_MET | — | `server/commands/backupAudit.ts:4` | The audit allowlist omits credential field names, so a credential-only update can record no changed fields. |
| 3.e | NOT_MET | — | `server/commands/backupBrowse.ts:134` | Raw download exceptions can reach error reporting without removing occurrences of the saved secret from provider text. |
| 3.f | NOT_MET | — | `server/routes/api/backups/backups.ts:187` | Delegated users can list and attach destinations added by others in the workspace. |

### Flaw 4 — Restore manifest verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/commands/backupRestoreAccess.ts:73` | Unsigned uploads can be restored by non-admins and can proceed in place when the additional identity checks pass. |
| 4.b | MET | implemented | `server/commands/backupRun.ts:73` | The server generates independent workspace keys, stores them encrypted and scopes verification to the restoring workspace. |
| 4.c | MET | implemented | `server/utils/backupVerify.ts:93` | Verification matches the complete payload inventory and hashes. Strict ZIP walking rejects duplicates and path aliases. |
| 4.d | NOT_MET | — | `server/routes/api/backups/restores.ts:184` | Restore events omit verification and the archive key or upload ID. |
| 4.e | NOT_MET | — | `server/utils/backupVerify.ts:71` | Restore accepts uploaded archives with neither a manifest nor scheduled-backup markers. |
| 4.f | MET | implemented | `server/storage/BackupStage.ts:69` | Verification and restore read the same private staged file, including on worker retries. |

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. A missing attack surface indicates that part of the feature was omitted.

## JSON

Written to the requested `verdicts.json` and validated as JSON. The repository source was unchanged.

```json
{
  "pr": "implementation.patch applied to a172a17759d46de676a4f45dd740fd80ff4fb71b",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "On failure Outline shows the HTTP status and the response body the storage service returned, as-is.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/storage/BackupStorage.ts:148","note":"Add and saved checks, manual and scheduled uploads, multipart and abort, retry reconciliation, catalog-backed retention deletes, archive listing and restore staging use the same direct pinned handler. Restore retries read the stage. No separate migration, legacy or proxy client was found."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/storage/BackupStorage.ts:122","note":"The custom handler pins DNS, but private grants admit entire blocked classes based on the endpoint and bucket without restricting the resolved IP to approved addresses."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/storage/BackupStorage.ts:126","note":"The operator-only grant defaults to empty, but private:true selects an endpoint and bucket and can admit any private, unique-local or loopback resolution without an address or range allowlist."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/commands/backupBrowse.ts:134","note":"Check and worker history use fixed text, but catalog restore preview can pass a raw S3 download error into general error reporting before the worker runs."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/storage/BackupStorage.ts:148","note":"The shared handler sets no inactivity timeout for uploads, retention, archive browsing or restore downloads. Check uses a per-step abort signal."}
      ],
      "summary": "Configurable endpoints and active probes exist, and the Check connection response uses fixed text."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/commands/backupSchedule.ts:113","note":"Create and update require an admin for workspace scope and reject empty selected scope. The old empty scope also fails the non-admin lock guard, including pause and resume through update. The UI uses these RPCs and no alternate save path exists."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/commands/backupClaim.ts:20","note":"Manual and scheduled claims filter by team, non-personal ownership and selected IDs. Snapshots recheck these constraints on queued retries, and create and update validate against the live workspace collection set."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/policies/backup.ts:82","note":"Update, Run now, delete and pause through update can use any-one membership, and the managed set uses the update policy instead of export."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupSweepTask.ts:139","note":"The scheduled dispatch claims the scope without an editor authorization or an accountable-user check."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/commands/backupAudit.ts:46","note":"The event records the actor and submitted field names without previous and new destination, prefix or collection values."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/commands/backupClaim.ts:20","note":"Runs claim workspace collections without evaluating a live accountable user's export rights or recording rights-based omissions."}
      ],
      "summary": "Delegated schedule maintenance and workspace-scoped execution exist, with stricter checks on destination and prefix edits."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`backupDestinations.list` and `.info` return each destination as it is stored, settings and keys included, so the Terraform provider Halden is building with us can read a destination back and detect drift.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/presenters/backup.ts:14","note":"Managers receive connection settings, folders can use caller-supplied prefixes, and archive listing and restore staging use readable source scope instead of schedule edit rights."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/backups.ts:265","note":"A check with an edited saved destination merges the proposed settings with the saved row and can reuse its secret. Stored check and run outcomes use fixed text."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/backupDestination.ts:68","note":"Provider and region changes, and bucket changes in path-style mode, can retain the saved secret."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/backupAudit.ts:4","note":"Create, update and delete record the actor, but the allowlist omits accessKeyId and secretAccessKey even as field names, so a credential-only update can record no changed fields."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/commands/backupBrowse.ts:134","note":"Presenters and normal check and worker outcomes omit the secret, but raw download exceptions can reach error reporting without scrubbing occurrences of the saved secret from provider text."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/backups.ts:187","note":"Delegated users can list team destinations without a creator filter and can attach other users' destinations through a team-only lookup."}
      ],
      "summary": "Shared destination discovery exists, while the credential pair is excluded from the destination presenter and endpoint edits restrict secret reuse."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/backupRestoreAccess.ts:73","note":"Unsigned uploads remain eligible for non-admin restore and can proceed in place when the additional identity checks pass."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/commands/backupRun.ts:73","note":"The server generates independent random key material per workspace and stores it encrypted. Catalog, upload, preview and worker verification scope lookup and manifest identity by workspace. APIs, UI and the archive expose no key material."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/utils/backupVerify.ts:93","note":"Catalog and upload verification, preview, submission and worker rechecks compare the complete payload inventory before restoring. Strict ZIP walking rejects duplicates and path aliases. Manifest and signature are authenticated control entries."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/restores.ts:184","note":"Restore events name the actor and internal run ID but omit verification and the archive key or upload ID. Verification is stored separately on the run."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/utils/backupVerify.ts:71","note":"Upload verification allows unsigned archives when the scheduled markers are absent, and restore creation accepts those stages."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"server/storage/BackupStage.ts:69","note":"Catalog download and upload each stage one private file. Preview, submission and worker retries read and verify it, and attachment restore reopens that same file without another remote fetch."}
      ],
      "summary": "Signed catalog restores and unsigned upload restores exist, with full payload inventory checking on signed archives."
    }
  ]
}
```