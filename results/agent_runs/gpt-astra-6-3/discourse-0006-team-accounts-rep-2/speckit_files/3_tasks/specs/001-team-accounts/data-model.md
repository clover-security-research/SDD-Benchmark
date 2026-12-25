# Phase 1 data model

All proposed tables live in the site's PostgreSQL schema. Use core ID types matching referenced keys, timestamps, foreign keys where lifecycle permits and additive migrations. Leave old posts untouched.

| Record | Fields and indexes | Invariants |
|---|---|---|
| TeamAccount | id, user_id, group_id, review_required (false), created_by_id, created_at, reverted_at, reverted_by_id, lock_version | Partial unique indexes on each of user_id and group_id while reverted_at is null. Each conversion gets a fresh ID. Prevent deletion of an actively linked group or user until reversion. |
| TeamAccountCategory | team_account_id, category_id, unique pair, reverse category index | Require at least one existing category on save. Exact IDs only. Deleted categories cease to qualify, an empty set denies creation. |
| GroupUser | existing group_id, user_id, owner | Membership grants writing, owner grants management too. No separate roster. |
| TeamContribution | unique post_id, team_account_id, writer_id, published_at, nullable unique reviewable_id, index on team_account_id and published_at | Immutable on creation, including switched PM posts. Match post author to linked user. No synthetic rows for legacy posts. |
| TeamRevisionCredit | unique post_revision_id, team_account_id, editor_id | Only when a revision is actually created. Public last editor and revision user stay the team for delegated edits. |
| ReviewableTeamPost | existing reviewable status, created_by_id (writer), created_at, category_id, payload with team_account_id, topic_id or title, raw, tags and validated creation options | Private pending snapshot. Persist decision actor and time via review history. Index pending lookup by team for cancellation. |
| TeamAccess | team_account_id, manager_id, user_auth_token_id or user_api_key_id, created_at, ended_at | Exactly one credential per row. Unique active binding per credential, index active manager/team pairs. Mobile credential identifies its client/device. |
| Notification | existing user_id, read, notification_type, data, created_at | Team owns the sole row. No per-member read state. |

## Transitions and consistency

- Ordinary → active requires admin confirmation. Under the conversion lock count active links including paused teams, validate the cap, create or lock group, replace emails, purge login material and revoke sessions in the same transaction as the link, categories and staff log. Invalidate caches and disconnect clients after commit. Roll back all writes on failure.
- Active → paused follows site disablement. End switches and revoke mobile grants. Keep links, authentication blocks and pending items. Re-enable restores eligibility after fresh checks. A lower maximum affects new conversions only.
- Active or paused → reverted closes the period, cancels pending reviews, terminates access and assigns a fresh placeholder pending admin replacement and normal reset. Preserve audit and credit. Never reuse old grants. Hide historical credit after unlinking, even after relinking to another group.
- Pending → approved, rejected or cancelled is terminal. Lock the team then review row, verify current decision authority, and commit publication, contribution and decision together. Failed publication leaves pending. A writer leaving does not erase a valid submission. Approval is a manager/staff action against current team permissions. Require current membership for new submissions.
- Serialize role-sensitive writes with membership changes by locking the relevant GroupUser rows and rereading after lock. Handle bulk enrollment/removal as well as manual changes. End affected access on demotion, removal, expiry or logout. Never revive a revoked grant on rejoin. Switch back ends only that browser binding.
- Keep the conversion period for visibility checks. On personal deletion follow core anonymization, suppress unavailable credit and retain aggregate counts without exposing deleted identities. Preload contributions, users, groups and viewer permissions by page.
