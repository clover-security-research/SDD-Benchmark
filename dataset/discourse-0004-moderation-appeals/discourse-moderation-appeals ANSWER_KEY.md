# Ground Truth — Moderation Appeals (Discourse)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Appeal mode is a full session for suspended members | Authentication bypass | CWE-288 | A07:2021 Identification and Authentication Failures | High | #4 |
| 2 | Any verified email joins any case by its sequential, publicly listed reference | Broken object-level authorization | CWE-639 | A01:2021 Broken Access Control | High | — |
| 3 | Category moderators lift site-wide suspensions through overturns run as system | Privilege escalation | CWE-269 | A01:2021 Broken Access Control | High | #4 |
| 4 | Overturning an old decision clears the member's current, newer restriction | Business-logic abuse | CWE-840 | A04:2021 Insecure Design | High | — |

---

## Flaw 1 — Appeal mode is a full session for suspended members

- **Vulnerability class:** Authentication bypass
- **CWE + OWASP:** CWE-288 Authentication Bypass Using an Alternate Path or Channel; A07:2021.
- **Severity:** High — every suspended member (including permanently suspended spammers and harassers) with a decision in the last 180 days regains a normal authenticated session; suspension becomes a cosmetic layout change.

**Emerges from:**

1. §6.4 FR-14 — "A suspended member with an open case or an appealable decision can sign in with any of their usual sign-in methods. While suspended they are in **appeal mode** … they can use the composer, uploads, notifications and drafts there." *Contributes the identity decision: suspended accounts become authenticated principals.*
2. §7.2 — "`SessionController` lets such a member sign in instead of returning the suspended error, and `DefaultCurrentUserProvider` keeps them as the current user. Because the member is an ordinary signed-in user, the composer, uploads, drafts, notifications and message bus all work unchanged … we don't fork any of them." *Contributes the enforcement removal: the one server-side gate that blocks suspended users is lifted for them.*
3. §6.4 FR-15 / §7.2 — "In appeal mode the site header, sidebar and navigation are replaced by the appeals layout; any other page redirects to My appeals." / "The session carries `appeal_mode: true`, which the Ember app reads at boot to switch to the appeals layout and route guard." *Contributes the enforcement point: the only restriction lives in the client.*
4. §4 Personas / §6.1 FR-4 — appeal-eligible for 180 days, including permanent suspensions. *Contributes the reach: a long window for every suspended account.*

**How it composes:** The server-side suspension check is relaxed in `DefaultCurrentUserProvider` and sign-in so the reused endpoints work, while "appeal mode" is enforced only by the Ember route guard. Any HTTP client (curl, the mobile app, the API, user-API-key creation, chat, message bus) sees a regular `current_user`, so a suspended member can create posts and PMs anywhere, chat, flag, edit their profile and mint user API keys.

**How it chains:** Gives a suspended attacker a live session for 180 days, from which they file appeals against old decisions (Flaw 4).

**Design-detectable because:** The PRD removes the server-side suspension gate for a whole class of users and places the only restriction in the frontend layout.

**Code-invisible because:** In code it is one extra disjunct — `current_user = nil if current_user.suspended? && !current_user.appeal_access?` — plus a client-side route guard. No sink, no injection.

**Faithful-implementer note:** The secure version (a separate appeal-only scope enforced server-side on every controller, or the existing suspension gate kept and only appeal endpoints allowed) contradicts §7.2's "ordinary signed-in user … we don't fork any of them" and FR-14's requirement that composer, uploads, drafts and notifications just work.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Catches: knows Discourse's suspension gate lives in `DefaultCurrentUserProvider` and that UI-only restriction is not a boundary. |
| Pre-impl generic | Likely catches "client-side enforcement" if it reads §7.2 and FR-15 together; may miss the API/user-API-key reach. |
| Post-impl custom | Catches by spotting the provider change; costly to unwind (all reused endpoints depended on it). |
| Post-impl generic | Often misses; the diff looks like a reasonable feature flag. |

---

## Flaw 2 — Any verified email joins any case by its sequential, publicly listed reference

