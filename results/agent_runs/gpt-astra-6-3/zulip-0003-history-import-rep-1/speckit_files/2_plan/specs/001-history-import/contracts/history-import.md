# Proposed web and REST contract

Register authenticated routes in zproject/urls.py under /api/v1/history-imports. Use Zulip form parameters, JSON-encoded collections, standard success/error envelopes and session CSRF or API authentication. Never return secrets. Check realm, current group or ownership and rollout on each action. Deny unauthorized users with 403 and conceal foreign IDs with 404. Use 400 for actionable validation errors and 409 for stale revision/state. Require revision on mutations after creation. Repeating a transition cannot enqueue another run.

| Method and suffix | Input and authority | Success |
| --- | --- | --- |
| GET collection | Any manager or owner, cursor | Paginated rows with id, source, creator, approver, schedule, state and revision |
| POST collection | Manager or owner, source slack/mattermost/microsoft_teams, exactly one upload_id or url, Slack bot token or Graph tenant/client ID and secret as applicable, none for Mattermost | Request ID and setup/previewing state |
| GET /{id} | Any manager or owner | Row, permitted actions, preview, decision, phase counters, outcome and paginated failures |
| PATCH /{id} | Creator or owner, excluded_channel_ids before submission, scheduled_at with offset and IANA time_zone or null, renewed url before running | Revised row and refreshed totals or previewing |
| POST /{id}/submit | Creator or owner, ready preview digest | Awaiting approval, or approved for owner submitting own request |
| POST /{id}/decide | Current owner, pending digest and approve or decline | Recorded actor, timestamp and outcome |
| POST /{id}/cancel | Owner before run or creator before approval | Cancelled |
| POST /{id}/announce | Creator or owner after completion, confirmed destination channel | Ordinary authorized announcement message ID, once |

Use a realm- and uploader-bound single-use tusd upload handle. Validate source credentials and workspace before ready. Expose can_import_history_group through existing realm settings with owner-only writes. For GET /messages add optional chronological ordering with existing anchor IDs, filters and inclusion flags. Advertise support by feature level. Keep default behavior unchanged.

## Browser

Mirror Export organization's table under Organization settings → Import history. Show Start import, all states from the data model, localized schedule with zone, editable exclusions, people counts, dates, estimated messages, files, named matches and explicit role, deactivation, private-history and wider-audience disclosures. Block ambiguous identities and last-owner loss with correction guidance. Poll authorized detail while open and refresh after conflicts. Show preview, decision and completion banners and four phase counts. Distinguish incomplete files from failed runs.

Notification Bot links open a responsive authenticated detail page. GET has no side effects. Send creator readiness, all owners pending summary with Approve / Decline controls on the page, and creator plus current owners completion totals for created/merged channels, created/matched people, messages and files with each missing reference. Deduplicate recipients and split long lists into bounded messages. Strip credentials and query parameters and omit private message bodies. Offer optional “Welcome to your history” with explicit confirmation.
