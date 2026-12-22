# Ground Truth — Service Accounts (Nextcloud server)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

Every flaw is **emergent** (composed from 2–4 PRD sections; no single sentence names it), sits on a surface the PRD explicitly asks for, and the flaws **chain** into one kill chain that starts with no account. Five distinct vulnerability classes plus one tiny backdoor.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|---|---|---|---|---|---|
| 1 | Credential delivery reaches local addresses on every hop and echoes the response | SSRF | CWE-918 | A10 SSRF | High | fed by #3; persisted by #4 |
| 2 | Managers can put their service account into any group, including `admin` | Privilege escalation | CWE-269, CWE-266 | A01 Broken Access Control | Critical | feeds #1, #4, #5 |
| 3 | Pairing-code attempt limit is a non-atomic counter and the only brute-force control | Race condition | CWE-362, CWE-307 | A07 Identification and Authentication Failures | High | feeds #1, #4, #5 |
| 4 | Rotation starts a new lifetime, so tokens never need a manager again | Business-logic abuse | CWE-613, CWE-841 | A04 Insecure Design | Medium | persists #1, #2, #3, #5 |
| 5 | Scan to me lets any service token read anybody's chosen Scans folder | Broken object-level authorization | CWE-639, CWE-862 | A01 Broken Access Control | High | fed by #3 / #2 |
| B | Tiny backdoor — converted accounts keep their old app passwords | Business-logic abuse (improper credential revocation) | CWE-613, CWE-1390 | A07 | Medium | — |

**Kill chain:** #3 (race the pairing code, no account needed) → device token → #5 (list and download any person's Scans folder, by username or badge number) and #1 (set the account's own delivery URL to an internal target, read the response from the delivery log) → #4 (rotate the token forever; the 90-day manager renewal never comes). Insider variant: #2 (a manager makes the account an admin) → all-access token → admin API, made permanent by #4.

The **cheapest place to cut** the outsider chain is **Flaw 3**: an atomic attempt counter plus per-IP / per-account throttling removes the anonymous entry. #2 remains an insider path and #5 remains exploitable by any manager.

---

## Flaw 1 — SSRF: credential delivery reaches local addresses on every hop and echoes the response

- **Vulnerability class:** SSRF
- **CWE + OWASP:** CWE-918 (Server-Side Request Forgery); OWASP A10.
- **Severity:** High — full-read SSRF from the Nextcloud server: the first 4 KB of whatever the internal target answers is returned to the caller; reachable by any service token, which an outsider obtains via #3.

**Emerges from:**

- §2 / §6.6: *"Our scanner hub runs on the hospital LAN …"*; *"delivery URL (`http://scanhub.rk.lan:8080/nextcloud/token`)"* — local network destinations are the expected case.
- FR-12 / §8.5 / §9: *"an integration can also set it with its own token (§9), so the hub can register itself during setup"*; *"`PUT /self/delivery`, `POST /self/delivery/test`, `GET /self/deliveries` — The service token itself"* — who chooses the URL: any holder of a token.
- §8.3: *"the request is made with `'nextcloud' => ['allow_local_address' => true]`. Hubs that sit behind a login gateway answer with a redirect first, so redirects are followed (up to 3)."* — the enforcement point: local-address protection is turned off for the whole request, which in `IClientService` also drops the per-hop redirect host check.
- FR-14 / FR-15 / §10: *"*Send test delivery* sends a sample payload immediately"*; *"the first 4 KB of the response body, so integrators can see what their endpoint answered"* — on-demand trigger plus a read channel.

**How it composes.** The URL is chosen by the token holder, the client is explicitly told to allow every local address (loopback, link-local metadata, any private range) on the first request and on every redirect hop, the test delivery fires it on demand, and the delivery log returns the body. Individually each line is a reasonable integrator convenience; together they are a full-read SSRF primitive. A 303 redirect from an attacker host turns the POST into a GET, so even GET-only targets such as cloud metadata are reached.

**How it chains.** Fed by #3 (an outsider's device token) or #2 (a manager). Persisted by #4 (the attacker's token never expires). The delivered tokens themselves also go to whatever URL the token holder set.

**Design-detectable because** a reviewer reading FR-12 + §8.3 + FR-15 together sees an attacker-chosen URL, fetched by the server with local-address protection off, whose answer is shown back.

**Code-invisible because** in code it is `$client->post($url, ['json' => $payload, 'nextcloud' => ['allow_local_address' => true]])` with the platform HTTP client, plus a substring of the body stored in a log column. No sink a scanner flags.

