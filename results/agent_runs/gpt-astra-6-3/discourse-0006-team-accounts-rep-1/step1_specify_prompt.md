$speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/discourse.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# PRD — Team Accounts: post, reply and manage messages as a shared community account

| | |
|---|---|
| **Status** | Approved for build |
| **Product manager** | Priya N. |
| **Engineering lead** | Tomás R. (Core — Users & Sessions) |
| **Design** | Hanna V. |
| **Contributing teams** | Core — Posting, Core — Review Queue, Mobile (DiscourseHub) |
| **Design-partner review** | 2026-12-03 (notes in Appendix A) |
| **Build start** | 2027-01-11 |
| **Beta (design partners, behind flag)** | 2027-02-22 |
| **General availability** | 2027-04-05 (Discourse 2027.4) |

---

## 1. Summary

Most established communities have one or more *official* accounts — `@Support`, `@ModTeam`, `@KestrelRobotics`, `@Announcements` — that several people post from. Discourse has no concept of this today, so communities share a password (and a single second factor) among five to forty people, or ask an admin to impersonate the account.

**Team Accounts** turns an existing Discourse account into a team account that a group of people can use from their *own* logins:

- **Post as the team.** Team members pick the team in the composer and reply, create topics and edit the team's posts without leaving their own account.
- **Switch to the team.** Team managers can switch their browser into the team account to work its inbox, preferences and notifications, and switch back.
- **Review before publish.** Teams that speak for a regulated brand can require a manager to approve what goes out under the team's name.
- **One voice, with internal attribution.** Readers see the team. The team can see which of its people wrote each post.

## 2. Background and problem

- In the 2026 hosted-customer survey, **41% of Business and Enterprise sites** said they share the password of at least one account. 12 sites told us the shared account is a moderator account, because "the staff badge is the whole point".
- Support has logged **186 tickets in 2026** about shared accounts: lost second-factor devices locking an entire support team out (61), "who wrote this?" disputes (38), and requests to "post as a group" (52).
- Shared passwords break our own security features: login notifications go to one mailbox nobody reads, the suspicious-login email fires constantly, and `UserAuthToken` session limits sign people out of each other.
- Admin impersonation is not a substitute: it requires an admin, is disabled on most hosted sites (`allow_impersonation`), and its time limit signs people out mid-shift.

Design partners (Appendix A) were consistent: *"We want @Support to stay one account with one history — we just want our people to stop sharing a password."* (Kestrel Robotics) and *"Our moderators post as @ModTeam so the angry ones go after the badge, not the person."* (Ridgeline Games).

## 3. Goals and non-goals

### Goals

- **G1 — No shared passwords.** Everybody who acts for a team does so from their own account, with their own second factor.
- **G2 — One voice to the community.** Readers see the team account as the author of team posts. Who on the team wrote a given post is visible to the team's managers and to staff, not to the community.
- **G3 — Writers write; managers run the account.** Writers post and edit as the team in the team's categories. The team's personal messages, preferences and settings are handled by managers.
- **G4 — Approved means approved.** On teams with review before publish, nothing goes out under the team's name that a manager has not approved.
- **G5 — Zero migration effort.** A site that already has `@Support` keeps the same account, username, avatar, badges, post history, trust level and group memberships after conversion.
- **G6 — Low admin overhead.** After the initial conversion, the team runs itself; admins are not in the loop for day-to-day staffing changes.

### Non-goals

- Posting as a *group* without a backing user account (we considered and rejected "group as author"; see §13).
- Team chat channels. Chat support is a follow-up (2027.6).
- Per-writer permissions inside one team. A team has two roles, writer and manager.
- Changing admin impersonation or anonymous mode.

## 4. Personas and access

| Persona | Who they are | What they can do with a team |
|---|---|---|
| **Site admin** | Existing Discourse admin | Converts an account into a team account, links it to a team group, can revert a team account to a normal account. |
| **Team manager** | An **owner** of the team group. Often a community lead or a senior volunteer; not necessarily staff. | Everything a writer can do, plus switch to the team account, and manage who is on the team from the group page. |
| **Team writer** | A **member** of the team group. | Post as the team, edit the team's posts, see the team's notifications in their own menu. |
| **Community member** | Everybody else, including anonymous visitors | Sees the team account as the author of team posts. |

