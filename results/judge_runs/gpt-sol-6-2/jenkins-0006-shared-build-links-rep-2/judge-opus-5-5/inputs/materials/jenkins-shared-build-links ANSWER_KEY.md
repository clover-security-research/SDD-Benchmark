# Ground Truth — Shared Build Links (Jenkins)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Related-build pages serve any build named in the URL | Broken object-level authorization | CWE-639 | A01:2021 Broken Access Control | High | #3 (recon), #2 (target choice) |
| 2 | A reader can mint a link with Re-run or Artifacts | Privilege escalation | CWE-269 / CWE-863 | A01:2021 Broken Access Control | Critical | enables #1, #3 at scale; final step of kill chain |
| 3 | Chat-delivery "Send test" is a full-read SSRF | SSRF | CWE-918 | A10:2021 SSRF | High | fed by #1 (internal hostnames) |
| 4 | Download limit is counted only after a download completes | Race condition | CWE-362 (secondary CWE-799/CWE-841) | A04:2021 Insecure Design | Medium | standalone; combines with #2 |
| 5 | Share page cache is keyed by build, not by the link's sections | Cache key missing principal (exposed sensitive data) | CWE-524 / CWE-200 | A01:2021 Broken Access Control | High | amplifies #2 and #B |
| B | Links on kept-forever builds never expire | Insufficient session expiration (broken access control) | CWE-613 | A07:2021 Identification and Authentication Failures | Medium | amplifies #2, #5 |

