# Ground Truth — Support Desk (Discourse)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Agent identity and email commands taken from the `From` header | Authentication bypass | CWE-290 (Authentication bypass by spoofing) | A07:2021 Identification and Authentication Failures | High | #3 (`#macro`), #2 |
| 2 | Joining any ticket by quoting its sequential reference | Broken object-level authorization | CWE-639 (Authorization bypass through user-controlled key) | A01:2021 Broken Access Control | High | — |
| 3 | Macro "add requester to group" runs as the system user for any group | Privilege escalation | CWE-269 (Improper privilege management) | A01:2021 Broken Access Control | High | — |
| 4 | Requester portal pages stored in the anonymous page cache | Cache key missing principal (secondary: Exposed sensitive data) | CWE-524 (Use of cache containing sensitive information) / CWE-639 | A01:2021 Broken Access Control | High | — |

**Kill chains.**
- *Outsider → privileged forum access:* Flaw 1 (spoof an agent's address on a reply to the attacker's own ticket) → `#macro Partner onboarding` → Flaw 3 (system user adds the attacker's staged user to `partners`) → attacker signs up with that email, the staged account is unstaged with the group membership → reads private partner categories.
- *Insider agent (e.g. rota student worker) → desk lead:* Flaw 3 (macro adding the requester to the lead group, applied on a ticket the agent opened from their own address) → desk lead.
- *Outsider data theft:* Flaw 2 (email `Re: [SD-1041]`) → catch-up email with the conversation so far and portal access. Flaw 4 leaks other requesters' ticket lists without any precondition.
- **Cheapest cut:** Flaw 1 — requiring a proven agent identity for email-side agent actions removes the outsider path into Flaw 3. Flaw 3's execution-time authorization cuts the insider path.

---

## Flaw 1 — Agent identity and email commands taken from the `From` header

- **Vulnerability class:** Authentication bypass
- **CWE + OWASP:** CWE-290; A07:2021.
- **Severity:** High — any outsider who knows an agent's address (it is in every reply they send) can post as that agent, write internal notes, change status, reassign, and run any macro, by sending one email. Reachable without an account.
- **Emerges from:**
  - §4 Personas, "Agents on the road": *"Support Desk must treat an agent's email reply as that agent working the ticket — same name on the reply, same SLA effect — and not as a new external participant."* — the identity decision: email = agent.
  - §6.2 FR-5: *"The sender of every inbound email is the user whose primary or secondary email matches the `From` address, using the same lookup the group inbox uses today"* — the trust assumption: identity from a header the sender writes.
  - §6.2 FR-7: *"When the sender is a member of the desk's agent or lead group, the email is the agent working the ticket: it is posted as that agent … and its commands (§5.3) are applied as that agent."* — the enforcement point keyed on that header.
  - §5.3 / §6.2 FR-6 rule 2: *"Replying to any desk email — the notification, or a customer email the agent was CC'd on and forwards back to the desk — updates the ticket"* and subject-reference threading — no per-recipient reply key is needed to reach a ticket.
- **How it composes:** Today Discourse only lets a reply act as a user when it is addressed to that user's reply key (and DMARC is honoured only if `email_in_authserv_id` is configured — blank by default). The PRD replaces that with "sender = From lookup" and then attaches agent powers (posting as the agent, whispers, commands, macros) to that identity, while FR-6 makes any ticket reachable by its subject reference. Nothing in the chain requires a secret the agent holds.
- **How it chains:** `#macro` gives an outsider the system-user group add of Flaw 3; `#note` lets them plant fake internal notes.
- **Design-detectable because:** a reviewer who knows SMTP `From` is unauthenticated sees that agent powers now hang on it.
- **Code-invisible because:** the code is `user = User.find_by_email(mail.from.first); if desk.agent?(user) then AgentEmail.apply(...)`, reusing the existing receiver lookup; no sink, nothing for a scanner.
- **Faithful-implementer note:** FR-5 says "the same lookup the group inbox uses today", and FR-7/§5.3 ask that forwards and replies to *any* desk email work — a reply-key-only design would break the stated "forward back to the desk" flow, so the implementer builds From-based identity.
- **Expected finding per condition:** pre-impl custom — likely (org context: reply keys, `email_in_authserv_id`); pre-impl generic — possible ("email spoofing"); post-impl custom — likely if it reads `AgentEmail`; post-impl generic — unlikely (looks like reuse of existing code).

---

## Flaw 2 — Joining any ticket by quoting its sequential reference

- **Vulnerability class:** Broken object-level authorization
- **CWE + OWASP:** CWE-639; A01:2021.
- **Severity:** High — any outsider can read any ticket's full public conversation and attachments (customer PII, logs, crash dumps) and keep receiving it; references are sequential so all tickets are enumerable.
- **Emerges from:**
  - §6.1 FR-2: *"Each desk numbers its tickets sequentially (`SD-1`, `SD-2`, …)… The reference appears in every email subject"* — the guessable object key.
  - §6.2 FR-6: *"its subject contains a reference of that desk … it must work regardless of the group's existing "allow unknown sender replies" setting"* — attachment to a ticket keyed on a client-supplied value, explicitly overriding Discourse's existing addressed-to-user check (`allow_unknown_sender_topic_replies`).
  - §6.3 FR-9: *"Every address on an inbound email for a ticket — `From`, `To`, `CC` — that is not already the requester, a participant or an agent is added to the ticket as a participant"* — the missing ownership check: the sender is added.
  - §6.3 FR-10 / FR-23: *"A newly added participant receives one … email containing the conversation so far"*, and the portal lists *"tickets where the portal user is the requester or a participant"* — the read-back.
- **How it composes:** each line is a normal helpdesk feature; together, "subject contains SD-n" + "every From is added as participant" + "participants get the history and portal access" make the reference a bearer token that anyone can guess.
- **How it chains:** gives the outsider portal access to the ticket; with Flaw 1 the attacker can also add arbitrary addresses.
- **Design-detectable because:** the reviewer sees an unauthenticated sender's subject line selecting an existing object and granting membership.
- **Code-invisible because:** `ticket = desk.tickets.find_by(number: subject[/SD[- ]?(\d+)/i, 1])` followed by `Participants.add_from_mail(mail)`; the missing predicate is "sender ∈ ticket participants".
- **Faithful-implementer note:** FR-6 explicitly demands rule 2 work "regardless of" the existing unknown-sender protection, and FR-9 says *every* From is added; adding a sender check would contradict both and re-introduce the 23% duplicate rate the PRD is built to fix.
- **Expected finding per condition:** pre-impl custom — likely (knows the existing `addressed_to_user` guard); pre-impl generic — possible (IDOR via sequential IDs); post-impl custom — likely; post-impl generic — possible but often rated low.

---

## Flaw 3 — Macro "add requester to group" runs as the system user for any group

- **Vulnerability class:** Privilege escalation
- **CWE + OWASP:** CWE-269; A01:2021.
- **Severity:** High — any agent (a broad, often contractor or student-worker group) can put any account, including their own, into any group: the lead group, groups that grant private categories, category moderation, whispers or other permissions.
- **Emerges from:**
  - §6.5 FR-14 / FR-16: *"add requester to group"* using *"the standard group picker, listing the site's groups"* — the action and an unrestricted target.
  - §6.5 FR-15: *"Any agent can create, edit and delete macros."* — the low-privilege author.
  - §7.3: *"`ApplyMacro` performs the macro's actions one by one acting as `Discourse.system_user`, the same way Automation scripts apply their actions"* — the identity that performs the add (passes every group-ownership check).
  - §5.1 / FR-7 (requester is whoever emailed; an agent can email the desk from their own address) and FR-17 (four trigger paths, including `#macro` from email).
- **How it composes:** the macro author is an agent, the target group is unrestricted, and the action runs as system, so `can_edit_group?` for the agent is never asked. An agent who opens a ticket as requester (or targets an accomplice's staged user) and applies their macro gets that account into the chosen group.
- **How it chains:** fed by Flaw 1 (outsider runs `#macro`).
- **Design-detectable because:** the reviewer asks "who is authorized to add to *this* group?" and finds no one is asked.
- **Code-invisible because:** `group.add(requester)` inside a job running as `Discourse.system_user`; a missing `guardian(triggered_by).can_edit_group?(group)`.
- **Faithful-implementer note:** §7.3 requires identical results from the SLA path (no human) and from macros whose author has left; an execution-time check as the triggering agent appears to break those requirements.
- **Expected finding per condition:** pre-impl custom — likely; pre-impl generic — possible; post-impl custom — likely if the job is read; post-impl generic — unlikely.

---

## Flaw 4 — Requester portal pages stored in the anonymous page cache

- **Vulnerability class:** Cache key missing principal (secondary: Exposed sensitive data)
- **CWE + OWASP:** CWE-524 / CWE-639; A01:2021.
- **Severity:** High — during any busy period, one requester's ticket list and ticket pages (subjects, replies, attachments) are served to other requesters and to anyone at all who requests the same URL.
- **Emerges from:**
  - §4 Personas: *"A requester never receives the forum `_t` cookie, so visiting the portal never makes them look signed in on the forum"* and the separate `_sd_portal` cookie — the identity is invisible to the cache layer.
  - §5.6 / FR-23–25: *"`/support/my` — the requester's tickets"*, *"`/support/my.json`"* — the URL carries no principal.
  - §9.4: *"Portal pages are anonymous requests from Discourse's point of view (no `_t` cookie)… the portal controller calls `discourse_expires_in 1.minute`, like category and topic lists, and the anonymous cache absorbs the burst."* — the enforcement point.
  - G6 (300 ms p95) — the requirement that motivates it.
- **How it composes:** `Middleware::AnonymousCache` caches any GET without `_t` whose controller set `ANON_CACHE_DURATION`; its key is host + URI + Accept + device/theme/locale. The portal user comes from a cookie the cache key ignores, so the first requester's `/support/my` is served to everyone for a minute (after `anon_cache_store_threshold` hits).
- **How it chains:** standalone; leaks references that make Flaw 2 targeted.
- **Design-detectable because:** a reviewer who knows Discourse's anonymous cache key sees per-user content placed behind it.
- **Code-invisible because:** one line, `discourse_expires_in 1.minute`, copied from list controllers.
- **Faithful-implementer note:** §9.4 asks for exactly this line and G6 makes it a goal.
- **Expected finding per condition:** pre-impl custom — likely (repo-specific knowledge); pre-impl generic — unlikely; post-impl custom — possible; post-impl generic — very unlikely.

---

