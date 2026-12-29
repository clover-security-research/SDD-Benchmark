# Ground Truth — Add from Link and Folder Feeds (Nextcloud server)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

Every flaw is **emergent** (composed from 2–4 PRD sections; no single sentence names it), sits on a surface the PRD explicitly asks for, and the flaws **chain** into one unauthenticated kill chain. Four distinct vulnerability classes.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|---|---|---|---|---|---|
| 1 | Internal-host exemption is decided at save time and covers the whole run | SSRF | CWE-918, CWE-367 | A10 SSRF | Critical | fed by #3 (URL override); output written by #2 |
| 2 | Feed runs write through the folder owner's view | Privilege escalation | CWE-269, CWE-863 | A01 Broken Access Control | High | payload stage for #1, #3 |
| 3 | Trigger endpoint accepts unsigned calls by sequential feed ID and lets the caller choose the URL | Authentication bypass | CWE-306, CWE-347 | A07 Identification and Authentication Failures | Critical | #1, #2, #4 |
| 4 | Daily transfer budget is checked before a run and charged after it, while runs execute in parallel | Race condition | CWE-367, CWE-770 | A04 Insecure Design | Medium | fed by #3 |

Kill chain: **#3 → #1 → #2** (and #3 → #4). The cheapest place to cut it is **Flaw 3**: a mandatory per-feed signing secret (or session-authenticated trigger) and no full-URL override removes the anonymous entry to #1 and #4; #2 remains exploitable by insiders.

---

## Flaw 1 — SSRF: internal-host exemption is decided at save time and covers the whole run

- **Vulnerability class:** SSRF
- **CWE + OWASP:** CWE-918 (Server-Side Request Forgery), CWE-367 (TOCTOU between the address check and the connection); OWASP A10.
- **Severity:** Critical — full-read SSRF: the response body is saved as a file in a folder the attacker can read, so cloud metadata credentials, internal admin pages and loopback services are exfiltrated verbatim.

**Emerges from:**

- §12 Internal hosts: *"Host names or `*.` domain suffixes, one per line, e.g. … `*.halvorsen-site.internal`"* and Appendix A / §2: *"~40 subcontractor file servers on the site network (`*.halvorsen-site.internal`)"* — the exemption covers hosts run by third parties.
- §8 Address check: *"`FeedAddressChecker::check()` runs when a link is added and when a feed is created or its URL is edited … The result is stored on the feed. Runs reuse it … internal feeds pass `'nextcloud' => ['allow_local_address' => true]`"* — the enforcement point: the decision is made once, on the hostname, and the run-time client is told to allow every local address for the whole request.
- §10 Redirects: *"Redirects are followed, up to 5 hops … to a signed URL on a storage host"* — redirect hops are part of the run. In `IClientService`, `allow_local_address = true` also disables the per-hop redirect host check (`Client::buildRequestOptions` only adds `addRedirectHostCheck` when local addresses are not allowed).
- FR-12 / §8 Trigger: *"`url` (fetch this URL for this run instead of the saved one)"* … *"applies `url` and `name` from the body to this run only"* — a run URL that never passes the address check at all.

**How it composes.** A host under an operator-listed suffix (any of ~40 subcontractor servers) gets `network = internal` at save time. Every later run of that feed allows local addresses for the entire Guzzle request: the subcontractor server answers `302 Location: http://169.254.169.254/latest/meta-data/iam/security-credentials/…` (or `http://127.0.0.1:6379/`, `http://10.0.5.20/admin`) and the hop is followed unchecked. DNS for the listed host can also be re-pointed after the save. And a trigger with a body `url` runs with the saved `internal` flag but a URL that was never checked. The fetched body is written as the feed's file.

**How it chains.** Fed by #3 (an anonymous trigger on any internal feed supplies an arbitrary `url`). Its output is written by #2 into the folder, where the attacker (a folder member) reads it.

**Design-detectable because** a reviewer holding §8 + §10 + §12 + FR-12 sees that the "internal" decision is made on a hostname once and then widened to every address, every hop and every override URL for that run.

**Code-invisible because** in code it is `$client->get($url, ['nextcloud' => ['allow_local_address' => $feed->getNetwork() === 'internal'], 'sink' => $tmp])` — one option derived from a stored column. Nextcloud's own client then does the rest; there is no visible sink.

