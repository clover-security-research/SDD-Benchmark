# Phase 1 data model

All new records live in the site database. Use Rails timestamps in UTC, matching parent key types, required references unless marked optional, and database uniqueness for contested writes.

| Record | Fields and relationships | Invariants and access paths |
|---|---|---|
| TeamAccount | id, user_id, group_id, converted_by_id, created_at, review_required (false), nullable reverted_at and reverted_by_id | Separate unique partial indexes on user_id and group_id while reverted_at is null. Each conversion gets a fresh id. |
| TeamAccountCategory | team_account_id, category_id | Unique pair, valid category ids only. Empty selection hides picker. Remove deleted categories. |
| GroupUser | existing group_id, user_id, owner | Current owners manage and write. Other members write. No delegated roles derived from staff flags. |
| TeamProposal | team_account_id, writer_id, validated creation payload including raw, category or topic and reply target, created_at, status, optional decided_by_id, decided_at, post_id, reviewable_id | Index team/status/time. Pending becomes approved, rejected or cancelled once. Unique linked publication when present. |
| TeamContribution | post_id, team_account_id, writer_id, optional proposal_id, published_at | Unique post and non-null proposal separately. Index conversion/time/writer. Post.user_id remains the team. |
| TeamEdit | post_id, team_account_id, editor_id, version, optional post_revision_id, created_at | Index post/version/time. Preserve each actor even if grace merges edits. Historical posts can have edits without a contribution. |
| TeamSwitch | team_account_id, manager_id, personal user_auth_token_id or originating user_api_key_id, created_at, optional ended_at | Exactly one origin. Unique active binding per origin. End on return, expiry or revocation. |
| TeamDevice | team_account_id, manager_id, issued user_api_key_id or browser subscription id, optional revoked_at | Unique per credential or subscription. Enforce owner check on use and delivery independently of active UI switch. |
| Notification | existing user_id, read, data, notification_type, created_at | Team is recipient. Page by time and id, count unread by recipient. |
| Staff action | existing UserHistory via StaffActionLogger | Actor, target user, conversion/group ids, timestamp and old/new review values. GroupHistory retains staffing changes. |

## Lifecycle and consistency

1. Under the site lock, lock target user and group, verify admin, confirmation, enabled state, eligibility, capacity and uniqueness. Create requested group in the same transaction. Preserve User id and all profile, trust, staff, membership and content fields. Clear password, recovery addresses, factors, passkeys, linked authentication, outstanding login/reset tokens, sessions, keys and subscriptions. Replace primary email per [research](research.md). Log conversion atomically. Broadcast logout after commit. Rollback leaves access intact.
2. Serialize delegated mutations with conversion and relevant membership changes using a consistent conversion then membership lock order. Recheck current role at write time. On ownership loss retire switches and devices, including bulk membership changes. Rejoining cannot revive an old connection. Disablement ends delegations and blocks new use while retaining configuration and pending records. Lower limits affect conversion only.
3. Lock conversion then pending proposal for a decision. Verify current reviewer and team destination rights. Approval runs normal creation once with original writer and current time. A site queue retains the proposal reference until publication. Roll back failed creation. Send effects after commit. Review changes never resolve pending work. Writers leaving lose action rights, submitted proposals remain reviewable.
4. Reversion closes the conversion, cancels unresolved team and downstream queued work, invalidates devices and switches, and releases the group atomically. Replace team address with a fresh placeholder until admin recovery. Keep history. Prevent deletion or merge of active backing users/groups until reverted. Missing historical roster denies attribution. Never infer writers for pre-conversion posts.
