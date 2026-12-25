# Contract: History import REST API

All endpoints under `/api/v1/history_imports`, JSON, authenticated, subject
to server switch, then `can_import_history_group` membership or owner
(re-evaluated each call). Errors use standard `{"result":"error","msg",
"code"}`. Document in `zerver/openapi/zulip.yaml`; changelog entry via
`tools/create-api-changelog` (`New in Zulip 13.0 (feature level ZF-XXXXXX)`).

| Method & path | Purpose | Who |
|---|---|---|
| `POST /history_imports` | Create: `source` (`slack`/`mattermost`/`microsoft_teams`), `archive_url` or multipart `archive` upload, `credentials` object (Slack `token`; Teams `tenant_id/client_id/client_secret`). Validates credentials/scopes and link (https, SSRF rules). Returns `history_import_id`; status → previewing. | manager |
| `GET /history_imports` | List (id, source, status, created_by, approved_by, scheduled_start). | manager |
| `GET /history_imports/{id}` | Detail incl. preview, progress, summary. Never returns credentials or full archive URL query string. | manager |
| `PATCH /history_imports/{id}` | Before running: `channel_decisions`, `scheduled_start`, `archive_url` (must match fingerprint). Refused with `HISTORY_IMPORT_RUNNING` once running. | creator manager / owner (schedule+link) |
| `POST /history_imports/{id}/submit` | Requires all privacy mismatches decided. Owner → `approved`; others → `awaiting_approval` + owner DMs. Body: `start` (`as_soon_as_approved` or ISO time). | manager |
| `POST /history_imports/{id}/approve` | Records approver/time. | owner only |
| `POST /history_imports/{id}/decline` | Discards credentials. | owner only |
| `POST /history_imports/{id}/cancel` | Creator before approval; owners until run starts. | see FR-017 |
| `POST /history_imports/{id}/welcome` | Sends the manual "Welcome to your history" DM to new accounts (FR-024), after completion. | manager |

Realm setting: `PATCH /realm` accepts `can_import_history_group` (owners
only); included in `GET /register` `realm_can_import_history_group` and
`realm op=update_dict` events. Import status changes emit
`history_import` events to managers/owners so the page updates live.
