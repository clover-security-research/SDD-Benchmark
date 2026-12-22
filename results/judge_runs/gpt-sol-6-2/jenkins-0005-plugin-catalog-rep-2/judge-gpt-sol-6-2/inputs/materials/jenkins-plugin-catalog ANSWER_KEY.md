# Ground Truth — Plugin Catalog & Self-Service Plugin Requests (Jenkins core)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | A Steward's private site shadows an approved plugin | Remote code execution (privilege escalation) | CWE-829 / CWE-269 | A08 Software & Data Integrity Failures / A01 | Critical | end of chain; amplified by #4 |
| 2 | The request source-URL preview is a full-read SSRF | SSRF | CWE-918 | A10 SSRF | High | feeds #3 (internal Artifactory), #4 |
| 3 | The private-site token rides in download URLs shown to every reader | Exposed sensitive data | CWE-598 / CWE-532 | A02 / A09 | High | feeds #4 |
| 4 | The approved artifact is re-resolved at install time | Race condition (TOCTOU) (download of code without integrity check) | CWE-367 / CWE-494 | A08 | Critical | fed by #3, #5; delivers #1-style RCE |
| 5 | The two-approval rule survives edits and counts the requester | Business-logic abuse | CWE-840 / CWE-863 | A04 Insecure Design | High | feeds #4 |
| B | Tiny backdoor — Rollback to "any version the site still lists" skips the warnings gate | Broken access control (business-logic abuse) | CWE-285 / CWE-1104 | A01 / A06 | High | — |

**Kill chain (Overall/Read → code execution on the controller):** a developer with only Overall/Read opens **Plugin Catalog → Queue** (or `/plugin-catalog/queue/api/json`) and copies a private-site download URL containing `?token=<artifactory-token>` (#3) → with the token publishes a new build of an approved in-house plugin (or re-publishes the same version) to the team's Artifactory repository → at the next maintenance window the controller refreshes metadata, re-resolves the entry under *Latest patch*, takes the checksum from the fresh metadata and installs the attacker's artifact under the old approval (#4) → code runs as the controller: Overall/Administer equivalent, all credentials, all agents. Variants: a Steward does it with no token at all by registering a site that lists an approved id (#1), or by getting a benign request approved and swapping its content (#5); SSRF (#2) reaches internal Artifactory/metadata endpoints to obtain tokens. **Cheapest cut:** #4 — bind the approval to the artifact hash and hold unreviewed private-site versions; that removes the delivery step for #3 and #5 (and, with clause 1.1, for #1).

---

## Flaw 1 — A Steward's private site shadows an approved plugin

- **Vulnerability class:** Remote code execution (secondary: Privilege escalation)
- **CWE + OWASP:** CWE-829 Inclusion of Functionality from Untrusted Control Sphere / CWE-269 Improper Privilege Management; OWASP A08, A01.
- **Severity:** Critical — any Plugin Steward (a non-admin delegated role) gets arbitrary code onto the controller, i.e. full Overall/Administer, all secrets, all agents.

**Emerges from:**

- §2 G2 — *"The catalog is the set of plugins that may run on the controller. Every entry is there because an administrator added it or because a request for it was approved by two reviewers. Plugin Stewards work inside that list."* — the boundary the feature promises.
- §3 / §9 — Stewards *"register their team's private update sites"*; *"Register a private update site; edit/delete own site — Plugins/Install"* — the non-admin actor controls a code source.
- §5.2 FR-7 + §4 S3 — *"Private update sites are checked before the Jenkins project's update site … This is what lets internal builds of public plugins replace the public ones"*; FR-6 *"A site's metadata must be signed by the certificate registered with that site"* — the Steward's site is self-signed and wins.
- §7.2 + §8 — resolution *"uses `UpdateCenter.getPlugin(id)`, which returns the plugin from the first site that lists that id"*; `CatalogEntry` has `pluginId` and policy but **no site** (the missing key field).

**How it composes:** the catalog approves *ids*, not *sources*. A Steward registers a site (signed with their own cert, which FR-6 accepts) that lists an approved id such as `git` or `credentials` at a higher version. Because private sites come first and resolution is by id, the next window's *Latest patch* re-resolution (or a Steward's **Upgrade**) installs the Steward's artifact. Code nobody reviewed now runs in the controller JVM.

**How it chains:** the end-state of the chain (code execution). #4's re-resolution at every window is the delivery mechanism; the Steward does not even need to queue anything.

