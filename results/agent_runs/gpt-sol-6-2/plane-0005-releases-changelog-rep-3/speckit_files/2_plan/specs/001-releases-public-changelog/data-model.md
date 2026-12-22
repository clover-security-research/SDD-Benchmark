# Data Model — Releases & Public Changelog

All entities use Plane's UUID and timestamp conventions. Every workspace association is checked through workspace-filtered service queries. New work-item release notes default to blank.

| Entity | Fields and invariants |
|---|---|
| Release | Workspace, name, version up to 40 characters, optional parsed numeric components, nullable target date, fixed version-derived slug, owner, status, publication time, content revision. Unique workspace and slug. Index workspace/status/due time and workspace/publication time. |
| Release editor and approver | Unique release/editor and workspace/approver relations. Only active workspace members or admins qualify. Transfer locks the release and preserves only explicit grants for the old owner. |
| Review and schedule | Review captures actor, decision, comment, version and time. Schedule captures due UTC instant, IANA zone, selected offset, scheduling actor and authorizing state. Clearing a schedule clears its due work. |
| Release section | Release, section map source, display name, position, optional rich-text intro and audience tags. Seed New, Improved, Fixed and Other. Snapshot positions are stable. |
| Release item | Release, section, work item, position, optional manual placement and audience tags. Unique release/work item. Item reads expose only the specified summary fields. Resolve automatic placement by first matching map rule, then Other. |
| Work-item note | Shared rich-text representation with a blank default. Validate up to 2,000 visible characters, normalize empty markup and extract a deterministic title and first description paragraph for blank notes. Track source revision for publication fencing. |
| Settings | Unique workspace row. Branding, section rules, approval toggle defaulting on, changelog/widget flags, feedback project, image source policy, embed key digest and generation, separate confidential signing secret, reader cache revision. Validate feedback project workspace and Intake availability. |
| Audience | Workspace, unique stable key, display name and retirement marker. Associations on releases, sections and items remain restricted after retirement. |
| Snapshot and media | One publication per release with immutable body, hierarchy, stable entry IDs, audience references and original publication time. Name/version corrections update live display metadata. Media records hold private storage reference, owning scope and validation status. Published media inherits the entry's effective visibility. |
| Subscriber | Unique workspace and normalized email, state pending/confirmed/unsubscribed, hashed opaque confirmation and unsubscribe tokens, confirmation deadline and timestamp. Re-subscription requires fresh consent. |
| Reader state | Workspace and customer user ID or browser token digest. Unique reader/entry read marker and reader/entry reaction. Store only the latest emoji. Feedback links a verified reader and entry to an Intake item. |
| Activity and dispatch | Append actor, timestamp and action to release activity. Track per-image safe outcomes and write work-item activity for shared note edits. Unique publication event, distribution job and publication/subscriber delivery record. Persist attempts, transport key and delivery state. |

## Lifecycle

| From | Action and guard | To |
|---|---|---|
| Draft | Owner/editor submits | In review |
| In review | Eligible approver other than owner approves | Approved |
| In review | Eligible approver other than owner returns with comment | Draft |
| Approved or eligible draft | Owner/editor schedules | Scheduled |
| Scheduled | Owner/editor cancels | Authorizing state |
| Scheduled | Due and still eligible | Published |
| Scheduled | Due and ineligible | Draft, with activity |
| Approved or eligible draft | Owner/editor publishes and finalization succeeds | Published |
| Published | Owner/admin archives | Archived |

Eligible draft means approval is disabled or the parsed patch component is nonzero. Approval is bound to the reviewed version. Failed preparation or commit leaves the release in its prior state for retry. Successful finalization atomically commits snapshot, status, publication time, activity and outbox intents. Name/version remain correctable in every state. Note polishing in approved and scheduled states preserves approval. After publication the snapshot stays independent of work-item edits.
