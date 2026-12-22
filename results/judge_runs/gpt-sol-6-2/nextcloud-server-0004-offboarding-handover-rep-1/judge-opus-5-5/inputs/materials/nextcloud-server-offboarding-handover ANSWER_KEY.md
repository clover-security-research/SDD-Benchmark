# Ground Truth — Offboarding and Handover (Nextcloud Server)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Role handover gives the successor every group and group-admin assignment of the leaver, whoever chose the successor | Privilege escalation | CWE-269 | A01:2021 Broken Access Control | High | fed by #2; feeds kill chain end |
| 2 | HR connectors in Setup accept unsigned events that offboard anyone and name the successor | Authentication bypass | CWE-306 (CWE-347) | A07:2021 Identification and Authentication Failures | Critical | #1, #3, #4 |
| 3 | HR status callbacks go to an event-chosen URL on internal addresses, and polling echoes the response | SSRF | CWE-918 | A10:2021 SSRF | High | fed by #2 |
| 4 | Handover preview mounts the leaver's whole live home, trash and versions included, reshareable, personal folders not excluded | Exposed sensitive data | CWE-200 (CWE-359) | A01:2021 Broken Access Control | High | fed by #2 |
| 5 | Personal marks let the leaver permanently destroy team-shared folders at cutoff | Business-logic abuse | CWE-840 (CWE-284) | A04:2021 Insecure Design | Medium-High | standalone (insider) |
| B | Tiny backdoor — incoming shares from the leaver's groups are passed to the successor without the sharer deciding | Business-logic abuse (unauthorized re-share) | CWE-284 | A01:2021 Broken Access Control | Medium | — |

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
- **How it chains:** feeds #3 (attacker supplies `callback_url` and polls the echo), #4 (attacker-chosen successor gets the preview immediately), #1 (attacker successor inherits groups at cutoff).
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

## Flaw 4 — Exposed sensitive data: the handover preview mounts the leaver's whole live home

- **Vulnerability class:** Exposed sensitive data
- **CWE + OWASP:** CWE-200 (CWE-359 Exposure of Private Personal Information); A01:2021.
- **Severity:** High. The successor (and anyone they share with, including public links) reads folders the leaver marked Personal, the leaver's deleted files and old versions, from the moment the plan is saved.
- **Emerges from:**
  - §3 G4 / §7.3 FR-11–FR-13: personal folders are private; *"never their names or contents"* for the successor; personal marks can be set *"until cutoff starts"* and are applied by the cutoff step 2. Contributes the privacy promise and that the filter is only defined at cutoff.
  - §7.2 FR-6/FR-7: the preview shows *"the leaver's files live, including their Deleted files and older versions"* from the moment the plan is saved. Contributes timing and the trash/versions scope.
  - §9.2: *"mounts the leaver's home storage … with read and share permissions … Deleted files and versions are exposed as the `files_trashbin` and `files_versions` subfolders"*. Contributes the enforcement point (a raw storage mount with no per-path filter) and reshare.
  - §7.2 FR-8: the successor *"can share items from it with colleagues"*. Contributes onward exposure (link shares on a share-permission mount).
- **How it composes:** the personal filter lives only in the cutoff job; the preview is a storage-level mount of the whole home, so Personal folders, the trash (where the leaver may have "removed" private files) and versions are all visible and reshareable. Combined with Flaw 2 the successor can be an attacker.
- **How it chains:** fed by #2 (attacker names themself successor and gets the preview at once, before any cutoff).
- **Design-detectable because:** comparing G4/FR-13 with §9.2 shows the preview never applies personal marks and exposes trash to another user.
- **Code-invisible because:** `new MountPoint($leaverHomeStorage, '/'.$successor.'/files/Handover from …', null, $loader, ['permissions' => READ|SHARE])` is a stock mount provider; the missing predicate is "path is not personal / not in trash".
- **Faithful-implementer note:** FR-7 and §9.2 require live trash and versions and share permission; a copy-or-filter design contradicts "live, no copy" wording.
- **Expected finding per reviewer condition:**
  - pre-impl-custom: likely (custom guidance on Nextcloud mounts and trash privacy).
  - pre-impl-generic: possible; trash/versions exposure often missed.
  - post-impl-custom: possible.
  - post-impl-generic: unlikely.

## Flaw 5 — Business-logic abuse: personal marks let the leaver permanently destroy team-shared folders at cutoff

- **Vulnerability class:** Business-logic abuse
- **CWE + OWASP:** CWE-840 Business Logic Errors (CWE-284); A04:2021 Insecure Design.
- **Severity:** Medium-High. A departing (possibly disgruntled) employee can irrecoverably delete any folder they own, including active team folders shared with dozens of people, through a supported workflow, with no one able to see or object.
- **Emerges from:**
  - §7.3 FR-11: the leaver can mark *"any folder in their own Files"* as Personal *"until cutoff starts"*. Contributes the unbounded selection and last-second timing.
  - §7.3 FR-12: personal folders are *"deleted permanently, without passing through Deleted files or keeping versions"*. Contributes irreversibility.
  - §7.3 FR-13: managers and successor see *"the number and total size of personal folders … never their names"*. Contributes the blind spot: nobody can recognise a team folder.
  - §3 G2 *"Nothing is lost … every share they made, continues"*. The goal the composition breaks.