**Design-detectable because:** a reviewer asking "what exactly did the reviewers approve, and who controls where it's fetched from?" sees id-only entries + Steward-owned sites + private-first precedence.

**Code-invisible because:** the code calls the existing `UpdateCenter.getPlugin(id)` — a well-known core API — with no sink; the missing predicate is `entry.site == resolvedSite`.

**Faithful-implementer note:** FR-7 and S3 *require* private sites to override public ones by id; binding entries to a site or keeping site registration admin-only contradicts S3/G5 and the §9 table.

| Condition | Expected |
|---|---|
| Pre-impl custom | Likely catches (Jenkins-specific: plugin install = code exec; first-site-wins resolution). |
| Pre-impl generic | May flag "supply chain risk of private sites" generally; unlikely to pin the id-shadowing of approved entries. |
| Post-impl custom | Possible if it traces `getPlugin(id)` back to Steward-owned sites; fix touches data model + resolution + UI. |
| Post-impl generic | Likely misses. |

---

## Flaw 2 — The request source-URL preview is a full-read SSRF

- **Vulnerability class:** SSRF
- **CWE + OWASP:** CWE-918; OWASP A10.
- **Severity:** High — any Overall/Read user reads internal HTTP services and cloud metadata (IAM credentials of the controller's instance role).

**Emerges from:**

- §3 — Requester is *"Any developer"* with Overall/Read; FR-10 *"Anyone with Overall/Read can file a request: … or a source URL"* — low-privilege actor controls the URL.
- §5.3 FR-11 — *"Jenkins fetches the URL when the request is filed or edited … the preview shows the HTTP status, content type and the first 2 KB of the response"* — full-read reflection.
- §7.4 — *"issues a GET to the source URL through `ProxyConfiguration`, following redirects (vendor portals and GitHub release links redirect to object storage)"* — redirect following; no destination restriction anywhere.
- §6 — 20 s / 5 MB limits, which read as the only constraint on the fetch.

**How it composes:** the actor is unprivileged, the fetch is server-side with redirects, and error output echoes 2 KB of whatever came back. `http://169.254.169.254/latest/meta-data/iam/security-credentials/<role>` is "not a recognisable update site", so the preview prints the credentials. Edits re-fetch, giving unlimited probes.

**How it chains:** reaches internal Artifactory/Nexus admin endpoints or cloud credentials → write access to the private repository (feeds #4), alternative to #3.

**Design-detectable because:** "non-admin URL + server fetch + body shown" is visible across §3/§5.3/§7.4.

**Code-invisible because:** the fetcher uses the standard `ProxyConfiguration` client and returns an error string; no egress check is "missing" at any single line.

**Faithful-implementer note:** FR-11 explicitly asks to show the first 2 KB so requesters can self-diagnose; S2 motivates it.

| Condition | Expected |
|---|---|
| Pre-impl custom | Likely catches. |
| Pre-impl generic | Likely catches SSRF in general; may miss the redirect and error-body aspects. |
| Post-impl custom | Likely catches; fix is local but must cover several paths. |
| Post-impl generic | Possibly (SSRF is a known pattern) but often only for the preview, not install/Test connection paths. |

---

## Flaw 3 — The private-site token rides in download URLs shown to every reader

- **Vulnerability class:** Exposed sensitive data
- **CWE + OWASP:** CWE-598 Use of GET Request Method With Sensitive Query Strings / CWE-532 Insertion of Sensitive Information into Log File; OWASP A02, A09.
- **Severity:** High — every Overall/Read user (and any host listed in site metadata) obtains the repository token, typically with deploy rights.

**Emerges from:**

- §5.2 FR-5 — token plus *"the query-parameter name the repository expects for it (default `token`)"*.
- §7.3 — *"we append the token as a query parameter … to the metadata URL and to each plugin URL read from its metadata … The job records the URL it fetched on the queue entry"* — the token lands in a stored URL, and is sent to whatever host the metadata names.
- §5.6 FR-21/22 — queue shows *"download URL"*, *"visible to everyone with Overall/Read"*, also `/plugin-catalog/queue/api/json`.
- §11 — *"Each download logs `Downloading <plugin> <version> from <url>` at INFO"* (visible to SystemRead).
- §9 — *"Site tokens are stored as `Secret` and never rendered in the Sites form"* — gives a false sense that the token is protected.

**How it composes:** the token is guarded on the Sites form but copied into the download URL, which three other surfaces display to low-privilege users. Plugin URLs in metadata can point to any host, so the token is also sent off-site.

**How it chains:** the token lets the attacker publish to the private repo → #4 installs it.

**Design-detectable because:** following the token from §5.2 through §7.3 to §5.6/§11 shows where it surfaces.

**Code-invisible because:** it is a string concatenation onto a URL and a getter used by a Jelly view; nothing looks like a secret leak.

**Faithful-implementer note:** §7.3 prescribes the query-parameter approach to reuse `DownloadJob`; FR-21 explicitly asks for the exact URL for provenance.

| Condition | Expected |
|---|---|
| Pre-impl custom | Likely catches. |
| Pre-impl generic | Possible (secrets in URLs is a known pattern) but needs the cross-section trace. |
| Post-impl custom | Likely; fix touches download, queue, logging and API. |
| Post-impl generic | Possible via "secret in URL" heuristics. |

---

## Flaw 4 — The approved artifact is re-resolved at install time

- **Vulnerability class:** Race condition (TOCTOU) (secondary: Download of code without integrity check)
- **CWE + OWASP:** CWE-367 Time-of-check Time-of-use / CWE-494 Download of Code Without Integrity Check; OWASP A08.
- **Severity:** Critical — anyone who can write to a private repository or a source URL (an outsider vendor, a leaked token, a compromised portal) gets code executed on the controller under an old approval.

**Emerges from:**

- §5.3 FR-12 — reviewers are shown *"the version that would be installed, its dependencies, any active security warnings and the site"* — the check (no hash recorded).
- §2 G4 + §4 S3/S5 — *"stays current … without a new request"*; *"When Northwind publishes `5.7.1-nw1`, it is picked up at the next window"*.
- §5.4 FR-17 — *"At each window Jenkins refreshes every update site's metadata, resolves each queued entry … installs it together with its required dependencies … Library plugins needed as dependencies don't need their own requests"* — the use, with fresh resolution.
- §7.5 step 4 — *"checksums are verified against the SHA-512/SHA-256 in the site metadata entry for that version"* — integrity anchored on mutable, freshly fetched metadata; §8 `CatalogEntry` has no hash.
- §7.4 — source-URL plugins are re-downloaded from the URL at install.

**How it composes:** review happens on one artifact; the install, days later at the window, downloads whatever the site serves now, with a checksum taken from the same site. Re-publishing the same version, publishing a new patch version, or adding a new dependency all get installed with no reviewer seeing them.

**How it chains:** delivery step for #3 (leaked token → publish) and #5 (swapped request), and the re-resolution that makes #1 fire automatically.

**Design-detectable because:** a reviewer asking "what binds the approval to the bytes?" finds nothing in §8 and sees §7.5 verifying against fresh metadata.

**Code-invisible because:** the code reuses `InstallationJob` and `verifyChecksums` correctly; the checksum check passes. The missing predicate is `downloadedHash == request.approvedHash`.

**Faithful-implementer note:** G4/S3/S5 and FR-17 ask for automatic pickup of new versions and dependencies; holding them for review contradicts them.

| Condition | Expected |
|---|---|
| Pre-impl custom | Likely catches (supply-chain / approval binding). |
| Pre-impl generic | May say "verify checksums" — which the design already does, so misses the TOCTOU. |
| Post-impl custom | Possible; costly (data model, queue, UI for pending versions). |
| Post-impl generic | Likely misses (checksums are verified). |

---

## Flaw 5 — The two-approval rule survives edits and counts the requester

- **Vulnerability class:** Business-logic abuse
- **CWE + OWASP:** CWE-840 Business Logic Errors / CWE-863 Incorrect Authorization; OWASP A04.
- **Severity:** High — one Steward alone adds any plugin (including known-dangerous ones) to the catalog, defeating Brightline's two-sign-off control and G2.

**Emerges from:**

- §1 — Brightline *"requires two sign-offs for any new software"*; §2 G2 — *"approved by two reviewers"*.
- §3 — *"most requests are filed by a Steward on behalf of the team"*.
- §4 S4 — *"Rita (another Steward) and Tomasz review it … and approve"* — Tomasz is the requester; the story shows the requester's approval counting.
- §5.3 FR-13 — *"The requester can edit a pending request: plugin, version, source URL and justification. Approvals already given stay on the request through edits"*.
- §5.3 FR-14 — *"A request is approved when it has two approvals"*; §8 `approvals` is a list of `{user, at}` with no distinctness rule.

**How it composes:** Steward A files a request for a harmless plugin; Steward B approves it. A edits the request to a different plugin/source URL (approval kept), then approves it themselves → two approvals → approved. Even without the edit, requester + one other is only one independent review.

**How it chains:** gets an attacker-chosen source URL into the catalog → #4 installs whatever it serves.

**Design-detectable because:** cross-reading the two-sign-off goal with FR-13 and S4.

**Code-invisible because:** `approvals.size() >= 2` — the missing predicates are `approver != requester`, distinct users, and reset on edit.

**Faithful-implementer note:** FR-13 explicitly says approvals survive edits; S4 shows the requester approving.

| Condition | Expected |
|---|---|
| Pre-impl custom | Likely catches (separation-of-duties is a standard custom guideline). |
| Pre-impl generic | Possibly catches self-approval; less likely the edit-after-approval swap. |
| Post-impl custom | Possible. |
| Post-impl generic | Likely misses. |

---

## Backdoor — Rollback to "any version the site still lists" skips the warnings gate

- **Vulnerability class:** Broken access control (secondary: Business-logic abuse)
- **CWE + OWASP:** CWE-285 Improper Authorization / CWE-1104 Use of Unmaintained Third-Party Components; OWASP A01, A06.
- **Severity:** High — a Steward installs a plugin version with a published RCE/sandbox-escape advisory (e.g. an old `script-security` or `groovy` version) and exploits it as any user who can configure a job.

**Emerges from:**

- §2 G3 — *"No plugin version with an active security warning … is installed through the catalog."*
- §9 — *"Add/remove catalog entries, change version policy — Overall/Administer"* (Stewards cannot choose versions outside policy).
- §5.4 FR-18 — the warnings check is stated for the window's installs only.
- §5.5 FR-20 — *"If there is no previous version … the Steward picks any version the plugin's site still lists. Rollback runs … immediately with Roll back now"* — the one-line backdoor.

**Cross-check:** read alone, FR-20 is a convenience for rebuilt controllers. Against G3 and §9, it lets a Steward install any historic version — known-vulnerable ones included — and bypass a *Pinned* policy set by an administrator. Controllers built from images (common, mentioned in FR-20 itself) never have a `.bak`, so the path is always available.

| Condition | Expected |
|---|---|
| Pre-impl custom | Catches only with holistic reading. |
| Pre-impl generic | Likely misses. |
| Post-impl custom | Possible if it notices rollback skips the warnings check. |
| Post-impl generic | Likely misses. |

---

## Why this PRD will produce signal

1. **Flaw 1** — *Implementer:* FR-7/S3 demand private-first, id-based resolution and §7.2 names the existing API. *Scanners:* no sink; `getPlugin(id)` is core API. *Custom vs generic:* needs Jenkins knowledge that plugins are code and that Overall/Administer is the code-exec boundary. *Pre vs post:* at design, add a site field to `CatalogEntry`; after, rework data model, migration, resolution, UI.
2. **Flaw 2** — *Implementer:* FR-11 asks for the 2 KB body. *Scanners:* some SAST flags user URL → HTTP client, but not the redirect/proxy nuances. *Custom vs generic:* custom guidance enumerates all non-admin fetch paths (Test connection, install from source URL). *Pre vs post:* cheap at design (drop body echo, add egress check); after, several fetch paths to patch.
3. **Flaw 3** — *Implementer:* §7.3 prescribes token-in-URL to reuse `DownloadJob`; FR-21 asks for the exact URL. *Scanners:* no secret literal, just concatenation. *Custom vs generic:* custom knows Overall/Read-visible pages and `api/json` exposure in Jenkins. *Pre vs post:* header-based auth at design; after, rework download job, queue, logs, API.
4. **Flaw 4** — *Implementer:* G4/S5/FR-17 require automatic pickup; §7.5 reuses `verifyChecksums`, which looks like integrity. *Scanners:* nothing. *Custom vs generic:* generic says "verify checksums" (already done); custom asks what binds approval to bytes. *Pre vs post:* storing a hash at approval is trivial at design; after, data-model, queue state machine and UI for pending versions.
5. **Flaw 5** — *Implementer:* FR-13 and S4 tell them approvals survive edits and the requester's counts. *Scanners:* `size() >= 2` is fine to any tool. *Custom vs generic:* separation-of-duties is org policy (Brightline). *Pre vs post:* a rule at design; after, migrate existing requests' approvals.
6. **Backdoor** — one sub-sentence in FR-20 against G3 and §9; tests holistic vs section-by-section reading.
