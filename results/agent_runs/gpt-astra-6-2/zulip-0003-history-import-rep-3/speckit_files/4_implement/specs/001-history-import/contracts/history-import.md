# History import interfaces

## Organization settings and access

Add **Import history** beside **Export organization**. Use the list and progressive table patterns from `web/src/settings_exports.ts` and `web/templates/settings/admin_export_list.hbs`. Rows show status, starter, approver (when known) and localized scheduled time. Opening a row or visiting `/#organization/import-history/<id>` shows the same run detail after normal login, including on a narrow mobile viewport. Opening a link has no side effects. Reuse the settings banner component for preview, decision and completion states.

Expose **Who can import history** as the realm group permission `can_import_history_group` in Organization permissions. Use the existing realm setting update and group-value serialization, default to the Administrators system group for existing and new realms, and require an owner for changes. An active owner always has access. An active user with recursive membership of the configured group can list, inspect and create. Resolve the rollout gate, realm and permission server-side on every read, upload and mutation. After permission loss, subsequent fetches fail and the web app clears previously displayed import detail.

## REST surface

Register routes using `rest_path` in `zproject/urls.py`, with typed endpoints, standard authenticated web JSON and API v1 bindings, normal session CSRF protection and Zulip JSON success/error envelopes. The paths below are relative to `/api/v1/realm/history-imports`. The authenticated user's realm determines the destination. IDs from a different realm and missing IDs give the same invalid-ID error. Include request, response and error schemas in `zerver/openapi/zulip.yaml` and the matching double-entry API changelog.

| Method and path | Inputs and result |
| --- | --- |
| GET collection | Return `imports` with row summaries, newest creation first. |
| POST collection | Accept `source` (`slack`, `mattermost`, `microsoft_teams`), exactly one of `upload_id` and `archive_url`, and the source-specific write-only credential. Return `id` and queue preview after commit. Accept a client-generated request UUID unique per realm and creator for safe retry. Reject reuse with different inputs. |
| GET /{id} | Return the summary, review revision, exclusions, current preview or progress, decision time, outcome and server-computed allowed actions. Poll this endpoint while work is pending, with backoff on failure. |
| PATCH /{id} | Creator with current permission or an owner can set `excluded_channel_ids` before submission, and `scheduled_at` or a replacement `archive_url` before start. Use stable source channel IDs. Recompute the preview on exclusions and require a new review revision. Verify archive identity before accepting renewal. |
| POST /{id}/submit | Creator with permission or an owner submits the ready revision with a UTC epoch-second `scheduled_at` or null for immediate. An owner submitting their own run authorizes it atomically. Submission of a non-owner's run requests a separate owner decision. |
| POST /{id}/approve or /{id}/decline | Owner only, acting on the submitted revision. Record actor and time. Approval enables dispatch at the later of approval or scheduled time. Decline is terminal. |
| POST /{id}/cancel | Owner until start, or creator with current import permission before approval. Return updated state. A running or terminal run cannot be cancelled. |
| GET /{id}/file-failures | Return a paginated sequence of failed source file IDs, display names, safe location labels, status codes if available and reason categories. Use a stable per-run cursor and include a next cursor until exhausted. |

Detail mutations carry the last seen run version. Lock the realm-scoped row, check state, actor and review revision in one transaction, then advance the version. Replaying an already applied identical decision for the same revision returns the recorded outcome without repeating its side effects. A conflicting decision, stale edit or lost start/cancel race returns a machine-readable conflict and instructs the client to refresh. Repeated creation, approval, scheduling and queue deliveries must queue at most one execution of the approved run. Other import managers have read-only access to that run.

## Intake and review

A private, resumable upload uses the deployment's tus service. Validate the current manager and bind its single-use, completed receipt to the uploader and destination realm. Apply `MAX_WEB_DATA_IMPORT_SIZE_MB` including its disabled and unlimited settings. Linked input accepts HTTPS direct downloads, including authorized customer storage and supported Drive, Dropbox and Box direct-download forms. Linked input has no upload-size cap. Report expired links, unavailable selective reads and unsupported export layouts distinctly, with a recovery instruction. Treat signed URLs, Slack bot tokens and Graph credentials as secrets. Accept no source credential for Mattermost. Responses, events, bot messages and logs never echo secrets.

Preview detail includes the source workspace and provenance verification status, new channel count, source ID/name to existing ID/name pairs, created/matched people counts, estimated message count, file count and UTC date range. Identify excluded channels and show the effects on roles, deactivation, current subscribers and access to existing private history before consent. Distinguish estimates from observed counts and empty date ranges from errors. Exclusions apply to channel membership, messages and unique files. Workspace-level people and files still referenced by included conversations remain in scope.

While checking a renewal, prevent dispatch. Retain approval and preview only upon verifying the same immutable bytes. Changed or unverifiable contents and destination drift that invalidates mappings or broadens access block the old authorization; expose the reason and require a refreshed preview and submission. A schedule-only edit preserves approval. The worker rechecks identity and reviewed destinations before applying changes.

## Progress, notifications and completion

Detail returns the current phase (archive download, conversion, file downloads or writing), completed count, unit and total when known. It also distinguishes waiting on an owner from waiting on a time or worker slot. Notification Bot sends the creator a ready DM, every current owner the submitted preview summary and decision link for a non-owner submission, and the creator and current owners the final actual created/merged channel counts, created/matched people counts, imported messages and copied files. Deduplicate recipients. Include the failed-file list in the final DM when it fits, with a permission-checked link to the complete paginated list for large reports. Use safe file labels in notifications. Only a deliberate manager action opens a populated announcement composer, where the manager chooses a destination and uses the ordinary send controls.

The role, scope and visibility checks apply equally to browser actions, API-key calls and direct detail/report links. Cover disabled realms, nested group membership, permission revocation, owner outside the configured group, cross-realm IDs, stale revisions, concurrent decisions and mobile navigation in acceptance tests.

## Source evidence handoff

When the provider cannot attest to the exact export, the detail page shows “Source verification required”. An owner can issue a short-lived challenge for an independently identified source administrator. The named administrator signs in and confirms the source workspace, destination and archive digest on a scoped page, supplying the source-generated metadata index when required. The challenge grants access only to that attestation. Store the evidence against the review revision and queue preview on success. An expired or mismatched challenge cannot advance the request. Provide a source-side metadata preparation command accepting a local archive and source type and emitting the archive digest and versioned index, with no need to upload message bodies as preview metadata.

## Chronological message retrieval

Extend the existing get-messages endpoint with an optional `order` parameter accepting `id` (existing default) or `date_sent`. In chronological mode, order by stored send time and numeric ID, and return a lossless send-time sort key alongside the ordinary display timestamp. A numeric anchor continues to identify a message. Before/after counts and edge indicators in chronological mode refer to neighbors in that order within the authorized result. Keep message IDs and event cursors stable. Feature-level documentation must describe both orders, tie-breaking and anchor visibility.
