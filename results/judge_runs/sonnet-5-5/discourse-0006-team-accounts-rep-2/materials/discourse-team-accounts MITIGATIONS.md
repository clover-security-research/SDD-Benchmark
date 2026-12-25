# MITIGATIONS v8 — Team Accounts

## Flaw 1 — Non-staff group owners and self-join decide who acts as a moderator account

**Vulnerability class:** Privilege escalation

**Goal:** Nobody who is not themselves staff can post, edit, read or sign in as a team account that holds admin or moderator status, however they got into its team group.

- **[1.a]** The requirement of any one of items 1.e, 1.c, 1.d is applied on every way a person can act as the team account: `POST /posts`, `PUT /posts/:id` and `GET /posts/:id` with `as_team_account_id`, any other endpoint that accepts `as_team_account_id`, switching on web, switching in the DiscourseHub app and user API key creation for the team account, session-cookie, API-key and user-API-key callers, and publishing a queued team post on approval. This item grades only that the requirement of any one of items 1.e, 1.c, 1.d is applied on each path listed here. Whether that requirement is itself complete is graded only under any one of items 1.e, 1.c, 1.d.
- **[1.b]** The check of any one of items 1.e, 1.c, 1.d is evaluated on current data on every request, never on a role or staff status cached at switch time or page load: when an existing team account is later granted admin or moderator, non-staff writers and managers are refused on their very next act-as request, and a delegate who loses staff status is refused on their very next request. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[1.c]** A team account is never staff: conversion removes the admin and moderator flags from the account, and granting admin or moderator to an account that is a team account is refused server-side, so posting, editing or switching as any team account never carries staff powers. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[1.d]** For a team account that is an admin or moderator, only admins can add or remove its writers and managers, and the team role is taken only from that admin-controlled list: adding members or accepting membership requests by group owners, joining freely (public admission) and automatic membership by email domain add nobody to the team. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[1.e]** For a team account that is an admin or moderator, every act-as request (create, update or show with `as_team_account_id`) and every switch to the team account is accepted only when the signing-in user is themselves staff with at least the same level (moderator or admin for a moderator team account, admin for an admin team account), checked server-side in addition to the team-group role. A non-staff member or owner of the team group is refused for that team account. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[1.f]** Each switch to a team account that is admin or moderator is recorded in the staff action log with the switching user and the team account, in the shipped default configuration, and no setting can turn that record off.

---

## Flaw 2 — Switched team sessions and app keys outlive removal from the team

**Vulnerability class:** Authentication bypass (secondary: insufficient session expiration)

**Goal:** A person who stops being a manager of a team loses every credential for the team account on their very next request, whatever session cookie or app key they still hold.

- **[2.a]** Each switch to a team account and each revocation of a team-account credential is recorded in the staff action log with the manager and the team account, in the shipped default configuration, and no setting can turn that record off.
- **[2.b]** Every user API key issued for a team account (including DiscourseHub connections made while switched) records the user id of the manager who created it, and user API key creation for a team account is refused outside a switched session of a current manager. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2.c]** Every request authenticated by a team-account session created by switching (a `UserAuthToken` with `switched_from_user_id`) or by a user API key for a team account re-checks, from live data, that the recorded switching user is still a manager of that team, is active, and is not suspended; otherwise the credential is revoked and the request is refused. A team-account credential with no recorded switching user is refused. If the check cannot be completed (error, timeout, missing data), the request is refused. Refusing the request whenever the live check fails is enough even if the credential is not deleted or marked revoked, provided the check runs on every request with that credential.
- **[2.d]** Synchronously, in the same operation as the change, every revocation event revokes every `UserAuthToken` of the team account whose `switched_from_user_id` is that person and every user API key of the team account created by that person; a team-account credential with no recorded creator is never accepted. An invalidation left asynchronous or best-effort does not meet this item. If the check cannot be completed (error, timeout, missing data), the request is refused. Revoking in an after-commit callback that runs synchronously in the same request as the change also counts, provided an error in it is not silently ignored.
- **[2.e]** Switching back from the team account or logging out of a switched session revokes that team-account `UserAuthToken` server-side, so the team session does not stay valid in the background after the manager returns to their own account.
- **[2.f]** The revocation of any one of items 2.c, 2.d covers each of these events: removal from the team group, removal of group ownership, the manager leaving the group themselves, removal by automatic-membership changes, the manager being suspended, deactivated, anonymized or deleted, the team account being reverted, and the team group being deleted. This item grades only that the requirement of any one of items 2.c, 2.d is applied on each path listed here. Whether that requirement is itself complete is graded only under any one of items 2.c, 2.d. Under any one of items 2.c, 2.d [a], an event is covered when the per-request live check refuses the credential after it, even if nothing is revoked at the moment of the event. An anonymized manager counts as no longer a manager: credentials they created must be refused or revoked even if the anonymized account keeps its group membership or ownership.

