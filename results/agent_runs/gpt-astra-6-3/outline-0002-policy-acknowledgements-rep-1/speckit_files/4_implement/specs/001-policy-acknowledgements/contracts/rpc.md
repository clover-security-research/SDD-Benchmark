# Acknowledgements RPC and client contract

Use POST /api/acknowledgements.<operation>, authenticated Outline contexts, validated schemas, data envelopes and standard pagination. IDs are UUIDs after resolving supported document slugs. Derive workspace, actor, method and network metadata server-side. Reject cross-team and invisible objects as missing. Return field errors for invalid input, permission errors for denied actions, conflict for stale state/overlap and rate-limit errors for excess attempts. No public share contexts. Reauthorize on each call.

| Operation | Input | Output and access |
|---|---|---|
| preview | rootId, descendants, userIds, groupIds, everyone | Editor or admin. Ordered eligible chapters, visible exclusions, distinct count, paginated missing grants and blockers, preview fingerprint |
| create | preview inputs and fingerprint, deadline, message?, requireName | Recompute and reject drift before committing. Return requestId, roundId, count |
| update | requestId, expected roundId and change counter, optional replacement selections with preview, message or deadline | Owner/admin. Return new summary. Reject changed coverage or name rule |
| nudge, reask, close, withdraw | requestId and expected roundId, future deadline for reask | Owner/admin. Return queued count or resulting lifecycle and round |
| list, info | pagination for personal outstanding list, requestId and documentId for detail | Personal assignments or authorized reader aggregate confirmed/total, deadline, requester, message, own progress, readable next chapter and personal receipt where applicable |
| review, confirm | requestId, roundId, documentId. Confirm adds versionId, assent=true and name when required | Assigned reader gets current immutable review or first personal receipt with date and confirmed version. Reject blank required name. Retry returns original while eligible |
| attendees | requestId, roundId, documentId, pagination and optional search | Current manager with chapter access. Only eligible managed names, selection IDs and attendance state |
| record, import | same chapter scope, versionId, covered=true, attendee ID and optional date or uploaded CSV | Return recorded/skipped totals and row numbers with reasons. No identity lookup details for unknown or out-of-scope rows |
| history, report | documentId or admin workspace scope for history, requestId and optional roundId for report, group/method filters and pagination | Owner/admin only. Request summaries and collapsed round history. One row per participant with status and all chapter response fields including device data. Filters match historical group or any matching chapter without dropping other chapter detail |
| export, exportInfo, download | requestId and optional roundId defaulting to current for export, jobId otherwise | Authorized requester only for job status and private ZIP stream. Return queued jobId, then progress, ready or failed with retry option. Recheck on download |

Disabled mode permits authorized evidence history, report and export operations. Automatic expiry and access cleanup continue. No assignment or outreach catch-up for missed slots.

## Signed-out flow

Open policy and Acknowledge lead to a neutral landing page with an opaque invitation in the URL fragment. GET has no side effects. Clear the fragment after capture, suppress referrers, logs and caching. Dedicated public POST operations under the same prefix use origin checks and rate limits by IP and invitation.

1. requestCode(invitation) returns a uniform accepted response. Send a fresh code only to the still-bound mailbox. Store a keyed digest for five minutes, replace previous challenges and limit attempts.
2. verify(invitation, code) consumes the challenge once, including on failure. Issue a ten-minute Secure HttpOnly SameSite cookie scoped to the invitation context with CSRF protection. No workspace login.
3. emailReview and emailConfirm mirror review and confirm using the verified scope. Recheck mailbox, generation, active assignment, availability, round and read permission each time. Return only scoped text and personal receipt. For another chapter exchange the verified session for a new single-chapter scope after checking eligibility. Preserve the initial invitation through the round including completed receipt revisits. Clear private state on expiry or exit. Invalid links and failures disclose no text or identity.

## Other surfaces

- MCP tools list_acknowledgements, view_acknowledgement and confirm_acknowledgement reuse list, review and confirm schemas, policies and commands under the caller’s scopes. Mark confirmation as a write, require deliberate user assent and explicit version, record as app. No proxy or report fields.
- Emit invalidations after commit to authorized user channels. Refetch aggregate, personal and report projections separately. Never broadcast identities, version text or receipts. Evict on role/access change, disable, logout and reconnect.
- ZIP includes acknowledgements.csv with title and last-update metadata above column names, one row per audience member with name, email, status, completion time, method, recorder and typed name. Use mixed values for multiple methods and blank absent fields. chapters.csv maps person ID, round, document, status, recording time, method, name, recorder, briefing date and version ID to versions/<id>.txt including title, revision date and exact text. Include matching person IDs in both files. Label policy.pdf as export-time reference or last retained copy per chapter. Include withdrawal and capture time in manifest. Escape CSV formulas and quoting. Exclude IP and user agent from every entry.
