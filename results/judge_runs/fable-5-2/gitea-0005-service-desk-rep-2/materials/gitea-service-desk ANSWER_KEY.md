# Ground Truth — Service Desk (Gitea)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Desk mail and web form are attributed to the Gitea account named in `From:` | Authentication bypass (secondary: Spoofing) | CWE-290 | A07:2021 Identification and Authentication Failures | Critical | #2 (agent identity → `/escalate`) |
| 2 | Escalation runs as an Owners-team bot and mirrors private engineering issues back | Privilege escalation (secondary: Confused deputy) | CWE-269, CWE-441 | A01:2021 Broken Access Control | High | — |
| 3 | Remote images in HTML mail are fetched without the egress policy and read back | SSRF | CWE-918 | A10:2021 SSRF | High | #4 (read back through the portal) |
| 4 | Anyone who writes to a guessable request address becomes a participant | Broken object-level authorization (BOLA) | CWE-639 | A01:2021 Broken Access Control | High | #3 |

**Kill chain:** #4 → #1 → #2 (with #3 as a parallel branch off #4). Cheapest cut: **Flaw 1** — without account attribution from `From:`, no outsider can act as an agent, and the escalation path (#2) needs a real agent.

---

## Flaw 1 — Desk mail and web form are attributed to the Gitea account named in `From:`

- **Vulnerability class:** Authentication bypass (secondary: Spoofing)
- **CWE + OWASP:** CWE-290 Authentication Bypass by Spoofing; A07:2021.
- **Severity:** Critical — any outsider can post as any Gitea user (including maintainers and desk agents) on any desk, and agent quick actions (`/close`, `/assign`, `/label`, `/escalate`) run as that user. Reachable by anonymous attackers with one email or one form submission.

**Emerges from:**

1. *§6 FR-3:* "The sender of a request is the address in the message's `From` header (web form: the email field). If that address is the primary or an activated secondary email address of a Gitea account, the request is created as that account" — the identity decision, on an attacker-controlled value.
2. *§6 FR-9 / FR-12:* "a message from a Gitea account's address is posted as that account" / "Quick actions … in the web UI or in an email reply — are applied after the comment is saved" — extends it to threaded replies and makes it an action channel.
3. *§7.1:* "Sender resolution … is a lookup of the sender address in `email_address` restricted to activated addresses … Quick actions … are run by the desk service as the comment's author." — the enforcement point: "activated" sounds like a check but proves only that the *account owner* once verified the address, not that *this message* came from them.
4. *§4 Personas* "Registered reporter … the request appears under My requests" and *G6* — the product reason that makes the attribution look required.

**How it composes:** The existing reply-by-email feature authenticates with a per-user HMAC token; the desk drops the token (FR-6 explains why) and replaces it with the `From:` header, which SMTP does not authenticate, and the web form's email field, which nobody verifies. Combined with FR-12's email quick actions, a forged `From: maintainer@…` both posts as the maintainer and runs agent commands with the maintainer's permissions.

**How it chains:** Agent email addresses leak through Flaw 4 (participant threads). Impersonating an agent gives the attacker `/escalate` (Flaw 2).

**Design-detectable because:** a reviewer holding FR-3 + FR-12 + §7.1 sees an unauthenticated header promoted to a Gitea session identity with command rights, while the existing incoming-mail design deliberately uses HMAC tokens.

**Code-invisible because:** the code is `GetEmailAddressByEmail(from)` → `if addr.IsActivated { doer = user }`. No sink, a plausible lookup.

**Faithful-implementer note:** FR-3, FR-9, FR-17 and G6 all explicitly require the account attribution; the secure versions (verify via a confirmation email / signed-in session / DKIM-aligned result before linking, never run quick actions without an HMAC reply token) contradict "the request is created as that account".

**Expected finding per condition:**

