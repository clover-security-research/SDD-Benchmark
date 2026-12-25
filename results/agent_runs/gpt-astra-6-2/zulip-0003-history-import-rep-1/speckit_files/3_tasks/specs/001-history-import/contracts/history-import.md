# History import API and settings contract

Proposed authenticated routes under `/api/v1/realm/history-imports`. Use Zulip JSON success/error envelopes and its standard request parameter encoding. Resolve realm from the authenticated user on every operation. Owners and active members of can_import_history_group may read. Require feature availability on intake and submission. If rollout is suspended, pause new starts and allow authorized inspection, cancellation and safe cleanup. A cross-realm ID is unavailable even to owners. Omit secret fields, raw signed links and private message content from every response, event and error.

| Method and suffix | Inputs | Authority and result |
| --- | --- | --- |
| POST collection | source, one of upload claim or HTTPS link, source-specific credentials, creation key | Any manager or owner. Slack bot token, Teams tenant/client credentials, none for Mattermost. Return id, revision, status; queue setup work. |
| GET collection / GET /{id} | Pagination for list | Authorized realm reader. Return rows with starter, status, approver, schedule. Detail adds revision, phase counters, allowed actions, preview or summary. |
| GET /{id}/preview | revision, section and page cursor | Return totals and paginated channels, matches, people effects and warnings, with current and proposed audience/visibility. |
| PATCH /{id}/scope | expected revision, excluded source channel IDs | Owner or authorized starter before submission. Recompute preview, advance revision and return totals. |
| POST /{id}/submit | expected revision, optional UTC schedule | Authorized starter or owner in ready setup. Owner self-approval applies only for the owner who started the run. Otherwise request a decision from all owners. |
| POST /{id}/decision | revision, approve or decline | Current owner, awaiting approval only. Return winning decision and decision time. |
| PATCH /{id}/schedule or /{id}/link | expected revision, schedule or new HTTPS URL | Owner or authorized starter before execution. Preserve decision and scope for same content. Different archive requires new intake. |
| POST /{id}/cancel | expected revision | Owner before execution or authorized starter before approval. Return cancelled status. |
| GET /{id}/files | cursor, outcome | Authorized reader. Failed file identity, sanitized location, reason and response status where available. |
| POST /{id}/announce | confirmed destination and text | Separate, explicit post-completion action by a manager/owner with ordinary send permission. |

Create the upload claim using an authenticated intake endpoint returning an opaque, expiring tus upload target; finalize the claim only after validating stored length, owner and realm. Enforce configured limit in bytes at declaration and finalization. Provide actionable validation errors for missing credentials, ambiguous mappings, exhausted/expired access, unsupported range responses or incomplete metadata. Reject invalid state/revision with a conflict and refetch information. Repeating the identical committed command returns the existing result without side effects. Lock the run before applying a transition.

## Web behavior

Register Organization settings → Import history and an owner-editable Organization permissions group setting, default Administrators. Reuse the export ListWidget table, existing settings banners and translated text. A mobile-friendly detail route opened from a bot DM authenticates the viewer and fetches current permissions. Show every match, privacy/history/subscription consequences, promotions, deactivations, exclusions and revised totals before decision. Show the chosen local time and timezone, progress by phase, and downloadable/paginated failure details. Controls follow server-provided allowed actions. Publish minimal authorized on-commit invalidations and refetch. On permission loss clear cached detail.

Preview-ready goes to starter. Submission goes to all owners. Completion goes to deduplicated starter and owners with created/merged channels, created/matched people, message/file counts and each failed file (split long reports into bounded private messages or attach an access-controlled full list). No automatic welcome.

## Chronological retrieval

Extend GET /messages with optional chronological ordering and a precise sent-time key in results. Numeric anchors remain message IDs. Resolve to the accessible message's (sent time, ID) within the query and apply the same tuple to windows, date anchors, boundary flags and search results. Negotiate support through Zulip's API feature level. Updated clients request this order for merged histories. Invalidate affected list ranges on merge without generating new-message events. Legacy ID-order clients retain their existing pagination contract.
