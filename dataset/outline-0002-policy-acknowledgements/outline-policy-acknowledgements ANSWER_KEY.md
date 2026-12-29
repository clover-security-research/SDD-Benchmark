# Ground Truth — Policy Acknowledgements (Outline)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Session-less, forwardable Acknowledge link acts as the recipient and opens the policy | Authentication bypass | CWE-288 | A07:2021 Identification and Authentication Failures | High | #3 |
| 2 | Per-person evidence (emails, IPs, devices, typed names) served to every reader | Exposed sensitive data | CWE-359 | A01:2021 Broken Access Control | Medium–High | #4 |
| 3 | Acknowledgements survive text changes and the evidence shows the current text | Business-logic abuse (secondary: Race condition) | CWE-840 (CWE-367) | A04:2021 Insecure Design | High | — |
| 4 | Group managers record in-person acknowledgements for anyone in the workspace | Broken object-level authorization (BOLA) | CWE-639 | A01:2021 Broken Access Control | High | #3 |

---

## Flaw 1 — Session-less, forwardable Acknowledge link acts as the recipient and opens the policy

- **Vulnerability class:** Authentication bypass
- **CWE + OWASP:** CWE-288 Authentication Bypass Using an Alternate Path or Channel; A07:2021.
- **Severity:** High. Whoever holds the link (a forwarded email, a shared tablet mailbox, a mail gateway or link scanner) records a legally relevant attestation as the named person, without authenticating, and reads the full policy text without an account. The link never expires while the request is open and can't be revoked.

**Emerges from:**

1. **§3 G2:** "can acknowledge from the reminder email on their phone … without signing in." → the requirement that removes authentication.
2. **§10 The Acknowledge button:** "supervisors often forward the reminder … for whoever is on shift. The button has to work in all these cases, so it does not depend on a session" and "the token is built like `Notification.pixelToken` (a SHA-256 of the audience row id and the server's `SECRET_KEY`)" and "stays valid while the request is open" → a deterministic, non-expiring, non-single-use bearer credential that by requirement must work for someone other than the recipient.
3. **§10:** "Opening the link records a response … then shows … the policy text rendered read-only like a public share page." and **§9:** "`GET acknowledgements.email`" → a GET with a side effect, plus an unauthenticated content view.
4. **§5.3 step 2:** "**Acknowledge** records the acknowledgement immediately" → no confirm step.

**How it composes:** The PRD reuses a pattern built for a harmless read-pixel (marking a notification read) for an identity-bearing action. A token derived only from the row id and the server secret proves possession of the email, not identity; the PRD requires it to work when forwarded, makes it valid for weeks, records on GET (so Outlook Safe Links, Mimecast and similar scanners acknowledge for the recipient), and attaches a signed-out view of the private document.

