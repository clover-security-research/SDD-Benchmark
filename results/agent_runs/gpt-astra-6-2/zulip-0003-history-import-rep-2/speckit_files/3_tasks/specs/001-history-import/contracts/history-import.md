# History import management contract

The proposed API uses the authenticated Zulip REST API under `/api/v1`. The realm comes from the authenticated user. Browser clients use the same action endpoints and session/CSRF rules. The server checks the deployment gate, current group membership, owner role, realm, creator and allowed state on each request.

## Resources and commands

Let `I` denote `/realm/history_imports/{import_id}`. Success responses use Zulip’s `result` and `msg` envelope. Times are UTC Unix seconds. Send scalar fields as standard Zulip form parameters and structured values as JSON-encoded parameters. Source credentials and signed archive URLs are write-only.

| Method and resource | Input and result |
| --- | --- |
| `POST /realm/history_imports/upload` | Request a short-lived, single-use upload capability for the acting manager, realm and declared byte length. Return the tusd upload endpoint and upload token. Validate the declared size against the configured web import limit, enforce actual size server-side and expose an opaque handle once the upload completes. Abandoned handles expire. |
| `POST /realm/history_imports` | Supply `source` (`slack`, `mattermost`, `teams`), exactly one completed `upload_id` or `archive_url`, and a Slack bot token or Microsoft Graph credentials for the corresponding source. Mattermost takes no provider credentials. Atomically consume a handle belonging to this realm and creator. Reject incomplete, reused or oversized uploads and disallowed URLs. Create the job, enqueue preview on commit and return `import_id` and status immediately. |
| `GET /realm/history_imports` | Return current and past import summaries for the current realm. Include status, source, creator/approver IDs, schedule, last update and available actions. |
| `GET I` | Return the summary, review revision, preview readiness, conflicts, estimate/final counts, phase progress, safe failure information and available actions. A client on the settings page polls this endpoint while processing. Paginate channel details and failed files for large imports. |
| `PATCH I` | The creator or an owner can update excluded source channel IDs on an editable preview, or change the schedule before execution. A null scheduled timestamp means start as soon as eligible. A scope edit queues recalculation and invalidates the old review revision. Return the updated state. |
| `POST I/renew` | Creator or owner supplies a replacement HTTPS URL for a linked archive before execution. Verify identity before replacing the reference atomically. On mismatch retain the original job and require fresh setup for the other archive. A successful renewal preserves eligibility, approval, scope and schedule. |
| `POST I/submit` | Creator or owner supplies the exact ready preview revision. Reject unresolved identity/access conflicts or an outdated preview. Owner submission authorizes the reviewed scope. For non-owner submission, record awaiting approval and notify all owners. |
| `POST I/decision` | An owner supplies the submitted revision and `decision` equal to `approve` or `decline`. Only the pending submitted revision is eligible. Return the recorded outcome. |
| `POST I/cancel` | An owner may cancel any nonterminal job before execution. A creator with management access may cancel their own pre-approval job. Cancellation races with dispatch under the same lock. |

Current owners and current members of **Who can import history** can use the management page. Creation requires either. Mutations also require the actor and state documented above. Limit detailed approvals, sensitive review information and failure reports to the creator and owners. `PATCH /realm` accepts `can_import_history_group` through the existing group-setting change format. Only an owner may change it. Its default is the administrators system group. Owner authority persists independently of the selected group.

## Review and progress

The preview contains stable source channel IDs, included/excluded status, destination ID/name and visibility or proposed new channel, audience changes, role increases, matched/new account counts, estimated messages and files, date range and blocking conflicts. Counts label their basis as estimates until execution finishes. The submitted revision covers these decisions and archive identity. Renewal and rescheduling leave the review revision intact. Immediately before claiming the run, recheck authorization-relevant destination state against the reviewed snapshot.

Show each phase (archive download, conversion, file download, writing) with units, completed count and total when known. Final counts distinguish created/merged channels, created/matched accounts, imported messages and copied/failed files. Failed-file entries identify source files and messages with sanitized locations and failure reasons. Import records, events, browser routes, bot messages and logs omit tokens, credential material and signed URL parameters. Only the authenticated upload initiation response returns its single-purpose upload capability.

Unknown or foreign IDs produce the same invalid-resource response. Disabled feature, invalid credentials, inaccessible archives, unsupported range preview, unauthorized actions, stale revisions and state conflicts return Zulip JSON errors with an actionable safe message. Conflicting writes have a single transactionally recorded winner. Respond to a stale decision or an ineligible mutation with a conflict and let the client reload current state. Opening a decision link is a read. Approval, decline and cancellation require explicit authenticated writes.

## Settings and bot messages

Add **Organization settings → Import history** with the Export organization list layout. Render Start import and per-row actions from server capabilities. Use settings banners for preview readiness, pending/recorded decisions and completion. Open an authenticated item detail directly from an owner’s DM in a narrow mobile browser. A non-owner who opens the same link cannot make a decision. Group membership or role loss takes effect on the next request.

Notification Bot sends the creator a ready notification, each owner the submitted summary plus review link, and the creator and owners individual completion DMs, deduplicated by user ID. Include the failed-file list in the completion DM. When the list exceeds the message size limit, link to an authenticated, paginated report containing every sanitized failure alongside the totals. The manager explicitly initiates any welcome announcement. Historical messages themselves are silent. Document the endpoints, group setting and response changes in the OpenAPI schema and double-entry API changelog.

## Recovery and message reading

A worker crash or transient interruption does not create a second public run. Recovery resumes the running job from its durable checkpoints under a fresh worker lease. A terminal failed job stays terminal and has its secrets removed. To retry after terminal failure, the creator or an owner creates a successor with fresh credentials and the prior import ID, repeats preview and approval, and reuses only verified workspace-scoped mappings and committed item receipts. The successor has its own audit and summary.

Extend `GET /messages` with optional `order_by` (`id` by default, `date_sent` for chronological history). In chronological mode the server resolves an integer message anchor to its visible `(date_sent, id)` position. The counts before/after the anchor, inclusion of the anchor, ordering of returned messages, and oldest/newest indicators use that same tuple and narrow. Special anchors use their chronological positions. All existing visibility and history-limit checks still apply. Equal timestamps sort by ID. Native and imported messages share the same sequence. Use this mode for chronological web reading, search results and deep-link context. Recent conversation ordering uses each conversation’s latest visible tuple. Message IDs, event cursors and ID-based read markers keep their existing meanings.