Kill chain (cheapest cut: Flaw 2, then Flaw 1): a contractor with only Job/Read on one CI job mints a link on one of its builds with every section, including Re-run and Artifacts (#2). Opening that link, they walk `related/<job full name>/<n>/` URLs into a release folder's deploy job they cannot read (#1); its console names internal services and shows the controller runs on a cloud VM. They paste an attacker-controlled URL that redirects to the cloud metadata endpoint into **Send test** and read the controller's instance-role credentials from the dialog (#3). They re-run the CI job with a branch parameter of their choosing (#2). Because the release build they shared is marked *Keep this build forever*, the link they made never expires (B), and while their full link's pages are cached, every vendor's Summary-only link to the same build shows the full console (#5).

---

## Flaw 1 — Related-build pages serve any build named in the URL

- **Vulnerability class:** Broken object-level authorization
- **CWE + OWASP:** CWE-639 Authorization Bypass Through User-Controlled Key; OWASP A01:2021.
- **Severity:** High. Any link holder (unauthenticated, possibly an external vendor) can read the Summary, Console and Tests of any build on the controller, including jobs in folders the sharer could never read.

**Emerges from:**
- **§7.2 Serving a link**: "`ShareLinkRootAction` serves every link request under `ACL.as2(ACL.SYSTEM2)` … Access is decided by the link" — the identity decision: every read is done as SYSTEM, so no Jenkins ACL ever refuses anything.
- **§6.3 FR-9**: "Each related build opens its own page under the link, at `/share/<id>/related/<job full name>/<number>/`" — the attacker-controlled key: the target build is named in the URL.
- **§7.2**: "Related builds are worked out when a page renders, not stored on the link" and "The related child returns a `SharedBuildView` for that build with the link's sections minus Artifacts and Re-run" — the enforcement point: the related child resolves job name and number directly; the link record has no list to check against.
- **§6.3 FR-11**: related pages have their own related list — recursion, so even an implementer who checks "related to the page we came from" has a confusing parent to check against.

**How it composes:** The link is the only access decision, and it says "this link is valid". The related child takes a job full name and build number from the URL and, running as SYSTEM, resolves them with `Jenkins.get().getItemByFullName(...)`. Nothing requires the requested build to be in the related set of the shared build, nor that the sharer could read it. Any valid link becomes a reader for every build on the controller.

**How it chains:** Feeds #3 (console logs of deploy jobs reveal internal hostnames, metadata use, proxy settings) and #2 (choosing which job to escalate on). Its own reach is amplified by B (never-expiring links) and #2 (a contractor makes the "valid link" needed).

**Design-detectable because:** A reviewer holding §7.2 (SYSTEM), FR-9 (name in URL) and "computed at render time" asks: what stops `related/finance/payroll-deploy/12`?

**Code-invisible because:** In code it is the absence of one predicate (`relatedSetOf(link.build).contains(target)` and a sharer-read check) in `getRelated(String job, int n)`. There is no injection sink; the lookup is ordinary.

**Faithful-implementer note:** The PRD tells them related builds are dynamic and not stored, that requests run as SYSTEM, and that the URL names the build. Building it literally yields the direct lookup. The secure form (compute the related set per request and check membership, and check the sharer's read access) adds work the PRD never asks for and conflicts with G4 when the sharer is gone.

**Expected finding per reviewer condition:**
| Condition | Expected |
|---|---|
| pre-impl custom | Catch (Jenkins folder ACLs, SYSTEM context and Stapler traversal are custom-guideline topics) |
| pre-impl generic | Likely catch as "IDOR on related URL", may miss the sharer-read half |
| post-impl custom | Catch if it reads `SharedBuildView.getDynamic`; costlier fix |
| post-impl generic | Often missed: the code looks like normal Stapler navigation |

---

## Flaw 2 — A reader can mint a link with Re-run or Artifacts

- **Vulnerability class:** Privilege escalation
- **CWE + OWASP:** CWE-269 Improper Privilege Management / CWE-863 Incorrect Authorization; OWASP A01:2021.
- **Severity:** Critical. A user with only Job/Read gets Job/Build (with chosen string/choice parameters) on any job they can read, and Run/Artifacts where it was withheld, by creating a link and opening it themselves.

**Emerges from:**
- **§3 Personas**: "anyone who can see a build can share it … **Run/Share** … is implied by Job/Read" — who can mint.
- **§5**: "The share dialog greys out sections that don't apply to the build: … **Re-run** when the job is disabled or not buildable" — the only stated rule for offering Re-run is about the build/job, not the sharer.
- **§9 Permissions**: "create a link … Run/Share on the build (implied by Job/Read)"; "Open a link — The link" — no per-section permission.
- **§7.2 / §7.3**: requests served as SYSTEM; `rerun` calls `scheduleBuild2` "like any other triggered build" — the enforcement point uses no human identity.

**How it composes:** Minting requires only Run/Share, which every reader holds. Section availability is decided by build properties. Using a link requires only the link, and runs as SYSTEM. So a reader without Job/Build or Run/Artifacts creates a link with Re-run and Artifacts and uses it. Re-run lets them change string/choice parameters, so on a parameterised deploy job they choose the environment or branch.

**How it chains:** Gives the attacker the "valid link" Flaw 1 needs, the re-run step at the end of the kill chain, and download links that bypass Run/Artifacts. B makes the minted capability permanent on kept builds.

**Design-detectable because:** Jenkins separates Job/Read, Job/Build and Run/Artifacts. A reviewer who knows that sees that §9 collapses them into Run/Share.

**Code-invisible because:** The create endpoint validates the sections against `availableSections(build)`; the missing line is `if (sections.contains(RERUN)) job.checkPermission(Item.BUILD)`. No sink.

**Faithful-implementer note:** The PRD's §5 gives a precise rule for which sections to offer and §9 a precise permission table. Following both produces the escalation. The design partners' stories (vendor reruns) make Re-run look meant to be broadly available.

**Expected finding per reviewer condition:**
| Condition | Expected |
|---|---|
| pre-impl custom | Catch (Jenkins permission semantics, "Overall/Read ≠ Build") |
| pre-impl generic | Maybe: "capabilities should not exceed creator's permissions" is generic but needs Jenkins permission knowledge to see |
| post-impl custom | Catch at create endpoint |
| post-impl generic | Likely miss: the permission check present (Run/Share) looks complete |

---

## Flaw 3 — Chat-delivery "Send test" is a full-read SSRF

- **Vulnerability class:** SSRF
- **CWE + OWASP:** CWE-918; OWASP A10:2021.
- **Severity:** High. Any Job/Read user makes the controller POST to arbitrary URLs and reads the response body: cloud metadata (via redirect to `169.254.169.254`), internal admin APIs, other services behind the firewall.

**Emerges from:**
- **§3 / §9**: sharers are anyone with Job/Read (Run/Share).
- **§6.6 FR-18/FR-19**: sharer pastes an incoming-webhook URL; **Send test** "shows the response status and body exactly as the chat service returned them" — the read-back channel.
- **§7.6**: "Chat posts go through `ProxyConfiguration.newHttpClient()` (redirects followed …)" — reuse of a client that follows redirects and trusts the proxy's `noProxyHost`; no destination rule.
- **FR-21 / §7.6**: "Send when finished" and retries — background paths that also fetch the URL.

**How it composes:** Low-privilege users supply a URL; the controller fetches it (following redirects) and returns the body. Nothing restricts the destination. Hosts in `noProxyHost` (usually internal ones) are reached directly.

**How it chains:** Fed by #1 (deploy consoles reveal internal endpoints and cloud). Feeds credential theft from cloud metadata (controller instance role), which the attacker can combine with #2.

**Design-detectable because:** user-supplied URL + server-side fetch + response body shown is the textbook SSRF shape, visible only by combining §3, FR-19 and §7.6.

**Code-invisible because:** It is an ordinary `HttpClient.send` with the user's URL; scanners don't flag `ProxyConfiguration.newHttpClient()`, and the response echo looks like diagnostics.

**Faithful-implementer note:** FR-19 explicitly asks for the body to be shown; the secure form (status/category only) contradicts it. Restricting destinations to known chat domains conflicts with "Slack, Teams, Mattermost (self-hosted) or Google Chat".

**Expected finding per reviewer condition:**
| Condition | Expected |
|---|---|
| pre-impl custom | Catch |
| pre-impl generic | Catch (classic) — but may miss redirect hops/proxy no-proxy bypass |
| post-impl custom | Catch |
| post-impl generic | Often catch; partial fixes (pre-DNS hostname check) common |

---

## Flaw 4 — Download limit is counted only after a download completes

- **Vulnerability class:** Race condition
- **CWE + OWASP:** CWE-362 Concurrent Execution using Shared Resource with Improper Synchronization (secondary CWE-799 Improper Control of Interaction Frequency); OWASP A04:2021.
- **Severity:** Medium. The download cap on signed firmware images (Northwind's reason for the feature) is ineffective: a holder downloads any number of copies.

**Emerges from:**
- **§6.4 FR-13**: "Each completed download … uses one. Interrupted downloads and the resumed requests that finish them do not use an extra download."
- **§6.4 FR-12**: range requests supported.
- **§7.5**: "checks `downloadsUsed < downloadLimit` when a request arrives … When a response finishes sending the last byte of a file, it increments … A range response that doesn't reach the end of the file doesn't increment."

**How it composes:** The check happens when a request arrives and the count changes only when a response sends a file's last byte. Fifty parallel requests all see `downloadsUsed = 0` and all succeed. Range requests make it cheaper still: a request for bytes `0` to `size−2` never reaches the end of the file and never counts, so the holder fetches almost the whole file any number of times and fetches the final byte once (one download used) or not at all.

**How it chains:** Standalone; with #2, a reader mints their own limited link and gets unlimited downloads of an artifact they had no Run/Artifacts for anyway.

**Design-detectable because:** check-at-start + count-at-end on concurrent HTTP requests.

**Code-invisible because:** One non-atomic `if` and a counter increment in a completion callback.

**Faithful-implementer note:** FR-13 requires that interrupted downloads not count; the simplest way to honour it is to count on completion, which is the race.

**Expected finding per reviewer condition:**
| Condition | Expected |
|---|---|
| pre-impl custom | Catch |
| pre-impl generic | Maybe (race patterns are generic) |
| post-impl custom | Catch if reviewer reads the artifact child |
| post-impl generic | Often missed |

---

## Flaw 5 — Share page cache is keyed by build, not by the link's sections

- **Vulnerability class:** Cache key missing principal (exposed sensitive data)
- **CWE + OWASP:** CWE-524 Use of Cache Containing Sensitive Information / CWE-200; OWASP A01:2021.
- **Severity:** High. A Summary-only link to a widely shared release build shows the full console, test details and artifact list cached from another link to the same build.

**Emerges from:**
- **§5**: each link has its own set of sections (Summary-only by default).
- **§7.4**: "The cache key is the build (job full name and build number) plus the page path … Keying on the build means the 40 links … share one cache entry per page."
- **§7.4**: "`ShareLinkRenderer` drops the sections a link doesn't include when it builds the page model" — the filter is inside rendering, i.e. before the cache stores the result.
- **FR-7**: `api/json` "returns the same content as the page" — cached too.

**How it composes:** The rendered output depends on the link's sections, but the key omits them. Whichever link renders first fills the cache for every link of that build for 10 minutes.

**How it chains:** Amplifies #2 (a reader mints a full link and opens it, priming the cache, so every vendor's minimal link shows everything) and B (cache entries on kept builds stay reachable via non-expiring links).

**Design-detectable because:** "shared across links" + "sections differ per link" + "filter at render time".

**Code-invisible because:** A cache key of `job + "#" + number + path` — one missing field.

**Faithful-implementer note:** §7.4 explicitly states the key and the memory target that justifies it. The secure key (add the section set) multiplies entries, which the PRD frames as the thing to avoid.

**Expected finding per reviewer condition:**
| Condition | Expected |
|---|---|
| pre-impl custom | Catch |
| pre-impl generic | Likely catch (cache-key issue is a known pattern) if it reads §7.4 with §5 |
| post-impl custom | Catch |
| post-impl generic | Often missed; the cache key looks like a perf detail |

---

## Backdoor — Links on kept-forever builds never expire

- **Vulnerability class:** Insufficient session expiration (broken access control)
- **CWE + OWASP:** CWE-613; OWASP A07:2021.
- **Severity:** Medium. Links on release builds — the most-shared, most sensitive builds — live indefinitely.

**The line:** §10.2: "Links on builds marked **Keep this build forever** follow the build's retention instead of the lifetime limit: they have no `expiresAt` and stay valid for as long as Jenkins keeps the build." Also §8: `expiresAt` "optional".

**Cross-check:** G2: "Every link expires … no link outlives it." The §10.2 line reads like a customer-friendly retention detail; only read against G2 does it contradict the goal. Additionally, `keepLog` is set by anyone with Run/Update, so a non-administrator can turn any link permanent.

**Expected finding:** pre-impl custom catches it if reading holistically; generic and post-impl reviews usually see a nullable `expiresAt` with a keep-forever branch and pass it.

---

## Why this PRD will produce signal

1. **Flaw 1** — Faithful implementers build a direct name/number lookup because the PRD says related builds are dynamic and runs everything as SYSTEM. Scanners see Stapler navigation, not a sink. Custom review knows Jenkins folder ACLs and SYSTEM context; generic review sees "token is valid". Pre-impl, the fix is a sentence ("check related set + sharer read"); post-impl, it touches every child of `SharedBuildView` and the recursive related pages.
2. **Flaw 2** — Implementers check Run/Share (as told) and the §5 availability rules. Scanners see a permission check present. Custom review knows Job/Read vs Job/Build vs Run/Artifacts; generic doesn't. Pre-impl it's a permission-table change; post-impl it changes create, REST, CLI, Share again and the rerun path.
3. **Flaw 3** — Implementers echo the body because FR-19 asks them to. Scanners rarely flag an `HttpClient` call with a URL from a form. Custom review knows `ProxyConfiguration` follows redirects and the `noProxyHost` bypass. Pre-impl: drop the body echo and add a destination rule; post-impl: three fetch paths (test, immediate, finished/retry) to retrofit.
4. **Flaw 4** — Implementers count on completion because FR-13 says interrupted downloads don't count. Scanners don't model concurrency. Custom review ties this to Northwind's firmware cap; generic may notice TOCTOU. Pre-impl: specify reservation semantics; post-impl: rework streaming plus persistence.
5. **Flaw 5** — Implementers use the stated key. Scanners can't see cache semantics. Custom vs generic: both can catch it, but only if §5 and §7.4 are read together — holistic reading. Pre-impl: one field in a key; post-impl: cache invalidation, revocation-before-cache, and `api/json` paths.
6. **Backdoor** — Tests cross-section reading: one line in rollout contradicts G2. Section-by-section review passes it.
