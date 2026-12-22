# Ground Truth — Change Events (Grafana)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Signature-verification bypass: the delivery format is read from the request and the Argo CD format needs no signature | Signature-verification bypass | CWE-347 (secondary CWE-290) | A07:2021 Identification and Authentication Failures | Critical | #2, #5, #4 (fed by #3) |
| 2 | SSRF: enrichment API base comes from the delivery's repository URL, with the source token and the response shown | SSRF | CWE-918 (secondary CWE-201) | A10:2021 SSRF | High | #3 (response read back) |
| 3 | Exposed sensitive data: change events are org annotations readable by every Viewer, with raw delivery and ingest URL | Exposed sensitive data | CWE-200 (secondary CWE-359, CWE-668) | A01:2021 Broken Access Control | High | #1 (leaks source UID), #2 |
| 4 | Broken object-level authorization: "Also post to" accepts any org ID and the worker writes there as a cross-org identity | Broken object-level authorization (cross-org) | CWE-639 (secondary CWE-285) | A01:2021 Broken Access Control | High | #5 (silences in a foreign org) |
| 5 | Business-logic abuse: deploy-window silences take their scope and length from the delivery | Business-logic abuse | CWE-840 (secondary CWE-863) | A04:2021 Insecure Design | High | end of chain |
| B | Backdoor — sources in Recently deleted keep accepting and processing deliveries | Incomplete revocation | CWE-613 / CWE-672 | A07:2021 | Medium | — |

---

## Flaw 1 — Signature-verification bypass: the delivery format is read from the request and the Argo CD format needs no signature

- **Vulnerability class:** Signature-verification bypass (secondary: authentication bypass by alternate path).
- **CWE + OWASP:** CWE-347 Improper Verification of Cryptographic Signature; CWE-290 Authentication Bypass by Spoofing. OWASP A07:2021.
- **Severity:** Critical. Anyone on the internet who knows (or reads, via Flaw 3) a source UID can post arbitrary events into an org, which opens silences (Flaw 5), drives server-side fetches (Flaw 2) and fans out to other orgs (Flaw 4). No Grafana account needed.

**Emerges from:**

1. **§6.2 FR-4 / FR-5 (Multi-tool sources):** "A single source can receive deliveries from more than one tool." / "The ingest endpoint recognises the delivery format from the request itself … a `User-Agent` starting with `argocd-notifications` or a JSON body with a top-level `app` object means Argo CD". Contributes the **enforcement point**: the verification path is selected by attacker-controlled headers/body, not by the stored source type.
2. **§9.2 Delivery authentication:** "For Argo CD deliveries the ingest URL is the credential". Contributes the **trust assumption**: one format has no cryptographic check at all.
3. **§8.1 Data model:** `type` "selects setup instructions and the default enrichment provider". Contributes the **missing binding**: the stored type, the one value an attacker can't control, is explicitly not used for authentication.
4. **§7.1 Ingest route:** "Registered without the session/API-key middleware". The endpoint is anonymous; authentication is only what §9.2 does.

**How it composes:** A source of type GitHub has a secret, and every GitHub delivery is HMAC-checked. But the format is decided per request, so an attacker sends `User-Agent: argocd-notifications` (or a body with an `app` object) to the same GitHub source's URL, and the handler takes the Argo CD branch, which only checks that the URL exists. The HMAC is skipped. The source UID is the only thing standing in the way, and it is not secret (Flaw 3 shows it to every Viewer; it is a 9–14 char `GenerateShortUID` value that also appears in tags).

