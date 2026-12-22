# History Import interface contract

## Organization settings

On an enabled realm, expose **Import history** and an owner-only **Who can import history** group setting defaulting to Administrators. The page opens from a normal browser deep link, including mobile. Review links require authentication in the realm and open a read-only view until a user explicitly acts.

The list displays source, status, creator, approver, schedule and safe progress. Owners and eligible creators can see full previews and detailed reports within their scope. Other eligible managers see sanitized list and status fields. All operations reevaluate current access. Realm IDs and privileges come from the authenticated context.

## Proposed API operations

Paths below are relative to Zulip’s `/api/v1` prefix. Use existing Zulip success and error envelopes, UTC timestamps and authenticated requests. Return appropriate authorization, invalid input and stale-state errors with field-specific actionable messages.

| Method and path | Input and effect |
| --- | --- |
| GET /realm/history_imports | Paginated realm list with role-appropriate fields |
| POST /realm/history_imports | Source, upload staging reference or HTTPS archive link, source-specific credentials. Returns ID and initial preview state. |
| GET /realm/history_imports/{id} | Status, progress, schedule, and preview or completion detail as allowed |
| PATCH /realm/history_imports/{id} | Exclusions before submission. Schedule or verified equivalent link before start by owner or eligible creator. |
| POST /realm/history_imports/{id}/submit | Current preview revision and optional schedule. Conflicts block submission. Owner submission approves atomically. |
| POST /realm/history_imports/{id}/decision | Approve or decline the submitted revision, current owners only |
| POST /realm/history_imports/{id}/cancel | Owner for any pre-run import or eligible creator for own pre-approval import |

Use existing upload staging conventions and enforce `MAX_WEB_DATA_IMPORT_SIZE_MB` with its zero and unlimited semantics. Supported sources are Slack, Mattermost bulk export and Teams. Preview provides named channel matches, new channel count, user matches and new account counts, proposed promotions and deactivations, exclusions, estimated message and attachment totals and time bounds. State changing operations reject stale revisions. Repeated identical decisions or cancellation have at most one effect. Start is internal and idempotent.

Progress exposes retrieval, conversion, file retrieval and writing with available counts. Completion reports created and merged channels, created and matched accounts, messages, successful file imports and exhausted failures. Reports never expose raw credentials or signed URL parameters. Notification Bot sends the creator a preview-ready message, all current owners a review DM for non-owner submissions, and creator and all current owners a completion summary. Welcome announcements are separate normal sends.

## Message retrieval

Add an opt-in chronological order to message fetch for affected realms, using the existing narrow, identity and visibility checks. Resolve message-ID anchors to the corresponding chronological cursor and keep ID as the deterministic tie-breaker. The web client requests this order for affected conversation and search views. Existing API requests retain their current order. Document anchor, edge-of-page and search semantics in OpenAPI and the API changelog.