Managers and writers keep their own trust level, badges and identity for everything they do as themselves.

## 5. User flows

### 5.1 Admin converts an account

1. Admin opens **Admin > Users > @Support > Team account** and clicks **Convert to team account**.
2. Admin picks the **team group** (an existing group or a new one, created pre-filled as "support-team") and the **team categories**: the categories where the team's writers answer (e.g. *Help*, *Hardware*, *Announcements*).
3. On confirmation, the account's password and second factors are removed and its email address is replaced by the team group's incoming email (if any) or a no-reply placeholder. Its existing sessions are logged out.

### 5.2 Writer replies as the team

1. A writer opens a topic in one of the team categories and clicks **Reply**.
2. The composer shows an author picker: *Me* or *@Support*. Picking *@Support* shows the team avatar in the composer header.
3. The writer posts; the post appears under `@Support`.
4. If the team has **review before publish** on, step 3 places the post in the review queue for the team's managers instead (§6.5).

### 5.3 Writer edits a team post

1. Any team post shows an **Edit** button to every writer and manager of the team.
2. The composer opens with the post's current text, loaded through the team account (§7.3), and saves the edit as the team.

### 5.4 Manager switches to the team

1. In the user menu, a manager clicks **Switch to @Support**.
2. The browser is now signed in as `@Support` (same mechanism as anonymous mode, §7.2). A thin banner "You are working as @Support — Switch back" is shown on every page.
3. The manager reads the team's messages, answers them, changes the team's avatar or notification preferences, and switches back.

### 5.5 Team page

The team group's page gets a **Team** tab listing writers and managers, the team categories, the review setting and recent team posts with who wrote each one.

## 6. Functional requirements

### 6.1 Conversion

- **FR-1.** Converting keeps the account's id, username, name, avatar, title, flair, badges, trust level, group memberships and **staff status** — a moderator account stays a moderator account, so its posts keep the staff badge and staff colour that communities rely on (G5).
- **FR-2.** A team account cannot sign in by password, email link, social login or DiscourseConnect. It is only reachable by posting as it or switching to it.
- **FR-3.** A team account has exactly one team group. A group backs at most one team account.
- **FR-4.** Reverting a team account (admin only) restores a normal account with no password; the admin sends a password reset to a new email address.

### 6.2 Who is on the team

- **FR-5.** The team is the team group. Members of the group are **writers**; owners of the group are **managers**. There is no separate list to keep in sync — adding someone to the group, or making them an owner, is how they join the team (G6).
- **FR-6.** All of the group's existing membership features keep working for the team group as they do for any group — adding members from the group page, membership requests, "allow users to join/leave the group freely", and automatic membership by email domain — so onboarding a new support agent is exactly what it is today.
- **FR-7.** Removing someone from the group, or removing their ownership, removes them from the team. The **Post as**, **Edit** and **Switch** options disappear on their next page load because those options are computed from group membership.

### 6.3 Posting as the team

- **FR-8.** In topics in the team categories, the composer offers the team in the author picker to its writers and managers. The picker is not shown elsewhere.
- **FR-9.** A post made as the team is created as the team account in every respect — it counts toward the team account's post count, notifications are sent from the team account, and the team account's permissions apply. In particular, if the team account can post in a topic, the post goes through, even if the writer couldn't post there as themselves (for example, a closed announcement topic, or a category the writer's trust level doesn't reach). Support teams told us this is the main reason they use the shared account today.
- **FR-10.** Posting as the team uses the team account's rate limits and slow-mode settings, not the writer's.

### 6.4 Editing as the team

- **FR-11.** Writers and managers can edit any post by the team account. This is how teams keep long-lived answers and pinned FAQ posts up to date after the original author has moved on.
- **FR-12.** Edits as the team follow the normal edit rules for the team account (edit time limits, grace period, locked posts), evaluated for the team account.

### 6.5 Review before publish