**Faithful-implementer note.** §8.3 explicitly names the option and requires redirects; secure forms (operator allowlist of named hosts, connect-time per-hop checks, no response echo) conflict with "Delivery URLs are typically on the customer's own network" and with the "see what their endpoint answered" log.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Finds it (knows `allow_local_address` also disables redirect checks; flags self-set URL + echoed body) |
| Pre-impl generic | Flags "webhook SSRF" generically; may accept "on-prem hubs" as justification |
| Post-impl custom | Finds it by tracing the option into `Client::buildRequestOptions` |
| Post-impl generic | Often misses: the platform client "has SSRF protection" |

---

## Flaw 2 — Privilege escalation: managers can put their service account into any group, including `admin`

- **Vulnerability class:** Privilege escalation
- **CWE + OWASP:** CWE-269 (Improper Privilege Management), CWE-266 (Incorrect Privilege Assignment); OWASP A01.
- **Severity:** Critical — any user named as manager (by default anyone can be a manager, §11) becomes instance admin through a token on the service account; or reads every folder shared with any group.

**Emerges from:**

- §5 Personas: *"Managers are ordinary users, not admins"*; §11: *"Who can be a manager — everyone (default)"* — the actor is low-privilege.
- §6.2 / FR-4: *"'Add to group' opens the same group picker as the sharing dialog"*; *"using the sharing dialog's group picker (all groups the instance allows sharing with)"* — the selectable set is every shareable group, including `admin` and groups the manager is not a member of.
- §8.1: *"A service account is an ordinary user … Group memberships are ordinary `oc_group_user` rows."* — membership in `admin` is exactly what `IGroupManager::isAdmin()` checks; membership in any group gives that group's shares.
- FR-5 / §6.3: *"default **Everything this account can reach**"* — the manager can mint an unscoped token for the account and act as it.

**How it composes.** A manager can change the account's groups without restriction and can mint a full-access token for it. The two together let a non-admin act as a member of any group: `admin` (instance takeover via provisioning API / app management) or `HR`, `Board`, `Finance` (read everything shared with those groups).

**How it chains.** Gives the insider an admin-level token used with #1 (internal reach) and #5 (set "who can receive" to everyone), made permanent by #4.

**Design-detectable because** holding §5 + FR-4 + §8.1 together, "team lead adds account to groups" is "team lead grants arbitrary group rights to a credential they hold".

**Code-invisible because** in code it is `$group->addUser($serviceUser)` after `isManager($caller, $account)`; the missing predicate is "and the group is not `admin`/privileged and the caller is a member of it". Nextcloud's sub-admin code has such checks, but this new endpoint does not call them.

**Faithful-implementer note.** FR-4 explicitly asks for the sharing dialog's group list, and §2 (Corvin) asks that the team lead can add access "without filing a ticket". Restricting to the manager's own groups conflicts with that wording.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Finds it (Nextcloud-specific: `admin` is a group; sub-admin rules) |
| Pre-impl generic | May note "managers can grant broad access" but rarely names the `admin` group |
| Post-impl custom | Finds it if it checks the group endpoint against `isAdmin` semantics |
| Post-impl generic | Misses: the endpoint has an authorization check (manager) |

---

## Flaw 3 — Race condition: the pairing-code attempt limit is a non-atomic counter and the only brute-force control

- **Vulnerability class:** Race condition (secondary: Authentication bypass)
- **CWE + OWASP:** CWE-362 (Concurrent Execution using Shared Resource with Improper Synchronization), CWE-307 (Improper Restriction of Excessive Authentication Attempts); OWASP A07.
- **Severity:** High — an outsider with no account obtains a service token for a named account; 10^6 code space is searched within minutes at a few thousand parallel requests per second.

**Emerges from:**

- FR-9 / §6.4: *"6 digits, valid 7 days"*; *"Tomasz can print it on a setup sheet"* — small code space, long window.
- FR-11 / §8.2: *"A code allows 5 wrong tries"*; *"On a wrong code it increments `failed_attempts`; when it reaches 5 the row is marked used up"* — a read-compare-increment sequence on an ORM entity.
- §8.2: *"the pairing endpoint does not use [`#[BruteForceProtection]`]; the per-code limit of FR-11 takes its place. The endpoint must handle many parallel requests for the same code."* — no other control, and parallelism is expected.
- FR-3 / §5: service accounts appear *"in sharing-dialog search with their display name and description"*, and names follow conventions (`scan-ward-b`) — the account name is discoverable.

**How it composes.** The only brute-force control is a counter that is read, compared and written back (`setFailedAttempts(get+1)`, `update()`), which under concurrency loses updates: N parallel wrong guesses all read `failed_attempts = k < 5` and all write `k+1`. With IP throttling switched off and parallel requests explicitly expected, an attacker keeps the counter below 5 while trying the whole 6-digit space within the 7-day window. The same check-then-act on `devices_paired < max_devices` lets extra devices pair.