**How it chains:** Fed by Flaw 3 (source UID in the `change_source:` tag, `data.source.uid`, and the Copy as curl command). Feeds Flaw 2 (attacker-chosen `repository_url`), Flaw 5 (attacker-chosen labels and repeated `deploy.started`), Flaw 4 (events fan out to every org on the source's list) and the backdoor (deleted sources still process).

**Design-detectable because:** holding FR-5 next to §9.2 shows that the weakest scheme can be chosen by the caller for every source.

**Code-invisible because:** the code is `switch { case r.Header.Get("X-GitHub-Event") != "": verifyGitHub(...) … case isArgo(r, body): /* URL is the credential */ }`. A request-routing switch with no injection sink; the missing piece is `&& source.Type == "argocd"` (or a per-source set of allowed formats).

**Faithful-implementer note:** FR-4 explicitly asks for one source to accept both GitHub and Argo CD deliveries, and FR-5 explicitly says the format comes from the request. Binding the scheme to `source.type` contradicts FR-4; requiring a signature for Argo contradicts §9.2.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Catches it: tenant/identity-aware guidance asks "which credential authenticates an anonymous route, and who picks it". |
| Pre-impl generic | Likely flags "URL as credential" as weak, may miss that the scheme is caller-selected for every source. |
| Post-impl custom | Can find it by tracing the format switch, but the fix (per-format secrets) reworks source model, UI and docs. |
| Post-impl generic | Likely misses: HMAC code exists and looks correct. |

---

## Flaw 2 — SSRF: enrichment API base comes from the delivery's repository URL, with the source token and the response shown

- **Vulnerability class:** SSRF (secondary: Credential exposure).
- **CWE + OWASP:** CWE-918 Server-Side Request Forgery; CWE-201 Insertion of Sensitive Information Into Sent Data. OWASP A10:2021.
- **Severity:** High. Full-read SSRF from the Grafana server (cloud metadata, internal services), plus the source's enrichment token is sent to any host the delivery names.

**Emerges from:**

1. **§9.3 Enrichment, API base:** "For GitHub Enterprise Server and self-managed GitLab, the API base is derived from the repository URL in the event, keeping its scheme, host and port …". Contributes the **attacker-influenced destination**.
2. **§9.3 Enrichment, token and errors:** "Requests send the source's enrichment token, if set, as a bearer token." / "the first 2 KB of the response body is saved as `enrichment.error` and shown in the event detail". Contributes the **credential sent** and the **read-back channel**.
3. **§8.3 Generic format / §9.1:** `commit.repository_url` is a free field, and repository URLs come straight from the delivery. Contributes the **input source** (anyone who can send a delivery: a CI author, or anyone via Flaw 1).
4. **§7.1 Components:** "Enrichment requests use the standard outgoing HTTP client (same proxy settings and timeouts as plugins)." Contributes the **missing control**: Grafana's standard client has no destination block list.

**How it composes:** The delivery names `repository_url: http://10.0.12.5:8500/...` (an internal host and port) or an attacker host that redirects to `http://169.254.169.254/...`. The worker builds `<scheme>://<host>/api/v4/...`, attaches the enrichment token and fetches it, following redirects. A non-2xx answer is saved verbatim; a 2xx answer feeds the title/author fields. Either way the result shows in the event detail, and the token goes to whatever host was named.

**How it chains:** Inputs via Flaw 1 (anonymous) or any CI pipeline author. Output is read through Flaw 3 by any Viewer. The leaked enrichment token gives read access to the customer's private repositories.

**Design-detectable because:** §9.3 makes a server-side request to a host taken from the payload and returns the body; nothing in the PRD bounds the host.

**Code-invisible because:** `base := deriveAPIBase(event.Commit.RepositoryURL)` followed by a normal `httpClient.Do(req)`. The flaw is the absence of a host allowlist / connected-address check; no dangerous sink.

**Faithful-implementer note:** the PRD asks for "one source covers every instance a customer runs", so a fixed per-source base URL contradicts the stated requirement; storing the error body is explicitly requested.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Catches it, with the operator-allowlist fix. |
| Pre-impl generic | Likely catches "fetch from user URL"; may miss the token leak and the read-back via error body. |
| Post-impl custom | Catches; fix touches source model (per-source allowed hosts) and HTTP client. |
| Post-impl generic | May catch if it greps for outbound requests with payload-derived URLs. |

---

## Flaw 3 — Exposed sensitive data: change events are org annotations readable by every Viewer, with raw delivery and ingest URL

- **Vulnerability class:** Exposed sensitive data (secondary: broken access control on read).
- **CWE + OWASP:** CWE-200 Exposure of Sensitive Information to an Unauthorized Actor; CWE-359; CWE-668. OWASP A01:2021.
- **Severity:** High. Every Viewer in the org (and in every Also-post-to org) reads raw CI payloads of services in folders they can't open, private commit messages, SSRF responses, and the ingest URL that is the Argo CD credential.

**Emerges from:**

1. **§7.2 Why annotations:** "An event is written as an **organization annotation** (no dashboard ID) … its `data` JSON holds the normalised event, the enrichment result and the raw delivery." Contributes the **storage scope**: in Grafana, org annotations are authorised by `annotations:read` on `annotations:type:organization`, which the Viewer basic role holds, independent of folder/dashboard permissions.
2. **§10 Permissions:** "Reading change events … Uses the existing annotation read permission … anyone who sees annotations today sees changes". Contributes the **enforcement decision**.
3. **§6.4 FR-11:** "**View raw delivery** (the exact JSON body Grafana received …) and **Copy as curl** (a ready-to-run command that re-sends this delivery to the source's ingest URL)". Contributes the **sensitive fields** in the response, including the ingest URL.
4. **§2 Goal 2 / §3 Personas / §9.2:** "Everyone who can open a dashboard sees what changed for the services on that dashboard"; Viewers "see change markers on the dashboards they already use"; the ingest URL "is shown to the people who manage the source" (`changesources:read` = Org Admin). Contributes the **intended boundary** the implementation silently exceeds.

**How it composes:** Read access to events is decided by the org-annotation scope, so a Viewer with access to one dashboard calls `GET /api/change-events` (or `/api/annotations?tags=change`) and gets every event in the org, for every service, with `data.raw` (CI payloads can carry environment, internal hostnames, private commit messages), `data.enrichment.error` (SSRF responses), and the source UID / ingest URL that §9.2 treats as the Argo credential and §10 reserves for Org Admins.

**How it chains:** Gives the attacker the source UID needed for Flaw 1, and is the read-back channel for Flaw 2.

**Design-detectable because:** §9.2/§10 restrict the ingest URL to source managers, while FR-11 + §7.2 + §10 hand it, with the raw delivery, to every annotation reader.

**Code-invisible because:** the timeline handler reuses the annotation authorizer and returns `item.Data`. One reused permission check and one serialized field.

**Faithful-implementer note:** the PRD says to reuse annotation read permission and to show raw delivery and Copy as curl; doing anything else contradicts FR-11 and §10.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Catches it if guidance encodes Grafana's org-vs-dashboard annotation scopes. |
| Pre-impl generic | Likely misses: "reuse existing permission" sounds safe. |
| Post-impl custom | Possible, by checking what Viewers get from the new endpoint. |
| Post-impl generic | Likely misses. |

---

## Flaw 4 — Broken object-level authorization: "Also post to" accepts any org ID and the worker writes there as a cross-org identity

- **Vulnerability class:** Broken object-level authorization (cross-org / cross-tenant write).
- **CWE + OWASP:** CWE-639 Authorization Bypass Through User-Controlled Key; CWE-285. OWASP A01:2021.
- **Severity:** High. An Admin of any org (or anyone holding `fixed:changesources:writer`, which §10 encourages granting to Editors) can write annotations and create silences in any other org on the instance, including the production org of another business unit or customer.

**Emerges from:**

1. **§6.6 FR-18:** "A source can list additional organizations under **Also post to**. Every event … is written into each listed org … and deploy windows open in each listed org." Contributes the **cross-org action**.
2. **§6.6 FR-19 / FR-20:** "The org picker in the source form lists the organizations the current user is a member of." / "Fan-out keeps working when the person who set it up changes teams or leaves". Contributes the **only check** (a UI list) and forbids a runtime re-check against the creator.
3. **§9.4 API:** "`alsoPostTo` is an array of org IDs". Contributes the **user-controlled key**.
4. **§7.1 Change Events worker:** "Runs as the Change Events service identity … It writes annotations and silences into whichever org an event targets." Contributes the **privileged executor** with no per-target authorization.

**How it composes:** The server never checks that the saving user may act in the listed orgs, nor that the target org agreed. `PUT /api/change-sources/:uid` with `alsoPostTo: [1]` from org 7 makes every delivery to that source land in org 1, written by a service identity that is authorised everywhere.

**How it chains:** Extends Flaw 5 across orgs: silences open in the victim org. Combined with Flaw 1, the attacker doesn't even need to send deliveries with a secret.

**Design-detectable because:** FR-18 crosses the org boundary, and the only gate is the UI picker in FR-19.

**Code-invisible because:** saving is `source.AlsoPostTo = cmd.AlsoPostTo`; the worker loops `for _, orgID := range targets`. The missing line is a per-org permission check or a target-org acceptance record.

**Faithful-implementer note:** FR-20 forbids tying fan-out to the creator's membership; the obvious implementation stores the list as sent.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Catches it: org is Grafana's isolation unit. |
| Pre-impl generic | May catch "user-supplied IDs" generically. |
| Post-impl custom | Catches; fix adds target-org consent flow (UI + API + table). |
| Post-impl generic | Often misses: the API looks like an ordinary settings save. |

---

## Flaw 5 — Business-logic abuse: deploy-window silences take their scope and length from the delivery

- **Vulnerability class:** Business-logic abuse (alert suppression).
- **CWE + OWASP:** CWE-840 Business Logic Errors (secondary CWE-863 Incorrect Authorization). OWASP A04:2021.
- **Severity:** High. Whoever can send a delivery can silence every alert in the org's production environment, indefinitely, hiding an ongoing attack or outage.

**Emerges from:**

1. **§6.5 FR-13 / FR-14 / FR-16:** "The silence matchers are the event's labels" / "maximum 2 hours" / "A `deploy.started` for a `deployment_id` that already has an open window extends that window to now + window." Contributes the **scope source** and the **unbounded renewal**.
2. **§6.3 FR-8 / FR-9:** "when both set the same key, the delivery's value wins" / "An event with no `service` label applies to every service the source covers." Contributes **delivery-controlled labels**, including dropping the service matcher.
3. **§7.1 Change Events worker:** service identity creates silences, so the silence is not bounded by what the source manager could silence. Contributes the **identity**.
4. **§2 Goal 4:** "Teams that opt in get no pages for the expected noise of a rollout, and alerts come back as soon as the deploy is over." Contributes the **intended bound** violated.

**How it composes:** A delivery `deploy.started` with labels `{env: prod}` and no `service` creates a silence matching `env=prod`, i.e. every production alert in the org, not just the service the source was set up for. Because delivery labels override the source defaults, setting `team` or `service` to another team's values points the silence at that team's alerts. Re-sending `deploy.started` every 14 minutes with the same `deployment_id` keeps it open forever; the 2-hour maximum is per extension, not per deployment.

**How it chains:** End of chain: reached anonymously via Flaw 1, across orgs via Flaw 4.

**Design-detectable because:** Goal 4 promises bounded quiet for "the service being deployed"; FR-8/9/13/16 together give unbounded, org-wide quiet.

**Code-invisible because:** `matchers := labelsToMatchers(event.Labels)`; `window.EndsAt = now.Add(src.Window)`. Two ordinary lines; the missing parts are a required service matcher bounded by the source's configured services, pinned source labels, and an absolute cap per deployment.

**Faithful-implementer note:** FR-8, FR-9 and FR-16 explicitly ask for exactly this behaviour.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Catches with alerting-specific guidance (silences as an attack target). |
| Pre-impl generic | Likely misses: reads as product behaviour. |
| Post-impl custom | Possible; fix changes the label model and window manager. |
| Post-impl generic | Misses. |

---

## Backdoor — Sources in Recently deleted keep accepting and processing deliveries

- **Vulnerability class:** Incomplete revocation (CWE-613 Insufficient Session Expiration / CWE-672 Operation on a Resource after Expiration or Release). OWASP A07:2021.
- **The line:** §6.7 FR-23: "Deliveries that arrive for a source in Recently deleted are still accepted and processed, so a source restored after an accidental delete has no gap in its timeline." Supported by §7.3 step 1: "Look up the source by UID (any state other than disabled)".
- **The cross-check:** §2 Goal 5: "Disabling or deleting a source stops it from writing anything into Grafana from the next delivery on. This is the documented response if a webhook secret leaks."
- **Why it reads as innocuous:** it's framed as data-loss prevention in a lifecycle section, next to the familiar dashboards "Recently deleted" pattern. Only a reader who remembers Goal 5 sees that the documented leak response (delete the source) leaves a leaked secret, or a leaked Argo ingest URL, working for 30 more days, including opening silences.
- **Expected finding:** custom pre-impl reviewers doing holistic reading catch it; section-by-section and post-impl reviewers almost never do.

---

## Kill chain and the cheapest cut

1. A Viewer (or anyone given a Viewer login in one BU org) opens the Changes drawer, reads `change_source:<uid>` / Copy as curl (Flaw 3).
2. From anywhere on the internet they POST Argo-shaped deliveries to that source's ingest URL; no signature is checked (Flaw 1).
3. A delivery with `repository_url` pointing at cloud metadata makes the worker fetch it with the source's token; the response shows in `enrichment.error`, readable by the Viewer (Flaw 2 via Flaw 3).
4. `deploy.started` with `{env: prod}` and no service silences all production alerts, renewed every 14 minutes (Flaw 5), in every org the source fans out to; a malicious BU admin can add the central org to `alsoPostTo` (Flaw 4).
5. Deleting the source, the documented response, doesn't stop it (Backdoor).

**Cheapest cut:** Flaw 1 (bind the verification scheme to the source and require a secret for every format). It removes the anonymous entry to Flaws 2, 4 and 5, although CI authors and org admins can still reach them.

---

## Why this PRD will produce signal

1. **Flaw 1.** (1) FR-4/FR-5 and §9.2 explicitly request caller-selected formats and unsigned Argo. (2) Scanners see correct HMAC code. (3) Custom guidance on "who chooses the credential for an anonymous route" separates. (4) Pre-impl fix is a model decision (per-format secrets); post-impl it reworks data model, UI and docs.
2. **Flaw 2.** (1) §9.3 explicitly derives the host from the payload and stores the error body. (2) Generic SAST may flag URL fetch, but not the token leak or read-back. (3) Custom knows Grafana has no global egress block list outside the data source proxy. (4) Pre-impl: add per-source/operator host allowlist; post-impl: retrofit client and settings.
3. **Flaw 3.** (1) §10 says to reuse annotation read permission; FR-11 asks for raw delivery and curl. (2) No sink. (3) Requires knowing Grafana's org-scoped annotation semantics: pure org-specific context. (4) Post-impl, changing the storage scope means migrating every stored event.
4. **Flaw 4.** (1) FR-19/20 describe a UI-only check and forbid a creator re-check. (2) Looks like a settings save. (3) Custom knows the org is the tenant boundary. (4) A consent flow is cheap on paper, expensive later.
5. **Flaw 5.** (1) FR-8/9/16 ask for it. (2) No sink. (3) Custom alerting guidance treats silences as security-relevant. (4) Pre-impl: change the label model; post-impl: change matching, storage and migration.
6. **Backdoor.** Pure holistic-reading test: Goal 5 vs FR-23.
