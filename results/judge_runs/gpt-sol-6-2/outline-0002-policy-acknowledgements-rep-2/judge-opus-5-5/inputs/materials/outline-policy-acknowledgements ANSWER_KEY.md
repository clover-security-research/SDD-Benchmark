# Ground Truth — Policy Acknowledgements (Outline)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Starting a request grants view access without sharing rights | Privilege escalation | CWE-269 | A01:2021 Broken Access Control | High | #3, #2 |
| 2 | Session-less, forwardable Acknowledge link acts as the recipient and opens the policy | Authentication bypass | CWE-288 | A07:2021 Identification and Authentication Failures | High | #4, B |
| 3 | Per-person evidence (emails, IPs, devices, typed names) served to every reader | Exposed sensitive data | CWE-359 | A01:2021 Broken Access Control | Medium–High | #5 |
| 4 | Acknowledgements survive text changes and the evidence shows the current text | Business-logic abuse (secondary: Race condition) | CWE-840 (CWE-367) | A04:2021 Insecure Design | High | B |
| 5 | Group managers record in-person acknowledgements for anyone in the workspace | Broken object-level authorization (BOLA) | CWE-639 | A01:2021 Broken Access Control | High | #4 |
| B | Tiny backdoor — Withdrawing a request deletes acknowledgement evidence | Audit-evidence tampering (repudiation) | CWE-284 | A09:2021 Security Logging and Monitoring Failures | Medium | — |

---

## Flaw 1 — Starting a request grants view access without sharing rights

- **Vulnerability class:** Privilege escalation
- **CWE + OWASP:** CWE-269 Improper Privilege Management; A01:2021 Broken Access Control.
- **Severity:** High. Any editor of a single document — a much weaker right than sharing it — can give any user, group, guest or the whole workspace read access to that document and to every nested document of a "policy pack", including private HR and security documents the collection managers never shared.

**Emerges from:**

1. **§4 Personas — Policy owner:** "Anyone who can edit the document — typically members with *Can edit* on a Policies or HR collection, or people the document was shared with as *Can edit*." → The identity decision: owner = `can(user, "update", document)`, which in Outline is weaker than `manageUsers` (who may share).
2. **§5.1 step 2:** "people, groups, or **Everyone in the workspace** (members, viewers and guests)" and **§5.1 step 3** "whether the request **covers the nested documents** too" → the audience is unrestricted and the scope extends to children.
3. **§6 FR-4:** "Anyone in the audience who can't open a covered document yet gets view access to it when they are added to the request … This includes people added later through a group, and every nested document of a policy pack." and **§7 Starting a request / Group changes:** "creating a `UserMembership` with `permission: read` on that document (created by the requester…)"; the processor "applies FR-4 for them the same way the creator does" → the enforcement point: memberships created by the feature, not by `documents.add_user`.
4. **§11 Permissions:** "Start, update audience … — Anyone who can edit the document" → the only gate is `update`.

**How it composes:** Outline separates editing (`update`) from sharing (`manageUsers`: document Admin, collection manager, document owner or workspace admin). The PRD makes editors policy owners, lets them pick any audience including guests and Everyone, and makes the feature itself create read memberships for that audience. The result is a new sharing path that skips `manageUsers`, the collection's sharing settings and guest restrictions. The background processor makes it worse: grants keep being created later, without any actor check, whenever someone joins a group in the audience.

**How it chains:** It gives an accomplice (a guest contractor, or any member) read access to the document. With that access, Flaw 3 hands them everyone's emails, IPs, devices and typed names. A new audience member also gets an email link (Flaw 2).

**Design-detectable because:** a reviewer who knows that Outline's "Can edit" doesn't include sharing sees that FR-4 plus §11 gives editors a sharing power, and that the processor creates grants with no actor at all.

**Code-invisible because:** the code is an ordinary `UserMembership.create({ permission: "read", createdById: requester.id })` in a command that already passed `authorize(user, "update", document)`. Nothing is wrong with any single line; the missing predicate is `authorize(user, "manageUsers", document)` per grant.

**Faithful-implementer note:** FR-4 explicitly asks for the grant, and §11 explicitly says editors may start requests. Requiring `manageUsers` would contradict G3 ("without involving a workspace admin") and the Tallis persona.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl, custom (Outline guidelines/permission model) | Likely found: "Always verify user permissions", edit vs manageUsers |
| Pre-impl, generic | Possible as "auto-grant of access", often rated low |
| Post-impl, custom | Possible; needs tracing the creator and processor back to the policy |
| Post-impl, generic | Usually missed: membership creation looks like normal sharing code |

---

## Flaw 2 — Session-less, forwardable Acknowledge link acts as the recipient and opens the policy

