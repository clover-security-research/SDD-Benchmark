# Release data model

Use UUID keys, workspace ownership and Plane timestamps. Scope every lookup and related write to the same workspace, including through tables. Enforce uniqueness in PostgreSQL, including conditional uniqueness for live soft-deletable rows. Protect historical references or store snapshots when originals disappear.

## Assembly

| Record | Fields and invariants |
| --- | --- |
| Release | workspace, required name, version (1–40), target date, status, creator, owner, revision, numeric major/minor/patch nullable decimal(40,0), reviewer and decision time, scheduled UTC instant, IANA zone, local minute, offset, scheduling actor, schedule generation, actual publication and archive times |
| ReleaseEditor | unique release and active Member/Admin user. Ownership is separate |
| Issue | nullable release_note_html and release_note_text, note revision. Existing rows remain empty. Index text through permission-scoped Issue search |
| Section | release, name, optional sanitized introduction, integer rank and stable map group key. Unique group per release |
| Placement | unique release and issue, section in release, rank, manual flag, added by/time and source (picker, paste, API). Index issue for draft propagation and project joins |
| Activity | append-only release, timestamp, actor or scheduler, action, revision, changed fields, identifiers and review comment. Retain all decisions even when current approval clears |
| Media and publish log | workspace, note/introduction revision, private object key, digest, processing state, sanitized host, HTTP status if available and safe failure enum. Log each outcome against edition and entry or section |

Parse only ^v?([0-9]+)\.([0-9]+)\.([0-9]+)$ by full match. Sort parsed first by descending tuple then descending target date and UUID, unparsed by descending date and UUID. Index workspace/status/date, workspace/owner and scheduled UTC for scheduled rows.

Map ordered case-normalized label names to groups, first match wins. Seed feature → New, improvement → Improved, bug → Fixed, fallback Other. Reconcile nonmanual rows only. Serialize moves under release lock and renumber affected ranks. Break ties by UUID. Empty notes derive escaped title and first description paragraph if present. Never persist fallback as authored.

## Configuration and distribution

- **Settings** unique workspace, approval required by default, approver users, ordered map, enabled flag, title, private logo reference, validated accent and optional HTTPS return URL, allowed wiki hosts/ranges, feedback project, embed key and generation, verification public key, distribution revision. Instance controls constrain network policy, bytes and sweep interval.
- **Audience** unique immutable workspace key and display name. Separate many-to-many joins for release, section and placement. Retire referenced keys without deleting restrictions or reusing keys.
- **Edition** unique release, frozen actual time and ordered sanitized document with stable entry IDs, display text, authored flags, introductions, media IDs and audience keys at all levels. Independent of live issues. Read corrected name/version from Release. **Slug** unique workspace and slug, release, canonical flag with one current alias. Reserve feed.xml and embed paths. Use normalized version or release ID fallback, append stable ID on collision and retain aliases.
- **Subscriber** unique workspace and normalized email, pending/confirmed/withdrawn, confirmation digest, expiry, consumed time, consent timestamps and unsubscribe digest. Reconfirmation after withdrawal requires fresh explicit consent. **Delivery** unique publication event and destination (webhook endpoint or subscriber), state, attempt/receipt times and first open. Store one logical release.published event per release.
- **Reader** workspace plus verified subject or random anonymous browser ID, unique per kind. **Read** unique verified reader and frozen entry, timestamp. Anonymous reads stay local. **Reaction** unique reader and entry, emoji, updated time. **Feedback** unique reader and request UUID, entry, IntakeIssue ID and creation time. Keep requester details in Intake only.

## Transitions and concurrency

| From | Action and guard | To |
| --- | --- | --- |
| new | active Member/Admin creates | draft |
| draft | owner/editor submits | in_review |
| in_review | active nonowner admin or designated approver returns with nonblank reason or approves | draft or approved |
| approved or draft | owner/editor schedules or launches with changelog enabled. Draft requires review off or parsed patch >0 | scheduled or published |
| scheduled | owner/editor cancels, disable occurs or eligibility lost | approved if valid review remains, otherwise draft |
| scheduled | due, current generation, eligible scheduling actor and valid approval or direct exemption | published |
| published | owner/admin archives | archived |

Lock settings then affected releases in UUID order then issues in UUID order. For shared note writes discover affected drafts under the workspace serialization lock. Recheck membership, revision and inclusion after locking. Record IssueActivity and every affected unpublished release edit atomically. Membership mutations close at publication. Name/version corrections remain possible in every state. Preserve valid approval and schedules on polish. Reevaluate roles, reviewer validity, owner conflicts, patch and settings on change and at launch. Invalid required review returns to draft and cancels scheduling. Increment generation on cancellation or replacement. Disable blocks reads and sending immediately, including while bulk cancellations drain. Fence old jobs by enablement generation.

At or after due time lock and recheck, snapshot latest content and ready media, log omissions, set actual time, append activity, advance distribution revision and insert unique event in one transaction. No network I/O under locks. Page through subscribers confirmed at publication and still confirmed at send. Suppress archived, disabled or empty public deliveries. Atomically claim destinations, use stable delivery IDs, retry known failures and reconcile ambiguous outcomes before resending. Corrections and archive invalidate projections without creating events or changing entry IDs.
