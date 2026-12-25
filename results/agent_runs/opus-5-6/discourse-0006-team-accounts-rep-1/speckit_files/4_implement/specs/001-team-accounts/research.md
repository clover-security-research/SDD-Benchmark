# Research: Team Accounts

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-23

Every decision below was made from the code in this checkout. Nobody was available to confirm them; the ones that need a product or owner decision are repeated in [plan.md → Open items](./plan.md#open-items).

## R1. Core or plugin

**Decision**: Build in core, behind the site setting `team_accounts_enabled` (default `false`, `client: true`).

**Rationale**: The feature changes how `Auth::DefaultCurrentUserProvider`, `UserAuthToken`, `PostCreator`, `PostRevisor`, `Reviewable.viewable_by` and the email receiver behave. "Locked against sign-in" must also hold while the feature is off (FR-066), which a disabled plugin cannot guarantee.

**Alternatives considered**:
- *Bundled plugin*: disabling it would unlock the accounts.
- *Upcoming change flag*: these are promoted automatically and eventually lose their off switch. FR-066 needs a permanent one.

## R2. One primitive for "team account, driven by a person"

**Decision**: Introduce an **acting context** carried on the `User` instance of the team account.

- `TeamAccount::ActingContext` is an immutable value: `team_account`, `person`, `mode` (`:post_as`, `:switched`, `:approval`), optional `approver` and `reviewable_id`.
- `team_account.acting_user_for(context)` loads a fresh `User`, sets `acting_context`, and extends that instance with `TeamAccount::BorrowedIdentity`.
- An instance of a team account **without** a context is just a record to display. It can never authenticate, post or edit.

**Rationale**: Posting as the team, switching, attribution and moderator suppression all need the same two facts: which team, and which person. Existing code passes the user instance through nearly every layer, so the facts travel without changing dozens of signatures. Extending only the borrowed instance adds no cost to ordinary users.

**Known weakness**: `User.find(current_user.id)` returns a plain instance and drops the context. Two things contain this: writes fail closed without a context (R5), and the seams that query by user id are listed in [contracts/authorization.md](./contracts/authorization.md#membership-seams) and covered by a leak-matrix spec.

**Alternatives considered**:
- *Pass `acting_user:` through every call*: `PostCreator` already has an `acting_user` option with a different meaning, and a missed call would silently lose attribution.
- *`CurrentAttributes`*: hidden global state that does not reach jobs and leaks across nested operations such as approval.

## R3. Switching: extend the token, not a second login

**Decision**: Add `team_account_id` to `user_auth_tokens`. The token still belongs to the manager (`user_id`); `UserAuthToken#user` resolves to the borrowed team user while the column is set. This follows the existing impersonation pattern (`impersonated_user_id`).

**What comes for free**:
- "Log out everywhere", password reset, suspension and deactivation of the manager already destroy tokens by `user_id`, so they end switched sessions (FR-050).
- Switching back can only return to the token's owner (FR-051).
- `Auth::SessionConfirmation.browser_token` and `authenticated_session_user` compare `token.user_id` with the current user, so credential changes already fail in a switched session.
- The session keeps the site's normal lifetime.

**Rules added**:
- The role is re-evaluated on **every** token lookup. If it fails, `UserAuthToken#user` returns `nil`. It never falls back to the manager, because a stale page would then publish a private team reply under the manager's own name.
- The provider destroys that token, so the person signs in again as themselves. In read-only mode the request is still refused; only the cleanup waits.
- Switching and switching back rotate the token.
- `log_off_user` with `log_out_strict` must revoke the **owner's** family sessions, not the team account's.
- Team push subscriptions tied to the token are deleted on switch back. Token destruction already removes them.
- Refused while impersonating, in anonymous mode, for API or user-API requests, and for shared-session requests.
- Site 2FA, approval and required-field checks in `ApplicationController` use the acting person. The team account is never asked to enroll.

**Two tabs**: After a switch in one tab, another tab still shows the old identity. `Discourse.request_refresh!` is sent to the person's tabs, and `ajax.ts` sends `Discourse-Expected-User-Id`. A state-changing request whose header does not match `current_user.id` gets a 409. The header is a safety net against mistakes, not an authorization check.

**Alternatives considered**:
- *Separate `UserAuthToken` owned by the team account* (as `AnonymousModeSession` does): needs its own retirement, cookie-replacement and revocation logic, and every "log out everywhere" path would have to learn about it.
- *Reuse `impersonated_user_id`*: impersonation is admin-only, time-limited and logged differently, and changes to it are out of scope.

## R4. Withholding moderator powers (FR-026)

**Decision**: When the acting person is not staff, `BorrowedIdentity` overrides role and group reads on the instance: `admin`/`moderator` (and `?` forms) are false, and the `admins`, `moderators` and `staff` automatic groups are removed from `belonging_to_group_ids`, `group_users`, `groups` and `secure_categories`. Category-group moderation is off, and effective trust level is capped at 3 so trust level 4's moderation-like tools are withheld too.

The database row is untouched, so badge, colour, group membership and trust level stay as they were for readers (FR-002). `PostCreator#setup_post` must therefore set `post.user` to a plain instance and `post.acting_user` to the borrowed one. Otherwise the first render and the webhook would lose the staff badge, and per-post rate limits would read the plain moderator as exempt; those limits must use `acting_user`.

**Overriding Ruby methods is not enough.** Several scopes join `group_users` by raw `user_id`, including `Category.scoped_to_permissions`, `Topic.allowed_to_user`, `Topic.private_messages_for_user` and `Topic#all_allowed_users`. Without a change there, a switched manager could read the moderators' group inbox. Each such seam takes the withheld group ids from the user instance.

If the acting person **is** staff, their switched session has moderator abilities only when the team account is itself a moderator. Actions are logged against both (R13).

**Alternatives considered**:
- *Remove the account from staff groups at conversion*: contradicts FR-002.
- *Override only `Guardian`*: much code reads `user.staff?` or joins by id without going through it.

## R5. Posting and editing as the team

**Decision**: Extend the existing `POST /posts` and `PUT /posts/:id` with `team_account_id`. The controller hands these to `TeamAccounts::CreatePost` and `TeamAccounts::EditPost` (`Service::Base`), which build the acting context and use the existing pipelines.

- **Strict allowlist of parameters.** `create_params` lets API callers set `created_at`, `skip_validations`, `import_mode`, `embed_url` and more. None are accepted with `team_account_id`; nor are whispers, warnings, shared drafts, `no_bump`, recipients or custom fields.
- **`WriterGuardian`** answers in team categories using the team account's *full* permissions for exactly three questions: see the category, create a topic in it, reply in a topic (including closed ones). Everything else, and every private message, uses the restricted identity (FR-027, FR-033). It is passed explicitly and also returned by `BorrowedIdentity#guardian`.
- **Editing** requires the post to be authored by the team account, not in a private message, not locked, and either in a team category or in a topic the person can see as themselves. A new category must itself be a team category.
- **One request edits everything.** `PUT /posts/:id` also takes `title`, `category_id` and `tags` so an edit to a first post is one submission, not two.
- **API memoization**: `signature_for` must include `team_account_id`, or the same text posted "as me" and "as the team" within 120 seconds returns the first result.

**Fail closed**: `PostCreator` and `PostRevisor` call `TeamAccount::PublishGate`. When the author or editor is a team account:

| Context on the instance | Result |
|---|---|
| None | Refused |
| Writer on a reviewed team, no approval | Refused |
| Writer on an unreviewed team, manager, or approval | Allowed, and attributed |
| Small action (`action_code`) created by the system, for example by a topic timer | Allowed |
| Explicit internal source: `:post_move`, `:site_approval` | Allowed; attribution is copied or read from the queue |

This makes a forgotten call site produce an error rather than an unattributed or unreviewed post (SC-006, SC-007). **Consequence**: automations or workflows configured to post as a converted account stop working and log a clear error. FR-013 allows no other way to act as the account, so this is intended, but admins are warned in the conversion dialog.

**Site rules still apply.** Unreviewed team posts go through `NewPostManager`, so watched words and category approval still queue them. Because the identity is restricted, `exempt_user?` is false for non-staff. The writer is kept in the attribution table against the queued item and used when staff approve it.

## R6. Edit time limits: a conflict inside the spec

**Finding**: FR-038 says edit time limits apply to the team account. User Story 4 describes correcting an answer "written months ago". With the default `tl2_post_edit_time_limit` of 43,200 minutes (30 days; 24 hours for trust levels 0 and 1), such an edit is refused.

**Decision**: Follow FR-038, the explicit requirement, and add no exemption. Make the effect visible: the conversion dialog and the Team tab state the current edit window and which setting controls it. Sites wanting unlimited maintenance set that limit to 0.

**Needs a product decision**: exempting team posts would be a one-line policy change in `WriterGuardian`, but it contradicts FR-038 as written.

## R7. Review before publish

**Decision**: Add `ReviewableTeamSubmission < Reviewable`, used for topics, replies and edits.

- `target_created_by` is the team account, which gives an indexed lookup by team without a new column. `created_by` is the system user, as in `ReviewableQueuedPost`; the writer lives only in the attribution table. This keeps the writer out of the reviewable webhook, the `username` filter and `Reviewable.delete_all_created_solely_by`, which would otherwise delete a removed writer's waiting submissions.
- `target` stays empty for a held edit. `(type, target_id)` is unique, so two writers' edits to one post would otherwise collide. The post id is in the payload.
- `reviewables.viewable_by` gains a separate branch evaluated **before** the category filters: this type is visible to staff and to managers of the team, never to category-group moderators.
- `Guardian#can_see_review_queue?` becomes true for managers of an active team. Every caller was listed so this does not widen anything else: `ReviewablesController`, `ReviewableNotesController`, `NotificationsController`, `Notification::Feed`, `UserSerializer`, `CurrentUserSerializer`, `DsaClassificationSerializer`, `ReviewableNote` mentions and the MCP moderation tool. Those that expose more than the queue switch to a new `can_see_site_review_queue?`, which keeps today's meaning.
- Actions are only `approve` and `reject`. There are no editable fields, penalties or account deletion, so what is approved is exactly what was submitted. To change something, the writer withdraws and resubmits.
- A person who is not a manager cannot approve their own submission, even if they are a moderator. The check uses the acting person.
- Topic claiming does not apply to this type.

**Approval** re-checks the team, the categories and the topic, then publishes with an `:approval` context, without API timestamps so the date is the approval time. Validations still run; only author rate limits are skipped, since they applied at submission. If the site's own rules would queue the post and the approver is not staff, approval fails with an explanation. Otherwise a manager could approve past a watched word that would hold their own post.

**Conflicts**: the payload keeps the base raw, title, category and tags. If any changed, `perform` returns 409 until the client repeats it with the current state's fingerprint, after showing the reviewer the difference. `PostRevisor`'s `expected_raw` closes the remaining race.

**Alternatives considered**:
- *Extend `ReviewableQueuedPost`*: brings penalty and delete-user actions, moderator visibility and `pending_posts` listings that would each need suppressing, and cannot represent an edit.

## R8. Attribution

**Decision**: A dedicated table, `team_account_attributions`, written inside the same transaction as the post or revision. There is one row per action, so two edits merged into one revision by the grace period keep two authors (FR-057).

**Never exposed by default**: the data is not a post custom field, a `PostRevision` column or an ordinary serializer attribute. `PostSerializer` includes `team_attribution` only when the caller passes preloaded data for a **human** viewer. This matters because webhooks and several plugins serialize posts with `Discourse.system_user`, which counts as staff.

**Performance** (SC-011): the ids of active team accounts are cached (`DistributedCache`), at most a few per site. `TopicView` checks the page's authors against that set in memory. Anonymous readers and pages with no team posts cause no extra query; a signed-in reader of a page with team posts costs at most two.

**Other paths handled**: `PostMover` copies the first post into a new row, so its attribution must be copied. `UserMerger` repoints `acting_user_id`. `UserDestroyer` sets it to null, shown as "former team member". Anonymized users show their new name.

**Webhooks** (FR-060): new column `web_hooks.include_team_attribution`, default false. The shared payload never contains attribution; it is added per webhook in `WebHook.enqueue_hooks`. The `notification_created` webhook skips the new submission-result notifications, which would link a writer to a team post.

## R9. Locking the account

**Decision**: Three independent layers. All are independent of `team_accounts_enabled`.

1. **Authentication**: `current_user` is `nil` for a team account with no acting context, whatever credential was used, including an all-users admin API key naming the team (FR-063). `CurrentUser#log_on_user` raises for team accounts, as it does for anonymous shadows.
2. **Credential records**: a `RefusesTeamAccounts` model concern blocks creating or changing `UserPassword`, `UserSecondFactor`, `UserSecurityKey`, `UserAssociatedAccount`, `Oauth2UserInfo`, `SingleSignOnRecord`, `ApiKey`, `UserApiKey` (except R10), `EmailToken`, `EmailChangeRequest`, secondary `UserEmail` and `McpOauthAuthorization`. Guarding the models covers controllers, admin tools, SSO sync and plugins at once.
3. **Matching**: `User.find_by_email` skips active team accounts, so no provider, SSO payload, email login or incoming email resolves to one (FR-015, FR-016). `NewPostManager` also refuses `via_email` for a team account. Uniqueness checks query `UserEmail` directly and still see the address.

**Conversion** removes: password, all second factors, security keys and passkeys, associated accounts, OAuth2 info, the SSO record, email tokens and login codes, email change requests, secondary emails, API keys, user API keys, MCP authorizations and tokens, push subscriptions, sessions (including anonymous-mode ones), reply-by-email keys and unsubscribe keys. It fires `:team_account_converted` so plugins can revoke their own.

**Also refused while an account is a team**: granting admin, impersonation, merging, anonymizing, deleting, deactivating by self-service, entering anonymous mode, acting as a DiscourseConnect provider identity, and authorizing MCP clients. Granting moderator is refused if the team group has email-domain joining (FR-020).

**Concurrency**: conversion and reversion run inside `with_credential_lock`, which login, key creation and password reset already use. A login in flight cannot survive conversion.

## R10. Mobile app connection (FR-047)

**Decision**: A switched manager may authorize a user API key only when the redirect is `discourse://auth_redirect` and the scopes are limited to `notifications`, `session_info`, `push` and `message_bus`. The key stores `acting_user_id` and `team_account_id`.

- Every use re-checks the role, exactly like a switched token.
- It expires after the site's `maximum_session_age` without use. It is revoked with the manager's "log out everywhere", on role loss and on reversion, and cannot be un-revoked.
- `one_time_password` is dropped from the granted scopes. It would turn an app key into a browser login.
- Re-connecting replaces only that manager's key for the client, not another manager's.
- `push_clients_for` skips keys whose manager no longer qualifies, and applies the notification rules in R11.

**External dependency**: DiscourseHub currently requests `one_time_password` and must accept its absence. In-app switching needs no app change because the app shows the web interface.

## R11. Notifications

**Decision**: Read the team account's existing notifications through a visibility rule; do not copy them to members. "Read for the whole team" (FR-055) then needs no synchronization.

- **Managers**: `Notification::Feed.new(borrowed_team_user)` filters by what the restricted identity can see, minus staff-only types (`admin_problems`, `new_features`, `upcoming_change_*`, reviewable mentions) unless the manager is staff.
- **Writers**: an **allowlist** of types, and the notification must point at a regular, visible post in a non-private topic that is in a team category or visible to the writer. Anything without a topic is withheld, including consolidated likes (which can include private messages), badges and chat. New notification types are therefore hidden from writers until someone allows them.
- The same relation serves the list, the count, "mark read" and "mark all read", so nobody can affect a notification they cannot see.
- **Live updates**: publish a content-free message to `/team-account/:id/notifications`, limited to the group, and let clients refetch their own count after a random delay. Computing 140 individual counts per notification would not scale.

**Email** (FR-056): `Jobs::UserEmail` resolves the address at send time from the group's current first incoming address and skips if there is none. Only an allowlist of public-content types is sent, and only for topics that are in a team category or publicly readable. Reply keys, unsubscribe links and digests are omitted. `Email::Receiver` drops messages whose `Message-ID` is in `EmailLog`, so mail to that address is not re-imported.

## R12. Group rules

**Decision**: Enforce on the `Group` model, because group settings are changed from at least five places (group page, admin, MCP tool, importer, plugins).

- Validation: a group backing an active team cannot have `public_admission`. `before_destroy` aborts.
- `GroupUpdater` offers `automatic_membership_email_domains` only to admins for a team group; today moderators can set it with `moderators_manage_groups`. Validation refuses domains when the team account is a moderator.
- **Confirmed addresses**: `User#email_confirmed?` returns true when a user has no email tokens at all, and `automatic_membership_users` also matches secondary addresses. For team groups both joining paths instead require a confirmed `EmailToken` for the matching address, or a matching verified SSO address.
- `can_edit_group?` is false for a team account on any team-backed group, so switched managers must switch back first (FR-023).
- Role lookups always exclude team accounts.
- Removing an owner or member enqueues `EndTeamAccess`, which destroys affected switched sessions and app keys. This is cleanup; the per-request check is what enforces access.

## R13. Logging and metrics

- Conversion, reversion, review-setting and category changes: new `UserHistory` staff actions with previous and new values.
- Staff actions in a switched session: `acting_user_id` is the person, and new column `user_histories.acting_as_user_id` is the team account (FR-028).
- Switches: new `GroupHistory` actions `switch_to_team_account` and `switch_back_from_team_account`. Shown on the Team tab, because the group log page is not visible to every moderator.
- Metrics (FR-067): four admin reports built from `team_account_attributions`, `team_accounts` and `reviewable_histories`.

## R14. Drafts and live indicators

- **Composing as the team**: the draft is saved under the writer's own account with the chosen team in its data, so it is private already. `PostCreator` and `PostRevisor` advance the draft sequence of `BorrowedIdentity#draft_user`, which is the person, not the team.
- **Switched sessions**: drafts would be stored on the team account and shared by all managers, contradicting FR-035. A nullable `acting_user_id` on `drafts` and `draft_sequences`, included in the unique key, keeps them apart. Suffixing `draft_key` was rejected: it is limited to 40 characters and parsed for topic ids.
- **Presence**: the composer does not enter any `discourse-presence` channel while the team is selected, and leaves it when the choice changes. The choice is resolved before the first entry so a remembered team never flashes the writer's name.

## R15. API style

**Decision**: Ordinary Rails JSON endpoints and `ApplicationSerializer`, matching posts, groups, reviewables and notifications.

**Rationale**: The JSON:API Kit is owned separately (`CODEOWNERS`, `CLAUDE.md`). Its current resources are minimal, and posts are not served through it. This feature needs no Kit change.

## R16. Files with other owners

`permission_acl` is overridden on the borrowed instance, so `app/models/access_control_list.rb` is not edited. Banner, menus and forms use existing `ui-kit` and FormKit components. No file listed in `CODEOWNERS` needs to change.
