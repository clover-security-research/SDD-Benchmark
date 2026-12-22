# Data Model — Releases & Public Changelog

All workspace-owned relationships are checked against the owning workspace. Use Plane UUIDs, timestamps and migration conventions. Existing issues start with an empty note and existing workspaces default to approval required and changelog disabled.

| Entity | Fields and invariants |
|---|---|
| Release | Workspace, name, raw version up to 40 characters, optional parsed numeric triplet, target date, owner, status, approval provenance, requested UTC publication minute and source time zone, schedule generation, published time, audience memberships, current publication reference. Keep historical actor attribution even when membership changes. |
| ReleaseEditor / Approver | Unique release/member or workspace/member pair. Active membership and role are checked on use. |
| ReleaseVersionAlias | Workspace, normalized URL slug, release, current marker. Reserve current and historical slugs workspace-wide, including after archival. Reject a collision with another release. Encode free-text versions to stable URL-safe slugs. |
| Section | Release, title, rich-text introduction, position, audience memberships. Seed New, Improved, Fixed and Other. Workspace mapping uses ordered label rules with first match winning. |
| Placement | Release, section, issue, position, audiences. Unique release/issue pair, allowing the same issue in other releases. Section must belong to the release. |
| Issue note | Issue rich-text document with derived sanitized representation. Count visible characters server-side. Empty notes derive a labeled title and optional first paragraph. Issue and release writes share the note validator. |
| Publication | Release, unique revision, publication time and stable feed ID, immutable release audiences and ordered section and entry snapshots. Copy note content, labels needed for rendering, targeting and asset references. The public projection joins current approved metadata for corrections. |
| Image asset / copy outcome | Workspace, source reference, staged revision and entry linkage, private object key, content type, size, processing state. Publish log retains restricted redacted source, available status, and failure reason. Only validated staged objects can enter a snapshot. |
| Changelog settings / Audience | One settings record per workspace with enabled flag, branding, back link, feedback project, embed and signing generations, and public generation. Audience stores unique workspace key and display name. Retain frozen targeting keys for published content. Reserve retired keys to prevent implicit reassignment. |
| Subscriber | Unique workspace/normalized email, pending/confirmed/unsubscribed state, hashed confirmation and unsubscribe tokens, expiry and timestamps. Confirmation expires at 48 hours. |
| Reader / Read marker / Reaction | Stable workspace reader ID or opaque anonymous browser ID. Read markers keyed by identified reader and visible entry. Reaction uniquely keyed by workspace, reader kind, reader ID and published entry. Repeat reaction replaces emoji. |
| Feedback | Workspace, entry and reader linkage, Intake record reference and creation timestamp. Create in one transaction using verified assertion details. |
| Activity / Outbox / Announcement | Append-only activity with actor, action, time and relevant identifiers. Index due schedules by status and timestamp. Unique publication dispatch per revision and recipient announcement per release/subscriber. Delivery rows carry retry state and deterministic provider idempotency key. |

## Lifecycle

| From | To | Trigger |
|---|---|---|
| Draft | In review | Owner or editor submits |
| In review | Approved or draft | Eligible non-owner approves or returns with comment |
| Draft or approved | Scheduled or published | Owner or editor requests launch. Draft requires a nonzero parsed patch or approval disabled |
| Scheduled | Approved or draft | Unschedule restores approval if present. A version correction that removes draft eligibility cancels the schedule |
| Scheduled | Published | Worker locks release, verifies generation, due timestamp, feature availability and current eligibility, and publishes once. If an unapproved release loses eligibility under current policy, return it to draft and audit cancellation |
| Published | Archived | Owner or admin archives. Published name/version corrections keep status and snapshot |

Approved and scheduled note edits preserve approval and increment staging generation where needed. Workers lock and recheck schedule eligibility against the current durable state. Publication reads a consistent set of source notes and binds asset results to the captured content. A later note edit leaves the snapshot intact. Confirmation and unsubscribe actions are idempotent. Send workers recheck the subscription and changelog state before dispatch.