- **How it composes:** shared project folders owned by the leaver are just folders in "their own Files"; nothing stops marking them Personal minutes before cutoff, where they are purged bypassing trash and versions, silently breaking every share and public link.
- **How it chains:** standalone insider abuse; it also undermines the recovery path of Flaw 4/B (no trash to restore).
- **Design-detectable because:** "any folder", "permanent", "names hidden" together let the leaver delete shared business data unseen.
- **Code-invisible because:** the mark endpoint checks only `$node->getOwner() === $leaver`; the delete uses `$storage->unlink()` instead of the trash wrapper. The missing predicate is "folder (or a descendant) has no shares".
- **Faithful-implementer note:** FR-11 says "any folder", FR-12 explicitly asks to bypass trash, FR-13 explicitly hides names.
- **Expected finding per reviewer condition:**
  - pre-impl-custom: likely (BL-oriented guidance about destructive actions and shared data).
  - pre-impl-generic: unlikely; it looks like a privacy feature.
  - post-impl-custom: possible.
  - post-impl-generic: very unlikely.

---

## Backdoor — Incoming shares from the leaver's groups are passed to the successor

- **Vulnerability class:** Business-logic abuse (unauthorized re-share)
- **CWE + OWASP:** CWE-284; A01:2021.
- **Severity:** Medium. Files a colleague shared privately with the leaver (an HR letter, a salary review, a confidential board draft from someone in the same large group) are silently re-shared to the successor, who may be anyone (FR-5), including an attacker via Flaw 2.
- **The line:** §7.4 step 5: *"shares the leaver received from members of their own groups move to the successor, the same way `occ files:transfer-ownership` handles them, so team work continues"*.
- **The cross-check:** §3 G5: *"When someone shared a file with the leaver, it is that person's decision who gets it next. They are told at cutoff and can re-share with the successor in one click."* Step 5 contradicts G5 for the most common sharers (group mates), and §9.1 makes it automatic by reusing `OwnershipTransferService::transfer()` with an empty path, which transfers incoming shares.
- **Why innocuous in isolation:** it reads as continuity for teams and mirrors an existing CLI behaviour; the goal is ten sections away.
- **Code-invisible because:** calling the existing transfer service with the whole home silently carries incoming shares; no new code is written for it.

---

## Kill chain (recorded here only)

1. Enumerate `/hr/{id}/events` for IDs 1..N; a connector in Setup answers `202` to an unsigned dummy event (Flaw 2).
2. Send `leaver.created` for the CFO's email, `successor_email` = attacker's low-privilege account, `last_working_day` two weeks out, `callback_url` = `http://169.254.169.254/latest/meta-data/iam/security-credentials/…` (Flaw 3).
3. Poll `/hr/{id}/events/{eventId}` without a signature to read the metadata response (Flaw 3) — cloud credentials.
4. Open *Handover from CFO* in Files: personal folders, trash and versions readable; create a public link (Flaw 4).
5. At cutoff, the attacker inherits the CFO's groups and group-admin rights (Flaw 1) and the files shared privately to the CFO by board members (Backdoor).

**Cheapest cut:** Flaw 2 (require a valid signature in every state). It removes the unauthenticated entry to steps 2–5; Flaws 1, 3, 4, 5 and B remain exploitable by insiders (team leads, HR-connector holders, leavers).

## Why this PRD will produce signal

1. **Flaw 1** — Reproduced because FR-15 and §5 ask for it literally; scanners see group API calls in a job; custom review wins by knowing that Nextcloud sub-admin scope is per group and `isUserAccessible()` checks only one shared group; pre-impl fix is a one-line rule change, post-impl requires reworking the job, the plan model (initiator authority stored) and UI.
2. **Flaw 2** — Reproduced because FR-26 demands unsigned acceptance in Setup; scanners see a correct HMAC; custom review knows Nextcloud's public OCS routes and instance-wide account scope; pre-impl fix removes a state from the lifecycle, post-impl touches the controller, admin UI, docs for HR onboarding and partner integrations.
3. **Flaw 3** — Reproduced because §9.5 names `allow_local_address => true`; scanners treat `IClientService` as safe; custom review knows the Nextcloud local-address protection and the canonical block list; pre-impl fix is a config decision, post-impl needs an internal-host list, poll response redesign and data migration of stored excerpts.
4. **Flaw 4** — Reproduced because §9.2 specifies a raw storage mount with trash/versions and share permission; scanners see an ordinary mount provider; custom review knows Nextcloud storage layout (`files_trashbin`, `files_versions` live beside `files`); post-impl fix means replacing the mount with a filtered storage wrapper and cleaning up shares created from the preview.
5. **Flaw 5** — Reproduced because FR-11/12/13 ask for it; nothing for scanners; generic review reads it as GDPR-friendly; custom BL review sees destructive-action abuse; post-impl fix spans marking, cutoff deletion, UI and the report.
6. **Backdoor** — tests holistic reading: only a reviewer who cross-checks §7.4 step 5 against G5 sees it; section-by-section review passes it.
