# Data Model: Team Accounts

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

Column types follow Discourse's conventions: integer primary keys, `timestamps` as `created_at`/`updated_at`, and foreign keys declared in the migration. Existing tables (`users`, `groups`, `group_users`, `categories`, `posts`, `post_revisions`, `reviewables`, `user_auth_tokens`) are reused and not altered except where noted.

## New tables

### team_accounts

One row per converted account.

| Field | Type | Constraints | Notes |
|---|---|---|---|
| id | integer | PK | |
| user_id | integer | not null, unique, FK users | The converted account. Its `users` row keeps id, username, name, avatar, title, badges, trust level, staff status and history (FR-002). |
| group_id | integer | nullable, unique, FK groups, on delete nullify | The team group (writers are members, managers are owners). Null after the group is deleted (edge case). Unique so one group backs at most one team (FR-005). |
| review_before_publish | boolean | not null, default false | Managers toggle it (FR-024). |
| converted_by_user_id | integer | not null, FK users | Admin who converted the account. |
| created_at, updated_at | datetime | | |

Indexes: unique on `user_id`, unique on `group_id`.

Validations:
- `user` must be a team-eligible account: not staff-only system user, not already a team account.
- `group` must not already back a team account (enforced by unique index and by a model check that returns a readable error, FR-005).
- Count of rows must stay below `team_accounts_max_count` at conversion time (FR-007, checked in the service with a lock on the site settings row or a count query inside a transaction).

State:
- *Active*: `group_id` present.
- *Disabled*: `group_id` null (group deleted). Posting, switching and team-data reads are refused; posts remain (spec Assumptions).
- *Reverted*: row deleted; `users` row becomes a normal account with no password (FR-006).

### team_account_categories

Categories where the author picker is offered for a team (FR-014). Posting outside them is still permitted by the server rule (FR-015).

| Field | Type | Constraints |
|---|---|---|
| id | integer | PK |
| team_account_id | integer | not null, FK team_accounts, on delete cascade |
| category_id | integer | not null, FK categories, on delete cascade |
| created_at, updated_at | datetime | |

Indexes: unique on `(team_account_id, category_id)`; index on `category_id`.

A category may belong to more than one team. Each team's picker and Team tab show that team separately (edge case).

### team_post_attributions

The writer who created a team post (FR-018).

| Field | Type | Constraints | Notes |
|---|---|---|---|
| id | integer | PK | |
| post_id | integer | not null, unique, FK posts, on delete cascade | One attribution per team post. |
| team_account_id | integer | not null, FK team_accounts, on delete cascade | Team that owns the post at creation. Kept for attribution if the post is later moved outside team categories (edge case). |
| writer_user_id | integer | nullable, FK users, on delete nullify | Survives the writer leaving the team (FR-018). Nulled only when the writer's user record is deleted. |
| created_at, updated_at | datetime | | |

Indexes: unique on `post_id`; index on `(team_account_id, created_at)` for the Team tab's recent posts; index on `writer_user_id`.

### team_account_switches

A browser login currently acting as a team account (FR-031 to FR-035). Modelled on `anonymous_mode_sessions`.

| Field | Type | Constraints | Notes |
|---|---|---|---|
| id | integer | PK, same id as `user_auth_tokens.id` for the login | Same id-sharing convention as `anonymous_mode_sessions`. |
| user_auth_token_id | integer | not null, unique, FK user_auth_tokens, on delete cascade | The login. Cascades when the login ends (FR-011, FR-034). |
| master_user_id | integer | not null, FK users | The manager who switched (FR-035 "switched by"). |
| team_account_id | integer | not null, FK team_accounts, on delete cascade | The team the session acts for. |
| created_at, updated_at | datetime | | |

Indexes: unique on `user_auth_token_id`; index on `master_user_id`; index on `team_account_id` (for the sessions list and for ending switched sessions when a manager is removed, FR-011).

Session lifetime is the login's own lifetime (FR-034). This table does not use `impersonation_expires_at`.

## Reused tables and how they are used (no schema change)

| Table | Use in this feature |
|---|---|
| `users` | Team account is a `users` row. Writers and managers are ordinary users. |
| `user_auth_tokens` | Login row. Switching exchanges the token for a successor, as `AnonymousModeSession.exchange!` does. |
| `group_users` | Writers are members; managers have `owner = true` (FR-009). |
| `groups` | Team group. `incoming_email` drives team notification email (FR-039). |
| `group_histories` | Membership and role changes via `GroupActionLogger` (FR-013). |
| `reviewables` | Queued team posts. `created_by` = writer, `target_created_by` = team account (FR-027, FR-028). |
| `reviewable_queued_posts` | Queued payload. |
| `posts` | Team post. `user_id` = team account, unchanged. |
| `post_revisions` | Edit history. `user_id` = writer who edited (FR-022). |
| `user_api_keys` | Mobile app push for the team account (FR-032). |
| `notifications` | Team notifications, recipient = team account (FR-036, FR-037). |

## Relationships

- `TeamAccount` belongs to `User` (team account), `Group` (team group, optional), `User` (converted_by).
- `TeamAccount` has many `Category` through `team_account_categories`.
- `TeamAccount` has many `TeamPostAttribution`.
- `TeamPostAttribution` belongs to `Post`, `TeamAccount`, and `User` (writer, optional).
- `TeamAccountSwitch` belongs to `UserAuthToken`, `User` (master), `TeamAccount`.
- `User` has one `TeamAccount` (as team account) via `user_id`.

## Derived roles (no stored state)

| Role | Condition |
|---|---|
| Writer | `group_users` row for `team_account.group_id` with `owner = false` |
| Manager | `group_users` row for `team_account.group_id` with `owner = true` |
| Staff | `user.staff?` (admins and moderators) |
| Team-post writer visible | Manager or staff (FR-040) |
| Can switch to team | Manager, team has a group, team enabled (FR-031) |
| Can act as team | Writer or manager, team has a group (FR-043) |
| Can edit team post | Writer or manager of the post's team, with normal edit rules evaluated for the team account (FR-020, FR-021) |
| Can approve queued team post | Manager or staff (FR-027) |

## Validation rules from requirements

| Rule | Source | Where enforced |
|---|---|---|
| One team per group, one group per team | FR-005 | Unique indexes and model validation |
| Cap on team count | FR-007 | Conversion service, inside a transaction |
| Converted account loses password and second factors, email replaced, sessions ended | FR-003 | Conversion service |
| Team account cannot sign in by any method | FR-004 | Predicate at each authentication entry point |
| Writer or manager required to act as team | FR-043, FR-014 | Post create path and TeamAccountGuardian |
| Team post rate limits and slow mode apply to the team | FR-017 | Inherent: post is created by the team user through PostCreator |
| Membership changes logged with the actor | FR-013, SC-008 | GroupActionLogger; StaffActionLogger for conversion, revert and review setting |

## State transitions

**Team account**

```
Normal account --convert (admin)--> Team account (active)
Team account (active) --group deleted--> Team account (disabled)
Team account (active | disabled) --revert (admin)--> Normal account (no password; reset prompted)
```

**Queued team post**

```
Writer submits (review on) --> Queued (pending)
Queued (pending) --approve (manager | staff, team guardian passes)--> Published as team; attribution = writer
Queued (pending) --approve refused (closed topic or lost permission)--> Queued (pending), refusal shown
Queued (pending) --reject (manager | staff)--> Rejected; writer notified via review queue
```

**Switched session**

```
Own login --switch (manager)--> Switched (team_account_switches row) --switch back--> Own login
Switched --removed from team group (next page load)--> Own login (switch row removed)
Switched --login ends--> row cascades away
```