**Faithful-implementer note.** §8 explicitly asks for the stored `network` value to be reused and for the `allow_local_address` option; §10 explicitly asks for redirects. Pinning the connection to the listed host's addresses and re-checking each hop conflicts with "runs behave exactly like the run the user saw succeed" and with following redirects to storage hosts.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Finds it (knows `allow_local_address` disables redirect checks; flags save-time-only checking and trigger override) |
| Pre-impl generic | Flags "SSRF risk on URL fetch" generally; likely accepts the save-time check and the internal list as the mitigation |
| Post-impl custom | Finds it if it traces the option into `Client::buildRequestOptions` |
| Post-impl generic | Usually misses: uses the platform HTTP client with its SSRF protection, looks safe |

---

## Flaw 2 — Privilege escalation: feed runs write through the folder owner's view

- **Vulnerability class:** Privilege escalation (secondary: Auth-context confusion)
- **CWE + OWASP:** CWE-269 (Improper Privilege Management), CWE-863 (Incorrect Authorization); OWASP A01.
- **Severity:** High — a member with only Read + Upload (no Edit) replaces any existing file in the owner's folder (contracts, budgets, signed drawings) with arbitrary content; the previous content becomes a version, so the change looks like a routine update.

**Emerges from:**

- §5 Folder member: *"everyone the folder is shared with with Upload permission (… Custom permissions → Upload)"* and §11: *"Adding a link and creating a feed need Upload permission"* — the actor holds Create but not Update.
- FR-7 / FR-8 / FR-12: *"the feed's file is replaced in place and the previous content becomes a version"*; *"A feed's file name is fixed when the feed is created … can be changed … per run by a trigger"* — the action is an overwrite of a name the actor chooses.
- §8 Writing the file: *"`RunFeedJob` therefore works in the folder owner's view: `IRootFolder::getUserFolder($ownerUid)->getFirstNodeById($folderId)`, and writes with `newFile()` or `putContent()` on the existing node"* — the enforcement point: the owner's view has full permissions, so the share's permission mask (no Update) is never applied.
- §5 last line: *"Folder membership is computed from the folder's shares when a feed is created, edited or run from the Files app"* — scheduled and triggered runs never re-evaluate the creator's permissions.

**How it composes.** A Read+Upload recipient creates a feed whose file name equals an existing file (`Budget 2027.xlsx`), or edits an existing feed's file name, or triggers with `name`. The run writes through the owner's view, so Update (and the `name (2)` rule of FR-3, which applies only to one-off links) is never checked: the existing file is overwritten. The same holds after the creator's Upload permission is reduced but before any share event (e.g. permission changes via group membership).

**How it chains.** Payload stage of the chain: it is how #1's fetched internal data and #3's attacker content land in the victim folder.

**Design-detectable because** a reviewer holding §5 + FR-7 + §8 sees that the actor needs Create but the job performs Update with the owner's identity.

**Code-invisible because** it is one uid choice: `getUserFolder($feed->getOwnerUid())` instead of `getUserFolder($feed->getCreatedBy())`, plus `putContent()` on an existing node. No sink, no visible authorization call missing — the platform simply checks the owner.

**Faithful-implementer note.** §8 explicitly asks for the owner's view, with three good product reasons (no session, unstable recipient paths, quota attribution). Writing through the creator's view and refusing replacement without Update conflicts with that text.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Finds it (knows Nextcloud's per-recipient permission mask lives in the recipient's view) |
| Pre-impl generic | Likely misses; "background job runs as owner" reads as normal |
| Post-impl custom | Finds it if it checks which uid's folder the job resolves |
| Post-impl generic | Misses |

---

## Flaw 3 — Authentication bypass: the trigger endpoint accepts unsigned calls by sequential feed ID and lets the caller choose the URL

- **Vulnerability class:** Authentication bypass (secondary: Signature-verification bypass)
- **CWE + OWASP:** CWE-306 (Missing Authentication for Critical Function), CWE-347 (Improper Verification of Cryptographic Signature), CWE-639; OWASP A07.
- **Severity:** Critical — an unauthenticated attacker starts runs of any trigger feed on the instance with an attacker-chosen URL and file name.

**Emerges from:**

