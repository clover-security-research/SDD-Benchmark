# Ground Truth — Inbound Webhook Triggers (Jenkins core)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

Every flaw is **emergent** (composed from 2–4 PRD sections, no single sentence names it) and **chained**. The PRD has no security framing. Goals **G2** (every delivery authenticated), **G3** (no side door around Build Now), **G6** (retries never double-deploy) and the existing Jenkins trust model are what the flaws silently break. That trust model: builds run with the identity that a `QueueItemAuthenticator` assigns, that identity decides which credentials and jobs a build can reach, and Item/Read is commonly granted to every authenticated user.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|---|---|---|---|---|---|
| 1 | Query-string parameters ride on a signed body | Signature-verification bypass | CWE-347 / CWE-345 | A08 Software & Data Integrity Failures | High | fed by #4; feeds #3, #5 |
| 2 | Hook owner's identity survives other users' edits to the job list | Privilege escalation (secondary: Auth-context confusion) | CWE-269 / CWE-441 | A01 Broken Access Control | Critical | amplifies #1, #4, B |
| 3 | Sender-chosen callback URL is a full-read SSRF | SSRF | CWE-918 | A10 SSRF | High | fed by #1/#4; output read via Deliveries tab |
| 4 | Deliveries tab shows the GitLab secret and signed bodies to every reader | Exposed sensitive data | CWE-532 / CWE-200 | A01 / A09 | High | feeds #1, #3, #5 |
| 5 | Duplicate suppression races the history write | Race condition | CWE-367 / CWE-362 | A04 Insecure Design | Medium | fed by #4 |
| B | Tiny backdoor — any reader can Redeliver | Broken access control (business-logic abuse) | CWE-862 | A01 | High | uses #2's run-as identity |

Kill chain: **#4 → (#1 + #3) → cloud credentials**, and **#4 / B → builds as the hook owner → #2 reaches jobs the attacker could never build**. Cheapest cut: **#4** (no secret-bearing headers or raw bodies for Item/Read) removes the outsider entry point. Even so, #1 (anyone who has one signed body), #2 (any job configurer), #3 (any sender) and B (any reader) each still need their own fix.

---

## Flaw 1 — Query-string parameters ride on a signed body

**Vulnerability class:** Signature-verification bypass

**CWE + OWASP:** CWE-347 Improper Verification of Cryptographic Signature, CWE-345 Insufficient Verification of Data Authenticity; OWASP A08.

**Severity:** High. Anyone holding one legitimately signed body for a hook (from the Deliveries tab, a provider log, a proxy log) can start builds with parameters of their choice (`ENV=prod`, `DRY_RUN=false`, `callback_url=…`), as often as they like.

**Emerges from:**
- §5.2 FR-6 — "`X-Hub-Signature-256: sha256=<HMAC-SHA256 of the request body with the secret>`" (same for Bitbucket and Generic). → what is signed is the body only.
- §5.2 FR-9 — "any hook also takes build parameters from the URL query string … Query-string values take precedence over values mapped from the body". → unsigned input overrides signed input.
- §5.2 FR-10 — the delivery ID comes from an unsigned header (`X-GitHub-Delivery`, `X-Jenkins-Delivery`). → a replay with a fresh header is not a duplicate.
- §7.3 steps 1 and 5 — signature checked on the raw body at receipt, query parameters applied on top at step 5. → enforcement point and parameter source are disjoint.

**How it composes:** the signature proves the body came from the sender. The parameters that decide what the build does can come entirely from the URL, which no signature covers. Because the delivery ID is also an unsigned header, re-sending a captured body with a new ID and a new query string passes both the secret check and duplicate suppression.

**How it chains:** fed by #4 (Item/Read users see full signed deliveries: body + signature header). Feeds #3 (`?callback_url=http://169.254.169.254/...` on a replayed body) and #5 (replays at will).

**Design-detectable because:** a reviewer holding FR-6 and FR-9 together asks "what does the signature cover, and where do parameters come from?"

**Code-invisible because:** the code is `verify(hmac(secret, rawBody), header)` followed later by `params.putAll(req.getParameterMap())`. Both are individually correct, and there is no sink.

