# Data model

Use Plane UUID/timestamp and workspace relationships. Scope every lookup to the owning workspace, including relationships accepted from API callers.

| Entity | Fields and invariants |
| --- | --- |
| Release | Workspace, name, version (≤40 characters), nullable numeric sort components, target date, owner, status, stable slug, content revision, approval actor/time, scheduled UTC instant, IANA zone and selected offset, effective publication time, actual publication time, archived time, current snapshot. Unique workspace/slug after assignment. Index workspace/status/target and due schedules. Numeric parsed versions sort before unparsed, then target date descending with nulls last and UUID tie-break. |
| Release editor | Unique release/member association. Eligible current Members/Admins only. Ownership transfer removes redundant editor membership for the new owner. Recheck current roles on every action. |
| Release section | Release, stable ID, position, title, rich-text introduction, audience keys. Ordered workspace label rules initialize placement, and unmatched items use Other. Explicit placement overrides label resolution. |
| Release item | Release, issue, position, manual section reference, audience keys. Unique release/issue. Validate workspace equality and same-release section. Use first matching ordered label rule when placement is automatic. |
| Issue release note | Optional sanitized editor content and searchable plain text on existing Issue. Limit to 2,000 plain-text characters. Empty content derives title plus first description paragraph within the display limit. Note edits log real actor in issue history and release activity when applicable. |
| Changelog settings | One row per workspace. Enabled, title, Plane logo asset, accent, optional product URL, ordered section map, approval required by default, designated approvers, optional Intake-enabled workspace project, public embed key, confidential credential reference, selected instance image sources and visibility generation. |
| Changelog audience | Workspace, unique normalized key, display name. Keep keys immutable once referenced or explicitly update references under workspace lock. Removing a group must preserve protected visibility until content targeting is explicitly changed. |
| Snapshot and asset | Immutable release revision with sanitized content, copied asset references, publication metadata, and targeting at each level. Unique release/revision. Reuse delivery entry IDs across corrections. Plane-controlled asset authorization must reflect current enablement, published status, and audience membership, or current workspace session for preview. |
| Activity and image outcome | Release, actor or system actor, timestamp, action, bounded structured metadata. Record identifiers on additions/removals and safe image status/source references for editors. Store audit separately from reader serialization. |
| Publication outbox | Unique release/event kind for initial publication. Subscriber delivery unique per release/subscriber, and webhook dispatch unique per release/destination. Store state, attempt metadata, lease and publication snapshot reference. Seed delivery from subscribers eligible at publication and recheck eligibility at send time. |
| Subscriber | Unique workspace/normalized email, pending/confirmed/unsubscribed state, timestamps and hashed opaque confirmation/unsubscribe tokens. Confirmation valid for 48 hours. Resubscription requires fresh confirmation. |
| Widget state | Reader keyed by workspace and verified subject or workspace-bound anonymous browser ID. Unread uses unique reader/entry read records. Reaction unique per reader/entry, with one emoji value. Feedback links reader, release, visible entry and created Intake item. |

## Transition rules

| From | Action and guard | Result |
| --- | --- | --- |
| Draft | Owner/editor submits | In review |
| In review | Eligible approver other than owner approves or returns with comment | Approved or draft |
| Draft or approved | Owner/editor schedules or publishes, subject to current policy and parsed patch exception | Scheduled or published |
| Scheduled | Owner/editor unschedules | Approved if approval remains valid, otherwise draft |
| Scheduled | Due worker verifies schedule, current eligibility and prepared content revision | Published |
| Scheduled | Version or settings change makes release ineligible | Draft with activity reason |
| Approved or scheduled | Edit note | Same state, updated preparation revision and activity |
| Published | Authorized editor corrects published content or metadata | Published with replacement snapshot and original slug, event identity and publication time |
| Published | Owner/Admin archives | Archived, removed from reader projections |
| Archived | Authorized editor changes name or version | Archived |

Lock and revalidate release state, settings eligibility and the source revision at commit. Concurrent authoring, relevant work-item updates and unscheduling invalidate stale publish preparations. A failed snapshot build leaves the current reader representation intact. Successful publication and correction advance reader generation atomically. Archive is terminal for publication.