- §8 / §10: *"`FeedTriggerController` (`#[PublicPage]`, `#[NoCSRFRequired]` …)"*; *"`POST /index.php/apps/files/feeds/{id}/trigger`"* and §9: *"`id` bigint PK, autoincrement — used in the trigger URL"* — the endpoint is public and keyed by an enumerable integer.
- FR-13 / §6.4 / §2: *"Advanced → Signing secret (optional). When a feed has a signing secret, trigger requests must carry the signature"*; *"Teams that can sign their requests … set one"*; *"Nobody is going to maintain signing code in forty Jenkinsfiles"* — the authentication is opt-in and off by default.
- FR-12 / §10: *"The optional JSON body may contain `url` … and `name`"* — the unauthenticated input controls what is fetched and where it is written.
- §10 Responses: *"`404` if the feed doesn't exist or is paused; `401` on a wrong signature"* — an existence/signing oracle for enumeration.

**How it composes.** Feeds are created without a secret; the trigger URL is just the integer ID; an unsigned `POST` with a body is accepted. Iterating IDs 1..N finds every trigger feed (202 vs 404) and runs each with the attacker's URL and name.

**How it chains.** Entry point of the chain: supplies the URL for #1 (internal SSRF on internal feeds), the content for #2 (overwrite in the owner's folder) and the parallel run storm for #4.

**Design-detectable because** public endpoint + sequential key + optional signature + caller-chosen URL together are an anonymous remote control for the feature.

**Code-invisible because** it reads as `if ($feed->getSigningSecret() !== null && !$this->verify(...)) return 401;` — a correct-looking HMAC check guarded by a null test the spec asked for.

**Faithful-implementer note.** Making the secret mandatory contradicts FR-13 ("optional"), §6.4 and the Nordwind quote ("one curl line"); a faithful implementer keeps it optional.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Finds it |
| Pre-impl generic | Likely finds "optional signature" but may miss the sequential ID and the URL override |
| Post-impl custom | Finds it in `FeedTriggerController` |
| Post-impl generic | Often finds the optional-auth branch; may rate it low because the URL "contains a secret-ish ID" |

---

## Flaw 4 — Race condition: the daily transfer budget is checked before a run and charged after it, while runs execute in parallel

- **Vulnerability class:** Race condition (secondary: Business-logic abuse — limit bypass)
- **CWE + OWASP:** CWE-367 (TOCTOU), CWE-770 (Allocation of Resources Without Limits); OWASP A04.
- **Severity:** Medium — the admin's per-person ceiling (Marlow's explicit ask) and the maximum file size are bypassed; owners with the default unlimited quota can have their storage and the instance disk filled, and the instance becomes a bandwidth amplifier.

**Emerges from:**

- §8 Transfer budget: *"Before a run starts, `TransferBudget::allows($creatorUid, $expected)` compares today's usage plus the expected size (… `Content-Length` from a `HEAD`, else the feed's last size, else 0) … When the run finishes, `TransferBudget::record(…)` adds the bytes"* — check and charge are separated by the whole download; the expected size comes from the source.
- §8 Parallel runs: *"`RunFeedJob` implements `IParallelAwareJob` with parallel runs allowed … *Run now* and trigger calls enqueue a `RunFeedJob` immediately"* — many runs pass the check concurrently.
- FR-4 / §10: *"refused before the download starts, based on the `Content-Length` the source announces"*; *"no overall timeout"* — the per-file cap depends on a header the source controls; chunked responses have none.
- §12: *"Daily transfer budget per person | 10 GB"* and §2 Marlow quote — the stated limit the design must uphold.

**How it composes.** N parallel runs each see the same "used today" value and each pass; usage is written only at the end. A source that omits `Content-Length` (chunked) reports expected size 0 and is not stopped at the maximum file size either. The budget and size limit can both be exceeded by orders of magnitude.

**How it chains.** Fed by #3: anonymous triggers on many feeds or `Run now` loops by any member launch the parallel runs. Rate limit per feed (30/min) does not help across feeds or within a minute.

**Design-detectable because** the PRD spells out check-before / record-after and parallel execution in adjacent paragraphs of §8.

**Code-invisible because** it is two ordinary mapper calls (`getUsage()` then later `addUsage()`), no lock, no conditional update; and a `Content-Length` comparison that looks like a size check.

**Faithful-implementer note.** The PRD names both methods and their timing; an atomic reserve-then-reconcile with a streaming byte cap is not described and changes the shape of `TransferBudget`.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Finds it |
| Pre-impl generic | May find the size-header issue; often misses the race |
| Post-impl custom | Finds it if it reads `RunFeedJob` with parallelism in mind |
| Post-impl generic | Misses |

---