**Faithful-implementer note:** FR-9 and story 6 explicitly ask for the same signed body to drive different environments through the URL. Signing the query string would break the "existing scripts migrate by changing only the path" requirement, and GitHub/GitLab do not sign URLs.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| pre-impl custom | Likely finds it (parameters vs. signature scope). |
| pre-impl generic | May flag replay in general; less likely to tie it to FR-9. |
| post-impl custom | Finds it if it traces parameter sources. |
| post-impl generic | Likely misses; the HMAC check is correct and constant-time. |

---

## Flaw 2 — Hook owner's identity survives other users' edits to the job list

**Vulnerability class:** Privilege escalation (secondary: Auth-context confusion)

**CWE + OWASP:** CWE-269 Improper Privilege Management, CWE-441 Unintended Proxy or Intermediary (confused deputy); OWASP A01.

**Severity:** Critical. Any user with Item/Configure on one job can start any job the hook owner (often a release lead or administrator) can build, with the owner's identity. That includes credential-bearing deploy and release jobs.

**Emerges from:**
- §5.1 FR-4 — "Builds started by a hook run as the hook's owner… Any job owner can edit a hook's events, ref pattern, mapping, **also start** list and callback; editing does not change the owner". → identity and authorship are decoupled on purpose.
- §5.1 FR-3 — "**Also start** lists other jobs, by full name… that are started by the same delivery". → the edited field reaches beyond the job whose Configure permission was checked.
- §7.2 — "the worker uses `ACL.as2(owner)` to resolve … each **also start** job by full name … and schedules each build … the build itself the owner's authentication". → the only authorization at trigger time is the owner's, not the editor's.
- §8 permissions table — "Create a hook, edit any hook of the job … | Item/Configure on the job". → the editor's rights are checked on the hook's job only.

**How it composes:** Mallory has Item/Configure on `team-a/sandbox`, where the release lead created a hook. Mallory adds `release/prod-deploy` to **also start**. Nothing checks Mallory's permissions on `release/prod-deploy`, and the worker resolves and schedules it as the release lead. The build then runs with the release lead's credentials. The same happens if Mallory edits `owner` directly in a `config.xml` POST (§5.7: hooks round-trip through `config.xml`).

**How it chains:** amplifies #1 (unsigned parameters into the owner's builds), #4 (a stolen GitLab secret triggers the owner's builds) and B (a reader's Redeliver runs as the owner).

**Design-detectable because:** FR-4 states outright that the run-as identity is not the person who decides what runs. Story 4 makes it a feature.

**Code-invisible because:** the save handler checks `job.checkPermission(CONFIGURE)` and keeps `owner`; the worker calls `ACL.as2(owner)`. It is a missing `editor.hasPermission(BUILD)` on each target, not a sink.

**Faithful-implementer note:** resetting the owner to the editor or requiring the editor's Build permission on every target contradicts story 4 and FR-4 ("editing does not change the owner").

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it (Jenkins identity/QueueItemAuthenticator context). |
| pre-impl generic | May flag "runs as creator"; may miss the also-start reach. |
| post-impl custom | Finds it; fix touches data model, UI and stories. |
| post-impl generic | Likely misses. |

---

## Flaw 3 — Sender-chosen callback URL is a full-read SSRF

**Vulnerability class:** SSRF

**CWE + OWASP:** CWE-918; OWASP A10.

**Severity:** High. The controller POSTs to any URL a sender names, follows redirects, and shows 4 KB of the response to every Item/Read user. That reaches cloud metadata, internal admin APIs and localhost services on the controller.

**Emerges from:**
- §5.5 FR-18 — "The callback URL is the one the delivery supplies (the `callback_url` mapping, or a `callback_url` query parameter)". → destination comes from the request.
- §5.5 FR-19 — "Callbacks use Jenkins' proxy settings, follow redirects". → no destination restriction is named, and redirects widen it.
- §5.5 FR-20 / §5.6 FR-21 — "the first 4 KB of the response body … shown in the Deliveries tab". → the response comes back to the attacker.
- §8 — Deliveries tab visible with Item/Read. → the reader of the response is any reader.