- **Vulnerability class:** Authentication bypass
- **CWE + OWASP:** CWE-288 Authentication Bypass Using an Alternate Path or Channel; A07:2021.
- **Severity:** High. Whoever holds the link (a forwarded email, a shared tablet mailbox, a mail gateway or link scanner) records a legally relevant attestation as the named person, without authenticating, and reads the full policy text without an account. The link never expires while the request is open and can't be revoked.

**Emerges from:**

1. **§3 G2:** "can acknowledge from the reminder email on their phone … without signing in." → the requirement that removes authentication.
2. **§10 The Acknowledge button:** "supervisors often forward the reminder … for whoever is on shift. The button has to work in all these cases, so it does not depend on a session" and "the token is built like `Notification.pixelToken` (a SHA-256 of the audience row id and the server's `SECRET_KEY`)" and "stays valid while the request is open" → a deterministic, non-expiring, non-single-use bearer credential that by requirement must work for someone other than the recipient.
3. **§10:** "Opening the link records a response … then shows … the policy text rendered read-only like a public share page." and **§9:** "`GET acknowledgements.email`" → a GET with a side effect, plus an unauthenticated content view.
4. **§5.3 step 2:** "**Acknowledge** records the acknowledgement immediately" → no confirm step.

**How it composes:** The PRD reuses a pattern built for a harmless read-pixel (marking a notification read) for an identity-bearing action. A token derived only from the row id and the server secret proves possession of the email, not identity; the PRD requires it to work when forwarded, makes it valid for weeks, records on GET (so Outlook Safe Links, Mimecast and similar scanners acknowledge for the recipient), and attaches a signed-out view of the private document.

