# Policy acknowledgement interfaces

## Workspace RPC

Proposed actions use authenticated POST under `/api/policyAcknowledgements.<action>`, Zod body validation, canonical UUIDs in output, Outline's `{ data }` envelope and standard error middleware. List endpoints return `pagination` alongside `data` and accept `offset` and `limit` (default 25, maximum 100). Calendar dates use YYYY-MM-DD in the workspace timezone (UTC fallback). Instants use ISO 8601 with an offset. Load slug-accepting document inputs through the existing resolver, then use the loaded UUID everywhere. Derive actor, workspace, recording time, IP and user agent from request context.

| Action | Input | Authorized result and effects |
|---|---|---|
| preview | root document, people IDs, group IDs, Everyone flag, include descendants | Eligible editor/admin sees distinct headcount, covered chapters, missing view shares by chapter and blockers. Paginate share detail. Preview has no side effects. |
| create | preview selections, optional message, typed-name flag, due date (default today + 14 days), accepted share preview | Revalidate published non-template, unarchived scope, exact audience, 1–10,000 limit, grant authority for every missing share and single open root. If the necessary grants differ from the accepted preview, return a refreshed preview for review. On success return request and first round. |
| update | request ID, expected round and request version, changed audience, message or due date and accepted share preview when needed | Current authorized editor or workspace admin. Recalculate source union and shares. Preserve all evidence. Reject stale writes with conflict. |
| list | pagination | Current actor’s outstanding open requests only, including overdue requests, ordered by deadline with stable ID tie-breaker. Each entry includes personal pack progress and next outstanding accessible chapter. |
| info | document ID and optional request/round ID | Current reader sees requester, deadline, message, aggregate completed/active, own chapter status, confirmation date, pack count and next chapter. Assignment review returns the displayed text and its server-issued snapshotId together. No public-share access. |
| confirm | roundId, documentId, snapshotId, optional typedName | Active assigned reader acknowledges their own displayed chapter. Require trimmed nonblank name when configured. Persist one receipt with method app. Respond with existing receipt on eligible repeat. Return review-required conflict if snapshot cannot be established as the displayed text. |
| nudge | request ID, expected round | Authorized editor or admin schedules checks for outstanding recipients under the combined daily limit. Return accepted status, without promising individual dispatch. |
| reissue | request ID, expected round and version, share preview acceptance | Authorized editor or admin. Re-evaluate scope, audience and grants as for launch. Freeze existing round, create the next numbered round and return its ID. A retry referencing a superseded round cannot start another round. |
| close / withdraw | request ID, expected round and version | Authorized editor or admin. Return terminal state and ending instant. Invalidate all active surfaces and queued delivery. |
| briefingCandidates | roundId, groupId, search, pagination | Current manager sees only eligible active members in their managed, selected group (or managed group for Everyone). Provide picker identity, eligible chapter IDs and own group’s completion state, without device details. |
| recordBriefing | roundId, groupId, user IDs, reviewed documentId/snapshotId pairs, optional briefing date | Recheck authority and read access per person/chapter. Default briefing date to today. Attribute in-person records to the authenticated recorder. Return recorded, already confirmed or skipped with reason per person/chapter. Personal typed-name requests cannot be briefed. |
| importBriefing | roundId, groupId, reviewed documentId/snapshotId pairs, CSV upload | Require an email column, accept optional date, bound input while parsing and reject >2,000 data rows before any write. Use the picker command for each valid row. Return input row number and per-chapter result including duplicate, existing, invalid email/date, unknown or ineligible. Unknown and out-of-scope identities need no further account detail. |
| report | request ID, optional roundId, pagination and optional status/group/method | Current root editor or workspace admin only. Current round first, earlier expandable rounds with frozen rosters. Return filtered people, personal pack and chapter detail, time, method, recorder, typed name and device. Apply filters together within the selected round. |
| export | request ID and roundId | Current request owner with current editor permission, or workspace admin. Return queued job ID. Email requester when ready. |
| download | job ID | Recheck same export permission and workspace at every download; stream private ZIP from protected storage. After root deletion, workspace admins may locate the request in workspace history and retrieve evidence. |

