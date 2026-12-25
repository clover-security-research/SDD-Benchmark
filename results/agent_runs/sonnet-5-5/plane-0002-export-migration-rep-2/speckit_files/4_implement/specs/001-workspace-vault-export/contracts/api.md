# HTTP Contract (`/api/workspaces/<slug>/vault/...`)

All endpoints: session auth, feature flag on (else 404), responses never contain download URLs,
storage keys or credentials. Errors: `{"error": "<message>", "code": "<slug>"}`.

| Method & path | Who | Purpose |
|---|---|---|
| `POST exports/` | workspace admin | Start manual export. `201` job; `409 export_in_progress` if one is active |
| `GET exports/` | admin or download-grant holder | List jobs (paginated) |
| `GET exports/<id>/` | admin or grant holder | Status: `id,status,progress,size_bytes,created_at,finished_at,error_code` |
| `POST exports/<id>/cancel/` | admin | Cancel queued/running job |
| `POST exports/<id>/download/` | admin or grant holder (re-checked each call) | `200 {"download_url","expires_in"}` (≤600 s), generated now; audited. Others: `403`, audited |
| `GET/POST/DELETE download-grants/` | admin | Manage who may download |
| `GET/POST backups/`, `GET/PATCH/DELETE backups/<id>/` | admin | Schedules (`name,cron,timezone,retention_days,destination_id,is_paused`) |
| `POST backups/<id>/pause/` `resume/` | admin | |
| `GET backups/<id>/runs/` | admin | Run history |
| `GET/POST destinations/`, `PATCH/DELETE destinations/<id>/` | admin | Credentials write-only; reads return `credential_hint` only. `400 destination_blocked` when guard refuses |
| `POST destinations/<id>/test/` | admin | Guarded connectivity check |
| `POST imports/` | admin of **target** | Body: `mode` (`clone`\|`migrate`), `source` (`upload_id`\|`export_job_id`), `allow_archive_helpers`. Authorization precedes any read. Clone ignores target slug and creates a new workspace via `POST /api/vault/clone/` |
| `POST /api/vault/clone/` | authenticated, admin of source | Creates new workspace owned by caller |
| `POST imports/from-url/` | admin of target | Body `{"url"}`; https only, guarded, throttled (`429`) |
| `GET imports/<id>/` | initiator/admin | Status, validation + conflict reports, `rolled_back/partial` |
| `POST imports/<id>/retry/` | initiator/admin | Idempotent retry |
| `GET/POST key/` | admin | Key status (version, provider) and rotation; never returns key material |
| `POST imports/uploads/` | admin | Create an upload slot for an archive to import |
| `GET/POST/DELETE key/recovery/` | admin | Opt-in recovery arrangement (audited) |
| `GET audit/` | admin | Audit records (scrubbed) |

Webhook event `export.completed`: `{event, workspace_id, job_id, status, size_bytes, finished_at}` only.