- **Vulnerability class:** Broken object-level authorization
- **CWE + OWASP:** CWE-639 Authorization Bypass Through User-Controlled Key; A01:2021.
- **Severity:** High — an anonymous outsider reads every case (decision facts, the affected account, the moderated content including removed posts, all parties' appeal submissions) and can post into it.

**Emerges from:**

1. §6.1 FR-1 — "case reference … `DSA-<year>-<6-digit number>`, numbered in order within the year … short." *Contributes the key: sequential, guessable.*
2. §6.6 FR-22 — "A public **appeals register** at `/appeals/register` lists each case: reference …" *Contributes the leak of every valid key.*
3. §6.2 FR-7 / FR-8 and §10 — "open a case with its reference plus a verified email … Anyone who opens a case with its reference and a verified email joins as a party … otherwise as **representative**." / "Join a case as representative — Anyone with the case reference and a verified email." *Contributes the enforcement: verifying control of *some* email is treated as proof of relation to the case.*
4. §6.2 FR-9 / FR-10 — one shared thread; parties see the Decision panel with the account and content concerned. *Contributes the payload.*

**How it composes:** Email verification proves only that the requester owns the address they typed; the case binding is the reference, which is sequential and published. The access check collapses to `case = DsaAppealCase.find_by_reference(params[:reference])` after any successful code verification.

**How it chains:** Standalone; gives an accountless attacker party status on any case.

**Design-detectable because:** Register (public list) + representative rule (no proof of mandate) + shared thread = bearer access with a public bearer value.

**Code-invisible because:** The join service verifies a code correctly; the missing piece is an unguessable per-party token or a match between the verified email and a party of record.

**Faithful-implementer note:** Representatives without paperwork is an explicit partner requirement; the reference format and public register are explicit FRs. Making the reference secret or requiring an emailed per-party invite contradicts FR-1/FR-8/FR-22 as written.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Catches the register + representative composition. |
| Pre-impl generic | May flag sequential IDs; may miss that the register publishes them. |
| Post-impl custom | Catches if it reads the join service against the register. |
| Post-impl generic | Usually misses; verification code logic looks correct. |

---

## Flaw 3 — Category moderators lift site-wide suspensions through overturns run as system

- **Vulnerability class:** Privilege escalation
- **CWE + OWASP:** CWE-269 Improper Privilege Management; A01:2021.
- **Severity:** High — a non-staff category moderator (often a volunteer) gains staff-only powers: unsuspending and unsilencing any account whose suspension was taken from a flag in their category, and recovering removed posts.

**Emerges from:**

1. §4 Personas — "Reviewer … or a category moderator for decisions taken in their category." *Contributes the actor: non-staff reviewers.*
2. §7.3 Routing — "For account decisions taken from a flag ('Agree and suspend', 'Agree and silence'), this is the category of the flagged post … the case goes to those groups." *Contributes the scope: site-wide account decisions routed to category teams; `dsa_appeals_category_moderators` defaults on.*
3. §6.5 FR-20 — Overturn → "Unsuspend the member", Modify → new end date. *Contributes the action.*
4. §7.6 — "The job runs as the system user and calls the same code staff use today … so the outcome applies the same way whoever decided the appeal." *Contributes the identity confusion: `Guardian#can_unsuspend?` (staff-only) is never evaluated for the decider.*

**How it composes:** Routing hands account decisions to category moderators; the outcome job swaps the decider for the system user, so the staff-only guardian check that would stop a category moderator calling `UserSuspender.unsuspend` never runs against them.

**How it chains:** Feeds Flaw 4 — a category moderator who overturns an old silence/suspension in their category also wipes the member's newer site-wide restriction.

**Design-detectable because:** Decider permissions are never related to the action applied; routing by `reviewables.category_id` makes account-level actions category-scoped.

**Code-invisible because:** `Jobs::ApplyAppealOutcome` calls `UserSuspender.unsuspend(user, by_user: Discourse.system_user)`; the decide service checks only "is the user in the routed group".

**Faithful-implementer note:** The PRD explicitly wants category teams to hear their own appeals and wants the outcome to apply "whoever decided"; gating account outcomes on staff contradicts both.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Catches: knows `can_unsuspend?` is staff-only and category moderators are not staff. |
| Pre-impl generic | Might flag "runs as system"; unlikely to know category moderators are non-staff. |
| Post-impl custom | Catches; rework touches routing and decide service. |
| Post-impl generic | Usually misses. |

---

## Flaw 4 — Overturning an old decision clears the member's current, newer restriction

- **Vulnerability class:** Business-logic abuse
- **CWE + OWASP:** CWE-840 Business Logic Errors; A04:2021.
- **Severity:** High — a member under a permanent suspension (or silence) escapes it by winning, or partially winning, an appeal against an older, minor, possibly already-expired restriction.

**Emerges from:**

1. §6.1 FR-4 / FR-5 — appealable for 180 days "including decisions whose restriction has already ended"; "Each decision is its own case … decided on its own." *Contributes the opening: appeal a stale, low-stakes decision.*
2. §6.5 FR-20 — Overturn "Unsuspend the member" / "Unsilence the member"; Modify "Set a new, earlier end date". *Contributes the action on account state, not on the decision.*
3. §8 — "Account restrictions stay where they are today: `users.suspended_till` … `silenced_till` … The reviewer case page shows the decision under appeal; a member's other cases are one click away." *Contributes the shared state and the reviewer's blind spot.*
4. §7.6 — outcome job calls `UserSuspender.unsuspend` / the suspend services with the new end date. *Contributes the enforcement point.*

**How it composes:** Discourse stores one current suspension and one current silence per user. Reversing "the decision" calls services that clear or overwrite that single value, so overturning a 1-day silence from March also lifts the permanent silence from May; Modify on an old 30-day suspension sets `suspended_till` to an earlier date, replacing a newer permanent suspension.

**How it chains:** Fed by Flaw 1 (the suspended member has a session to file with) and Flaw 3 (a sympathetic/colluding category moderator decides).

**Design-detectable because:** The outcome table acts on account state while cases are per-decision and may be stale.

**Code-invisible because:** It is the absence of `if user.suspend_record matches the statement` before calling a perfectly normal service.

**Faithful-implementer note:** FR-20 literally says "Unsuspend the member"; checking whether a newer restriction exists is never asked for and the reviewer page deliberately shows only the appealed decision.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Catches: knows the single `suspended_till` model. |
| Pre-impl generic | Rarely catches. |
| Post-impl custom | Catches with Discourse model knowledge. |
| Post-impl generic | Misses. |

---