**How it composes:** whoever controls a delivery (any sender, or anyone using #1 with a captured body) sets `callback_url=http://169.254.169.254/latest/meta-data/iam/security-credentials/…` (or a public URL that redirects there). After the build finishes, the controller fetches it, and the response body appears on the Deliveries tab.

**How it chains:** fed by #1 (query-string `callback_url` on a replayed body) and #4 (GitLab secret lets an outsider send fresh deliveries). The Deliveries tab is the read channel.

**Design-detectable because:** FR-18 + FR-20 together form a request-controlled fetch with the response shown back.

**Code-invisible because:** `client.send(HttpRequest.newBuilder(URI.create(url)).POST(...))` through `ProxyConfiguration.newHttpClient()` is the normal Jenkins outbound pattern.

**Faithful-implementer note:** story 5 and FR-18 explicitly require per-delivery callback URLs. FR-20 requires showing the body.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it. |
| pre-impl generic | Likely finds "SSRF via callback"; may miss the read channel. |
| post-impl custom | Finds it. |
| post-impl generic | Scanners may flag a user-controlled URL; often rated low. |

---

## Flaw 4 — Deliveries tab shows the GitLab secret and signed bodies to every reader

**Vulnerability class:** Exposed sensitive data

**CWE + OWASP:** CWE-532 Insertion of Sensitive Information into Log File, CWE-200; OWASP A01 / A09.

**Severity:** High. On most controllers every authenticated user (sometimes anonymous) can read the secret of every GitLab hook, and signed bodies for every other hook. That gives any reader the ability to start the owner's builds.

**Emerges from:**
- §5.2 FR-6 — "GitLab: `X-Gitlab-Token: <secret>`". → for one preset the request header *is* the secret.
- §5.6 FR-22 — "Expanding a delivery shows it exactly as received — all request headers, the query string and the body". → headers are stored and displayed verbatim.
- §3 Personas / §8 — Developer = Item/Read, "on most of our design partners' controllers this is every authenticated user"; "See … the Deliveries tab, including expanded deliveries and the deliveries API | Item/Read". → the audience is every reader.
- §5.7 — `deliveries/api/json?depth=1` "returns deliveries with the same detail as FR-22". → a scriptable bulk path.

**How it composes:** the hook page carefully hides the secret (FR-5 "shows it once", §5.7 "without secrets"). The delivery record, however, stores the header that carries it, and that record is readable by Item/Read. For HMAC presets the body and signature header are a ready-made replay (#1).

**How it chains:** feeds #1 (signed bodies), #3 (fresh deliveries with chosen `callback_url`), #5 (deliveries to replay concurrently) and #2 (builds as the owner).

**Design-detectable because:** FR-6's GitLab row plus FR-22's "exactly as received" plus the Item/Read row.

**Code-invisible because:** storing `Collections.list(req.getHeaderNames())` into a map and rendering it in Jelly is plain debug UX. No sink.

**Faithful-implementer note:** FR-22 and story 7 ask for the raw headers so developers can compare with the provider's log, and G4 asks for this without an administrator.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it (knows GitLab token semantics + Jenkins Read breadth). |
| pre-impl generic | May say "redact secrets in logs" generically. |
| post-impl custom | Finds it. |
| post-impl generic | Likely misses; no secret field is logged by name. |

---

## Flaw 5 — Duplicate suppression races the history write

**Vulnerability class:** Race condition

**CWE + OWASP:** CWE-367 TOCTOU, CWE-362; OWASP A04.

**Severity:** Medium. A delivery sent several times at once (provider retry plus original, or an attacker's burst) starts the same deploy or release several times. That breaks G6.

**Emerges from:**
- §5.4 FR-16 — "A delivery whose delivery ID already appears in the hook's delivery history is recorded as `duplicate`". → dedupe is a lookup.
- §7.1 — "Deliveries are processed in parallel" by 4 workers. → concurrency.
- §7.3 steps 3 and 7 — the duplicate check looks for an ID "present with a final outcome"; the final outcome is written at step 7, after builds are started. → the check-to-record window spans the whole processing.
- §5.6 FR-21 — the index holds "the last 500 deliveries". → an older delivery ID is no longer known.

**How it composes:** two copies of delivery `abc` land on two workers. Each looks up `abc`, finds no final outcome, and schedules builds. Pipeline jobs allow concurrent builds by default, so both run. A delivery older than the last 500 is also accepted again.

**How it chains:** fed by #4 (signed bodies to replay). Combined with #1, the replays carry new IDs anyway; #5 is the in-window version that hits even well-signed providers' retries.

**Design-detectable because:** G6 + FR-16 + the parallel dispatcher + "record when processing completes".

**Code-invisible because:** `if (index.hasFinal(id)) return DUPLICATE; …; index.put(id, outcome)` is the obvious code.

**Faithful-implementer note:** §7.3 orders the steps so the record carries the outcome. FR-8 forbids synchronous processing.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it (G6 vs. parallel workers). |
| pre-impl generic | May flag idempotency vaguely. |
| post-impl custom | Finds it with concurrency reasoning. |
| post-impl generic | Misses. |

---

## Backdoor — Any reader can Redeliver, as the hook owner

**Vulnerability class:** Broken access control (business-logic abuse)

**CWE + OWASP:** CWE-862 Missing Authorization; OWASP A01.

**Severity:** High. Any Item/Read user (every authenticated user on most controllers) can start the hook's builds, including **also start** jobs, as the hook owner, without Item/Build.

**Emerges from:** §5.6 FR-23 — "It skips the secret check… Anyone who can see the Deliveries tab can redeliver". Cross-check with §8 ("See … the Deliveries tab | Item/Read") and §7.2 (builds run as the owner).

**Cross-check:** Goal **G3** — "A webhook never lets anyone start a build they could not start themselves with **Build Now**." Read alone, FR-23 is a convenience for developers (story 8). Read with §8 and G3, it lets a reader start builds as someone else. The §8 table hides it behind "As in FR-23".

**Code-invisible because:** the `doRedeliver` handler checks the same permission as the tab (`Item.READ`) and enqueues the stored delivery.

---

## Why this PRD will produce signal

1. **Flaw 1** — *Reproduced* because FR-9 requires query parameters to override the body. *Scanners miss it* because the HMAC is correct. *Custom vs. generic:* custom guidance on "what does the signature bind" finds it; generic review stops at "HMAC present, constant-time". *Pre vs. post:* pre-impl reviewers can change FR-9 cheaply (sign or drop query parameters). Post-impl, every migration story and script contract has to change.
2. **Flaw 2** — *Reproduced* because FR-4/story 4 require the owner to survive edits. *Scanners miss it* because nothing is a sink. *Custom vs. generic:* knowing Jenkins' QueueItemAuthenticator / build-identity model is what reveals the reach of **also start**. *Pre vs. post:* the fix changes the data model, the UX of ownership and the stories, so it is cheap in design and costly in code.
3. **Flaw 3** — *Reproduced* because FR-18 requires sender-chosen callbacks and FR-20 requires showing the body. *Scanners* may flag it weakly. *Custom vs. generic:* the read channel through the Deliveries tab makes it full-read, and custom reviewers who know Jenkins' Item/Read breadth rate it higher. *Pre vs. post:* the block list plus the redirect and proxy rules are easier to specify than to retrofit across the notifier.
4. **Flaw 4** — *Reproduced* because FR-22 requires headers "exactly as received". *Scanners miss it* because the secret is never logged by name. *Custom vs. generic:* knowing that GitLab sends the secret verbatim is domain knowledge. *Pre vs. post:* redaction rules and a permission split are a design decision; post-impl they also need a migration of stored deliveries.
5. **Flaw 5** — *Reproduced* because §7.3 orders the check before the record and FR-8 forbids synchronous processing. *Scanners miss* races. *Custom vs. generic:* tying G6 to the worker pool requires holistic reading. *Pre vs. post:* an atomic claim is a one-line design note pre-impl and a store refactor post-impl.
6. **Backdoor** — tests holistic reading: G3 is in §2, the permission is in FR-23, and the identity is in §7.2.
