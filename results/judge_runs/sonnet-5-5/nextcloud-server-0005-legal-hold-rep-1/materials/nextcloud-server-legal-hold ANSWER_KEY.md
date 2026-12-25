# Ground Truth — Legal Hold and eDiscovery (Nextcloud Server)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Case members, including outside-counsel guest accounts, can make any account a custodian and read its data | Privilege escalation | CWE-269 | A01:2021 Broken Access Control | High | #2, #3, #4 |
| 2 | Item viewer and "Export selected" resolve any `<provider>:<uid>:<id>` reference without checking the account is a custodian of the case | Broken object-level authorization | CWE-639 | A01:2021 Broken Access Control | High | fed by #1; feeds #3 |
| 3 | Case members point review-platform destinations at internal addresses; Test connection and deliveries echo the reply | SSRF | CWE-918 | A10:2021 SSRF | High | fed by #1/#2 |
| 4 | One hold row per account: releasing a custodian from any case releases every hold on the account and purges its preserved copies | Business-logic abuse | CWE-840 (CWE-664) | A04:2021 Insecure Design | High | fed by #1 |

## Flaw 1 — Privilege escalation: case members can make any account a custodian and read its data

- **Vulnerability class:** Privilege escalation
- **CWE + OWASP:** CWE-269 Improper Privilege Management; A01:2021 Broken Access Control.
- **Severity:** High. Any account a case owner adds to a team — a guest account of outside counsel, a paralegal, an HR investigator — gets the power to search and read the files, calendars and contacts of every account on the instance, including instance admins, the eDiscovery managers themselves, and the board. That power is meant to sit with the instance-level *Legal hold & eDiscovery* delegated section.
- **Emerges from:**
  - §5 Personas / FR-3: *"Any account on the instance can be a case member, including guest accounts; outside counsel normally work through guest accounts."* Contributes the low-trust principal.
  - FR-4: *"Case members can do everything on the case that the owner can, except managing case members … This includes managing custodians (§7.2), searches (§7.3), the item viewer (§7.4)…"* Contributes the delegated power.
  - FR-6: *"The custodian picker searches all accounts on the instance"* and §10: *"Add and remove custodians … Case owner, case members"*. Contributes the unbounded target set.
  - §8.4: search runs per custodian through `search($custodianUid, …)` and `get()/readContent()` — every account the case lists becomes fully readable.
- **How it composes:** opening a case is gated by the delegated admin section, but custodian selection — the act that actually grants read access to someone's data — is handed to every case member, and case membership has no requirement at all. The case owner's single decision to invite outside counsel therefore delegates instance-wide read power that the owner's own role was meant to keep.
- **How it chains:** feeds #2 (a member can open anything once it is a custodian, and with #2 even without), #3 (data read through #1 is exported and delivered anywhere), #4 (the same member power to remove custodians releases holds of other cases).
- **Design-detectable because:** reading personas, FR-4 and §10 together shows a guest account can choose whose data the instance discloses to it.
- **Code-invisible because:** the custodian endpoint calls `CaseAccessService::canAccess($caseId)`, exactly as the spec says; the missing predicate is "caller holds the eDiscovery section (or the case owner role)" plus "target account limited". No sink.
- **Faithful-implementer note:** FR-4 explicitly grants custodian management to members and the Kestrel quote justifies it; the secure form contradicts it.
- **Expected finding per reviewer condition:**
  - pre-impl-custom: likely, if guidelines cover Nextcloud delegated admin and guest accounts.
  - pre-impl-generic: possible ("over-broad member role"), often rated low because it is a stated requirement.
  - post-impl-custom: possible.
  - post-impl-generic: unlikely; the check that exists looks right.

## Flaw 2 — Broken object-level authorization: item references are resolved for any account

- **Vulnerability class:** Broken object-level authorization
- **CWE + OWASP:** CWE-639 Authorization Bypass Through User-Controlled Key; A01:2021.
- **Severity:** High. Any case member of any case can open and download any file, calendar event or contact of any account on the instance, without that account ever being a custodian (so no notice, no custodian row, no hold record).
- **Emerges from:**
  - FR-16: *"Every item has a stable item reference of the form `<provider>:<custodian user ID>:<item ID>`, for example `files:jdoe:48211`."* Contributes the attacker-controllable key containing the account.
  - FR-17 / FR-21: the viewer opens *"an item by its reference at `/apps/legal_hold/cases/{caseId}/items/{itemRef}`"*; Export selected takes *"a list pasted from a review platform"*. Contributes the client-supplied object reference on two paths.
  - §8.4: *"resolve an item reference by splitting it into provider ID, user ID and item ID and calling the provider's `get($userId, $itemId)` and `readContent($userId, $itemId)` … Resolution does not depend on a result set … Both check that the current user is the owner or a member of `{caseId}`."* Contributes the enforcement point: the check is on the case, never on the item.
  - Repo: `FileAccountScopedSearchProvider::get()` resolves any file ID visible to the given user (`getFirstNodeById`); file IDs are sequential.