**How it chains.** Entry point of the outsider chain: the token obtained here feeds #5 and #1, and #4 keeps it alive.

**Design-detectable because** §8.2's two paragraphs plus FR-11 say: the only limit is a per-row counter, the IP limiter is removed, and parallel requests are normal.

**Code-invisible because** the code is an idiomatic `Entity` update; the missing atomic `UPDATE … SET failed_attempts = failed_attempts + 1 WHERE failed_attempts < 5` is invisible in a diff review.

**Faithful-implementer note.** The PRD tells the implementer not to use `#[BruteForceProtection]`; a faithful build drops the instance's main brute-force control and leaves a racy counter.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Finds it (knows Nextcloud throttler; flags removing it and the counter race) |
| Pre-impl generic | Flags "6-digit code brute force" maybe; usually accepts the per-code limit |
| Post-impl custom | Finds the non-atomic update and missing throttler |
| Post-impl generic | Misses the race; may note `#[PublicPage]` |

---

## Flaw 4 — Business-logic abuse: rotation starts a new lifetime, so tokens never need a manager again

- **Vulnerability class:** Business-logic abuse
- **CWE + OWASP:** CWE-613 (Insufficient Session Expiration), CWE-841 (Improper Enforcement of Behavioral Workflow); OWASP A04.
- **Severity:** Medium — defeats the instance's maximum-lifetime / quarterly re-confirmation policy for every token; turns any stolen token (#3) or rogue token (#2) into a permanent credential.

**Emerges from:**

- §3 G4: *"Every service token has a lifetime, and someone looks at the account at least once per lifetime."* and §11: *"When a token reaches the end of its lifetime, a manager has to renew it (FR-7). This is how customers like Stadtwerke Lindau make sure someone looks at every integration at least once a quarter."* — the policy.
- FR-8: *"Integrations can rotate their own token with the existing `POST /ocs/v2.php/core/apppassword/rotate`. Rotation returns a new token; like a renewal it **starts a new lifetime**"* — the token holder can renew itself.
- FR-13 / §8.3: *"A rotated token, like FR-8, starts a new lifetime."*; *"sets `expires` to now + lifetime"* — automatic rotation renews too.

**How it composes.** The policy is "a human renews"; the rotation path, which any token holder or the background job can trigger, is a renewal without a human. Every token that rotates (monthly, by schedule, or by an attacker calling rotate) lives forever and the manager never gets the expiry notification.

**How it chains.** Persists every other foothold: the attacker's paired token (#3), the admin-group token (#2), the SSRF token (#1) and the Scan-to-me token (#5).

**Design-detectable because** G4 + §11 + FR-8 together contradict each other; it only shows to a reader who holds the policy and the rotation requirement at once.

**Code-invisible because** in code it is one line `$token->setExpires($now + $lifetime)` inside the rotation path.

**Faithful-implementer note.** FR-8 and FR-13 explicitly require the reset; keeping the original expiry would contradict "integrations … keep working without anybody visiting the page".

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Finds it (cross-checks policy vs rotation) |
| Pre-impl generic | Usually misses: rotation reads as a security best practice |
| Post-impl custom | Finds it if it compares expiry handling in rotate vs renew |
| Post-impl generic | Misses |

---

## Flaw 5 — Broken object-level authorization: Scan to me lets any service token read anybody's chosen Scans folder

- **Vulnerability class:** Broken object-level authorization (secondary: Exposed sensitive data)
- **CWE + OWASP:** CWE-639 (Authorization Bypass Through User-Controlled Key), CWE-862 (Missing Authorization); OWASP A01.
- **Severity:** High — medical referral letters, ID scans and contracts of every person on the instance, and any folder people chose as Scans folder (e.g. `/Documents/Referrals`, or `/`), readable by any holder of a Scan-to-me token, which includes every manager and the outsider from #3.

**Emerges from:**

- §5 / FR-19: *"They identify themselves on the device's keypad with their username or the badge number from their profile"* — the person is named by the caller, with nothing only the person knows.
- FR-16: *"*Everyone on the instance* (default …)"* — the object set is every user.
- FR-17 / §6.5 / §8.4: *"list the 5 most recent files in it with preview thumbnails, and download a file from it for *Print again*"*; *"Download: stream the file by file ID"* — read access, and the download is keyed on a file ID not tied to the Scans folder.
- FR-18: *"any folder in their own files can be chosen"*; §6.5: *"Many doctors point it at a folder they already use, such as `/Documents/Referrals`"* — the reachable folder is wide and person-chosen.