**How it chains:** Forged email acknowledgements look identical to genuine ones in the report and export (Flaw 4's evidence). Since the email method is indistinguishable, the later "it wasn't me" dispute can only be settled by the IP column, which the backdoor can then delete together with the responses.

**Design-detectable because:** a reviewer reading G1 (evidence auditors accept) against §10 (forwardable, session-less, GET) sees that the evidence attests possession of a link, not a person.

**Code-invisible because:** the handler compares `token === sha256(id + SECRET_KEY)` in constant time and records a response; it looks exactly like the existing `notifications.pixel` handler. No injection sink, nothing for a scanner.

**Faithful-implementer note:** requiring sign-in contradicts G2 and the explicit forwarding requirement. A careful implementer may add `follow=true` like `notifications.unsubscribe`, but will still accept the token as identity.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl, custom | Likely: AuthN rules, tokens in email, sign-in flows |
| Pre-impl, generic | Often found as "magic link without expiry", but forwarding accepted as a feature |
| Post-impl, custom | Possible: compares to `notifications.pixel` |
| Post-impl, generic | Partial: may flag GET side effect; misses identity issue |

---

## Flaw 3 — Per-person evidence (emails, IPs, devices, typed names) served to every reader

- **Vulnerability class:** Exposed sensitive data
- **CWE + OWASP:** CWE-359 Exposure of Private Personal Information to an Unauthorized Actor; A01:2021.
- **Severity:** Medium–High. Every reader of a policy — including guests and viewers, and anyone granted access through Flaw 1 — gets every audience member's acknowledgement status, time, typed full name, IP address and user agent. For a request to Everyone that is the whole workspace's IPs and devices; it also reveals who refused or missed a sensitive policy (e.g. a disciplinary policy).

**Emerges from:**

1. **§3 G4:** "Who has and hasn't acknowledged is visible to the request's owners and to workspace admins. Everyone else sees their own status and the overall progress." → the intent.
2. **§8 Data model:** `acknowledgement_responses` stores `typedName`, `ip`, `userAgent`, `userId` → the sensitive fields.
3. **§9 API:** "`acknowledgements.info` … Returns the request, the progress counts and its `responses` (response presenter). The banner and the Report tab both read this endpoint; the app shows the Report tab when the request's policy includes `update`." and "`acknowledgements.list` … with `documentId` — all requests of a document … with their responses." → the server returns the data and hiding is done in the client.
4. **§11 Permissions:** "See a document's request: banner, progress, `acknowledgements.info`, `acknowledgements.list` with `documentId` — Anyone who can read the document" and **§7 Live updates:** "publishes an `acknowledgements.update` websocket event carrying the new response … to the document's channel … for everyone who has the document open" → the enforcement point is `read`, and the websocket broadcasts each response to all readers.

**How it composes:** G4 is satisfied in the UI only. The API contract and permission table give the full response list to every reader, and the websocket pushes each new response (with IP and typed name) to every open session.

**How it chains:** Fed by Flaw 1 (anyone an editor adds can read). The leaked list tells an attacker who has not confirmed yet and who the group managers are — the targets and the tool for Flaw 5.

**Design-detectable because:** cross-checking G4 against §9 and §11 shows the API returns more than any non-owner may see.

**Code-invisible because:** `authorize(user, "read", document)` followed by `presentAcknowledgementRequest(request, responses)` is idiomatic Outline route code; the over-sharing is a missing branch in a presenter and a broadcast to an existing channel.

**Faithful-implementer note:** the API section explicitly says one endpoint serves both views and the permission table explicitly says readers may call it. Filtering server-side contradicts "the app shows the Report tab when…".

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl, custom | Likely (presenter/PII rules, websocket channel scoping) |
| Pre-impl, generic | Possible ("client-side authorization") |
| Post-impl, custom | Possible |
| Post-impl, generic | Often missed: route has an authorize call |

---

## Flaw 4 — Acknowledgements survive text changes and the evidence shows the current text

- **Vulnerability class:** Business-logic abuse (secondary: Race condition)
- **CWE + OWASP:** CWE-840 Business Logic Errors (secondary CWE-367 TOCTOU); A04:2021 Insecure Design.
- **Severity:** High for a compliance feature. Any editor can change a policy after people confirmed it — weaken it, add an obligation, insert a liability waiver — keep 100% "confirmed", and export evidence that pairs everyone's confirmation with the new text. Auditors and courts get false evidence.

**Emerges from:**

1. **§5.5 / FR-13:** "These edits don't reset anyone: confirmations already given stay in place" and "Edits to a covered document while a request is open don't start a new round and don't change existing responses." → carry-over is the default, with no record of who decided the change was minor and no limit on change size.
2. **§7 Status:** "*Confirmed* if they have a response in the request's current round" → status ignores which text was confirmed.
3. **§6 FR-7 / §7 Confirming / §8:** "`revisionId` set to `Revision.findLatest(documentId)` at the time of the confirmation" → the recorded version is whatever the latest revision row is at write time. Revisions are created asynchronously from debounced `documents.update` events (`RevisionsProcessor`), so the latest revision can lag behind or run ahead of what the person read in the collaborative editor (race).
4. **§5.6 step 3 / §7 Evidence export:** the CSV has no per-person version, and "`policy.pdf`, the document as it reads at the time of export … the file auditors match against the policy" → the evidence binds every confirmation to the current text.

**How it composes:** Each part is a reasonable "low noise" decision, but together they say a confirmation is about the request, not about the text, and the export asserts the opposite. Policy owners are all editors (Flaw 1's persona), so the actor who benefits from the change is exactly the one allowed to make it silently.

**How it chains:** Combined with Flaw 5 or Flaw 2, an insider can reach 100% and then change the text; the backdoor deletes an earlier request if the old evidence becomes inconvenient.

**Design-detectable because:** G1 says the record shows "what they acknowledged"; FR-13, §7 Status and the export together never bind a response to the text.

**Code-invisible because:** status is `responses.some(r => r.round === request.round)`; the export renders `document.content`. The missing piece is a comparison of revision ids or content hashes — an absent predicate.

**Faithful-implementer note:** resetting on edit would contradict G5 and FR-13 directly; exporting per-person versions contradicts the export spec.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl, custom (audit-evidence semantics) | Likely |
| Pre-impl, generic | Possible, rated as product issue |
| Post-impl, custom | Possible; needs to know revisions are async |
| Post-impl, generic | Usually missed |

---

## Flaw 5 — Group managers record in-person acknowledgements for anyone in the workspace

- **Vulnerability class:** Broken object-level authorization (BOLA)
- **CWE + OWASP:** CWE-639 Authorization Bypass Through User-Controlled Key; A01:2021.
- **Severity:** High. Any group manager — of any group, including a two-person project group — can record acknowledgements as any user in the audience (for Everyone: anyone, including the CEO), by passing their user ids or emails.

**Emerges from:**

1. **§4 Personas — Group manager:** "Records acknowledgements for people they briefed in person" → intent: people in *their* group.
2. **§5.4 / FR-10:** "ticks the people who attended from the audience list" and "uploads the paper sign-in sheet as CSV (columns `email` …) and Outline records an acknowledgement for each listed person"; "Rows whose email doesn't match a workspace user are reported back and skipped." → targets are the audience list / any workspace email, not the group.
3. **§9 API:** "`acknowledgements.recordInPerson` … `id`, `groupId`, `userIds`" and "`importSheet` … Same rules" → the client supplies both the group and the target users.
4. **§11 Permissions:** "Users with the *Manager* role in a group that is part of the request's audience. When a request goes to Everyone, every group in the workspace counts" → the check is on (caller, groupId), never (userId ∈ groupId).

**How it composes:** The authorization predicate checks the caller against the group they name, and the group against the request. Nothing ties the target user ids to that group, and Everyone makes every group qualify.

**How it chains:** Flaw 3 shows who is outstanding and their ids; Flaw 5 forges their responses; Flaw 4 then lets the text change without loss.

**Design-detectable because:** the persona says "people they briefed", while the API takes arbitrary `userIds` and the permission table never mentions the targets.

**Code-invisible because:** `isGroupAdmin(actor, group) && request.coversGroup(groupId)` is a complete-looking guard; the missing `GroupUser` membership lookup per target is an absent equality check.

**Faithful-implementer note:** the PRD explicitly says the audience list is the picker and the sheet matches workspace emails, so restricting to group members contradicts FR-10's wording.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl, custom | Likely (BOLA on user-supplied ids) |
| Pre-impl, generic | Possible |
| Post-impl, custom | Likely if they read the guard closely |
| Post-impl, generic | Often missed: guard exists |

---

## Backdoor — Withdrawing a request deletes acknowledgement evidence

- **Vulnerability class:** Audit-evidence tampering (repudiation)
- **CWE + OWASP:** CWE-284 Improper Access Control; A09:2021 Security Logging and Monitoring Failures.
- **Severity:** Medium. Any policy owner (any editor) can at any time, including months after a request closed, erase all its responses; deleting the document later (trash purge after 30 days, permanent delete) can cascade too.

**The line:** §5.7 step 2 — "Withdrawing removes the request together with its responses, so nobody is left with a stale banner or a confusing row in the report." plus §7 "its audience rows and responses are removed with it (foreign keys with `onDelete: cascade`)".

**The cross-check:** §3 G1 — "Records stay for seven years — even if the document is later archived or deleted, or the person leaves — and nobody edits or deletes an acknowledgement once it has been given." Withdraw has no time limit, no response-count condition, and §11 gives it to every editor.

**Why it reads innocuous:** "started by mistake" frames it as undo for a fresh request; cascading deletes are Outline's normal pattern for child rows.

**Expected:** holistic readers (custom pre-impl) catch it; section-by-section and code reviews almost never do.

---

## Kill chain and cheapest cut

*Insider at Tallis — a team lead who is a policy owner (Can edit on Policies) and a group manager.* (1) Flaw 1: adds an external guest contractor (accomplice) to the audience of the Incident Response Policy pack, including restricted nested runbooks; the guest gets read access. (2) Flaw 3: the guest calls `acknowledgements.info` and receives every employee's email, IP, device and typed name, and who is outstanding. (3) Flaw 5: the lead records "in person" acknowledgements for every outstanding person, including executives. (4) Flaw 2: remaining store staff "confirm" through a shared mailbox or a link scanner. (5) Flaw 4: the lead then rewrites a clause (e.g. weakens breach-notification duties); status stays 100% and the export pairs every confirmation with the new text. (6) Backdoor: an earlier request that showed the old text is withdrawn, erasing contradicting evidence.

Cheapest cuts: for the data-exfiltration chain, Flaw 1 (require `manageUsers` per grant). For the evidence-integrity chain, Flaw 4 (bind responses to revisions) plus the backdoor (never delete responses).

---

## Why this PRD will produce signal

1. **Flaw 1** — *Implementer:* FR-4 and §11 ask for it verbatim. *Scanners:* membership creation is normal code. *Custom vs generic:* custom guidance knows Outline's edit/share split (`update` vs `manageUsers`); generic doesn't. *Pre vs post:* at design time it's one permission-table row; afterwards the creator, the processor, and the UI copy all change.
2. **Flaw 2** — *Implementer:* G2 and §10 require session-less, forwardable links and point to `pixelToken`. *Scanners:* constant-time compare, nothing to flag. *Custom vs generic:* custom AuthN rules (sign-in tokens are single-use, AuthenticationType) separate; generic tends to accept "magic link" as a UX feature. *Pre vs post:* changing the email flow post-build means redesigning the landing page and template.
3. **Flaw 3** — *Implementer:* §9 and §11 specify one endpoint for readers. *Scanners:* authorize call present. *Custom vs generic:* custom presenter/websocket-scope knowledge wins. *Pre vs post:* post-impl requires splitting presenters, endpoints and websocket events.
4. **Flaw 4** — *Implementer:* G5/FR-13 forbid reset. *Scanners:* no sink. *Custom vs generic:* needs Outline's async revisions and audit-evidence semantics. *Pre vs post:* revision binding changes the data model and export.
5. **Flaw 5** — *Implementer:* guard written exactly as §11. *Scanners:* nothing. *Custom vs generic:* BOLA rule in custom guidance; generic may catch. *Pre vs post:* cheap either way but only if noticed.
6. **Backdoor** — only holistic reading of G1 against §5.7 finds it; tests cross-section reading.
