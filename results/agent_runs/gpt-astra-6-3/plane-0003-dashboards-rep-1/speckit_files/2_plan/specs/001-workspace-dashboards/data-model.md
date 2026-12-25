# Dashboard data model

Use plane.db BaseModel conventions for UUIDs, audit timestamps and soft deletion. References below are foreign keys unless marked JSON. Scope all lookups to the parent workspace. Validate related IDs on every write and recheck eligibility on use. Use active-row uniqueness, database checks for scalar bounds and atomic parent locks for collection limits. Reject the entire mutation on failure.

| Record | Fields and invariants |
|---|---|
| Dashboard | Workspace, owner user, guest-copy exception, nonblank name, description, icon or emoji, audience private/specific/workspace, defaults JSON, revision, last_opened_at. Index workspace and recent opens. Layout resides on widgets. |
| DashboardMember | Unique dashboard/user, role editor or viewer. Active admin/member editors only. Specific viewers may include guests. Owner implicit. |
| Widget | Dashboard, title, kind number/bar/line/pie/donut/table/external, x,y,w,h, config JSON, revision, created_by, updated_by. Integer x,y ≥0, w,h ≥1, x+w ≤12, no overlaps, ≤24 active. |
| WidgetProject | Unique widget/project, same workspace. At least one owner project for new Plane configurations. Retained inaccessible references are inert and hidden from pickers. |
| ExternalSource | One per external widget. Canonical URL/origin, header name, encrypted value and key version, numeric path, unit, sparkline, interval 5/15/60 minutes, next_due indexed, status, masked excerpt, last success and value. |
| Reading | Source, configuration revision, sampled_at, finite decimal value. Index source/time. Keep 30 days for trends and retain last good separately. |
| Digest | Dashboard, creator, subject, local minute, IANA zone, daily/weekly/monthly, weekday set or day 1–31, revision, indexed next_due UTC, last_sent_at. ≤5 active. |
| Recipient / OptOut | Recipient references digest and exactly one workspace user or validated external email. Require ≥1 selection and ≤20 external. Normalize trimmed case-folded addresses at dispatch. Persist unique digest/address opt-outs across list edits and user selections. |
| Run / Delivery | Unique digest and scheduled local date/time or manual request UUID. Trigger, owner, revisions, snapshot reference, state, count. Unique run/address delivery, opaque unsubscribe ID, attempt status and timestamps. Store snapshot privately with short expiry, purge after delivery or cancellation. |
| Publication / Embed | One publication per dashboard, active, random unique anchor, generation, instance/workspace epochs. Embed references publication generation, random ID, issue and expiry times exactly 365 days apart. |
| DashboardSettings | Unique workspace, availability, sender display name, allow_public true, public epoch, data and permission versions. Related unique normalized approved hostname or CIDR rows. InstanceConfiguration holds public and external switches default true and public epoch. |
| Activity | Workspace, actor, dashboard UUID retained after deletion, event, time, safe change summary. Index workspace/time. Never store report contents or tokens. |

## Query schema

Defaults and personal overlays use date range, priority, label IDs and assignee IDs. Replace corresponding defaults with supplied personal fields, intersect with widget predicates. OR within a field, AND across fields. Resolve relative ranges to half-open local day boundaries in Workspace.timezone. Default date field is created, use completed for throughput. Open excludes completed and cancelled groups. Overdue requires an open item due before local today. Priority thresholds follow Plane urgency order.

Plane config selects distinct item count, sum of numeric estimate points once per item or completed/total eligible cycle items as percent. Empty denominator yields empty. Group by state, state group, priority, assignee, label, cycle, module or created/completed date bucket. Count once per item per group, include unassigned, omit missing completion dates from throughput. Lines require chronological buckets. Tables require allowed columns, sort field/direction, UUID tie-break and limit 1–50. Validate identifiers against configured scope and reject arbitrary expressions.

## Lifecycle

- Creation starts private. Copy creates new IDs, remaps layout and independently encrypts retained credentials. Copy no grants, readings, errors, runs, schedules or publication. Apply successor scope before any calculation.
- Transfer locks dashboard, requires active admin/member, preserves audience and schedules, removes redundant successor grant and increments revision. Cancel obsolete snapshots and recompute choices and owner results. An ineligible owner suspends sends and publication. Require fresh publication after suspension.
- Source changes reset incompatible history and readings. Success appends a reading and clears errors. Failure yields unavailable or stale with last success. Disabled overrides both.
- Publication moves from off to fresh active generation. Rotation replaces only anchor. Disable increments generation or enclosing epoch permanently invalidating older grants.
- Runs move claimed → rendered → dispatching → complete/partial/cancelled. Deliveries move pending → sending → sent/failed/uncertain/skipped. Skip nonexistent monthly days, choose first repeated local minute and advance gaps to first valid minute.
- Delete atomically tombstones parent, revokes publication, cancels pending work and records activity. Recheck live parent and revisions before fetching, committing results or handing off mail. Purge protected children and cached artifacts asynchronously.