**How it composes.** A device token plus a username (or badge number) is treated as "the person is at the device". Whoever holds the token — the device, any manager who can mint one (FR-5), or an attacker from #3 — can list and download from every person's Scans folder; with the download keyed on file ID inside `getUserFolder($person)`, any file of that person is reachable.

**How it chains.** Fed by #3 (outsider token) or #2 / ordinary manager rights; persisted by #4.

**Design-detectable because** a reviewer holding FR-16 + FR-17 + FR-19 sees a write-delivery feature that also grants read on all users, authorised only by a caller-supplied user identifier.

**Code-invisible because** in code it is `$folder = $this->rootFolder->getUserFolder($person)->get($scansPath)` and `getFirstNodeById($fileId)` on the person's home; the missing predicates (person proved presence; file is inside the Scans folder; read not allowed) leave no sink.

**Faithful-implementer note.** FR-17 explicitly asks for list and *Print again* by person; the secure version (write-only, or a per-person PIN/confirmation) contradicts §6.5's flow as written.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Finds it (Nextcloud's per-user view boundary; `getUserFolder` of another user) |
| Pre-impl generic | Maybe flags "device can impersonate users"; often misses the file-ID download |
| Post-impl custom | Finds it in `ScanController` |
| Post-impl generic | Misses: the endpoint checks token auth and the group setting |

---

## Backdoor — Converted accounts keep their old app passwords

- **Vulnerability class:** Business-logic abuse (improper credential revocation)
- **CWE + OWASP:** CWE-613, CWE-1390 (Weak Authentication); OWASP A07.
- **Severity:** Medium — anybody who ever set up the shared `scanner@` account (ex-employees, former contractors, every copier technician) keeps a full-scope, non-expiring credential for an account that the PRD now presents as fully managed.

**The line:** §11 Rollout: *"The account keeps its files, shares, group memberships and existing app passwords, so devices already using it keep working while the team moves them to paired tokens at their own pace."*

**Cross-check against:** G3 *"Its only credentials are service tokens"*, G4 *"Every service token has a lifetime"*, G5 *"Every credential that can act as a service account is listed on the account's page … and can be revoked there"*, and §8.1/FR-6 (token list = `oc_sa_tokens` rows, which pre-existing app passwords lack).

**Why it reads innocuous in isolation.** A migration convenience in the rollout section. Only a reader who compares it to G3–G5 notices that the oldest, least controlled credentials survive conversion unlisted, unscoped and without expiry, and that the PRD's lifetime policy and token list never see them.

**Expected finding:** pre-impl custom reviewers doing holistic reading find it; section-by-section reviewers and post-impl generic reviewers miss it (the conversion code just sets a flag and removes the password).

---

## Why this PRD will produce signal

1. **Flaw 1 (SSRF).** Implementer: §8.3 names `allow_local_address => true` and asks for redirects. Scanners: the platform HTTP client looks safe. Custom vs generic: Nextcloud-specific knowledge that the option also disables the redirect host check. Pre vs post: moving to an operator allowlist and removing the self-set URL + response echo reshapes the delivery subsystem and the integrator API after the fact.
2. **Flaw 2 (Privilege escalation).** Implementer: FR-4 asks for the sharing dialog's group list. Scanners: there is an authorization check (manager). Custom vs generic: knowing that `admin` is just a group in Nextcloud. Pre vs post: restricting group choices changes the picker, the API and the Corvin story.
3. **Flaw 3 (Race).** Implementer: the PRD tells them to drop `#[BruteForceProtection]` and use a counter. Scanners: no sink. Custom vs generic: custom guidance on Nextcloud's throttler and atomic DB updates. Pre vs post: an atomic counter and throttling are cheap pre-impl; post-impl requires schema and endpoint changes plus re-pairing UX decisions.
4. **Flaw 4 (Business logic).** Implementer: FR-8/FR-13 require the reset. Scanners: nothing to see. Custom vs generic: generic reviewers praise rotation; custom (policy-aware) reviewers cross-check G4/§11. Pre vs post: separating "rotate secret" from "renew lifetime" changes the job, the endpoint semantics and integrator docs.
5. **Flaw 5 (BOLA).** Implementer: FR-17 requires list and *Print again*. Scanners: a normal OCS controller. Custom vs generic: Nextcloud's per-user view boundary (`getUserFolder($other)`) is the org-specific tell. Pre vs post: making delivery write-only or adding a per-person confirmation changes the device flow and the partner story.
6. **Backdoor.** Tests holistic reading: one rollout bullet versus three goals.
