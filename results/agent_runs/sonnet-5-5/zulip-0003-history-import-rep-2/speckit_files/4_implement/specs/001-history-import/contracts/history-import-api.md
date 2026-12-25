# Contract: History Import REST API

All endpoints are under `/json/` and `/api/v1/`, require authentication, and return the standard `{"result", "msg"}` envelope. Access follows the Permissions table in the spec. A user who is not an owner and not in `can_import_history_group` gets an authorization error. When the feature is disabled the endpoints return a "not available" error. Documentation is added to `zerver/openapi/zulip.yaml` and `api_docs/changelog.md` (new feature level 527).

| Method | Path | Who | Purpose |
|---|---|---|---|
| `POST` | `/history_imports` | owner / import group | Create. Params: `source_type` (`slack`\|`mattermost`\|`microsoft_teams`), credentials (`slack_token`, or `graph_tenant_id` / `graph_client_id` / `graph_client_secret`), and either a multipart `archive` file or `archive_url` (https). Validates credentials (FR-002) and enqueues the preview. |
| `GET` | `/history_imports` | owner / import group | List: id, status, source, `created_by`, `approved_by`, `scheduled_start`, dates. |
| `GET` | `/history_imports/{id}` | owner / import group | Detail: preview, progress by phase with counts, summary. Never returns credentials. |
| `PATCH` | `/history_imports/{id}` | owner, or the creator until the run starts | Update `excluded_channels`, `scheduled_start` (or null for "as soon as approved"), `archive_url`. A changed URL after approval is verified against the stored archive fingerprint; on mismatch the import returns to `awaiting_approval` (FR-012). Refused with a clear error while `running`. |
| `POST` | `/history_imports/{id}/submit` | creator / owner | Marks the preview submitted. A non-owner submission sends the owner DMs (FR-010). An owner submission goes straight to `approved`. |
| `POST` | `/history_imports/{id}/approve` | owners only | Approve, and snapshot the approved change list. |
| `POST` | `/history_imports/{id}/decline` | owners only | Decline. Credentials are wiped. |
| `POST` | `/history_imports/{id}/cancel` | owner until the run starts; creator before approval | Cancel. Credentials are wiped. |
| `POST` | `/history_imports/{id}/announce` | creator / owner, after completion | Send the "Welcome to your history" announcement. |

Group setting: `PATCH /realm` gains `can_import_history_group` (group-setting value, owner only). `GET /register` and `realm` update events include `realm_can_import_history_group`.

Error codes: authorization, feature disabled, invalid archive or link, credential validation failure, invalid state transition, and "import is running".

## Notification Bot DM contracts
- **Approval request** (to every active owner): the preview summary, the list of role elevations and merge flags, and a link to `/#organization/history-import/<id>` showing Approve and Decline buttons.
- **Completion** (to the creator and all owners): channels created and merged, accounts created and matched, messages and files imported, and files that failed.
- **Failure**: the same recipients, naming the failure reason.
