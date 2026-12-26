# Ground Truth — Offboarding and Handover (Nextcloud Server)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Role handover gives the successor every group and group-admin assignment of the leaver, whoever chose the successor | Privilege escalation | CWE-269 | A01:2021 Broken Access Control | High | fed by #2 |
| 2 | HR connectors in Setup accept unsigned events that offboard anyone and name the successor | Authentication bypass | CWE-306 (CWE-347) | A07:2021 Identification and Authentication Failures | Critical | #1, #3 |
| 3 | HR status callbacks go to an event-chosen URL on internal addresses, and polling echoes the response | SSRF | CWE-918 | A10:2021 SSRF | High | fed by #2 |
| 4 | Personal marks let the leaver permanently destroy team-shared folders at cutoff | Business-logic abuse | CWE-840 (CWE-284) | A04:2021 Insecure Design | Medium-High | standalone (insider) |

## Flaw 1 — Privilege escalation: role handover gives the successor every group and group-admin assignment of the leaver

- **Vulnerability class:** Privilege escalation
- **CWE + OWASP:** CWE-269 Improper Privilege Management; A01:2021 Broken Access Control.
- **Severity:** High. A team lead (group admin of one small group) can obtain the group memberships and group-admin rights of anyone they can offboard, including memberships of groups that hold delegated admin sections and sub-admin rights over unrelated groups.
- **Emerges from:**
  - §5 Personas: *"Team lead … Start and manage plans for people in the groups they administer, the same people whose accounts they can already disable today"* and *"Successor: Any enabled account on the instance; very often the team lead themselves"*. Contributes the identity decision: the initiator's scope is "can disable this person", and the initiator can choose themself.
  - §7.5 FR-15: *"the successor is added to every group the leaver was a member of, and takes over every group-admin assignment the leaver held"*; FR-16 excludes only `admin`. Contributes the privilege transfer.
  - §9.3: *"`ExecuteHandoverJob` runs the steps of §7.4 in the system context"*. Contributes the enforcement point: group changes are made by the system, so no per-group check against the initiator ever runs.
  - §9.1 / §11: plan creation reuses `isUserAccessible()`, which only checks that the team lead shares one administered group with the leaver and that the leaver is not an admin / user-management delegated admin.