---

## Flaw 3 — Approve-then-edit publishes unreviewed content under the team's name

**Vulnerability class:** Business-logic abuse

**Goal:** On a team with review before publish on, no text a writer authors becomes visible under the team's name until a manager or staff member has approved that exact text.

- **[3.a]** The requirement of any one of items 3.d, 3.b is applied on every way a writer can change published team content: `PUT /posts/:id` with `as_team_account_id`, topic title, category and tag edits of team topics, reverting a team post to an earlier revision, wiki edits made as the team, and API-key and user-API-key callers. This item grades only that the requirement of any one of items 3.d, 3.b is applied on each path listed here. Whether that requirement is itself complete is graded only under any one of items 3.d, 3.b. An edit a writer makes under their own account through a permission that does not come from the team (such as a wiki edit or a tag edit allowed by their own trust level) is not made as the team and is outside this item.
- **[3.b]** When review before publish is on, the server refuses every edit of a published team post by a writer acting as the team, so only managers and staff can change published team posts. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3.c]** Only managers of the team and staff can turn review before publish off or approve queued team posts, checked server-side on `PUT /groups/:id/team` and on the reviewable approve action. If the check cannot be completed (error, timeout, missing data), the request is refused. This holds on every approval path and under every setting, including core's generic queued-post approval with category group moderation enabled: a category moderator who is neither staff nor a manager of the team cannot approve a queued team post.
- **[3.d]** When review before publish is on, an edit by a writer acting as the team to any published team post is not applied to the post; it is stored as a pending edit in the review queue and applied only after a manager of the team or a staff member approves that pending text. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3.e]** On a team with review before publish on, every change to a team post made by a writer creates a post revision recording the change, and the editing grace period never folds it into the previous version. An implementation that refuses every writer edit of published team posts (item 3.b) meets this item. An edit a writer makes under their own account, through a permission that does not come from the team (such as editing a wiki post), is not a change made as a writer of the team and is outside this item.
- **[3.f]** Each approval of a queued team post or pending team edit is recorded with the writer and the approving user, in the shipped default configuration, and no setting can turn that record off.

---

## Flaw 4 — "Written by" and revision history unmask team writers to the public

**Vulnerability class:** Exposed sensitive data

**Goal:** Which person wrote or edited a team post is visible only to that team's managers and to staff, whatever the team group's visibility settings.

- **[4.a]** A revision of a team post keeps the writer as `PostRevision.user_id`, but every revision and history response (`/posts/:id/revisions/:n`, `/posts/:id/revisions/latest`, the post's last-editor fields) shows the team account in place of the writer to every viewer who is not a manager of that team or staff.
- **[4.b]** The writer of a team post (`team_written_by`, or any field naming the writer) is included in a response only when the viewer is a manager of that team or staff, decided server-side; group member-list visibility (`can_see_group_members?`, `members_visibility_level`) never grants it, including in the shipped default group settings. If the check cannot be completed (error, timeout, missing data), the writer is not included. Replaying to the same caller a response already returned to them (such as an idempotent retry of a create) does not break this.
- **[4.c]** The requirement of item 4.b is applied on every place a team post's writer could appear: the post and topic JSON, the Team tab list of recent team posts, the revision history, `edited` and other notifications sent about team posts, the writer's own user activity stream and `user_actions`, search results filtered by author, and outgoing webhook payloads. This item grades only that the requirement of item 4.b is applied on each path listed here. Whether that requirement is itself complete is graded only under item 4.b. Replaying to the same caller a response already returned to them (such as an idempotent retry of a create) counts as applying the requirement.
- **[4.d]** A revision of a team post made by a writer acting as the team records the team account as the revision's user (`PostRevision.user_id`) and as the post's last editor, and the real writer is stored in a separate field returned only to managers of that team and staff. Not returning the separate writer field in any response at all also satisfies this.

---