Display Confirmed only for a complete pack. Use Outstanding or Overdue for incomplete active people and Left the workspace for departed or suspended people. Mark explicit removals separately. Filters use stored round membership for historical reports. Preserve evidence for partial and departed people without including them in active totals. On disablement, allow authorized historical report/export operations, suppress active reads, mutations and delivery. Return validation errors for malformed inputs, conflict for incompatible state, authentication required for anonymous workspace RPC, and the repository's access/not-found response for inaccessible objects. Never include another tenant’s identities or share preview on error.

## Passwordless email surface

Initial invitations and reminders contain the owner message, local deadline, original-language plain-text excerpt (first 600 characters of the target chapter or its full shorter text), Open policy and Acknowledge. Both links may open the same scoped review flow with different initial focus.

1. GET or HEAD on a link returns a neutral private, non-cacheable landing page. Opening, scanning and prefetching create no attestation and return no restricted text or receipt. The opaque link identifies one recipient, document and round. Do not include PII in URLs.
2. An intentional POST starts review. Require a matching authenticated personal session or fresh possession of the originally addressed mailbox, including fresh proof on shared or unrecognized devices. Send the code only to the intended address and return a generic response. Rate-limit issuance and attempts, expire and consume successful challenges atomically and bind proof to this browser and assignment. Provide no general account session.
3. Revalidate round, workspace feature, person and current document access before releasing scoped read-only text and its snapshotId. Require an explicit “I’ve read and understood” submit and a nonblank name when configured. Protect session-bound POSTs against CSRF. Repeat submissions during a valid open round return the original receipt and exact acknowledged text. Old/closed/withdrawn rounds, removal and disabled workspaces cannot use these links.
4. Offer the next eligible chapter after confirmation through a separately scoped review. End shared-device sessions and clear private receipt state on exit; never persist a remembered recipient on a shared device.

## MCP and live surfaces

Register `list_policy_acknowledgements`, `get_policy_acknowledgement` and `confirm_policy_acknowledgement` against the corresponding list, info and confirm RPC scopes. Detail returns the caller’s reviewable text, snapshotId and personal progress. Reuse the RPC validators, presenters and self-confirm command with the authenticated MCP principal. Accept no target-user, method or device override. Carry observed transport IP and user-agent into the command; classify as app. Use MCP success/error envelopes. List and detail have read-only annotations, confirm is idempotent.

The document scene shows the banner on each covered readable chapter, “To confirm” links to outstanding work, and Report sits beside History for authorized roles. The settings switch is admin-only. WebSocket notifications on authorized document channels indicate that aggregate progress needs refreshing. Send no actor ID, attendee, event method, timestamps, device or roster in a shared event. Personal and named views refetch through their own authorized reads. On permission loss or disablement clear affected cached surfaces.

## Portable ZIP

| Path | Contract |
|---|---|
| acknowledgements.csv | Include policy title and last-updated timestamp in header metadata, then one uniquely keyed row per roster member with name, email, status, completion time, method, recorder and typed name. Leave incomplete completion time empty; label mixed methods and refer to chapter details. |
| manifest.json | Identifies request, round, export instant, reference chapter order and snapshot-to-file mapping. |
| policy.pdf | Reference text at export time for all round chapters in order. Identify each chapter, title and last update. Label last retained text when content was deleted. |
| confirmations.csv | One row per assigned person/chapter, including incomplete chapters. Join to summary by roster key, and to text by snapshotId and archive path. Include document and round identifiers, attested time, method, typed name, recorder, briefing date, IP and user agent when applicable. |
| revisions/<snapshotId>.html | One self-contained UTF-8 read-only copy per distinct attested text, with chapter title, stable identifiers and revision metadata. Escape user text, disable active content, preserve document structure and avoid account-dependent URLs for policy text. |

Use consistent identifiers across entries, explicit timezone for timestamps, proper CSV escaping and spreadsheet-formula protection for untrusted fields. Validate archives offline with two attested versions of one chapter, an incomplete pack, a departed person and deleted source text.
