# Phase 1 data model

Use Django UUID records, UTC timestamps and workspace scoping. Validate all related IDs against the same workspace inside writes. Use active-row uniqueness for removable links and permanent uniqueness for publication keys.

## Authoring

- **ChangelogSettings** has one workspace, enabled=false, title, logo asset, validated accent and optional HTTPS product URL, review_required=true, approver memberships, ordered label-name rules and section templates, internal source subset of instance grants, feedback project, widget enabled, key digest, encrypted signing material, key generation and public revision. Reveal generated credentials at setup or rotation. **Audience** has unique (workspace, key) and display name. Retire used keys without reuse to preserve frozen restrictions.
- **Release** belongs to workspace with creator, owner, editor memberships, name, version (trimmed 1–40), nullable arbitrary-precision numeric major/minor/patch, target date, immutable unique workspace slug, status, approver/time, scheduler, zone, local minute, selected offset, scheduled UTC, published and archived times. Parse only ^v?([0-9]+)\.([0-9]+)\.([0-9]+)$ with full match. Use slugified initial version or release plus collision suffix as needed. Index workspace/status/date, owner and scheduled UTC for scheduled rows. Creator starts as owner. Transfer removes old owner's implicit rights and clears any conflicting approval.
- **Issue** gains nullable release_note_json and indexed release_note_text, blank for existing rows. Enforce 2,000 visible characters before atomic save and activity creation. **ReleaseSection** has release, stable ID, heading, intro document, rank and audience keys. Seed New, Improved, Fixed and Other. First matching ordered rule (feature, improvement, bug) wins, otherwise Other.
- **ReleaseItem** uniquely joins release and issue with section of same release, rank, manual-placement flag, contributor, addition method and timestamp. Index issue and release/section/rank. Lock release for reorders. Reapply mappings only to automatic placements before freeze. Read current shared note or derive title plus first nonempty description paragraph without persisting fallback. Remove deleted sources from drafts with audit. Preserve published entries independently.
- **ImageCopy** identifies document revision, node, workspace, restricted temporary source locator, safe display host or upload name, state (pending, ready, failed, omitted), reason code, private asset and completion time. Discard sensitive locator after processing. Ignore late results for frozen documents.
- **ReleaseActivity** append-only release, actor or system, initiating user, timestamp, operation, affected identifiers, sanitized change summary, decision/comment and schedule context. Record every FR-015 mutation including shared note changes affecting drafts. Link normal IssueActivity to note changes.

## Lifecycle

| From | Command and check | Result |
| --- | --- | --- |
| Draft | Owner/editor submits | In review |
| In review | Independent admin or designated active Member approves or returns with nonblank comment | Approved with actor/time or draft with decision cleared |
| Draft or approved | Owner/editor schedules future valid minute with eligibility | Scheduled retaining approval evidence |
| Scheduled | Cancel or lose eligibility | Approved for reviewed non-patch on cancel, otherwise draft with reason |
| Eligible draft, approved or due scheduled | Authorized immediate call or due worker | Published with one edition |
| Published | Owner/admin archives | Archived terminal visibility |

Eligibility requires approval, disabled review or numeric patch above zero. Preserve approval through ordinary content edits. Reevaluate on policy, role, ownership or version changes and under lock at execution. Cancel invalid schedules to draft with audit and editor notice. Require current scheduler authority. Name/version corrections allowed throughout, with only those content fields mutable after freeze. Reject other invalid transitions.

## Publication and readers

- **Edition** unique release, immutable ordered JSON of sanitized sections, intros, item IDs, titles, notes, fallback flags, audience key sets at all three levels and ready asset IDs, schema version, scheduled and actual timestamps. Overlay current name/version on reads. Keep assets referenced until retention allows disposal.
- **Outbox** stores edition, kind, recipient key, immutable payload reference, state, attempts, next retry, lease and provider receipt. Unique (edition, kind, recipient key), using a fixed workspace key for the event. Index pending attempts by due time.
- **Subscriber** unique workspace/normalized email, pending/confirmed/unsubscribed, token digests, expiry, confirmed and revoked times. Renewal invalidates prior confirmation. Resubscription needs fresh consent.
- **Reader** unique workspace, identity kind and opaque browser ID or verified customer subject. Keep claims request-scoped. **Read** and **Reaction** each unique per reader and edition item ID with timestamp and, for reactions, one emoji. Anonymous history uses local IDs and local read markers, storing only pseudonymous reaction association server-side.
- **Feedback** links verified reader, edition item, request ID and created IntakeIssue. Unique reader/request ID prevents double submission. Store requester details and message on the Intake work item.
