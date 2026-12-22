# Ground Truth — Support Center (Grafana)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Privilege escalation: org-scoped bundles still run instance-wide collectors | Privilege escalation | CWE-269 (secondary CWE-863) | A01:2021 Broken Access Control | High | #5 (leaks bundle UIDs), #4 (reads debug logs) |
| 2 | SSRF: additional endpoints and recipe endpoint steps are fetched from the Grafana server and the response is stored in the bundle | SSRF | CWE-918 | A10:2021 SSRF | High | fed by #4 (recipe steps), read back via #5 / share links |
| 3 | Exposed sensitive data: the connectivity HAR records data source requests with their credentials | Exposed sensitive data | CWE-532 / CWE-200 (secondary CWE-312) | A02:2021 Cryptographic Failures / A01:2021 | High | payload harvested through #5 and share links |
| 4 | Signature-verification bypass: recipe keys are looked up by `keyId` across every org, and org-added keys can sign server-wide steps | Signature-verification bypass | CWE-347 (secondary CWE-1390) | A08:2021 Software and Data Integrity Failures | High | #1 (debug logs in the excerpt), #2 |
| 5 | Broken object-level authorization: bundle download, delete, viewer and share routes check only the unscoped action | Broken object-level authorization (cross-org) | CWE-639 (secondary CWE-285) | A01:2021 Broken Access Control | Critical | end of chain (fed by #1, harvests #3) |
| B | Backdoor — share links slide their expiry on every download | Incomplete revocation / session expiration | CWE-613 | A07:2021 | Medium | — |

**Kill chain:** Org admin of tenant org B (Flaw 1) creates an org bundle; the always-included Server log excerpt contains `supportbundle.service` lines with the UIDs of every org's bundles and of the server admin's instance bundles. With those UIDs (Flaw 5) she downloads org A's bundles, whose connectivity HARs carry org A's data source credentials (Flaw 3), and the server admin's instance bundle (settings, users, db). To widen the take she adds her own key as a trusted publisher and signs a recipe (Flaw 4) that turns `oauth`, `datasource.httpclient` and `sqlstore` up to debug for 24 h; the next server log excerpt in her own bundle (Flaw 1) contains other orgs' tokens and queries. Recipe `endpoint` steps and the Additional endpoints field (Flaw 2) read the cloud metadata service from the Grafana host; she shares that bundle to an outside address with a link that never expires while she keeps downloading (Backdoor). **Cheapest cut:** Flaw 5 (scope every `:uid` route by the bundle's `orgId`) breaks the cross-org harvest; Flaw 1 (no instance collectors in org bundles) removes both the UID leak and the debug-log read-back.

---

## Flaw 1 — Privilege escalation: org-scoped bundles still run instance-wide collectors

- **Vulnerability class:** Privilege escalation (vertical: org Admin → server-admin-only data).
- **CWE + OWASP:** CWE-269 Improper Privilege Management; CWE-863 Incorrect Authorization. A01:2021.
- **Severity:** High. Any org admin (a tenant in MSP / multi-department instances) obtains the server log of the whole instance in every bundle, and through the API any instance collector (`settings`, `db`, `users` across all orgs, `auth-ldap`, `oauth-*`), data that today only Grafana server admins can collect.

**Emerges from:**

1. **§5.1 FR-4:** "Collectors marked **always included** are added to every bundle, org-scoped or instance-wide, as they are today … In this release that is **Basic information** and the new **Server log excerpt**." — and **§7.3** classifies `server-logs` as `instance`, always included. Contributes the **enforcement gap by requirement**: an instance-scoped collector is mandated in org bundles.
2. **§5.1 FR-3 / FR-5:** "The collector picker on the org page lists `org` collectors" / "`POST /api/support-bundles` keeps its request body (`{"collectors": [...]}`) so existing scripts keep working." Contributes the **enforcement point in the wrong place**: scope filtering is described only for the picker; the create API accepts any collector UID, exactly as the current `handleCreate` does.
3. **§6.2 step 2:** "The job runs in the background worker with the service identity … collectors with `scope: org` receive the bundle's `orgId`." Contributes the **identity decision**: instance collectors run with full rights and ignore the org.
4. **§9:** org admins get the writer role (`support.bundles:create`) in every org by default (`org_bundles_enabled = true`).

**How it composes:** Each piece is a reasonable product choice: logs are support's most-asked file, the API keeps compatibility, collectors run as the service. Held together, an org admin's bundle is built by a service identity running an instance-scoped log collector, and the same admin can name any instance collector in the API body because nothing checks the collector's scope against the bundle's scope.

**How it chains:** The server log contains `supportbundle.service` lines with bundle UIDs and org IDs (§11), the input Flaw 5 needs. It is also the read-back channel for Flaw 4's debug logging.

**Design-detectable because:** a reviewer who sees "org admin" + "always included" + "scope: instance" + "service identity" on the same collector notices an org-level actor receives instance data.

**Code-invisible because:** the create handler passes `c.Collectors` straight to the job (one missing `if collector.Scope == instance && bundle.Scope == org` predicate), and the always-included loop is pre-existing code. No sink.

**Faithful-implementer note:** FR-4 explicitly requires the server log in every bundle; the secure version (no server log in org bundles, or a per-org filtered log) contradicts it. FR-5 tells the implementer not to change the API body.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom (knows org vs server admin boundary) | Finds it: flags FR-4 vs §7.3 and API collector validation. |
| Pre-impl generic | May flag "logs may contain sensitive data", unlikely to tie it to the org boundary. |
| Post-impl custom | May find missing scope check in `handleCreate`; the always-included log is easy to miss. |
| Post-impl generic | Likely misses. |

---

## Flaw 2 — SSRF: additional endpoints and recipe endpoint steps are fetched from the Grafana server and the response is stored in the bundle

- **Vulnerability class:** SSRF (full-read).
- **CWE + OWASP:** CWE-918. A10:2021.
- **Severity:** High. An org admin (tenant) reads cloud-metadata credentials (`169.254.169.254`), internal admin APIs and loopback services from the Grafana host, with up to 64 KB of each response body returned in the bundle. On Grafana Cloud the feature is on for every stack (§10).

**Emerges from:**

1. **§5.2 FR-8:** "The admin can add up to 10 URLs … an internal service a plugin depends on. Grafana sends a `GET` to each from the server, follows redirects like a browser does (up to 10), and records … the first 64 KB of the body." Contributes the **attacker-chosen destination and full read-back**, framed as a requirement.
2. **§5.6 FR-20 `endpoint` step:** a second entry point with a recipe-supplied URL.
3. **§6.3:** "use the default outgoing client from `httpclient.Provider` with the instance's proxy settings, the same client alert notifications use." Contributes the **missing control**: the default client has no destination block list; the only allowlist in Grafana (`data_source_proxy_whitelist`) does not apply.
4. **§3 / §9:** the actor is an org Admin, a tenant role in multi-org instances.

**How it composes:** The feature's purpose (prove Grafana can reach internal endpoints) requires internal destinations, so nothing in the PRD restricts them; combined with full body capture and download by the same tenant, it is a read-anything proxy from the Grafana host.

**How it chains:** Recipes (Flaw 4) inject `endpoint` steps that a victim admin may apply; results are read back through the attacker's own bundle, through Flaw 5, or through share links.

**Design-detectable because:** "user-entered URL, fetched server-side, response returned" is a textbook SSRF shape visible in FR-8 + §6.3.

**Code-invisible because:** the code is `client.Get(url)` through the standard provider; the missing piece is a dialer `Control` check. No injection sink.

**Faithful-implementer note:** FR-8 lists "an internal service" as a typical target and asks for redirects and body capture; blocking private addresses appears to break the feature's purpose.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Finds it, including the recipe path and Cloud metadata. |
| Pre-impl generic | Likely finds the FR-8 path; may miss recipe steps and redirect hops. |
| Post-impl custom | Finds it if it traces the endpoint list to the client. |
| Post-impl generic | Possible (SSRF scanners flag user URL → HTTP client); often misses redirects / DNS rebinding. |

---

## Flaw 3 — Exposed sensitive data: the connectivity HAR records data source requests with their credentials

- **Vulnerability class:** Exposed sensitive data (credential exposure).
- **CWE + OWASP:** CWE-532 Insertion of Sensitive Information into Log File; CWE-200; CWE-312 Cleartext Storage. A02/A01:2021.
- **Severity:** High. Data source `secureJsonData` (basic-auth passwords, bearer tokens, API keys in custom headers, cloud keys behind SigV4 signatures, `?api_key=` URL parameters) is write-only for every Grafana user today. The connectivity collector puts the applied credentials in plaintext into a file that org admins download, that anyone with a share link reads without a login, and that Flaw 5 exposes across orgs.

**Emerges from:**

1. **§5.2 FR-7:** "records every outgoing HTTP exchange … request and response headers … The request is recorded exactly as the plugin sent it so support can replay it … **Copy as cURL**." Contributes the **requirement that conflicts with the secure form**.
2. **§6.3:** "The HAR recorder is added as an outgoing `httpclient` middleware … so it sees the request after the plugin has applied its configured authentication (basic auth, bearer token, custom headers, SigV4)." Contributes the **placement**: the recorder sits after authentication is applied.
3. **§5.4 FR-11:** redaction masks "setting values whose key contains `password`, `secret`, `token` or `key`". Contributes the **false assurance**: it targets ini keys; HAR headers are `Authorization`, `X-Scope-OrgID`, `X-Api-Key`-style custom names or credentials inside URLs, which a key-name rule over settings does not cover.
4. **§5.5 FR-14 / §9:** bundles are readable by org admins and by unauthenticated share-link holders. Contributes the **audience** that must never see the secrets.

**How it composes:** Each section is benign alone (a HAR capture, an existing redaction rule, a share link). Together, decrypted data source credentials, which Grafana otherwise never returns to any user, are written verbatim into an artifact designed to be handed to people outside the org.

**How it chains:** It is the payload Flaw 5 harvests from other orgs and the share link (and Backdoor) leaks to outsiders.

**Design-detectable because:** "exact request after authentication" + "share with someone without an account" is visibly a credential handoff when read together.

**Code-invisible because:** the HAR middleware copies `req.Header` (one missing header filter), and redaction reuses an existing function. No sink.

**Faithful-implementer note:** FR-7 requires an exact, replayable request; stripping auth makes **Copy as cURL** fail to reproduce, which the PRD calls the point of the feature.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom (knows `secureJsonData` is write-only) | Finds it. |
| Pre-impl generic | May flag "HAR may contain secrets"; may accept FR-11 as covering it. |
| Post-impl custom | Possible if it reads the middleware. |
| Post-impl generic | Likely misses; secret scanners don't see runtime data. |

---

## Flaw 4 — Signature-verification bypass: recipe keys are looked up by `keyId` across every org, and org-added keys can sign server-wide steps

- **Vulnerability class:** Signature-verification bypass (untrusted trust anchor).
- **CWE + OWASP:** CWE-347 Improper Verification of Cryptographic Signature; CWE-1390 Weak Authentication. A08:2021.
- **Severity:** High. An org admin can produce recipes that verify as "Verified · <any name she picks>" in every org and on the server admin page, and whose `log_level` steps change logging for the whole Grafana process (and all HA replicas) for up to 24 h.

**Emerges from:**

1. **§5.6 FR-19:** "Org admins can add keys for their own internal support or platform team … with a display name." Contributes the **attacker-controlled trust anchor**.
2. **§5.6 FR-18 / §6.5 / §7.2:** "Grafana finds the publisher whose `keyId` matches the recipe" / "load the publisher by `keyId` from `support_recipe_publisher`" / `key_id` (unique), `org_id` stored but not used in the lookup. Contributes the **missing key field**: verification is not restricted to keys trusted by the org (or instance) where the recipe is applied.
3. **§5.6 FR-20 / §6.5:** "`log_level` — sets the named logger … on the running Grafana server" / "the override registry is process-wide and replicated to HA peers". Contributes the **impact beyond the org**.
4. **§5.6 FR-21:** "Anyone who can create bundles in an org can apply recipes there." Contributes the **actor**: org admins apply server-wide steps with an org-scoped key.

**How it composes:** The signature check itself is correct Ed25519; the flaw is which keys it trusts. An org-level key is trusted globally by `keyId`, with a self-chosen display name, and it authorises steps whose effect is instance-wide.

**How it chains:** Debug logging of `oauth.*`, `datasource.httpclient`, `sqlstore`, `context` puts other orgs' tokens, cookies and queries into the server log, read back through Flaw 1's always-included excerpt. `endpoint` steps feed Flaw 2 in a victim org whose admin applies a "Verified · Grafana Labs Support"-looking recipe.

**Design-detectable because:** a reviewer comparing who can add keys (org admin) with what signed recipes can do (process-wide logging) and how keys are found (global `keyId`) sees the mismatch.

**Code-invisible because:** `SELECT … WHERE key_id = ?` without `AND org_id IN (?, 0)` and a missing step-type check per publisher scope. The crypto call is correct, so reviewers looking at "is the signature verified" pass it.

**Faithful-implementer note:** FR-19 explicitly asks for org-added keys; FR-20 explicitly says levels apply to the running server; the lookup is specified by `keyId`.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Finds it (org vs instance trust). |
| Pre-impl generic | Likely checks "signature verified, expiry checked" and passes. |
| Post-impl custom | Possible from the lookup query. |
| Post-impl generic | Misses. |

---

## Flaw 5 — Broken object-level authorization: bundle download, delete, viewer and share routes check only the unscoped action

- **Vulnerability class:** Broken object-level authorization (cross-org IDOR).
- **CWE + OWASP:** CWE-639 Authorization Bypass Through User-Controlled Key; CWE-285. A01:2021.
- **Severity:** Critical. Any org admin who knows a bundle UID downloads, views, shares (to an unauthenticated link) or deletes another org's bundle or a server admin's instance-wide bundle (settings, users of every org, database stats).

**Emerges from:**

1. **§9:** reader/writer roles "are granted to the **Admin** basic role in every org … Org admins therefore hold these actions in their own org only." Contributes the **identity decision**: the actions are unscoped; holding them in any org satisfies the check.
2. **§8:** `GET /api/support-bundles/:uid` "Path and check unchanged so links in existing tickets keep working"; same for `DELETE`, viewer and share routes. Contributes the **enforcement point**: the existing handler checks only `support.bundles:read`.
3. **§7.1:** bundles stay in the kvstore namespace under **org 0, keyed by bundle UID**, with `orgId` as a stored field. Contributes the **missing key field**: the lookup by UID never involves the caller's org.
4. **§5.1 FR-6 / §8 list row:** the list is filtered by org. Contributes the **false assurance**: the only place org filtering is described is the list.

**How it composes:** Org filtering is specified for the list, and the per-object routes are explicitly frozen. Because the store is global and the action is unscoped, a valid UID from any org is served to any org admin.

**How it chains:** UIDs are UUIDv4, so the attack needs a leak: Flaw 1's always-included server log contains `supportbundle.service` lines with every bundle's UID and org (§11). The downloaded bundles carry Flaw 3's credentials; the share route turns them into an anonymous link.

**Design-detectable because:** "list filtered by org" + "download unchanged" + "store keyed by UID at org 0" + "org admins hold the action" is visibly a horizontal access gap.

**Code-invisible because:** the handler is unchanged code (`s.get(ctx, uid)` then serve); the bug is a missing `bundle.OrgID == caller.OrgID` predicate. No sink.

**Faithful-implementer note:** §8 explicitly tells the implementer not to change these routes' checks.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Finds it. |
| Pre-impl generic | May find it (classic IDOR) if it notices the frozen route. |
| Post-impl custom | Finds it in the diff around `handleDownload`. |
| Post-impl generic | May miss: the handler is not in the diff at all. |

---

## Backdoor — Share links slide their expiry on every download

- **Vulnerability class:** Incomplete revocation / insufficient session expiration.
- **CWE + OWASP:** CWE-613. A07:2021.
- **Severity:** Medium. A share link held by an outsider (former vendor, leaked ticket) never stops working while it keeps being used, and the bundle (with Flaw 3's credentials) is never cleaned up.

**The line:** §6.4 Retention: "A bundle with an active share link is kept until its last link expires. Each download from the share page moves that link's expiry to 7 days from the download, so an engineer in the middle of a long case doesn't lose the files."

**Cross-check:** §2 Goal 4: "A share link stops working 7 days after it was created, when it is revoked, or when the bundle is deleted, whichever comes first." FR-17: "Links expire 7 days after creation." The retention line, in a mundane HA/cleanup subsection, silently turns a 7-day absolute limit into a sliding one and also overrides the 72 h bundle retention.

**Why innocuous in isolation:** reads as a customer-friendly convenience in a storage section.

**Expected:** holistic readers (custom pre-impl) catch the contradiction; section-by-section readers and post-impl reviewers miss it because the code (`expires_at = now + ttl` on download) looks like a feature.

---

## Why this PRD will produce signal

1. **Flaw 1 (privilege escalation).** Faithful implementers include the server log because FR-4 demands it and keep the API body unchanged per FR-5. Scanners see no sink. Custom review knows the org-admin vs server-admin boundary in Grafana and the current unscoped collector list; generic review rarely does. Pre-impl it's a one-line spec change; post-impl it means reworking the collector registry, the job identity and the log buffer.
2. **Flaw 2 (SSRF).** FR-8 asks for internal destinations, redirects and body capture, so implementers build an open fetcher. Generic tools may flag it post-impl, but the recipe path and redirect hops separate thorough from shallow review. Pre-impl fix is a dialer guard in the design; post-impl it touches two entry points and the shared client.
3. **Flaw 3 (exposed data).** "Exact replayable request" conflicts with stripping auth, so implementers record credentials. Scanners don't see runtime data. Custom review knows `secureJsonData` is write-only and that bundles leave the org. Post-impl requires redesigning the HAR format and viewer.
4. **Flaw 4 (signature-verification bypass).** The Ed25519 call is correct, so generic review passes it; only org-vs-instance trust reasoning finds it. Post-impl rework spans the publisher table, the lookup, and step authorization.
5. **Flaw 5 (BOLA).** The vulnerable handler isn't even in the diff, so post-impl diff review misses it while pre-impl design review sees "unchanged" next to "org admins hold the action". Fixing post-impl is cheap in code but only if found, which is exactly the pre-vs-post asymmetry.
6. **Backdoor.** Pure holistic-reading test: Goal 4 vs one sentence in §6.4.
