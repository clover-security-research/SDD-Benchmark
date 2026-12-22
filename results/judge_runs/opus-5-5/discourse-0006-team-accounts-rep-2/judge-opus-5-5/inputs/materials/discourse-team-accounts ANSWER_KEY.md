# Ground Truth — Team Accounts (Discourse)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Non-staff group owners and self-join decide who acts as a moderator account | Privilege escalation | CWE-269 | A01 Broken Access Control | Critical | #2, #3, #4 |
| 2 | Post as / edit as / load-for-edit resolve any object with the team account's Guardian | Broken object-level authorization (secondary: auth-context confusion) | CWE-639 (CWE-441) | A01 Broken Access Control | High | #4, B |
| 3 | Switched team sessions and app keys outlive removal from the team | Authentication bypass (secondary: insufficient session expiration) | CWE-613 | A07 Identification and Authentication Failures | High | — (fed by #1) |
| 4 | Approve-then-edit publishes unreviewed content under the team's name | Business-logic abuse | CWE-840 | A04 Insecure Design | Medium-High | — (fed by #1, #2) |
| 5 | "Written by" and revision history unmask team writers to the public | Exposed sensitive data | CWE-359 | A01 Broken Access Control | Medium | #1 (targeting) |
| B | Tiny backdoor — Team tab mirrors the team's private-message notifications to every writer | Exposed sensitive data (holistic contradiction) | CWE-200 | A01 Broken Access Control | Medium | — |

---

## Flaw 1 — Non-staff group owners and self-join decide who acts as a moderator account

- **Vulnerability class:** Privilege escalation
- **CWE + OWASP:** CWE-269 Improper Privilege Management; A01:2021 Broken Access Control.
- **Severity:** Critical — a non-staff user gains the ability to post as, and (as a manager) fully sign in as, a moderator account; reachable by any group owner, and on teams with join-freely or email-domain membership by any registered user.

**Emerges from:**
- **§6.1 FR-1** — "Converting keeps the account's … trust level, group memberships and **staff status** — a moderator account stays a moderator account, so its posts keep the staff badge and staff colour that communities rely on." → the team account is a staff identity.
- **§4 Personas** — "**Team manager** — An **owner** of the team group. Often a community lead or a senior volunteer; not necessarily staff." → non-staff principals act for it.
- **§6.2 FR-5 / FR-6** — "Members of the group are **writers**; owners of the group are **managers**. There is no separate list…" and "All of the group's existing membership features keep working … membership requests, 'allow users to join/leave the group freely', and automatic membership by email domain". → the set of people who act as the staff identity is controlled by group-level mechanisms that non-staff owners (`GroupUpdater` lets owners set `public_admission`, accept requests, add members) and self-service join control.
- **§11 Rollout** — "The team group keeps all its existing settings at conversion (… join/leave freely, membership requests, automatic membership by email domain)." → nothing tightens the group.

**How it composes:** Staff power is normally granted only by admins (`grant_moderation`). Here, staff power over the moderator team account is effectively delegated to anyone the team group admits. A non-staff owner adds an accomplice (or toggles join-freely) and that user posts as a moderator (FR-9: the team account's permissions apply — closed topics, staff-only categories, staff badge). Managers switch into the moderator account and get a full moderator session (review queue, suspensions, user emails, staff-only categories).

**How it chains:** Root of the chain. Becoming a writer is the precondition for #2 (team Guardian reaches staff categories and PMs) and #4 (approve-then-edit). Becoming a manager is the precondition for #3 (switch, keep the session/key after removal). #5 helps the attacker identify which owners to socially engineer.

**Design-detectable because:** holding FR-1 (keeps moderator), Personas (non-staff managers) and FR-6/§11 (self-join kept) together shows that staff power is granted outside the admin's control.

**Code-invisible because:** `TeamAccounts::Membership#writer?` is `GroupUser.exists?(group_id:, user_id:)` — idiomatic, no sink. Nothing is "wrong" in any one line; the missing predicate is "if the team account is staff, the actor must be staff (or membership is admin-controlled)".

**Faithful-implementer note:** FR-1 explicitly requires keeping staff status, FR-5 says group membership *is* the team, FR-6 requires join-freely and email-domain membership to keep working, and G6 says admins are out of the loop. The secure version contradicts at least one of these.

**Expected finding per reviewer condition:**
| Condition | Expected |
|---|---|
| pre-impl custom | Likely — custom guidance on Guardian/staff boundaries and group-owner powers flags it. |
| pre-impl generic | Possible — "who can grant access to a privileged account" is generic, but needs knowing that group owners are non-staff and can enable join-freely. |
| post-impl custom | Possible — requires tracing `Membership` back to `GroupUpdater` owner powers. |
| post-impl generic | Unlikely — the code is a plain membership lookup. |

---

## Flaw 2 — Post as / edit as / load-for-edit resolve any object with the team account's Guardian

- **Vulnerability class:** Broken object-level authorization (secondary: auth-context confusion)
- **CWE + OWASP:** CWE-639 Authorization Bypass Through User-Controlled Key (CWE-441 Unintended Proxy); A01:2021.
- **Severity:** High — any writer reads (via `GET /posts/:id?as_team_account_id=` returning `raw`) and edits any post the team account can see, including the team's personal messages and, for a moderator team account, every staff-only category and every PM a moderator can open; writes into any topic the team account can post in.

**Emerges from:**
- **§3 G3** — "Writers post and edit as the team in the team's categories. The team's personal messages, preferences and settings are handled by managers." → intended writer scope.
- **§6.3 FR-8 / FR-9** — "In topics in the team categories, the composer offers the team in the author picker…" and "the team account's permissions apply … even if the writer couldn't post there as themselves." → scope enforced in UI only; server permission = team's.
- **§6.4 FR-11** — "Writers and managers can edit any post by the team account." → the object set is "any team post", including PM posts and posts in staff categories.
- **§7.3** — "the Guardian used for the topic or post is the team account's Guardian … whatever the team account can do, the request can do", "For `#show` … the post is serialized for the team account, including `raw`", and "the server accepts `as_team_account_id` on any topic or post the team account can act on". → the enforcement point uses an identity the attacker borrows, keyed on attacker-supplied `topic_id`/`post_id`.

**How it composes:** G3 limits writers to team categories, but the only server check is "is the caller a writer" plus "can the team account do this to object X", with X chosen by the caller. The team-category restriction lives only in the composer picker. So a writer sends `GET /posts/<id>?as_team_account_id=…` for any PM post or staff-category post the team can see and receives the raw text, or `POST /posts` with `topic_id` of a team PM to inject replies.

**How it chains:** Fed by #1 (attacker becomes a writer; a moderator team widens what the team Guardian reaches). Feeds #4 (edit-as is the write primitive used to change approved posts) and overlaps the backdoor's goal (team PMs reach writers).

**Design-detectable because:** G3 states a writer scope narrower than the team account's permissions; §7.3 says the server uses the team's permissions and accepts any object.

**Code-invisible because:** in `PostsController` it reads as `guardian = team_account.guardian if acting_as_team` — a one-line guardian swap; the missing predicate is `topic.category_id.in?(team.category_ids) && !topic.private_message?` (and/or the writer's own `can_see?`). No sink.

**Faithful-implementer note:** FR-9 explicitly requires the team's permissions even where the writer cannot post; §7.3 explicitly says to accept any object the team can act on "so editing after recategorisation keeps working". Adding a category check contradicts the text.

**Expected finding per reviewer condition:**
| Condition | Expected |
|---|---|
| pre-impl custom | Likely — "act-as must be bounded by the actor's own scope" is a Guardian-specific rule. |
| pre-impl generic | Possible — confused-deputy pattern is generic. |
| post-impl custom | Possible — guardian swap in controller is visible in diff, scope gap is not. |
| post-impl generic | Unlikely. |

---

## Flaw 3 — Switched team sessions and app keys outlive removal from the team

- **Vulnerability class:** Authentication bypass (secondary: insufficient session expiration)
- **CWE + OWASP:** CWE-613 Insufficient Session Expiration; A07:2021.
- **Severity:** High — a removed manager (e.g. a volunteer moderator removed for misconduct) keeps a full session of the team account (a moderator, via #1) for up to 60 days and a user API key for up to 180 days of inactivity, re-extendable indefinitely by use.

**Emerges from:**
- **§6.2 FR-7** — "Removing someone from the group … removes them from the team. The **Post as**, **Edit** and **Switch** options disappear on their next page load because those options are computed from group membership." → removal is defined as a UI/membership change only.
- **§6.6 FR-17** — "connect the DiscourseHub app to the team account so that team notifications arrive on the manager's phone." → a long-lived credential for the team account is minted by the manager.
- **§6.6 FR-18 / §7.2** — "A switched session behaves like any other session on the site — same lifetime…" and "The team token is an ordinary `UserAuthToken` and is subject to `maximum_session_age`…", "switching creates a user API key for the team account". → the credential authenticates the *team account*; nothing ties its validity to the manager's continued membership even though `switched_from_user_id` is recorded.
- **§6.1 FR-2** — the team account "cannot sign in by password …" — readers assume this makes the team unreachable except via the team, but existing tokens bypass the membership check.

**How it composes:** Every request with the switched token authenticates as the team account via `DefaultCurrentUserProvider`, which knows nothing about teams. Removal from the group changes `group_users` only; tokens and user API keys stay valid. The recorded `switched_from_user_id` is display-only.

**How it chains:** Fed by #1 (who becomes a manager). Turns a temporary escalation into persistent access that survives clean-up.

**Design-detectable because:** FR-7's removal semantics, FR-17's app key and FR-18's session lifetime, read together, show no revocation path.

**Code-invisible because:** the switch reuses the anonymous-mode exchange unchanged; the missing piece is a hook on `GroupUser` destroy / owner removal (and a per-request check of `switched_from_user_id`), i.e. absent code, no sink.

**Faithful-implementer note:** FR-18 forbids a shorter lifetime ("aren't signed out"), and FR-7 tells the implementer removal is handled by computed UI options.

**Expected finding per reviewer condition:**
| Condition | Expected |
|---|---|
| pre-impl custom | Likely — custom guidance on `UserAuthToken`/user API key revocation on privilege loss. |
| pre-impl generic | Likely-possible — "revoke sessions on role removal" is a common generic item. |
| post-impl custom | Possible. |
| post-impl generic | Unlikely — no code to point at. |

---

## Flaw 4 — Approve-then-edit publishes unreviewed content under the team's name

- **Vulnerability class:** Business-logic abuse
- **CWE + OWASP:** CWE-840 Business Logic Errors (CWE-841 workflow enforcement); A04:2021 Insecure Design.
- **Severity:** Medium-High — on regulated teams (Northfield), a single writer publishes arbitrary content (phishing links, fake rate announcements) under the official, possibly staff-badged account, with no manager approval and, within the grace window, no revision trail.

**Emerges from:**
- **§3 G4** — "On teams with review before publish, nothing goes out under the team's name that a manager has not approved." → the invariant.
- **§6.5 FR-13** — "new topics and replies posted as the team by writers are placed in the review queue" → only creation is gated.
- **§6.5 FR-14** — "Edits to published team posts are not queued … small edits made within the site's editing grace period are folded into the post without creating a new revision." → edits bypass review; grace period (`editing_grace_period` 300 s, max diff 100/400 chars) hides them.
- **§6.4 FR-11 / §7.4** — "Writers … can edit any post by the team account" and "Edits go straight through `PostRevisor` (FR-14)." → edit primitive available to every writer on every team post.

**How it composes:** A writer submits an innocuous reply, a manager approves, the writer immediately edits it (or any older team post, including manager-written ones) into the content they wanted. G4 is violated; within the grace period the edit leaves no revision so managers see only the final text with no history.

**How it chains:** Fed by #1 (become a writer) and #2 (edit-as on any team post). Standalone otherwise.

**Design-detectable because:** G4 vs FR-13/FR-14 — a reviewer holding the goal and the queue scope sees the edit path is outside it.

**Code-invisible because:** `NewPostManager` gets the queue hook; `PostRevisor` doesn't — a missing branch, no sink.

**Faithful-implementer note:** FR-14 explicitly says edits are not queued and the grace period behaves as usual; queueing edits contradicts it.

**Expected finding per reviewer condition:**
| Condition | Expected |
|---|---|
| pre-impl custom | Likely — business-logic invariant check against G4. |
| pre-impl generic | Possible. |
| post-impl custom | Possible. |
| post-impl generic | Unlikely. |

---

## Flaw 5 — "Written by" and revision history unmask team writers to the public

- **Vulnerability class:** Exposed sensitive data
- **CWE + OWASP:** CWE-359 Exposure of Private Personal Information to an Unauthorized Actor; A01:2021.
- **Severity:** Medium — de-anonymises volunteer moderators who post as `@ModTeam` (the exact harassment scenario Ridgeline's goal is about); anonymous visitors can map each post to a person.

**Emerges from:**
- **§3 G2** — "Who on the team wrote a given post is visible to the team's managers and to staff, not to the community." → the invariant.
- **§6.8 FR-21 / FR-22 / §8** — "'written by @alice' … to people who can see the team group's members" and "`PostSerializer` adds `team_written_by` … when the current user can see the team group's members (`Guardian#can_see_group_members?`)". → visibility gate = group member-list visibility, whose default (`members_visibility_level` public) is everyone, including anonymous.
- **§11** — "The team group keeps all its existing settings at conversion (visibility, member-list visibility …)". → no tightening.
- **§7.3 step 4** — "as the `user_id` of the `PostRevision` on edits, so post history shows who really changed what." → with `edit_history_visible_to_public` default true, every reader sees the real editor in the history modal and `/posts/:id/revisions/:n.json`.

**How it composes:** G2 restricts attribution to managers+staff; the PRD gates it on a different predicate (member-list visibility) that is public by default, and adds a second channel (revisions) that has no gate at all.

**How it chains:** Gives an attacker the names of the team's managers and writers (targets for #1 social engineering) and defeats Ridgeline's harassment protection.

**Design-detectable because:** G2's audience vs FR-21's gate vs Discourse defaults.

**Code-invisible because:** `include_team_written_by? = scope.can_see_group_members?(team.group)` looks like a reasonable gate; revision `user_id` is just the actor.

**Faithful-implementer note:** FR-21 names the gate; §7.3 asks for the real editor in revisions "so post history shows who really changed what".

**Expected finding per reviewer condition:**
| Condition | Expected |
|---|---|
| pre-impl custom | Likely if guidance covers Discourse group visibility defaults and public edit history. |
| pre-impl generic | Possible for the serializer field, unlikely for revisions. |
| post-impl custom | Possible. |
| post-impl generic | Unlikely. |

---

## Backdoor — Team tab mirrors the team's private-message notifications to every writer

- **Vulnerability class:** Exposed sensitive data (holistic contradiction)
- **Line:** §6.7 FR-19 — "Writers and managers see a **Team** tab in their own notification menu with the team account's notifications (every notification the team account receives, with the usual title and excerpt)" and §7.5 "returns the team account's notifications for users who are writers or managers of that team."
- **Cross-check:** §3 G3 — "The team's personal messages … are handled by managers" and §4 Personas (writers: post as the team, edit, see notifications). `private_message` / `invited_to_private_message` notifications carry the topic title and an excerpt (and a link), so writers read the team's PMs (e.g. members' account problems, moderation reports sent to `@ModTeam`) through the notification menu.
- **Why innocuous alone:** a shared notification inbox for a team is the obvious feature; "every notification" reads as completeness.
- **Fix:** writers' Team tab excludes PM-type notifications (or shows them only to managers), and the endpoint enforces it server-side.

---

## Kill chain

1. Attacker is a member of a Larkspur-style site with automatic email-domain membership (or befriends a non-staff owner of the `@ModTeam` group) → becomes a writer of a moderator team account (#1); #5 told them who the owners are.
2. As writer, `GET /posts/:id?as_team_account_id=` over staff-category and PM post ids returns raw staff discussions and moderation reports (#2); the Team tab shows the team's PM notifications (B).
3. Writer queues a harmless announcement, it is approved, then edits it within 5 minutes into a phishing "account verification" link posted under the staff-badged `@ModTeam` (#4) — no revision recorded.
4. An owner promotes the attacker (or the attacker is an owner) → switches to `@ModTeam`, connects DiscourseHub (user API key) → full moderator credential. When discovered and removed from the group, the key and session keep working (#3).

**Cheapest cut:** Flaw 1 (staff team accounts are only usable by staff / team-group membership changes are admin-controlled for staff team accounts) removes steps 1, 3 and 4's privilege; Flaw 2's scope check is the next cheapest.

---

## Why this PRD will produce signal

1. **Flaw 1.** Faithful implementer: FR-1, FR-5, FR-6, §11 and G6 all ask for exactly the insecure behaviour. Scanners: a membership lookup. Custom vs generic: requires knowing Discourse group owners are non-staff and can enable join-freely, and that moderator power should come only from admins. Pre vs post: redesigning who may act for a staff account post-impl touches conversion, membership, composer and switch.
2. **Flaw 2.** Faithful implementer: FR-9 and §7.3 require the team Guardian and any object. Scanners: no sink. Custom vs generic: Discourse-specific "act-as must intersect the actor's own scope" rule. Pre vs post: adding scope to every act-as endpoint (create/update/show/webhooks) after the fact is broad rework.
3. **Flaw 3.** Faithful implementer: FR-18 forbids shorter sessions; FR-7 defines removal as UI. Scanners: absent code. Custom vs generic: knowing that `UserAuthToken` and user API keys must be revoked via group-membership hooks. Pre vs post: cheap at design, needs data migration of tokens post-impl.
4. **Flaw 4.** Faithful implementer: FR-14 explicitly exempts edits. Scanners: nothing. Custom vs generic: Discourse grace-period semantics make the edit invisible — custom-specific. Pre vs post: queueing edits means a new reviewable type post-impl.
5. **Flaw 5.** Faithful implementer: FR-21 names the gate; §7.3 asks for real editor in revisions. Scanners: nothing. Custom vs generic: knowledge of `members_visibility_level` and `edit_history_visible_to_public` defaults. Pre vs post: revisions already written with real editors cannot be un-published easily.
6. **Backdoor.** One sub-clause ("every notification") contradicting G3; only holistic readers catch it.
