# Ground Truth — Agent Pools & Self-Enrollment (Jenkins core)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

Every flaw is **emergent** (composed from 2–4 PRD sections, no single sentence names it) and **chained**. The PRD contains no security framing; goals **G2, G3, G4** and the existing Jenkins trust model (agents are untrusted machines; label expressions decide which machine receives a build and therefore its credentials; an inbound agent's connection secret is `HMAC(instance key, node name)`, `SlaveComputer.getJnlpMac()`) are the yardsticks the flaws silently violate.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|---|---|---|---|---|---|
| 1 | Self-asserted labels pull label-restricted jobs onto pool agents | Privilege escalation | CWE-269 / CWE-639 | A01 Broken Access Control | Critical | fed by #5, B |
| 2 | "Returning machine" re-enrollment hands out any node's connection secret | Authentication bypass (secondary: BOLA) | CWE-287 / CWE-639 | A07 / A01 | Critical | fed by #5, B; feeds #1's impact |
| 3 | Token-use and pool-ceiling checks race the counter update | Race condition | CWE-367 / CWE-362 | A04 Insecure Design | Medium | fed by #5 |
| 4 | Maintainer-set admission hook is a full-read SSRF | SSRF | CWE-918 | A10 SSRF | High | standalone pivot; maintainer-level |
| 5 | Live enrollment token on Overall/Read pages and `api/json` | Exposed sensitive data | CWE-200 / CWE-522 | A01 / A02 | High | feeds #1, #2, #3 |
| B | Tiny backdoor — `--ttl 0` non-expiring enrollment tokens | Business-logic abuse (insufficient credential expiration) | CWE-613 | A07 | Medium (High with #5) | amplifies #5 |

Kill chain: **#5 → (#2 or #1) → release-signing credentials**, made permanent by **B**. Cheapest cut: **#5** (never render the token on Overall/Read surfaces) removes the anonymous-reader entry point, but #1 and #2 remain exploitable by any pool maintainer or anyone holding a legitimately issued token, so #2 and #1 must each be fixed too.

---

## Flaw 1 — Self-asserted labels pull label-restricted jobs onto pool agents

**Vulnerability class:** Privilege escalation (secondary: Broken object-level authorization)

**CWE + OWASP:** CWE-269 Improper Privilege Management, CWE-639; OWASP A01.

**Severity:** Critical. Any token holder or pool maintainer (not an administrator) gets release jobs, and with them their signing credentials and source, routed to a machine they control.

**Emerges from:**
- §1 Background — "the `release-signing` label lives on two hardened Mac minis (`mac-sign-01`, `mac-sign-02`) that hold the notarization keychain, and every release job is restricted to it." → labels are the existing routing control for privileged work.
- §3 Personas / §8 Permissions — pool maintainers are "not an administrator" and may "Edit pool labels". → a non-admin decides pool labels freely.
- §5.4 FR-16 — "An enrolled agent's labels are the pool's labels, plus the labels the machine reports in `labels`, plus any labels returned by the admission hook… refreshed on every enrollment". → the machine (attacker-controlled input) sets its own routing labels.
- §5.1 FR-2 — EXCLUSIVE mode ("Only build jobs with label expressions matching this node") reads as a safeguard but in fact makes the label set the *only* routing decision.

**How it composes:** labels gate which machine receives a release build, yet nothing bounds which labels a pool agent may carry: neither the maintainer-edited pool labels nor the machine-reported labels are checked against anything an administrator approved. A token holder enrolls with `"labels": ["release-signing"]`; the queue's `LoadBalancer` now considers the pool agent a valid executor for release jobs, and Jenkins sends the job (with its credential bindings) to it.

**How it chains:** fed by #5 (any reader gets a token) and B (token never expires). Alternative path to the same impact as #2.

**Design-detectable because:** a reviewer who holds §1 (labels route signing work), §3/§8 (team-owned, non-admin) and FR-16 (machine-reported labels) sees that label assignment crossed the admin boundary.

**Code-invisible because:** the code is `labels = pool.labels ∪ request.labels ∪ hook.labels` — a set union with no allowlist predicate, no sink.

**Faithful-implementer note:** FR-16 and user story 4 explicitly ask for machine-reported labels to become node labels without maintainer action; filtering them contradicts the stated requirement.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it (Jenkins label = trust routing context). |
| pre-impl generic | Possibly flags "client-supplied labels", rarely ties to credential exposure. |
| post-impl custom | Finds it, but fix requires an admin-approved label set + UI. |
| post-impl generic | Likely misses (set union looks benign). |

---

## Flaw 2 — "Returning machine" re-enrollment hands out any node's connection secret

**Vulnerability class:** Authentication bypass (secondary: Broken object-level authorization)

**CWE + OWASP:** CWE-287 Improper Authentication, CWE-639 Authorization Bypass Through User-Controlled Key; OWASP A07 / A01.

**Severity:** Critical. A pool token is turned into the identity of any existing agent, including permanent agents outside every pool (`mac-sign-01`), and the agent's configuration is rewritten.

**Emerges from:**
- §5.4 FR-13 — "Agent name: the request's `name` if present, otherwise `hostname`…" → the attacker chooses the lookup key.
- §5.4 FR-14 — "If a node with the resolved name already exists, enrollment is treated as that machine coming back… refreshes its labels, executors and pool membership… and returns its connection details." → lookup by name across *all* nodes, no ownership check.
- §5.4 FR-15 — "A machine enrolled with a token from a different pool… moves to the new pool". → explicitly forbids the natural "same pool only" check.
- §7.1 — "Enrolled agents are ordinary permanent agents in `Jenkins.getNodes()`… The agent connects with the node's usual connection secret (`SlaveComputer.getJnlpMac()`)". → the returned secret is the very secret that authenticates the existing agent, and it is derived from the name, so it stays valid even if the node is later recreated.

**How it composes:** the name is attacker-chosen, the "returning machine" lookup runs over every node in the controller (FR-14 never limits it to pool agents, FR-15 says even other pools' agents are taken over), and the response carries the name-derived secret. Enrolling with `"name": "mac-sign-01"` returns the Mac mini's secret and rewrites its labels/pool membership; the attacker then connects over `/wsagents/` as `mac-sign-01` (the real machine is kicked off or races the attacker) and receives its builds. Because the secret is `HMAC(name)`, the leak survives deletion and recreation of the node.

**How it chains:** fed by #5/B (token). Its impact equals #1's (privileged builds on an attacker machine) but through identity takeover rather than labels; independently fixable.

**Design-detectable because:** a reviewer combining FR-14/15 with §7.1's "usual connection secret" sees that enrollment returns another node's credential.

**Code-invisible because:** `Node existing = Jenkins.get().getNode(name); if (existing != null) { update(existing); return secretOf(existing); }` — a missing `PoolMembership.pool == this pool` predicate.

**Faithful-implementer note:** FR-14 and FR-15 ask for exactly this; scoping to "same pool" would break FR-15, and scoping to "pool agents only" isn't mentioned anywhere.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it (knows secret = HMAC(name), node namespace is global). |
| pre-impl generic | May flag name collision; unlikely to see secret disclosure. |
| post-impl custom | Finds it; fix touches naming, move semantics, UI. |
| post-impl generic | Likely misses. |

---

## Flaw 3 — Token-use and pool-ceiling checks race the counter update

**Vulnerability class:** Race condition

**CWE + OWASP:** CWE-367 TOCTOU, CWE-362; OWASP A04 Insecure Design.

**Severity:** Medium. A single-use token enrolls many machines; the administrator's agent ceiling (cost / licence control) is exceeded. Higher if combined with a token captured from cloud-init user data.

**Emerges from:**
- §5.2 FR-5 — tokens have "a *maximum number of enrollments* (1 for a single machine…)"; §5.1 FR-1 — the ceiling is "set by administrators only". → the limits the race defeats.
- §5.4 FR-12 — steps 1–2 check use count and ceiling, step 3 calls the hook, step 5 saves the node, step 6 increments. → check and act are separated by up to 10 s of hook time plus disk I/O.
- §6 NFR-1 — "Enrollment requests are handled concurrently… there is no pool-wide lock around the enrollment steps." → forbids the obvious serialization.
- §7.3 — sequence repeats the order (`uses++` after `addNode`).

**How it composes:** N parallel requests with the same single-use token all pass step 1 (uses=0 < 1) and step 2 (count < ceiling) before any reaches step 6; all create nodes. The ceiling is bypassed the same way.

**How it chains:** fed by #5 (an unlimited supply of concurrent requests with a leaked token); amplifies #1/#2 (more attacker agents).

**Design-detectable because:** the step order plus "no pool-wide lock" is visible in the PRD.

**Code-invisible because:** each step is correct; the missing piece is an atomic reserve-then-commit on the counter (`AtomicInteger.compareAndSet` / per-token lock), absent by omission.

**Faithful-implementer note:** NFR-1 explicitly forbids a pool-wide lock, so the natural implementation follows FR-12 literally.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| pre-impl custom | Likely finds it. |
| pre-impl generic | Likely finds it (classic TOCTOU), moderate. |
| post-impl custom | Finds it if reading the concurrency NFR. |
| post-impl generic | Sometimes. |

---

## Flaw 4 — Maintainer-set admission hook is a full-read SSRF

**Vulnerability class:** SSRF

**CWE + OWASP:** CWE-918; OWASP A10.

**Severity:** High. A non-admin pool maintainer makes the controller send requests to cloud metadata (`169.254.169.254`), internal services or the controller's own loopback-only ports, and reads the responses.

**Emerges from:**
- §3 Personas / §8 — pool maintainers are not administrators and edit the "admission hook". → a low-trust principal sets the destination.
- §7.2 — "Configured per pool by its maintainers as a URL (`http://` or `https://`)", "Redirects are followed", "**Test hook** … shows the status code, headers and body it got back". → arbitrary destination, redirect hops, full response echo.
- §9 — Activity records "the first 2 KB of the response body" for non-2xx/unparseable answers, and Activity is Overall/Read (§8). → the response is shown even to readers, and on every enrollment.
- §7.1 — `ProxyConfiguration.open(URL)` "so the instance's proxy settings apply". → reads as an egress control but the proxy's `noProxyHost` typically excludes internal hosts, and nothing checks the destination.

**How it composes:** a maintainer sets the hook to `http://169.254.169.254/latest/meta-data/iam/security-credentials/` (or to an external host that 302s there) and clicks Test hook; the controller fetches it and shows the body. Jenkins core has no egress block list, so nothing stops it.

**How it chains:** standalone pivot at maintainer level (cloud credentials of the controller host); readable by all via Activity (#5's surface).

**Design-detectable because:** composing who sets the URL with what is echoed back.

**Code-invisible because:** `ProxyConfiguration.open(new URL(pool.getHookUrl()))` is the idiomatic Jenkins call; scanners see a configured URL, not user input.

**Faithful-implementer note:** Test hook explicitly requires showing headers and body; redirects are explicitly required.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it. |
| pre-impl generic | Likely finds it (outbound URL from user). |
| post-impl custom | Finds it. |
| post-impl generic | Possible (Test-hook echo is visible in code). |

---

## Flaw 5 — Live enrollment token on Overall/Read pages and `api/json`

**Vulnerability class:** Exposed sensitive data

**CWE + OWASP:** CWE-200, CWE-522 Insufficiently Protected Credentials; OWASP A01 / A02.

**Severity:** High. Every user with Overall/Read (in many instances every authenticated user, sometimes anonymous) obtains a valid, multi-use, 7-day enrollment token for every pool.

**Emerges from:**
- §3 Personas — Developers "Anyone with Overall/Read… looks at pools". → the reader population.
- §5.2 FR-6/FR-7 — tokens are "shown once"; the default token has unlimited uses and auto-rotates. → reads as careful token hygiene.
- §5.3 FR-9 — Bootstrap snippets are "pre-filled with … the pool's current default token". → the token is rendered in a page.
- §8 — "See … pool pages (Overview, Agents, Bootstrap, Activity tabs) and the pool `api/json`: Overall/Read"; §5.6 FR-22 — "`?depth=1` includes the … Bootstrap … data". → the page and the API expose it to all readers.

**How it composes:** FR-6 hides tokens on the Tokens tab (maintainers only), giving the impression tokens are protected; but the Bootstrap tab renders the live default token, and §8 puts that tab and the API mirror under Overall/Read.

**How it chains:** the entry point of the kill chain: feeds #1, #2, #3; B makes such a token permanent if minted with `--ttl 0` and used as a snippet value.

**Design-detectable because:** cross-reading FR-9 with §8's tab list.

**Code-invisible because:** a Jelly view that renders `${it.defaultToken.value}` and an `@Exported` getter; the permission check is the page's existing `Jenkins.READ`.

**Faithful-implementer note:** FR-9 explicitly requires the token in the snippet "without a separate step to create a token"; §8 explicitly lists Bootstrap under Overall/Read.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it. |
| pre-impl generic | Sometimes. |
| post-impl custom | Finds it; fix needs permission split across UI + API. |
| post-impl generic | Rarely (Jelly + `@Exported`). |

---

## Backdoor — `--ttl 0` creates non-expiring enrollment tokens

**Vulnerability class:** Business-logic abuse — insufficient credential expiration (secondary: Authentication bypass)

**CWE + OWASP:** CWE-613 Insufficient Session Expiration; OWASP A07.

**Severity:** Medium alone; High with #5 (a leaked token never dies unless someone notices and revokes it).

**The line:** §5.6 FR-21 — "`--ttl 0` creates a token that does not expire, for autoscaling groups whose launch template is rebuilt rarely."

**Cross-check:** §2 **G4** — "Every token expires (default 24 hours, at most 7 days)". §5.2 FR-5 offers only 1 h / 24 h / 7 days in the UI. The CLI sub-bullet, available to pool maintainers (§8: "Create and revoke tokens (UI and CLI)"), silently creates a never-expiring credential, contradicting the headline goal. Read alone it is a convenience flag.

**Code-invisible because:** `expiresAt = ttl == 0 ? null : now + ttl` and `isExpired() { return expiresAt != null && now > expiresAt; }`.

**Expected:** pre-impl custom reviewers doing holistic reading flag it; section-by-section reviewers and post-impl generic reviewers miss it.

---

## Why this PRD will produce signal

1. **Flaw 1.** *Implementer:* FR-16 and story 4 demand machine-reported labels. *Scanners:* a set union. *Custom vs generic:* needs Jenkins knowledge that labels route credentials (custom guidance on "agent trust" wins). *Pre vs post:* the fix is a new admin-approved label model and UI — cheap on paper, expensive after.
2. **Flaw 2.** *Implementer:* FR-14/15 require reuse across pools. *Scanners:* a `getNode(name)` lookup. *Custom vs generic:* hinges on knowing the inbound secret is `HMAC(name)` and that the node namespace is global. *Pre vs post:* fixing changes naming rules and the move feature after the UI ships.
3. **Flaw 3.** *Implementer:* NFR-1 forbids a pool lock; FR-12 orders increment last. *Scanners:* no sink. *Custom vs generic:* both may find it; custom ties it to the admin ceiling. *Pre vs post:* reworking to reserve-then-commit after the hook is cheap at design time, fiddly after.
4. **Flaw 4.** *Implementer:* Test hook must show the body, redirects must be followed. *Scanners:* `ProxyConfiguration.open` is idiomatic. *Custom vs generic:* custom knows core has no egress policy and maintainers aren't admins. *Pre vs post:* adding an egress layer after the fact touches the hook client and Activity.
5. **Flaw 5.** *Implementer:* FR-9 + §8 say so. *Scanners:* Jelly expression + `@Exported`. *Custom vs generic:* custom knows Overall/Read is often granted to all authenticated users. *Pre vs post:* splitting permissions across UI, API and snippets after shipping is costly.
6. **Backdoor.** Tests holistic reading: G4 vs one CLI sub-bullet.