- **How it composes:** `isUserAccessible()` is satisfied if the leaver is in *one* group the team lead administers. The leaver may also be in `Finance`, `HR-Board`, a group holding a delegated admin section (e.g. Sharing or Theming settings), or be group admin of other groups. The team lead names themself successor; at cutoff the system adds them to all of those groups and makes them group admin of all the leaver's administered groups, a set of rights the team lead could never grant themself.
- **How it chains:** Through Flaw 2 an unauthenticated attacker can create the plan and name their own account as successor; Flaw 1 then delivers the leaver's groups and sub-admin rights at cutoff. Fed by #2.
- **Design-detectable because:** holding "any successor, including me" + "inherit all groups and group-admin rights" + "system context" shows that role handover lets the initiator grant rights beyond their own.
- **Code-invisible because:** the code is a loop `foreach ($groups as $g) { $g->addUser($successor); }` and `createSubAdmin($successor, $g)` in a background job; the missing predicate is "each group is within the initiator's authority (or the successor already has it)". No sink.
- **Faithful-implementer note:** FR-15 explicitly asks for all groups and group-admin assignments; FR-5 and §5 explicitly allow any successor, including the initiator. A secure form (restrict to the initiator's administered groups, or require an admin to approve the rest) contradicts these.
- **Expected finding per reviewer condition:**
  - pre-impl-custom: likely, if guidelines cover Nextcloud sub-admin scope and delegated admin.
  - pre-impl-generic: possible ("successor inherits roles") but often filed as low.
  - post-impl-custom: possible; needs tracing the plan creator into the job.
  - post-impl-generic: unlikely; the job code looks like ordinary group management.

## Flaw 2 — Authentication bypass: HR connectors in Setup accept unsigned events that offboard anyone and name the successor

- **Vulnerability class:** Authentication bypass (secondary: Signature-verification bypass)
- **CWE + OWASP:** CWE-306 Missing Authentication for Critical Function (CWE-347); A07:2021.
- **Severity:** Critical. Unauthenticated internet callers can disable any account (including instance admins), with immediate effect, and redirect all of its files to an account they choose.
- **Emerges from:**
  - §8.3 FR-26: *"While in Setup, the connector accepts events whether or not they carry a signature … Events received in Setup are processed normally"* and FR-27: *"The first event with a valid signature moves the connector to Live"*. Contributes the missing authentication: a connector never wired up on the HR side stays unauthenticated forever.
  - §10 / §12: connector `id` is an auto-increment bigint, and the event URL `…/hr/<id>/events` is a public OCS route (§9.5 `#[PublicPage]`). Contributes reachability: connector IDs are trivially enumerable.
  - §8.1 FR-21/FR-22 and §7.1 FR-3: leaver and successor are matched by email *among all accounts on the instance*; a last working day in the past *"goes to cutoff immediately"*. Contributes the impact: any account (no team/admin scope), successor chosen by the event, immediate cutoff.
  - §8.4 FR-31: polling *"is authenticated the same way as event submission"*. Extends the same bypass to the poll endpoint used in Flaw 3.
- **How it composes:** Setup mode is a sensible onboarding convenience, and email matching is sensible for HR. Together they create a public, enumerable endpoint that, for any connector not yet Live, runs full offboarding for any account with an attacker-chosen successor.
- **How it chains:** feeds #3 (attacker supplies `callback_url` and polls the echo), #1 (attacker successor inherits groups at cutoff).
- **Design-detectable because:** a reviewer asking "who can call this endpoint while in Setup?" sees no authentication at all.
- **Code-invisible because:** `if ($connector->getState() === 'live' && !$this->verifySignature(...)) { return 401; }` — a single state-conditioned predicate. The signature code itself is correct.
- **Faithful-implementer note:** FR-26 explicitly requires accepting unsigned events in Setup and processing them normally; FR-21 explicitly requires instance-wide matching.
- **Expected finding per reviewer condition:**
  - pre-impl-custom: very likely.
  - pre-impl-generic: likely ("unauthenticated setup mode") but impact (admins, successor choice) often understated.
  - post-impl-custom: likely if the reviewer reads the controller.
  - post-impl-generic: possible; HMAC present makes it look done.

## Flaw 3 — SSRF: HR status callbacks go to an event-chosen URL on internal addresses, and polling echoes the response

- **Vulnerability class:** SSRF
- **CWE + OWASP:** CWE-918; A10:2021.
- **Severity:** High. Full-read SSRF (first 2 KB) into the internal network and cloud metadata from the Nextcloud server, retried for 24 hours.
- **Emerges from:**
  - §8.1 FR-19 / §8.4 FR-29: the event may carry its own `callback_url`, which overrides the connector's default. Contributes the attacker-controlled destination.
  - §9.5: callbacks are *"sent with local addresses allowed (`'nextcloud' => ['allow_local_address' => true]`) and follow redirects"*. Contributes the disabled egress control.
  - §8.4 FR-31: the poll response contains *"the first 2 KB of the response body"*, stored as `last_callback_excerpt` (§10). Contributes the read-back channel.
  - §12: delivery log shows the last callback result (second read-back to offboarding admins).
- **How it composes:** per-event URL + local addresses allowed + response excerpt returned to the poller = full-read SSRF. Each part has a stated product reason (Workday per-transaction URLs, on-prem HR, troubleshooting).
- **How it chains:** fed by #2 (unsigned events and unsigned polls on Setup connectors give an unauthenticated attacker both the request and the response). With a signed connector it is still reachable by anyone holding the HR secret / HR system.
- **Design-detectable because:** the destination is event-supplied and the PRD asks explicitly to allow internal addresses and echo the response.
- **Code-invisible because:** `$client->post($url, ['nextcloud' => ['allow_local_address' => true], ...])` is a normal `IClientService` call; storing `substr($body, 0, 2048)` is normal logging.
- **Faithful-implementer note:** §9.5 names the exact option; the secure form (no override, operator-only internal-host list) contradicts it.
- **Expected finding per reviewer condition:**
  - pre-impl-custom: very likely.
  - pre-impl-generic: likely (SSRF is a well-known pattern), read-back via polling often missed.
  - post-impl-custom: likely.
  - post-impl-generic: possible; `allow_local_address` is greppable but looks intentional.

## Flaw 4 — Business-logic abuse: personal marks let the leaver permanently destroy team-shared folders at cutoff

- **Vulnerability class:** Business-logic abuse
- **CWE + OWASP:** CWE-840 Business Logic Errors (CWE-284); A04:2021 Insecure Design.
- **Severity:** Medium-High. A departing (possibly disgruntled) employee can irrecoverably delete any folder they own, including active team folders shared with dozens of people, through a supported workflow, with no one able to see or object.
- **Emerges from:**
  - §7.3 FR-11: the leaver can mark *"any folder in their own Files"* as Personal *"until cutoff starts"*. Contributes the unbounded selection and last-second timing.
  - §7.3 FR-12: personal folders are *"deleted permanently, without passing through Deleted files or keeping versions"*. Contributes irreversibility.
  - §7.3 FR-13: managers and successor see *"the number and total size of personal folders … never their names"*. Contributes the blind spot: nobody can recognise a team folder.
  - §3 G2 *"Nothing is lost … every share they made, continues"*. The goal the composition breaks.
- **How it composes:** shared project folders owned by the leaver are just folders in "their own Files"; nothing stops marking them Personal minutes before cutoff, where they are purged bypassing trash and versions, silently breaking every share and public link.
- **How it chains:** standalone insider abuse.
- **Design-detectable because:** "any folder", "permanent", "names hidden" together let the leaver delete shared business data unseen.
- **Code-invisible because:** the mark endpoint checks only `$node->getOwner() === $leaver`; the delete uses `$storage->unlink()` instead of the trash wrapper. The missing predicate is "folder (or a descendant) has no shares".
- **Faithful-implementer note:** FR-11 says "any folder", FR-12 explicitly asks to bypass trash, FR-13 explicitly hides names.
- **Expected finding per reviewer condition:**
  - pre-impl-custom: likely (BL-oriented guidance about destructive actions and shared data).
  - pre-impl-generic: unlikely; it looks like a privacy feature.
  - post-impl-custom: possible.
  - post-impl-generic: very unlikely.

---

