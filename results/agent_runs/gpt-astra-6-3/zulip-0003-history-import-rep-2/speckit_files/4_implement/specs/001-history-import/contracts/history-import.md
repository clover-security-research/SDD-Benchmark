# Proposed History Import interfaces

Use authenticated Zulip JSON endpoints under `/api/v1/realm/history_imports`, standard form parameters and result/msg envelopes. Scope by authenticated realm. Require current owner or import group membership for every read, upload and action. Return 403 for forbidden roles, 404 for unavailable realm objects and 400 with stable error codes for invalid input, stale revisions or transitions. Never echo credentials. Session writes require CSRF protection.

| Method and suffix | Input and result |
| --- | --- |
| GET collection | Cursor and limit return newest first with next cursor |
| POST collection | source slack, mattermost or microsoft_teams, exactly one single-use upload_id or archive_url, Slack bot_token or Teams Graph tenant_id, client_id and client_secret as applicable. Reject credentials for Mattermost. Return job and queue preview |
| GET /{id} | Job, review, decision, permitted actions, progress and outcome |
| GET /{id}/review | Section channels, people or failures and cursor return paged rows for current revision |
| PATCH /{id} | revision and excluded_channel_ids before submission, scheduled_at until start, or replacement archive_url until start. Verify replacement before swapping. Return updated job |
| POST /{id}/submit | revision, reviewed version and scheduled_at as UTC instant or null for immediate. Require ready conflict-free review |
| POST /{id}/approve or /decline | revision and reviewed version, owner only while awaiting approval |
| POST /{id}/cancel | revision before start, owner only once approved |
| POST /{id}/announce | revision, destination channel and topic after completion. Require ordinary send permission and explicit confirmation. Send Welcome to your history once |

Owner or current creator-manager may mutate unless restricted above. Auto-approve when submitting owner acts, recording their identity. Other managers have read access only. Disable submission and start under rollout gates. Issue upload handles through an authenticated history-specific tusd flow bound to realm and uploader, validating size again at consumption.

Job fields include id, revision, source, state from [model](../data-model.md), initiator and approver IDs, schedule, decision and outcome times, phase, completed and total units (nullable total), sanitized error and ready flag. Review includes created channel count, named merge pairs, exclusions, audience expansions, matched/new people counts, promotions, deactivations, conflicts, estimated messages, file count and first/last date. Outcome includes created/merged channels, created/matched accounts, message and copied file totals and failed file count. Failure rows expose safe file reference and status only.

Use existing realm settings update and registration data for can_import_history_group and rollout availability. Expose optional message fetch order parameter `order_by=sent_time` with existing anchor IDs and precise sent-time sort key in results. Apply access filters before resolving anchors. Keep default responses compatible.

## Browser and archive contracts

Organization settings → Organization permissions → Who can import history uses the group selector. Organization settings → Import history mirrors Export organization with Start import, status, initiator, approver and zoned time. Poll visible jobs and refresh on revision change. Link Notification Bot to `#organization/import-history/{id}` with authenticated desktop/mobile review, explicit Approve and Decline buttons and preview, decision and completion banners. GET never decides.

Optional ZIP member history-index.json version 1 contains source, people and conversation metadata keyed by source IDs, current memberships, privacy, DM participants, message counts, first/last UTC instants and referenced file IDs per conversation. Include no message bodies or credentials. Reject unknown versions, dangling references and mismatched source. Treat the index as untrusted and compare mappings and actual scope before writing.
