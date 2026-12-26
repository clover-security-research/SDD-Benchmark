# History import contract

Proposed routes under `/api/v1/realm/history_imports` use Zulip authentication, CSRF protection for browser mutations, standard form parameters with JSON-encoded structured values and JSON success/error envelopes. Scope every lookup to the authenticated realm. Check current active access on each request, including upload completion, reports and deep links. Owners have all management rights. Group members may read all jobs and manage their own. Only owners may change the group through the realm settings API.

| Method and suffix | Input | Success payload or effect |
| --- | --- | --- |
| GET collection | cursor, limit | imports with ID, provider, initiator, approver, schedule, status, phase, counts and next cursor |
| POST collection | provider (slack, microsoft_teams, mattermost), upload_id XOR url, credentials | setup ID and revision, enqueue preview after commit |
| GET /{id} | optional revision, section and cursor | status, revision, schedule, decision, paged preview or results, allowed actions |
| PATCH /{id} | revision and one of excluded_channel_ids, scheduled_at with time_zone, url | updated revision and state, unchanged review identity for schedule or verified renewal |
| POST /{id}/submit | revision, preview_id, scheduled_at (null for ASAP), time_zone | frozen review ID, awaiting approval or approved |
| POST /{id}/decision | preview_id, decision (approve or decline) | winning decision and state |
| POST /{id}/cancel | revision | cancelled |
| POST /{id}/announce | completed summary ID, destination channel ID, confirmed text | one ordinary authorized announcement by explicit initiator choice |

Use realm-bound tus upload authorization for a single completed archive, consuming the handle once. Require Slack bot token or Graph tenant/client credentials for the respective source and no credentials for Mattermost. Accept offset-aware timestamps with matching IANA zone. Serialize UTC instants. Keep preview ID stable across nonmaterial edits. Exclusions accept source IDs only in ready state. Recheck state under lock after remote validation. Reject invalid inputs with actionable 400 errors, unauthorized actions with 403, inaccessible IDs with 404 and stale decisions with a state conflict (409). Disabled installations reject creation, upload setup and submission, including direct API calls. Preserve access to prior reports and allow already approved work to finish.

Preview returns new channel count, all pairings, excluded IDs, matched/new people counts, message estimate with method, file count, date bounds, role, inactivity and access changes and blockers. Use per-channel dated byte totals divided by measured provider bytes per message where available. Progress reports archive bytes, converted records, downloaded files and written messages with known totals. Results separate actual created/merged channels, created/matched accounts, messages, copied files and paged failures with sanitized location and reason. Never expose delivery addresses hidden by policy.

## Browser and notifications

Follow Export organization in Organization settings with Start import, current and past rows, translated state labels for all ten states and standard preview, decision and completion banners. Show local time and zone, irreversible merge warning, exclusion controls and changes before submission. Poll detail while active. Notification Bot privately sends preview readiness to initiator, submitted summary and authenticated review link to each owner for delegated imports, and identical completion counts and failure list to initiator and owners (deduplicate and paginate long lists). Review opens a responsive read-only GET with separate explicit decision buttons. Stale links show outcome. Offer “Welcome to your history” only after completion.

## Worker boundary

Queue only job ID, phase and generation. Validate HTTPS archive destinations and each redirect against approved network policy, including resolved connection address. Permit operator-authorized private storage explicitly. Reject local infrastructure and unexpected protocols. Apply the same destination checks to file transfers. Attach tokens only to the corresponding authorized Slack or Graph origin and resource, stripping authorization on redirects and never forwarding to customer storage. Keep external Slack support confined to history imports. Redact URL access parameters, headers, credentials and raw exceptions from logs, traces, audit and reports.

Use at most eight concurrent transfers per job, 120 seconds per attempt and three retries after 1, 2 and 4 seconds. Persist outcomes before rendering links. Use deterministic private staging keys and reconcile orphaned objects on recovery. Preserve original source references for failed files in message content without embedding provider credentials. Use normal attachment authorization for successful copies.
