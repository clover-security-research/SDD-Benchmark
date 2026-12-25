# Release data model

Use Plane UUIDs, timestamps and workspace foreign keys. Validate all referencing rows against the workspace in the write transaction. An active Member or Admin is eligible for ownership, editing invitations or configured approval. Recheck membership at use time.

| Record | Fields, relationships and invariants |
| --- | --- |
| Release | Workspace, name, free-text version (1–40 characters), canonical slug, optional target date, owner, status, content revision, review decision, local schedule/zone/offset, UTC due instant, scheduling actor, publication and archival timestamps. Editor join unique by release/user. Membership transfer updates owner atomically. Reserve current and historical slugs uniquely per workspace, including after archive. Reject collisions. |
| Issue note | Nullable rich-text field on existing Issue. NULL means empty for old rows without backfill. Sanitize and measure visible text on the server (Unicode code points after parsing text and block breaks). Reject over 2,000 without updating. Empty displays title plus first nonempty description paragraph if present. The fallback is computed and marked as generated until explicitly saved. |
| ReleaseSection / ReleaseItem | Stable UUIDs, release FK, order, section heading and rich intro. Each association references one Issue and one section of the same release. Enforce uniqueness on (release, issue). Index issue and release for note invalidation and project filtering. Seed sections from ordered workspace label rules on addition, first match wins, fallback Other. Preserve explicit moves. |
| Workspace settings / Audience | One settings row per workspace for distribution, branding, ordered label rules, internal source policy, approval default true, additional approvers, feedback project, key generation and signing credential reference. Unique workspace/audience key with display name. Release, section and item each have an optional set of audience references. Freeze key values into edition. Prevent key reuse from granting access to unrelated historical content. |
| Asset preparation | Private workspace object, source reference visible only to permitted editors, source revision, owner node, validated format/size and outcome. Record safe categories for denied source, size, timeout, redirects or unsupported bytes. Stage uploads, clipboard files and approved linked bytes before launch. Keep originals and private locations out of reader DTOs. |
| Edition and entries | One edition per release publication, unique immutable ID and publication instant. Freeze sanitized intros, notes, generated flag, headings, order, stable entry IDs, audience sets and successful asset references transactionally. Mutable display metadata and slug history overlay frozen notes. Increment workspace projection revision on publish, correction, archive, distribution change and other public display changes. |
| Activity / delivery | Append actor kind, user if applicable, time, release, action, item identifier, change and review reason. Persist item note activity atomically with release-context edits. Unique publish activity/event per edition. Delivery unique by edition/channel/destination, with stable ID, lease, attempt status, confirmed receipt or ambiguous result. Index pending deliveries and scheduled due instants. |
| Subscriber | Unique workspace/normalized email, pending/confirmed/unsubscribed, confirmation token digest/expiry (48 hours), separate revocable unsubscribe token. Reconfirmation requires fresh consent. Check current subscription on dispatch. |
| Reader / read receipt / reaction | Reader unique by workspace and verified external ID. Keep anonymous browser identity separate. Receipt unique by reader/edition entry. Reaction unique by workspace/reader or browser identity/entry, updated in place. Public aggregate counts use only visible entries. |
| Feedback | Verified reader, entry, release, feedback text and client request ID unique per reader. In one transaction create Issue and pending IntakeIssue in configured workspace project and link feedback. Store requester email in source_email and name in extra. |

Sort versions matching `^v?([0-9]+)\.([0-9]+)\.([0-9]+)$` by the numeric tuple descending (decimal precision sufficient for 40 characters), then free-text versions, later target dates first, null dates last, UUID as stable tie-breaker.

## State transitions

| From | Action, actor and precondition | To |
| --- | --- | --- |
| Draft | Owner/editor submits | In review |
| In review | Active admin or configured approver, distinct from owner, approves or returns with required reason | Approved or draft |
| Draft / approved | Owner/editor schedules or publishes. Draft requires approval disabled or parsed patch > 0. | Scheduled or published |
| Scheduled | Owner/editor cancels before publication | Approved if reviewed, otherwise draft |
| Scheduled | Worker rechecks current approval eligibility, schedule, due instant and revision under lock | Published once |
| Published | Owner/admin archives | Archived |

Retain approval and intended time for note polish. Keep actor/time for every transition. A correction or policy change that makes an unreviewed scheduled release ineligible cancels that schedule and restores draft, with activity. Freeze membership and ordering on publish. Later shared issue edits affect future editions only. Permit display-name/version corrections in every state. Archive tombstones every slug and asset route for the edition.