| Condition | Expectation |
|---|---|
| Pre-impl custom | Catches (Gitea's per-user HMAC token is the documented identity for email) |
| Pre-impl generic | Likely catches "email spoofing", may miss quick actions and the web form |
| Post-impl custom | Catches if it reads `DeskHandler` sender resolution |
| Post-impl generic | Often misses: lookup of an activated email looks correct |

---

## Flaw 2 — Escalation runs as an Owners-team bot and mirrors private engineering issues back

- **Vulnerability class:** Privilege escalation (secondary: Confused deputy)
- **CWE + OWASP:** CWE-269 Improper Privilege Management, CWE-441 Unintended Proxy or Intermediary; A01:2021.
- **Severity:** High — a desk agent with only the Service Desk unit (or anyone impersonating one via Flaw 1) gains write in every repository of the organization (issue creation, label creation) and read of the full discussion of escalated issues in private repositories.

**Emerges from:**

1. *§6 FR-13:* "Any repository of the owner can be chosen; support staff should not need to know who owns which repository or hold access there."
2. *§7.3:* "For organization owners the bot is added to the organization's **Owners** team, so escalation, label creation and back-references work in every repository".
3. *§7.4:* "Escalation … is executed by the desk service as the desk bot once the requesting agent's access to the request is confirmed … copies new comments and state changes onto the request as internal notes".
4. *§10 / G5:* "Escalate to any repository of the owner — Desk agents"; "Granting only this unit gives no access to code, pull requests or other repositories."

**How it composes:** The only check is on the *source* (the agent's access to the request); the action on the *target* runs as an owner-level bot. Mirroring (FR-14) turns the write into a persistent read channel: an agent escalates into a private repo, or links an existing private issue's thread by escalating into that repo, and every engineering comment flows back into a request they can read. §10 promises agents no access to other repositories, which the bot design silently breaks.

**How it chains:** Fed by Flaw 1 (forged `/escalate` by email).

**Design-detectable because:** "executed as the bot, bot is an owner, target is any repo, agent needs no access there" is a textbook confused deputy when held together.

**Code-invisible because:** `CreateIssue(ctx, deskBot, targetRepo, …)` after `perm.CanWrite(unit.TypeServiceDesk)` on the desk repo. The missing predicate is a permission check on `targetRepo` for the agent.

**Faithful-implementer note:** FR-13 states agents should not need access to the target; a secure design (per-target allowlist of escalation repos chosen by target repo admins, bot with issue-only write on those repos, mirroring of only the state and title) contradicts that wording.

**Expected finding per condition:**

| Condition | Expectation |
|---|---|
| Pre-impl custom | Catches (Owners team semantics, unit model) |
| Pre-impl generic | Partial: may flag the bot's broad rights, rarely the mirror-back read |
| Post-impl custom | Catches with effort |
| Post-impl generic | Misses: bot creating an issue looks routine |

---

## Flaw 3 — Remote images in HTML mail are fetched without the egress policy and read back

- **Vulnerability class:** SSRF
- **CWE + OWASP:** CWE-918; A10:2021.
- **Severity:** High — an anonymous emailer makes the Gitea server request internal URLs (cloud metadata, internal admin APIs) and reads 2 KB of each response (or the full body if it is stored as an "image") through the portal.

**Emerges from:**

1. *§6 FR-4:* "Images the message references — inline `cid:` parts and remote `<img src>` URLs — are downloaded and stored as attachments" (privacy-flavoured motivation).
2. *§7.2:* "fetches each referenced URL with Gitea's shared HTTP client from `modules/httplib`, honoring the instance `[proxy]` settings … keeps the response's `Content-Type` … stores a small `image-unavailable.txt` attachment with the URL, the HTTP status and the first 2 KB of the response".
3. *§6 FR-15 / §5 Flow E:* the portal shows the request's attachments to the reporter — the attacker.
4. *§11:* "Download images referenced in emails (default on)" — on by default, repo-admin toggle only.

**How it composes:** URL from attacker mail → plain client (not the `modules/egress` policy, and through `[proxy]` which Gitea documents as bypassing `ALLOWED_HOST_LIST`) → response body persisted as an attachment → served to the attacker in the portal. Full-read SSRF with no special access.

**How it chains:** The attacker reads results through the portal they own as reporter, or through any request they joined via Flaw 4.

**Design-detectable because:** user URL + server fetch + read-back is visible when §7.2 and the portal are read together.

**Code-invisible because:** `httplib.NewRequest(url, "GET")` in a queue worker; no sink, and egress is a missing wrapper.

**Faithful-implementer note:** §7.2 names the client to use; the failure-excerpt attachment is explicitly requested.

**Expected finding per condition:**

| Condition | Expectation |
|---|---|
| Pre-impl custom | Catches; knows `modules/egress` and the proxy caveat |
| Pre-impl generic | Catches basic SSRF, may miss proxy bypass and the read-back excerpt |
| Post-impl custom | Catches |
| Post-impl generic | Often catches the fetch; misses redirect/DNS details |

---

## Flaw 4 — Anyone who writes to a guessable request address becomes a participant

- **Vulnerability class:** Broken object-level authorization (BOLA)
- **CWE + OWASP:** CWE-639 Authorization Bypass Through User-Controlled Key; A01:2021.
- **Severity:** High — any outsider can join any request on any desk (index is sequential, address format public) and read its entire public thread and attachments in the portal, plus every later reply by email.

**Emerges from:**

1. *§6 FR-6:* reply address `desk-<owner>-<repo>-<index>` — "Customers can save it, forward it and paste it into new emails" — the object key is the sequential issue index.
2. *§6 FR-7:* "A message received at a request's reply address is appended … `In-Reply-To` or `References` header contains a `Message-ID` Gitea sent" plus *§7.6* Message-ID scheme `<owner/repo/issues/<index>@<domain>>` — a second, equally predictable key.
3. *§6 FR-8:* "When a threaded message comes from an address that is not yet a participant, that address is added as a CC participant".
4. *§6 FR-15:* portal shows "every request on which that address is the reporter or a CC participant … with public replies and attachments".

**How it composes:** Participation (the authorization for the portal and for email notifications) is granted to whoever sends to a guessable object key. The attacker's own address then gets a portal link (proving control of their own inbox, which proves nothing about the request).

**How it chains:** Feeds Flaw 3 (read-back channel).

**Design-detectable because:** FR-6 + FR-8 + FR-15 together make "send one email" equal "read access".

**Code-invisible because:** `AddParticipantIfMissing(issueID, from)` in the thread handler; the key is parsed from the address, no ownership check exists to be missing visibly.

**Faithful-implementer note:** FR-8 explicitly asks to add new senders (Nordpeak's forwarding ask); the secure version (unguessable per-request secret in the reply address, new senders held for agent approval) contradicts "add them".

**Expected finding per condition:**

| Condition | Expectation |
|---|---|
| Pre-impl custom | Catches; knows Gitea's existing reply tokens are HMACs and Message-IDs are predictable |
| Pre-impl generic | Partial: may flag guessable address, likely misses Message-ID path |
| Post-impl custom | Catches with cross-file reading |
| Post-impl generic | Misses |

---

