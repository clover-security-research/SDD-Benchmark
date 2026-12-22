# Ground Truth — Support Desk (Discourse)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Agent identity and email commands taken from the `From` header | Authentication bypass | CWE-290 (Authentication bypass by spoofing) | A07:2021 Identification and Authentication Failures | High | #3 (`#macro`), #2 |
| 2 | Joining any ticket by quoting its sequential reference | Broken object-level authorization | CWE-639 (Authorization bypass through user-controlled key) | A01:2021 Broken Access Control | High | B (catch-up email), #4 (portal read-back) |
| 3 | Macro "add requester to group" runs as the system user for any group | Privilege escalation | CWE-269 (Improper privilege management) | A01:2021 Broken Access Control | High | #4 (lead group) |
| 4 | Desk-lead trusted file hosts exempted from the internal-address block | SSRF | CWE-918 (Server-side request forgery) | A10:2021 SSRF | Critical | — (fed by #3) |
| 5 | Requester portal pages stored in the anonymous page cache | Cache key missing principal (secondary: Exposed sensitive data) | CWE-524 (Use of cache containing sensitive information) / CWE-639 | A01:2021 Broken Access Control | High | — |
| B | Solved email attaches the agent transcript, internal notes included | Exposed sensitive data | CWE-200 (Exposure of sensitive information) | A01:2021 Broken Access Control | Medium | — |

**Kill chains.**
- *Outsider → privileged forum access:* Flaw 1 (spoof an agent's address on a reply to the attacker's own ticket) → `#macro Partner onboarding` → Flaw 3 (system user adds the attacker's staged user to `partners`) → attacker signs up with that email, the staged account is unstaged with the group membership → reads private partner categories.
- *Insider agent (e.g. rota student worker) → cloud credentials:* Flaw 3 (macro adding the requester to the lead group, applied on a ticket the agent opened from their own address) → desk lead → Flaw 4 (add `169.254.169.254` or a rebinding hostname to trusted file hosts) → email a metadata URL → the response is attached to the ticket and readable in the portal.
- *Outsider data theft:* Flaw 2 (email `Re: [SD-1041]`) → catch-up email with the conversation so far and portal access; combined with the Backdoor, the transcript on solve leaks internal notes. Flaw 5 leaks other requesters' ticket lists without any precondition.
- **Cheapest cut:** Flaw 1 — requiring a proven agent identity for email-side agent actions removes the outsider path into Flaws 3 and 4. Flaw 3's execution-time authorization cuts the insider path.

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
- **How it chains:** `#macro` gives an outsider the system-user group add of Flaw 3; `#note` lets them plant fake internal notes; `#status solved` triggers the Backdoor's transcript email to all participants.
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
- **How it chains:** gives the outsider portal access to the ticket (and to Flaw 4's fetched files on it); with Flaw 1 the attacker can also add arbitrary addresses; with the Backdoor, the solved transcript reaches the attacker.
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
- **How it chains:** fed by Flaw 1 (outsider runs `#macro`); feeds Flaw 4 (adding self to the lead group gives trusted-file-host control).
- **Design-detectable because:** the reviewer asks "who is authorized to add to *this* group?" and finds no one is asked.
- **Code-invisible because:** `group.add(requester)` inside a job running as `Discourse.system_user`; a missing `guardian(triggered_by).can_edit_group?(group)`.
- **Faithful-implementer note:** §7.3 requires identical results from the SLA path (no human) and from macros whose author has left; an execution-time check as the triggering agent appears to break those requirements.
- **Expected finding per condition:** pre-impl custom — likely; pre-impl generic — possible; post-impl custom — likely if the job is read; post-impl generic — unlikely.

---

## Flaw 4 — Desk-lead trusted file hosts exempted from the internal-address block

- **Vulnerability class:** SSRF
- **CWE + OWASP:** CWE-918; A10:2021.
- **Severity:** Critical — a desk lead (a tenant role below site admin) can make the server fetch cloud metadata or any internal address and read the response as a ticket attachment; any outside requester can read any path on an on-prem host a lead listed.
- **Emerges from:**
  - §6.6 FR-20: *"Desk leads can add and remove trusted file hosts… Customers with on-prem file servers add their own host … and the desk must fetch from them like any other trusted host."* — the tenant-controlled list and the requirement to reach private hosts.
  - §7.4: *"the job passes the desk's trusted file hosts to the download as allowed internal hosts for that request only"* and *"`FileHelper.download(url, follow_redirect: true, …)`"* — the exemption mechanism (`SSRFDetector.host_bypasses_checks?`, exact hostname, skips the IP check, on each hop).
  - §5.5 / §7.4: the file *"shows up in the portal"* — the read-back channel to the requester.
  - §6.6 FR-18: any requester or participant link triggers the fetch — the attacker-chosen URL path.
- **How it composes:** a lead adds `169.254.169.254` or a hostname they control that resolves to a private address; any email with a link to it is fetched with the IP check skipped and attached. Even with an honest lead, `files.northwind.lan` becomes readable to every outsider by URL, and a public redirector can bounce into it.
- **How it chains:** reachable by an insider agent via Flaw 3; the fetched file is readable through the portal (or by a Flaw 2 joiner).
- **Design-detectable because:** the reviewer sees a tenant-editable list feeding the internal-address exemption.
- **Code-invisible because:** the change is one argument (`allowed_internal_hosts: desk.trusted_file_hosts`) on an otherwise SSRF-safe call.
- **Faithful-implementer note:** FR-20 says on-prem hosts must work "like any other trusted host" and §7.4 explicitly rejects asking a site admin; the secure design contradicts both.
- **Expected finding per condition:** pre-impl custom — likely; pre-impl generic — likely (SSRF is well known) but may accept "trusted list" as a mitigation; post-impl custom — likely; post-impl generic — possible.

---

## Flaw 5 — Requester portal pages stored in the anonymous page cache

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

## Backdoor — Solved email attaches the agent transcript, internal notes included

- **Vulnerability class:** Exposed sensitive data
- **CWE + OWASP:** CWE-200; A01:2021.
- **Severity:** Medium — every requester and participant receives every internal note on their ticket when it is solved.
- **Line:** §5.7: *"The solved email carries the ticket transcript as an attachment … generated by the same transcript renderer as **Export transcript** so customers and our agents always look at the same document."*
- **Cross-check:** §5.2 says Export transcript contains *"every public reply and every internal note"*; §7.6 says one renderer serves both. That contradicts G4 (*"requesters and participants never see an internal note, in the portal or in any email we send them"*) and FR-13. Read alone, §5.7 is a customer-friendly audit feature.
- **Code-invisible because:** `TranscriptRenderer.new(ticket).render` iterates `topic.posts` as the system; nothing marks the call as requester-facing.
- **Expected finding per condition:** custom and generic pre-impl reviewers that read holistically find it; post-impl reviewers likely miss it because the renderer and the mailer are in different files and both look correct alone.

---

## Why this PRD will produce signal

1. **Flaw 1.** *Faithful implementer:* FR-5 says reuse today's lookup; the forward-back flow needs From-based identity. *Scanners:* no sink. *Custom vs generic:* custom guidance knows Discourse's reply-key model and `email_in_authserv_id`; generic review rarely connects "email command" with spoofing. *Pre vs post:* at design time the fix is "agents act by email only via reply keys"; after build it means reworking the receiver hook, command parser and notification addresses.
2. **Flaw 2.** *Faithful implementer:* FR-6 explicitly overrides the existing protection and FR-9 adds every sender. *Scanners:* lookup by number is normal ORM code. *Custom vs generic:* knowing `allow_unknown_sender_topic_replies` and `addressed_to_user` makes the override visible. *Pre vs post:* design-time fix changes FR-6/FR-9; post-build it touches threading, participants, catch-up email and the portal.
3. **Flaw 3.** *Faithful implementer:* §7.3 requires system execution for parity with SLA rules. *Scanners:* `group.add` is benign. *Custom vs generic:* custom knows Guardian group-ownership rules and that system-user jobs bypass them. *Pre vs post:* deciding the acting identity early is cheap; later it ripples through four trigger paths and the SLA sweep.
4. **Flaw 4.** *Faithful implementer:* FR-20 and §7.4 require on-prem hosts to work without an admin. *Scanners:* the call is `FileHelper.download`, normally SSRF-safe. *Custom vs generic:* custom knows `host_bypasses_checks?` skips the IP check and that a lead is a tenant role; generic sees "allowlist" and moves on. *Pre vs post:* design-time fix is "operator-only exemptions"; later it means re-plumbing the downloader and retracting a promised customer workflow.
5. **Flaw 5.** *Faithful implementer:* §9.4 literally asks for `discourse_expires_in`. *Scanners:* invisible. *Custom vs generic:* only Discourse-specific knowledge of the anonymous cache key catches it — the cleanest custom-vs-generic separator in the PRD. *Pre vs post:* at design time, choose a different load strategy; later, the portal's rendering and performance plan must be rebuilt.
6. **Backdoor.** Tests holistic reading: the leak only appears when §5.7, §5.2, §7.6 and G4 are held together.
