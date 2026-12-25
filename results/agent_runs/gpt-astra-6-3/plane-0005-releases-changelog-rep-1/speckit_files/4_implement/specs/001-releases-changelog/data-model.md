# Release data model

Use Plane UUIDs, timestamps and workspace foreign keys. Enforce workspace consistency in transactional services, active-row uniqueness for mutable links and permanent uniqueness for publication identities. Store instants in UTC.

## Authoring

- **ChangelogSettings** one per workspace. Enabled false, paused flag, approval required true, title, private logo reference, accent, optional validated HTTPS product URL, ordered label-name mappings, approved internal hosts/CIDRs, widget key digest and recoverable protected snippet key, encrypted identity secret, nullable feedback project and visibility revision. Approver links unique by workspace and eligible user. Instance controls hold feature flag, polling interval (default 60 seconds), image limits and outer network policy.
- **Audience** unique permanent workspace key, display name and retired timestamp. Restriction sets on releases, sections and memberships store immutable audience IDs. Empty means public only when intentionally unrestricted. Retire by tombstone, never cascade away a restriction or reuse its identity. Explicit retargeting replaces the visibility overlay with audit and revision bump, preserving original snapshot evidence.
- **Release** workspace, nonblank name, trimmed version (1–40), target date, owner, state, revision, creation time, reviewer, approval time, scheduled wall time, IANA zone, occurrence, UTC due time, scheduler, actual publication and archive times. Unique editor links. Match ASCII ^v?([0-9]+)\.([0-9]+)\.([0-9]+)$ by full match. Store nullable decimal components with 40-digit precision. Index workspace/state/date, owner and scheduled due time. Sort numeric first descending by tuple then target descending, text by target descending, UUID for ties.
- **ReleaseAddress** unique workspace and normalized lowercase slug, release ID and current marker. Reserve at creation and each correction atomically. Reject empty, reserved and colliding slugs before changing metadata. Retain published aliases and original canonical link even after archive.
- **IssueReleaseNote** optional one-to-one Issue, sanitized HTML, visible text, revision and actor. Absence means blank. Reject over-limit writes atomically. Record IssueActivity and append to every attached unpublished release activity. Derive blank fallback live from escaped title and first paragraph.
- **Section** release, heading, introduction and position. **ReleaseItem** unique active release/Issue pair, section in that release, position, manual override, added by, method and time. Index reverse Issue lookup. Resolve case-insensitive labels by first configured match (feature → New, improvement → Improved, bug → Fixed, else Other). Recompute automatic placements on label/mapping changes. Persist manual placement and stable order under release lock. Exclude deleted sources from draft rendering and recheck nonempty at launch.
- **MediaCopy** workspace, release, parent entry or section, source revision, opaque source fingerprint, safe host label, status, HTTP code, bounded reason, private object key, digest, size and detected format. Record each attempt. Keep source locators private and temporary. Snapshot links protect matching successful objects from source deletion. Collect unreferenced staging objects only.
- **ReleaseActivity** append-only release, actor or system, timestamp, action, changed fields, identifiers, review comment, scheduler reference and correlation ID. Include creation, participant changes, every edit, item changes and all transitions in the same transaction.

## State machine

| From | Action and guard | To |
|---|---|---|
| New | Member or Admin creates as owner | Draft |
| Draft | Owner/editor submits | In review |
| In review | Current admin or designated Member, excluding owner, approves or returns with required comment | Approved or draft |
| Approved or exempt draft | Owner/editor schedules a valid instant | Scheduled |
| Scheduled | Owner/editor cancels and clears due fields | Approved for reviewed non-patch, otherwise draft with approval cleared |
| Scheduled | No approval and exemption lost through version or policy change | Draft, cancel and notify owner |
| Approved, exempt draft or due scheduled | Authorized immediate action or due worker, active delivery, eligible and nonempty | Published |
| Published | Owner or workspace admin archives | Archived |

Exempt draft means approval disabled or parsed patch greater than zero. In-review never bypasses review. Retain review through polishing and scheduling. On ownership transfer prevent self-approval by invalidating approval if reviewer becomes owner and reassessing schedule. Preserve historical decisions in activity. Revalidate scheduler's current membership and owner/editor role at execution, cancel and notify on loss. Allow metadata corrections in all states. Freeze other published content except explicit audience remediation. A paused schedule retains its due instant until resumed.

## Publication and readers

Under a consistent database snapshot lock settings, release and relevant source rows in stable order, retry serialization conflicts. Check current gates, status, authorization, due time and approval. Capture the latest committed ordered content including generated drafts, section context, audience IDs and private media references or placeholders. Commit these together:

- **Publication** unique release, schema version, actual and optional scheduled timestamps, immutable rendered sections and entries keyed by stable membership UUID, handwritten flags and visibility index. Join live release metadata. Never cascade source deletion into a publication.
- **Outbox** unique publication/event type, event UUID, payload, attempts, lease and completion. Create subscriber delivery rows from confirmed active addresses at launch only for public content. Dispatch after commit with periodic recovery. Claims expire, external IDs remain stable. Recheck live gates, visibility and opt-out before sending. Suppress archived or ineligible sends.
- **Subscriber** unique workspace/normalized email, confirmation digest, expiry, consumed time, confirmed time, opt-out token digest and unsubscribe time. Rejoining requires fresh confirmation. **Delivery** unique publication/subscriber, subscription generation, provider key, status, sent and first-open timestamps. Previous generations cannot revive pending mail.
- **Reader** unique workspace/customer subject, current name/email or separate anonymous opaque identity. Evaluate audience assertions per request. **Read** unique identified reader/entry and time. **Reaction** unique reader/entry, emoji and updated time. Anonymous reads use local workspace-scoped storage. Never merge identities implicitly.
- **Feedback** workspace, reader, entry, request UUID, message, requester details, release link and IntakeIssue reference. Unique reader/request UUID. Create Issue, IssueLink, IntakeIssue and Feedback atomically after validating configured project and active Intake.
