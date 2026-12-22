# Research

## Decision capture and historical references

**Decision** — Extend `DsaStatementOfRecord`, which currently stores a UUID, reviewable ID and classification payload. Capture a typed decision envelope during the review/action transaction and link it to the exact effect and notice where applicable. Pass the statement explicitly into existing notification paths using `Dsa::AppealInstructions`, including the suspension mailer's staff action history lookup. Enqueue delivery after commit. Create the No action statement from verified notice closure using the linked notice PM and original reported target.

**Rationale** — `Reviewable#perform` records statements around action execution, and the mailer, post deletion and silence flows currently get generic appeal instructions. Persisted action identity, rather than a latest-statement query, prevents one decision's invitation from linking to another case. Historical rows with insufficient context still get references. Recover supported type and ownership only from unambiguous recorded metadata and history. Indicate unavailable snapshots explicitly.

**Alternatives considered** — Parsing notification prose, joining to the latest action on demand, and copying the entire moderation history into every case. Those approaches lose durable per-action identity or risk exposing mutable/private data.

## Reference cutover and deadlines

**Decision** — Stage nullable metadata before backfill. Allocate from a per-year counter using a transaction and unique reference index. During rolling deployment, keep recording compatible statements and leave appeals inactive until reference cutover. Drain historical rows per year ordered by decision timestamp and UUID, then serialize the final catch-up with new allocation using the same database lock. Assign the site-zone decision year once and never renumber issued references. Persist deadline at capture, using the activation window for legacy rows and their original timestamps. Allow insertion of newer late-arriving records after cutover without renumbering.

**Rationale** — Count-plus-one races and deletions can duplicate references. Reserving the historical range before live allocation preserves chronological order among existing statements. A stable deadline avoids shortening an already communicated window after a setting edit.

**Alternatives considered** — One global sequence, generating references in the serializer, and recalculating deadlines at login.

## Access and verification

**Decision** — Use Guardian-backed case policies with three distinct principal types. Active members use normal login. Eligible suspended users complete their normal authentication and receive an appeals-only session with no normal current-user or API identity. Verified email browsers use a separate case-bound grant. Reuse the six-digit notice UX and challenge patterns in `Dsa::NoticeVerification` and `Dsa::VerifyNoticeEmail`. Scope challenges to the case, email, browser and invitation purpose, limit attempts and sends, and consume on success. Redeem opaque forwarded invitations before verifying a representative's email. Keep the original notice submitter identity tied to the recorded notice email.

**Rationale** — `Auth::DefaultCurrentUserProvider` rejects suspended users in normal authentication paths. Reusing an ordinary session would broaden the authorization surface. Explicit case-only identity preserves the provider's guarantees across API keys, MessageBus and direct requests. References are published identifiers.

**Alternatives considered** — PM topics for the thread, ordinary suspended-user sessions with frontend navigation checks, and reference-only representative enrollment.

## Case content and delivery

**Decision** — Store a dedicated thread plus events and derive separate shared and reviewer projections. Reuse PrettyText for safe formatting, existing link preview behavior for external URLs, and scoped private uploads. Capture immutable authorized post snapshots from local references and use the first post for topics. Check whole-case disclosure at submission and again before admitting a representative. Restrict uploads and downloads to explicit case authorization, including storage delivery. Route messages as moderation-team events with localized notifications, using verified email and hourly coalescing for accountless replies.

**Rationale** — Ordinary forum visibility and live links are insufficient for historical evidence. Shared exports should use the same projection as the browser thread. Standard uploads, previews and export views require explicit privacy checks at the serving boundary.

**Alternatives considered** — Live references, court-style evidence export with unrestricted staff data, and generic upload URLs.

## Review and remedy application

**Decision** — Compute reviewer eligibility using current category moderator access, configured appeals group membership and the admin fallback. Exclude the original actor before selecting a lane or authorizing any review mutation. Revalidate assignee eligibility and reroute when permissions change. Persist the outcome in a transaction with an application record, then apply through a job using a stable operation key and authenticated reviewer attribution. Lock the effect target, compare exact original provenance, and write the application result and audit event with the mutation. Deliver side effects after commit with deduplication. Retry transient errors for 24 hours and expose final failure to staff.

**Rationale** — `UserSuspender` already compares original suspension timestamps for expiry, and moderation helpers handle post and user side effects. A remedy-specific compare-and-apply path can reuse those primitives without replaying the original sanction, notices or unrelated effects. Current state alone cannot distinguish two similar actions.

**Alternatives considered** — Applying inside the decision request, reopening every reviewable after overturn, and unconditionally resetting the current post or account restriction.

## Reporting and rollout

**Decision** — Use one database projection and filter builder for CSV and public register. Store a public label drawn from vetted configured rule labels, leaving it empty if provenance is uncertain. Use all supported recorded decisions as register rows, including unappealed historical records, and compute admin metrics from appeal timestamps and decided outcomes. Ship disabled, using the existing appeal email instructions until activation and for chat. Schedule the eligible-site admin notice for GA.

**Rationale** — The statement payload can contain private reasons or free text. An explicit projection prevents accidental exposure and keeps report filters consistent when public publication is off.

**Alternatives considered** — Exporting the statement payload, a separate analytics data store, and a separate reporting plugin.

## Integration details

- Register `/my/appeals` before the Rails `my/*path` route and add the Ember routes in `frontend/discourse/app/routes/app-route-map.js`. Put Review navigation in `frontend/discourse/app/components/reviewable/nav.gjs`. Appeals queue permissions need their own scope because ordinary queue visibility can depend on visible reviewables.
- Review password, MFA, OmniAuth, passkey and DiscourseConnect completion paths. Bind restricted sessions to the authenticated account and current suspension, recheck eligibility per request, and audit boot payload, API, plugin routes, MessageBus and upload delivery. On suspension lift, resume ordinary access through normal session issuance or reauthentication as required by the existing authenticator.
- Store appeal blobs privately even when ordinary secure uploads are disabled. Authorization must cover staging, raw delivery, previews and export links on local storage and S3. Keep invitation secrets out of URLs sent to preview providers, logs and referrers. Exchange the invitation for a browser-bound continuation before displaying the case.
- Use Rails application time zone for reference years (UTC at this checkout). At the six-digit capacity boundary, surface an operational error and preserve the unnumbered record for operator resolution. Never wrap or reuse a reference.
- Create an explicit staff-only notice closure operation on the notice PM. Preserve that PM as staff-only. Requeue the reported target through a uniquely appeal-linked reviewable. Its original closure stays in the audit history.
- Use `Category#moderating_group_ids` with core category access checks. Derive the original reviewer from action history. Classification can be edited by someone else. Reviewers can decide only while eligible and assigned to the case, with unassigned pickup allowed atomically at decision time.
- Carry action generation through every relevant moderation write path, including bulk changes, or require equivalent immutable history proof under the target lock. Shorten suspensions while preserving their original start, enqueue a new expiry check and let stale expiry jobs self-reject. Use existing recover, hide and unhide side effects with appeal-specific notification control. Recover-and-hide commits as a unit.