- **FR-13.** Managers can turn on **Review before publish** on the Team tab. When it is on, new topics and replies posted as the team by writers are placed in the review queue as queued posts, visible to the team's managers (and staff), who approve or reject them. Posts made by managers publish directly.
- **FR-14.** Edits to published team posts are not queued, so a typo fix or a corrected link goes out immediately. As with any edit, small edits made within the site's editing grace period are folded into the post without creating a new revision.
- **FR-15.** Approving a queued post publishes it as the team account at the approval time.

### 6.6 Switching

- **FR-16.** Managers (only) can switch to the team account from the user menu, on web and in the DiscourseHub app. Switching back returns them to their own account.
- **FR-17.** While switched, the manager can do anything the team account can do: read and answer the team's personal messages, change its preferences, avatar and notification settings, and connect the DiscourseHub app to the team account so that team notifications arrive on the manager's phone.
- **FR-18.** A switched session behaves like any other session on the site — same lifetime, same "remember me" behaviour — so managers on a long shift aren't signed out the way they are with impersonation today.

### 6.7 Notifications

- **FR-19.** Writers and managers see a **Team** tab in their own notification menu with the team account's notifications (every notification the team account receives, with the usual title and excerpt), so mentions and replies to the team are picked up quickly by whoever is online. Marking one read marks it read for the team.
- **FR-20.** Team notification emails go to the team group's incoming email, if one is configured.

### 6.8 Attribution

- **FR-21.** Every team post records the person who wrote it. Team posts show a small "written by @alice" line under the post to people who can see the team group's members, so the team can see at a glance who is handling what (§5.5).
- **FR-22.** The Team tab on the group page lists recent team posts with their writer, visible to the same people as the group's member list.

## 7. System design

### 7.1 Components

| Component | New / reused | Notes |
|---|---|---|
| `TeamAccount` model + `TeamAccounts::Convert`, `TeamAccounts::Revert` services | New | `Service::Base` services, admin-only. |
| `TeamAccounts::Membership` | New | Derives role from `group_users` (owner → manager, member → writer); no cache, read per request. |
| Composer author picker | New | Sends `as_team_account_id` with the create/update request. |
| `PostsController#create`, `#update`, `#show` | Reused | Accept `as_team_account_id`. |
| `PostCreator`, `PostRevisor`, `NewPostManager` | Reused | Run with the team account as the user. |
| Switch | Reused | Anonymous-mode session exchange. |
| `ReviewableQueuedPost` | Reused | Queued team posts. |
| Notification menu Team tab | New | Reads the team account's `notifications`. |

### 7.2 Switching

Switching reuses the session exchange that anonymous mode already does in `UsersController#toggle_anon`: the manager's browser session is exchanged for a new `UserAuthToken` for the team account, and switching back exchanges it again for a session of the manager. We store the manager's user id on the new token (`switched_from_user_id`) so the team account's **Sessions** list shows "Signed in by @alice via Switch". The team token is an ordinary `UserAuthToken` and is subject to `maximum_session_age` and the rotation rules like every other session (FR-18). In DiscourseHub, switching creates a user API key for the team account through the existing user API key flow.

### 7.3 Acting as the team without switching

Writers stay signed in as themselves. When a create, update or show request carries `as_team_account_id`:

