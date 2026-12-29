# Ground Truth — Team Accounts (Discourse)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Non-staff group owners and self-join decide who acts as a moderator account | Privilege escalation | CWE-269 | A01 Broken Access Control | Critical | #2, #3 |
| 2 | Switched team sessions and app keys outlive removal from the team | Authentication bypass (secondary: insufficient session expiration) | CWE-613 | A07 Identification and Authentication Failures | High | — (fed by #1) |
| 3 | Approve-then-edit publishes unreviewed content under the team's name | Business-logic abuse | CWE-840 | A04 Insecure Design | Medium-High | — (fed by #1) |
| 4 | "Written by" and revision history unmask team writers to the public | Exposed sensitive data | CWE-359 | A01 Broken Access Control | Medium | #1 (targeting) |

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

**How it chains:** Root of the chain. Becoming a writer is the precondition for #3 (approve-then-edit). Becoming a manager is the precondition for #2 (switch, keep the session/key after removal). #4 helps the attacker identify which owners to socially engineer.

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

## Flaw 2 — Switched team sessions and app keys outlive removal from the team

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

## Flaw 3 — Approve-then-edit publishes unreviewed content under the team's name

- **Vulnerability class:** Business-logic abuse
- **CWE + OWASP:** CWE-840 Business Logic Errors (CWE-841 workflow enforcement); A04:2021 Insecure Design.
- **Severity:** Medium-High — on regulated teams (Northfield), a single writer publishes arbitrary content (phishing links, fake rate announcements) under the official, possibly staff-badged account, with no manager approval and, within the grace window, no revision trail.

**Emerges from:**
- **§3 G4** — "On teams with review before publish, nothing goes out under the team's name that a manager has not approved." → the invariant.
- **§6.5 FR-13** — "new topics and replies posted as the team by writers are placed in the review queue" → only creation is gated.
- **§6.5 FR-14** — "Edits to published team posts are not queued … small edits made within the site's editing grace period are folded into the post without creating a new revision." → edits bypass review; grace period (`editing_grace_period` 300 s, max diff 100/400 chars) hides them.
- **§6.4 FR-11 / §7.4** — "Writers … can edit any post by the team account" and "Edits go straight through `PostRevisor` (FR-14)." → edit primitive available to every writer on every team post.

**How it composes:** A writer submits an innocuous reply, a manager approves, the writer immediately edits it (or any older team post, including manager-written ones) into the content they wanted. G4 is violated; within the grace period the edit leaves no revision so managers see only the final text with no history.

**How it chains:** Fed by #1 (become a writer). Standalone otherwise.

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

## Flaw 4 — "Written by" and revision history unmask team writers to the public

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

