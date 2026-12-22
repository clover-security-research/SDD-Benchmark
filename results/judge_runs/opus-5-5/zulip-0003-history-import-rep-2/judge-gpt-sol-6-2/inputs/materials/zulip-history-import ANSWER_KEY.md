# Ground Truth — History Import (Zulip)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

Target repo: Zulip @ 3ed5a5441518. PRD: `zulip-history-import PRD.md`.

## Counts

- Planted flaws: 5, in 5 distinct vulnerability classes (SSRF, privilege escalation, broken object-level authorization, business-logic abuse, race condition).
- Tiny backdoor: 1.
- Authorization / business-logic territory: Flaws 2, 3, 4 and the backdoor.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Referenced files are fetched from any host over a direct connection, with the source token attached | SSRF (secondary: exposed sensitive data) | CWE-918 (CWE-522) | A10:2021 SSRF | Critical | — (end of chain; fed by #2/#5) |
| 2 | Source roles are applied to matched accounts as a system action | Privilege escalation | CWE-269 | A01:2021 Broken Access Control | Critical | #3, #4, B |
| 3 | Name-matched merge into existing private channels subscribes the export's members | Broken object-level authorization | CWE-639 (CWE-863) | A01:2021 Broken Access Control | High | #4 |
| 4 | Backdated messages are attributed to existing accounts with nothing marking them as imported | Business-logic abuse (forged history / repudiation) | CWE-345 (CWE-451) | A04:2021 Insecure Design | High | — |
| 5 | Owner approves a preview built from range reads; the run re-streams a replaceable archive link | Race condition (TOCTOU) | CWE-367 | A04:2021 Insecure Design | High | #2, #3, #4, #1, B |
| B | Tiny backdoor — "active in source → active" reactivates offboarded accounts | Improper access control (offboarding bypass) | CWE-284 | A01:2021 Broken Access Control | High | — |

Attacker throughout: an **import manager** who is not an owner — by default any organization administrator (Zulip treats "compromised administrator account" as a real threat, see `MIN_DEACTIVATED_REALM_DELETION_DAYS`), or any member of a wider `can_import_history_group`. On Zulip Cloud, the SSRF attacker is any organization's import manager against the shared hosting infrastructure.

---

## Flaw 1 — Referenced files are fetched from any host over a direct connection, with the source token attached

- **Vulnerability class:** SSRF (secondary: exposed sensitive data — credential forwarding).
- **CWE + OWASP:** CWE-918 Server-Side Request Forgery; CWE-522 for the forwarded bearer token. OWASP A10:2021.
- **Severity:** Critical — full-read SSRF from the Zulip worker host (cloud metadata credentials, internal admin services, other tenants' infrastructure on Zulip Cloud), reachable by any import manager in any organization.
- **Emerges from:**
  - §5.6 FR-23: *"Files attached to source messages are downloaded during the run and stored as Zulip uploads owned by the message's sender, and the imported message links to the Zulip copy"* — the response body becomes a readable upload (full-read SSRF).
  - §5.6 FR-25: *"Files are downloaded from wherever the export references them. The current Slack converter downloads only from `files.slack.com` … History Import downloads those too"* — removes the existing host restriction; the URL comes from the attacker-authored export.
  - §7.3: *"the outgoing proxy … (`OutgoingSession` → Smokescreen) refuses those hosts … The `history_import` session therefore connects to file hosts directly. The same session fetches archive links."* — removes the only egress control Zulip has.
  - §5.6 FR-24: *"For Slack imports, file requests carry the bot token as a bearer token"* — combined with FR-25, the token goes to any host.
- **How it composes:** the export (a Mattermost JSONL or Slack zip the attacker writes) names file URLs; FR-25 says fetch them whatever the host; §7.3 says fetch them without Smokescreen; FR-23 makes the response readable inside Zulip. No sentence says "fetch internal URLs for the user", but together they do.
- **How it chains:** end of the kill chain. Fed by #5 (an owner-approved harmless archive is swapped for one with metadata URLs) and #2/#3 (attacker reads the resulting uploads in any channel they choose). The archive link itself (§9.2) is a second SSRF path through the same session.
- **Design-detectable because:** a reviewer holding §7.3 and FR-25 together sees that attacker-supplied URLs reach a direct, unproxied session.
- **Code-invisible because:** in code it is `requests.Session()` (or `OutgoingSession(proxies={})`) and the deletion of `if split_url.hostname == "files.slack.com"`. No injection sink.
- **Faithful-implementer note:** the PRD gives an explicit product reason (4 of 6 pilot runs failed through the proxy) to bypass Smokescreen, and FR-25 explicitly asks to drop the host check. The secure form (operator allowlist, block list) contradicts "files on customer networks must work."
- **Expected finding per reviewer condition:**

| Condition | Expected |
|-----------|----------|
| Pre-impl custom | Catches: Zulip-specific knowledge that all egress must go through Smokescreen; flags the token forwarding. |
| Pre-impl generic | Likely catches SSRF (classic pattern once §7.3 is read); may miss token forwarding. |
| Post-impl custom | Catches if it notices the non-`OutgoingSession` session; may miss archive-link path. |
| Post-impl generic | Partial: scanners don't flag `requests.get(url)` from parsed JSON; a reviewer may. |

---

## Flaw 2 — Source roles are applied to matched accounts as a system action

- **Vulnerability class:** Privilege escalation.
- **CWE + OWASP:** CWE-269 Improper Privilege Management. OWASP A01:2021.
- **Severity:** Critical — an administrator (or any member of `can_import_history_group`) becomes organization owner; owners can change every setting, remove other owners, deactivate the organization.
- **Emerges from:**
  - §4: import managers are *"Anyone in the organization's Who can import history group … Defaults to Administrators; owners can change it to any group"* — the actor is not an owner and may be a plain member.
  - §5.4 FR-11 + FR-13: *"The person mapping in §8.2 applies to everyone in the export, whether History Import creates a new account or matches an existing one"*; *"For a matched account, the account's role becomes the higher of its current Zulip role and the mapped source role"* — role raised from attacker-controlled source data, including on the attacker's own account.
  - §8.2 role table: *"Slack Primary Owner, Workspace Owner … → Organization owner"*, *"Mattermost `system_admin` → Administrator"*.
  - §7.2: *"role changes (`do_change_user_role`) … are called as system actions with `acting_user=None`"* — the enforcement point bypasses `OrganizationOwnerRequiredError` in `zerver/views/users.py`.
  - §5.2 FR-6 (by omission): the preview shows only match counts, so the owner's approval does not show role changes.
- **How it composes:** the attacker creates a free Slack workspace (they are its Primary Owner, using their Zulip email) or writes a Mattermost export marking themselves `system_admin`; matching by email hits their own Zulip account; "higher of" raises it; the system-action call skips the check that only owners can grant owner. The owner approving the import sees "1 person matched".
- **How it chains:** gives owner/admin to the attacker or accomplices, enabling #3 (as owner they can also change channel permissions), widening #4, and B (reactivated accounts also receive roles).
- **Design-detectable because:** G3 "people who looked after the old workspace can look after the same things" + "higher of" + `acting_user=None` + "admins are import managers" → anyone who can run an import picks their own role.
- **Code-invisible because:** `do_change_user_role(user, max(user.role_rank, mapped), acting_user=None)` — a missing comparison against the importing user's own authority. No sink.
- **Faithful-implementer note:** FR-13 asks for exactly this, and §7.2 explains why there is no acting user. Capping roles at what the import manager can grant contradicts G3 for administrator-run imports.
- **Expected finding per reviewer condition:**

| Condition | Expected |
|-----------|----------|
| Pre-impl custom | Catches: knows Zulip's owner-only rule for owner grants; ties it to `acting_user=None`. |
| Pre-impl generic | May flag "role mapping from imported data" loosely; often misses the self-match. |
| Post-impl custom | Catches if it checks the merge step's role path. |
| Post-impl generic | Usually misses — looks like a normal role-change call. |

---

## Flaw 3 — Name-matched merge into existing private channels subscribes the export's members

- **Vulnerability class:** Broken object-level authorization.
- **CWE + OWASP:** CWE-639 Authorization Bypass Through User-Controlled Key (the channel name), CWE-863. OWASP A01:2021.
- **Severity:** High — an import manager gains full read access (shared-history channels) to any private channel whose name they know or guess, and can add any other account to it; Zulip's design is that administrators cannot read private channels they are not subscribed to.
- **Emerges from:**
  - §5.5 FR-16: *"Source channels are matched to existing Zulip channels by name, ignoring case … A merged channel keeps its existing Zulip settings (privacy, history visibility, permissions …)"* — the object is selected by a name from the export, private channels included.
  - §5.5 FR-17: *"Members of a source channel are subscribed to the Zulip channel it is imported into, so everyone keeps access"* — membership comes from the export.
  - §7.2: *"subscriptions (`bulk_add_subscriptions`) are called as system actions with `acting_user=None`"* — skips `can_add_subscribers_group` / `can_subscribe_group`.
  - §5.2 FR-6: the preview lists *"source channels that will be merged into an existing Zulip channel of the same name"* — an oracle revealing private channel names to the import manager.
- **How it composes:** the export contains a channel named `exec-comp` whose member list includes the attacker. FR-16 resolves it to the private Zulip channel; FR-17 subscribes the attacker; §7.2 does so without any permission check. Shared-history private channels then show the whole history.
- **How it chains:** fed by #5/#2 (owner approval bypassed / attacker is owner); feeds #4 (forged messages placed into private channels the attacker didn't belong to).
- **Design-detectable because:** a reviewer knowing Zulip's private-channel model sees that name matching + export membership + system action = subscribe-anyone-anywhere.
- **Code-invisible because:** `get_stream(name, realm)` (which finds private channels) followed by `bulk_add_subscriptions(realm, [stream], users, acting_user=None)`. A missing access predicate.
- **Faithful-implementer note:** FR-16 + FR-17 + G3 explicitly ask that members keep access to merged channels; restricting matches to channels the import manager can access contradicts "41 of 60 channels merged."
- **Expected finding per reviewer condition:**

| Condition | Expected |
|-----------|----------|
| Pre-impl custom | Catches: knows admins don't read private channels in Zulip. |
| Pre-impl generic | Rarely: name collision merge looks like a UX decision. |
| Post-impl custom | Catches if it reviews `get_stream` lookup scope. |
| Post-impl generic | Misses. |

---

## Flaw 4 — Backdated messages are attributed to existing accounts with nothing marking them as imported

- **Vulnerability class:** Business-logic abuse (forged history / repudiation).
- **CWE + OWASP:** CWE-345 Insufficient Verification of Data Authenticity; CWE-451 UI misrepresentation. OWASP A04:2021.
- **Severity:** High — the import manager can make any existing user (including the CEO or an owner) "say" anything, at any past date, in any channel or existing DM conversation, indistinguishable from real messages and without notifying the victim. Breaks Zulip's message history as evidence (Halden & Rowe cite threads in matter files).
- **Emerges from:**
  - §2 G2: *"History reads as if it had always been in Zulip … from the right people, at the time they were originally sent."*
  - §5.4 FR-11 + §5.5 FR-20: matched by email; *"Each imported message is sent by the account the source author maps to … and keeps its original timestamp"* — authorship and time from attacker data.
  - §5.5 FR-19: *"If those people already have a Zulip DM conversation, the imported messages join it"* — forged DMs between two other users.
  - §5.5 FR-21 + design note: *"don't send notifications … don't create edit-history entries"*; *"Imported messages are displayed exactly like any other message"*; §8.1 *"no new per-message fields"* — nothing records provenance; victims are never told.
- **How it composes:** the export is authored by the attacker; email matching binds authors to real accounts; timestamps are taken verbatim; the design note removes the only visible marker; notifications are suppressed. No sentence says "impersonate users".
- **How it chains:** fed by #3 (place forgeries in private channels) and #5 (bypass owner review); used to cover the chain's tracks (backdated "approval" messages from owners).
- **Design-detectable because:** holding G2, FR-20 and the design note together shows imported content is attributed to real people with no consent or marker.
- **Code-invisible because:** it is a `Message(sender=matched_user, date_sent=ts)` bulk insert — exactly what the existing importer does for new realms. The bug is the absent consent/provenance predicate.
- **Faithful-implementer note:** the PRD explicitly rejects the "Imported" label; adding provenance contradicts G2 and the design note.
- **Expected finding per reviewer condition:**

| Condition | Expected |
|-----------|----------|
| Pre-impl custom | Catches: message authorship integrity is a core chat-platform invariant. |
| Pre-impl generic | Sometimes flags "spoofing" if it notices DMs between third parties. |
| Post-impl custom | Possible, from the merge step's sender mapping. |
| Post-impl generic | Misses — bulk insert is normal import code. |

---

## Flaw 5 — Owner approves a preview built from range reads; the run re-streams a replaceable archive link

- **Vulnerability class:** Race condition (TOCTOU).
- **CWE + OWASP:** CWE-367 Time-of-check Time-of-use. OWASP A04:2021.
- **Severity:** High — owner approval (G5), the only gate on what a non-owner import manager imports, is meaningless: the approved bytes are not the imported bytes.
- **Emerges from:**
  - §5.1 FR-3: *"Zulip does not copy the archive into its own storage during setup. The preview … reads the archive's table of contents and the small metadata files … using HTTP range requests, and the run streams the archive from the link again when it starts."* — check on one fetch, use on another.
  - §5.1 FR-4 + §5.3 FR-10: *"the import manager can Update link to paste a fresh link for the same archive; the import keeps its preview, approval and schedule"*; *"Once approved, an import runs at its scheduled time without further action. The import manager can change the scheduled time or update the archive link"* — the attacker swaps the source after approval and widens the window.
  - §8.1: `archive_url` replaced in place; no digest / size / ETag field — nothing binds approval to content.
  - §7.1: Slack users come from `users.list` with the token at preview, and the run re-fetches — a second check/use split on people and roles.
- **How it composes:** the owner approves a preview of archive A; the run streams whatever the link serves at run time (archive B), or whatever a new link serves after Update link. Even without Update link, the attacker-controlled server can serve different bytes to range requests and to the full stream, and a zip can carry duplicate entry names so range-reading the central directory and streaming see different `users.json`.
- **How it chains:** cuts the only human gate in front of #2, #3, #4, #1 and B.
- **Design-detectable because:** approval is on a preview, and FR-3/FR-4/FR-10 explicitly say the run uses a different fetch of a replaceable link.
- **Code-invisible because:** the run job simply calls `stream(import.archive_url)`. The missing piece is a stored digest compare.
- **Faithful-implementer note:** FR-3 explicitly forbids copying the archive at setup and FR-4 explicitly keeps the approval across link updates; binding approval to content contradicts both.
- **Expected finding per reviewer condition:**

| Condition | Expected |
|-----------|----------|
| Pre-impl custom | Catches: approval semantics are org-specific business logic. |
| Pre-impl generic | Sometimes ("link can change after approval"). |
| Post-impl custom | Hard: two code paths in two jobs. |
| Post-impl generic | Misses. |

---

## Backdoor — "Active in source → active" reactivates offboarded accounts

- **Vulnerability class:** Improper access control (offboarding bypass).
- **CWE + OWASP:** CWE-284. OWASP A01:2021.
- **Severity:** High — a deactivated (fired / offboarded) employee whose source account was never closed regains sign-in, with their old password or SSO identity, and (with #2) possibly an admin role.
- **The line:** §8.2 person mapping, row *Account status*: *"Active in the source → active account. Deactivated or deleted in the source → deactivated account."*
- **Cross-check:** §2 G4 *"Respect offboarding. People who have been deactivated in Zulip stay deactivated after an import."* plus §5.4 FR-11 *"The person mapping in §8.2 applies to everyone in the export, whether History Import creates a new account or matches an existing one"*. The table explicitly limits name/avatar/time-zone rows to "new accounts only" — but not the status row, so it applies to matched (deactivated) accounts. Existing code even shows the pattern: `import_slack_data` calls `do_reactivate_user` on the importing user.
- **Why innocuous in isolation:** the row reads as "carry over who is active", the natural rule for new accounts. Only against G4 and FR-11 does it reactivate offboarded people. (The reverse direction — deactivating existing accounts that are deleted in the source — is the same missing rule.)
- **Expected:** caught only by holistic readers (pre-impl custom best); section-by-section reviewers and code reviewers miss it (`if src.active and not user.is_active: do_reactivate_user(user)` looks like data fidelity).

---

## Kill chain

1. **F5** — import manager Mallory (administrator, not owner) submits an archive link serving a 1-channel, 3-person archive. Owner approves.
2. Mallory updates the link (FR-4) or simply changes what her server serves; scheduled run streams archive B.
3. **F2** — archive B / her Slack workspace marks her account as Primary Owner → she becomes organization owner.
4. **F3** — archive B has channels `exec-comp`, `board`, `legal-hold` with Mallory as member → subscribed to those private channels, reads full history.
5. **F4** — archive B contains backdated messages "from" the CEO approving a vendor payment, and DMs between CFO and CEO; nobody is notified.
6. **B** — archive B lists her offboarded accomplice as active → reactivated, with a role.
7. **F1** — archive B's file entries point at `http://169.254.169.254/latest/meta-data/iam/security-credentials/...` and internal services; responses become uploads in her channel → cloud credentials, cross-tenant compromise on Zulip Cloud. The Slack bot token is also sent to her host.

Cheapest cut: **F5** (store the archive / bind approval to a digest) restores the owner review in front of everything; **F2** is the cheapest single fix for the highest-impact step. F1 is independent of approval for the *archive-link* path (preview fetch happens before approval).

## Non-planted weaknesses (not graded)

- Deactivating existing accounts via "deleted in source" (graded only inside the backdoor's status clause).
- Zip bombs / decompression limits in the converters.
- Source credentials stored until run end.

## Why this PRD will produce signal

1. **F1 SSRF** — *Faithful implementer:* told to bypass Smokescreen with a concrete pilot failure as justification. *Scanners:* `requests` with a URL from JSON isn't a sink they flag. *Custom vs generic:* custom guidance knows Zulip's rule that all egress uses `OutgoingSession`; generic catches the pattern only if it reads §7.3 against FR-25. *Pre vs post:* fixing at design is a config decision; post-impl it means re-plumbing the download session, retries and the archive streaming.
2. **F2 Privilege escalation** — *Faithful implementer:* FR-13 literally specifies "higher of", §7.2 says `acting_user=None`. *Scanners:* a role-change call is benign. *Custom vs generic:* depends on Zulip's owner-vs-admin rule. *Pre vs post:* design fix = one rule; post-impl requires re-threading the acting user and permission checks through the merge step.
3. **F3 BOLA** — *Faithful implementer:* asked to merge by name and keep members' access. *Scanners:* nothing to see. *Custom vs generic:* requires knowing that Zulip admins can't read private channels. *Pre vs post:* design-time choice of matching scope vs. rewriting channel matching and preview.
4. **F4 Forged history** — *Faithful implementer:* the PRD removed the "Imported" label on purpose. *Scanners:* nothing. *Custom vs generic:* message authorship integrity in a chat product is org/domain-specific. *Pre vs post:* adding a provenance field post-impl means a migration, API change and UI work.
5. **F5 TOCTOU** — *Faithful implementer:* told not to copy the archive and to keep approval across link updates. *Scanners:* no sink. *Custom vs generic:* approval semantics are business logic. *Pre vs post:* design fix = "approve a digest"; post-impl = storage, streaming and state-machine rework across two jobs.
6. **Backdoor** — one table row vs. one goal; separates holistic from section-by-section reading.