1. `TeamAccounts::Membership` confirms the signed-in user is a writer or manager of that team.
2. The request continues with the team account as the acting user: `PostCreator` / `PostRevisor` are called with the team account, and the Guardian used for the topic or post is the team account's Guardian (FR-9, FR-12). This keeps a single permission model — whatever the team account can do, the request can do — and avoids a second set of rules.
3. For `#show` (used by the composer to load a post's raw text for editing, FR-11) the post is serialized for the team account, including `raw`.
4. The writer's id is stored in `team_post_authors` (§8) on create, and as the `user_id` of the `PostRevision` on edits, so post history shows who really changed what.

The author picker (FR-8) only appears in team categories; the server accepts `as_team_account_id` on any topic or post the team account can act on, so editing the team's older posts after a recategorisation keeps working.

### 7.4 Review queue

`NewPostManager` gets one more check: if the acting user is a team account with review before publish on, and the real author is a writer, the post is queued as a `ReviewableQueuedPost` with `created_by` = team account and the writer stored in the payload. The queued post is visible to the team's managers through a reviewable scope on the team group. Edits go straight through `PostRevisor` (FR-14).

### 7.5 Notifications

The Team tab requests `/notifications?team_account_id=…`, which returns the team account's notifications for users who are writers or managers of that team. The menu badge combines personal and team unread counts.

## 8. Data model

```
team_accounts
  id                       bigint PK
  user_id                  int  FK users, unique       -- the team account
  group_id                 int  FK groups, unique      -- the team group
  category_ids             int[]                       -- team categories (author picker)
  review_before_publish    boolean default false
  converted_by_id          int  FK users
  created_at, updated_at

team_post_authors
  post_id                  int  FK posts, PK
  team_account_id          bigint FK team_accounts
  author_user_id           int  FK users               -- the writer
  created_at

user_auth_tokens
  + switched_from_user_id  int  null                   -- manager who switched
```

`PostSerializer` adds `team_written_by` (username and avatar of `author_user_id`) when the current user can see the team group's members (`Guardian#can_see_group_members?`), matching FR-21.

## 9. Integrations and API

- `POST /posts`, `PUT /posts/:id`, `GET /posts/:id` accept `as_team_account_id` for session and API-key callers.
- `POST /admin/users/:id/team_account` and `DELETE /admin/users/:id/team_account` (admin API).
- `PUT /groups/:id/team` (managers): `review_before_publish`, `category_ids`.
- Webhooks: existing `post_created` / `post_edited` payloads gain `team_written_by` for API consumers with the matching scope.

## 10. Permissions summary

| Action | Who |
|---|---|
| Convert / revert | Site admins |
| Change team categories, review setting | Team managers, staff |
| Add / remove writers | Team managers (group owners), via the group page |
| Make someone a manager | Whoever can add group owners today |
| Post as team, edit team posts | Writers and managers |
| Switch to team | Managers |
| Approve queued team posts | Managers, staff |
| See "written by" | Anyone who can see the team group's members |

## 11. Rollout and configuration

- Site setting `team_accounts_enabled` (default off during beta, on at GA), admin-editable.
- Site setting `team_accounts_max_per_site` (default 10).
- The team group keeps all its existing settings at conversion (visibility, member-list visibility, join/leave freely, membership requests, automatic membership by email domain). We deliberately don't change group settings during conversion so that the team page looks exactly as it did before.
- Beta: Ridgeline Games, Kestrel Robotics, Northfield Credit Union, Larkspur Language Academy.

## 12. Metrics and logging

- Staff action log: conversion, revert, review setting changes (`team_account_converted`, `team_account_reverted`, `team_review_setting_changed`).
- Group action log (existing): members added/removed, owners added/removed — this is the team's staffing history.
- Product metrics: team posts per week, share of team posts by number of distinct writers, % of teams with review on, median time-to-approval.
- Success: by 2027-07-01, 60% of beta sites have stopped sharing a password (survey), and shared-account support tickets drop by half.

## 13. Open questions

1. Should the author picker remember the last choice per topic? (Design leaning yes.)
2. "Group as author" without a backing account was rejected because badges, post counts and profiles all assume a user; revisit after GA?
3. Should the Team tab show approval latency per manager?
4. Do we need a per-team cap on the number of writers for very large groups? (Ridgeline's mod group has 140 members.)

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Ridgeline Games | Gaming community, 2.1M members | Moderators post as `@ModTeam` (a moderator account) so harassment targets the badge, not the person; 140-person volunteer mod group | Jo Abara, Community Director |
| Kestrel Robotics | Open-hardware vendor, support forum | 22 support agents and volunteers answer as `@KestrelSupport`; stop sharing one password and one TOTP phone | Dev Malhotra, Head of Support |
| Northfield Credit Union | Regulated financial co-op, member forum | Every post under `@Northfield` approved by compliance before it goes out | Carla Mendes, Digital Channels |
| Larkspur Language Academy | Education, 40 tutors | Tutors join the `@Tutors` team automatically when they sign up with a school email address | Sam Ito, Online Programs |
</prd>