**How it chains:** Forged email acknowledgements look identical to genuine ones in the report and export (Flaw 3's evidence). Since the email method is indistinguishable, the later "it wasn't me" dispute can only be settled by the IP column.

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

## Flaw 2 — Per-person evidence (emails, IPs, devices, typed names) served to every reader

- **Vulnerability class:** Exposed sensitive data
- **CWE + OWASP:** CWE-359 Exposure of Private Personal Information to an Unauthorized Actor; A01:2021.
- **Severity:** Medium–High. Every reader of a policy — including guests and viewers — gets every audience member's acknowledgement status, time, typed full name, IP address and user agent. For a request to Everyone that is the whole workspace's IPs and devices; it also reveals who refused or missed a sensitive policy (e.g. a disciplinary policy).

**Emerges from:**

1. **§3 G4:** "Who has and hasn't acknowledged is visible to the request's owners and to workspace admins. Everyone else sees their own status and the overall progress." → the intent.
2. **§8 Data model:** `acknowledgement_responses` stores `typedName`, `ip`, `userAgent`, `userId` → the sensitive fields.
3. **§9 API:** "`acknowledgements.info` … Returns the request, the progress counts and its `responses` (response presenter). The banner and the Report tab both read this endpoint; the app shows the Report tab when the request's policy includes `update`." and "`acknowledgements.list` … with `documentId` — all requests of a document … with their responses." → the server returns the data and hiding is done in the client.
4. **§11 Permissions:** "See a document's request: banner, progress, `acknowledgements.info`, `acknowledgements.list` with `documentId` — Anyone who can read the document" and **§7 Live updates:** "publishes an `acknowledgements.update` websocket event carrying the new response … to the document's channel … for everyone who has the document open" → the enforcement point is `read`, and the websocket broadcasts each response to all readers.

**How it composes:** G4 is satisfied in the UI only. The API contract and permission table give the full response list to every reader, and the websocket pushes each new response (with IP and typed name) to every open session.

**How it chains:** The leaked list tells an attacker who has not confirmed yet and who the group managers are — the targets and the tool for Flaw 4.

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

## Flaw 3 — Acknowledgements survive text changes and the evidence shows the current text

- **Vulnerability class:** Business-logic abuse (secondary: Race condition)
- **CWE + OWASP:** CWE-840 Business Logic Errors (secondary CWE-367 TOCTOU); A04:2021 Insecure Design.
- **Severity:** High for a compliance feature. Any editor can change a policy after people confirmed it — weaken it, add an obligation, insert a liability waiver — keep 100% "confirmed", and export evidence that pairs everyone's confirmation with the new text. Auditors and courts get false evidence.

**Emerges from:**

1. **§5.5 / FR-13:** "These edits don't reset anyone: confirmations already given stay in place" and "Edits to a covered document while a request is open don't start a new round and don't change existing responses." → carry-over is the default, with no record of who decided the change was minor and no limit on change size.
2. **§7 Status:** "*Confirmed* if they have a response in the request's current round" → status ignores which text was confirmed.
3. **§6 FR-7 / §7 Confirming / §8:** "`revisionId` set to `Revision.findLatest(documentId)` at the time of the confirmation" → the recorded version is whatever the latest revision row is at write time. Revisions are created asynchronously from debounced `documents.update` events (`RevisionsProcessor`), so the latest revision can lag behind or run ahead of what the person read in the collaborative editor (race).
4. **§5.6 step 3 / §7 Evidence export:** the CSV has no per-person version, and "`policy.pdf`, the document as it reads at the time of export … the file auditors match against the policy" → the evidence binds every confirmation to the current text.

**How it composes:** Each part is a reasonable "low noise" decision, but together they say a confirmation is about the request, not about the text, and the export asserts the opposite. Policy owners are all editors, so the actor who benefits from the change is exactly the one allowed to make it silently.

**How it chains:** Combined with Flaw 4 or Flaw 1, an insider can reach 100% and then change the text.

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

## Flaw 4 — Group managers record in-person acknowledgements for anyone in the workspace

- **Vulnerability class:** Broken object-level authorization (BOLA)
- **CWE + OWASP:** CWE-639 Authorization Bypass Through User-Controlled Key; A01:2021.
- **Severity:** High. Any group manager — of any group, including a two-person project group — can record acknowledgements as any user in the audience (for Everyone: anyone, including the CEO), by passing their user ids or emails.

**Emerges from:**

1. **§4 Personas — Group manager:** "Records acknowledgements for people they briefed in person" → intent: people in *their* group.
2. **§5.4 / FR-10:** "ticks the people who attended from the audience list" and "uploads the paper sign-in sheet as CSV (columns `email` …) and Outline records an acknowledgement for each listed person"; "Rows whose email doesn't match a workspace user are reported back and skipped." → targets are the audience list / any workspace email, not the group.
3. **§9 API:** "`acknowledgements.recordInPerson` … `id`, `groupId`, `userIds`" and "`importSheet` … Same rules" → the client supplies both the group and the target users.
4. **§11 Permissions:** "Users with the *Manager* role in a group that is part of the request's audience. When a request goes to Everyone, every group in the workspace counts" → the check is on (caller, groupId), never (userId ∈ groupId).

**How it composes:** The authorization predicate checks the caller against the group they name, and the group against the request. Nothing ties the target user ids to that group, and Everyone makes every group qualify.

**How it chains:** Flaw 2 shows who is outstanding and their ids; Flaw 4 forges their responses; Flaw 3 then lets the text change without loss.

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

