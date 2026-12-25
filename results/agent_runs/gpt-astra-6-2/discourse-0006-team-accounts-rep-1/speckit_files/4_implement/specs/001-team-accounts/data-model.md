# Team accounts data model

| Record | Relationships, fields and invariants |
| --- | --- |
| Team account generation (new) | Primary key, user_id, group_id, converted_by_id, review_required (false), created_at, reverted_at. Partial unique indexes on user_id and group_id for unreverted rows enforce one active pairing. Retain historical generation and original group reference for disclosure. |
| Team category (new) | Generation and category foreign keys, unique pair. An empty set hides composer discovery. Category removal drops the association. |
| GroupUser (existing) | Membership grants writing. Its owner flag grants managing. Read authoritative rows on every request, including scoped API calls. |
| Team post provenance (new) | Unique post_id, indexed generation_id and writer_id. Insert alongside the published post, including switched writes. Original writer is immutable. An absent row on a pre-conversion post means unknown. |
| PostRevision (extended) | Nullable individual team editor reference and generation reference for recorded delegated revisions. Preserve effective team for edit policy and grace decisions. A folded edit creates no synthetic revision. |
| Team submission (new) | Unique reviewable_id, generation_id, writer_id, submitted_at, decided_at, reviewer_id, outcome, unique nullable published_post_id. Queued raw, title, target topic/category and ordinary post options stay in the reviewable payload. Index generation, state and time. |
| Switch binding (new) | Generation, manager_id and exactly one parent UserAuthToken or UserApiKey, unique per parent. Bind a team push registration to this authorized device context. No independent lifetime. Revoke bindings on demotion, departure, disablement, parent expiry/revocation and reversion. |
| Notification (existing) | Recipient user_id is the team. Read state remains on the team row. Batch team IDs for unread totals and paginate by stable time and ID. |
| Audit and settings | StaffActionLogger records actor, account/group and changed settings without credentials. GroupHistory retains ordinary staffing events. Site settings store availability and maximum active conversions (default 10). |

## Atomic transitions

1. Under a site-scoped transaction lock, authorize admin, lock account/group, validate capacity, eligibility, categories and address uniqueness, and create an optional group and pairing. Exclude system, staged, anonymous and already converted identities and automatic groups. Preserve staff users. Replace all account addresses, clear authentication factors, external login associations, outstanding recovery links and active credentials, and record the audit event. Dispatch invalidations after commit. Serialize credential issuance against conversion.
2. Reversion locks the generation, ends its bindings, invalidates team mobile registrations, cancels pending review, installs the supplied unused new address and leaves the password empty. Dispatch reset to that address after commit using the normal recovery flow. Old credentials stay retired. Suspend new delegation when disabled and allow admin recovery.
3. New submissions evaluate membership, feature state and team posting rules. A writer requiring review creates a pending record before any public post, new topic, counter or notification. Approval locks the pending record, rechecks authorization and ordinary publishing constraints and records the published post and decision in one transaction. Repeated approval returns the existing outcome. Rejection is terminal. Failed publication rolls back and leaves the item pending.
4. Membership changes invalidate affected device contexts and menus after commit. At use time recheck current role, including on push delivery. Serializing switch creation and revocation against membership changes prevents an obsolete binding from becoming valid again after a later promotion.