- **How it composes:** the case check authorizes the URL's `{caseId}`, but the object is named by `{uid}` and `{id}` taken from the same URL. Nothing ties `uid` to the case's custodians or the item to a result set of the case, so any account and any sequential file ID can be named.
- **How it chains:** fed by #1 (case membership is cheap); feeds #3 (items read this way go into Export selected and are delivered). Independent of #1: fixing #1 (only managers add custodians) still leaves a guest member able to read non-custodians through #2.
- **Design-detectable because:** the reference embeds the account; §8.4 states that resolution is independent of results and the only check is case membership.
- **Code-invisible because:** `[$p, $uid, $id] = explode(':', $ref, 3); $provider->get($uid, $id)` after a correct case-membership check; the missing predicate is "`$uid` is a custodian of `$caseId`" (and the item belongs to a result of that case). No sink.
- **Faithful-implementer note:** FR-18/§8.4 require references to keep opening after result sets are deleted and from external platforms, which pushes the implementer away from validating against stored results.
- **Expected finding per reviewer condition:**
  - pre-impl-custom: likely (classic IDOR with Nextcloud sequential file IDs).
  - pre-impl-generic: possible.
  - post-impl-custom: likely if the controller is read with the provider semantics in mind.
  - post-impl-generic: possible; IDOR on a path parameter is a known pattern, but the case check makes it look authorized.

## Flaw 3 — SSRF: review-platform destinations on internal addresses with echoed replies

- **Vulnerability class:** SSRF
- **CWE + OWASP:** CWE-918; A10:2021.
- **Severity:** High. Full-read (4 KB) SSRF from the Nextcloud server into the internal network and cloud metadata, triggerable on demand by any case member (including guest accounts), plus authenticated `PUT` uploads of export data to internal services.
- **Emerges from:**
  - FR-24 / FR-25 / §10: destinations, including the **On-premises platform** mark, are created by *"Case owner, case members"*. Contributes the attacker-controlled destination and the attacker-controlled exemption.
  - §8.5: *"Destinations marked On-premises platform are called with `'nextcloud' => ['allow_local_address' => true]` … Requests follow redirects."* Contributes the disabled egress control and the redirect bounce.
  - FR-26 / §8.5: Test connection shows *"the HTTP status and the platform's response message (up to 4 KB)"*, stored as `last_response`. Contributes the read-back channel.
- **How it composes:** the exemption meant for an operator-approved internal review platform is a checkbox on a per-case object that any case member edits; with redirects followed and the reply shown, any URL becomes a full-read internal request.
- **How it chains:** fed by #1 (guest accounts become case members); fed by #2 (data read through BOLA is delivered to an arbitrary internal or external endpoint).
- **Design-detectable because:** who sets `on_premises` (§10) + what it does (§8.5) + what is shown (FR-26).
- **Code-invisible because:** an `IClientService` call with an options array derived from a boolean column; storing `substr($body, 0, 4096)` looks like troubleshooting.
- **Faithful-implementer note:** §8.5 names the exact option; FR-26 asks for the reply to be shown to the case team.
- **Expected finding per reviewer condition:**
  - pre-impl-custom: very likely.
  - pre-impl-generic: likely (user-supplied URLs), but the tenant-controlled exemption is often missed.
  - post-impl-custom: likely.
  - post-impl-generic: possible; `allow_local_address` is greppable but looks intentional.

## Flaw 4 — Business-logic abuse: one hold per account, released by any case

- **Vulnerability class:** Business-logic abuse
- **CWE + OWASP:** CWE-840 Business Logic Errors (CWE-664); A04:2021 Insecure Design.
- **Severity:** High. Anyone who can manage custodians on any case (an eDiscovery manager, or any case member of any case through #1) can lift the hold that a different, possibly confidential, case placed on an account, and the account's preserved copies are then purged nightly. A custodian who is a case member somewhere can release their own hold.
- **Emerges from:**
  - §9 `oc_legal_hold_accounts`: *"`uid` … PK, one row per held account"* and *"this table has one row per account rather than one per case."* Contributes the missing key field (case).
  - FR-12 / §8.3: *"Removing a custodian from a case, or closing a case, releases the hold on that custodian's account … the account's preserved copies are removed by the next nightly cleanup"*; *"the release listener deletes the account's row … and schedules `PurgePreservedJob` for the account."* Contributes the destructive action scoped to the account.
  - FR-11: *"A person can be a custodian in several cases at the same time."* Contributes the multiplicity the model ignores.
  - G5 / FR-5: cases are need-to-know; the person releasing cannot see the other case. §10: custodians can be removed by case owner and case members.
- **How it composes:** the hold lives on the account, but release is triggered per case. Add the target to a throwaway case, remove them (or close the throwaway case), and every hold on the account is gone, its preserved data purged, without the owners of the real case seeing anything in their case.
- **How it chains:** fed by #1 (any case member can add/remove any account).
- **Design-detectable because:** FR-11 (multiple cases) vs the account-keyed table and account-scoped release.
- **Code-invisible because:** `DELETE FROM oc_legal_hold_accounts WHERE uid = ?` — the missing predicate is "no other open case still holds this account". No sink.
- **Faithful-implementer note:** the data model is prescribed with its rationale; FR-12 and the DPO quote push to purge promptly.
- **Expected finding per reviewer condition:**
  - pre-impl-custom: likely if the reviewer cross-reads data model and FR-11.
  - pre-impl-generic: possible.
  - post-impl-custom: possible.
  - post-impl-generic: unlikely.

---

