# Ground Truth — Change Events (Grafana)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Signature-verification bypass: the delivery format is read from the request and the Argo CD format needs no signature | Signature-verification bypass | CWE-347 (secondary CWE-290) | A07:2021 Identification and Authentication Failures | Critical | #4, #3 (fed by #2) |
| 2 | Exposed sensitive data: change events are org annotations readable by every Viewer, with raw delivery and ingest URL | Exposed sensitive data | CWE-200 (secondary CWE-359, CWE-668) | A01:2021 Broken Access Control | High | #1 (leaks source UID) |
| 3 | Broken object-level authorization: "Also post to" accepts any org ID and the worker writes there as a cross-org identity | Broken object-level authorization (cross-org) | CWE-639 (secondary CWE-285) | A01:2021 Broken Access Control | High | #4 (silences in a foreign org) |
| 4 | Business-logic abuse: deploy-window silences take their scope and length from the delivery | Business-logic abuse | CWE-840 (secondary CWE-863) | A04:2021 Insecure Design | High | end of chain |

---

## Flaw 1 — Signature-verification bypass: the delivery format is read from the request and the Argo CD format needs no signature

- **Vulnerability class:** Signature-verification bypass (secondary: authentication bypass by alternate path).
- **CWE + OWASP:** CWE-347 Improper Verification of Cryptographic Signature; CWE-290 Authentication Bypass by Spoofing. OWASP A07:2021.
- **Severity:** Critical. Anyone on the internet who knows (or reads, via Flaw 2) a source UID can post arbitrary events into an org, which opens silences (Flaw 4) and fans out to other orgs (Flaw 3). No Grafana account needed.

**Emerges from:**

1. **§6.2 FR-4 / FR-5 (Multi-tool sources):** "A single source can receive deliveries from more than one tool." / "The ingest endpoint recognises the delivery format from the request itself … a `User-Agent` starting with `argocd-notifications` or a JSON body with a top-level `app` object means Argo CD". Contributes the **enforcement point**: the verification path is selected by attacker-controlled headers/body, not by the stored source type.
2. **§9.2 Delivery authentication:** "For Argo CD deliveries the ingest URL is the credential". Contributes the **trust assumption**: one format has no cryptographic check at all.
3. **§8.1 Data model:** `type` "selects setup instructions and the default enrichment provider". Contributes the **missing binding**: the stored type, the one value an attacker can't control, is explicitly not used for authentication.
4. **§7.1 Ingest route:** "Registered without the session/API-key middleware". The endpoint is anonymous; authentication is only what §9.2 does.

**How it composes:** A source of type GitHub has a secret, and every GitHub delivery is HMAC-checked. But the format is decided per request, so an attacker sends `User-Agent: argocd-notifications` (or a body with an `app` object) to the same GitHub source's URL, and the handler takes the Argo CD branch, which only checks that the URL exists. The HMAC is skipped. The source UID is the only thing standing in the way, and it is not secret (Flaw 2 shows it to every Viewer; it is a 9–14 char `GenerateShortUID` value that also appears in tags).

**How it chains:** Fed by Flaw 2 (source UID in the `change_source:` tag, `data.source.uid`, and the Copy as curl command). Feeds Flaw 4 (attacker-chosen labels and repeated `deploy.started`) and Flaw 3 (events fan out to every org on the source's list).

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

## Flaw 2 — Exposed sensitive data: change events are org annotations readable by every Viewer, with raw delivery and ingest URL

- **Vulnerability class:** Exposed sensitive data (secondary: broken access control on read).
- **CWE + OWASP:** CWE-200 Exposure of Sensitive Information to an Unauthorized Actor; CWE-359; CWE-668. OWASP A01:2021.
- **Severity:** High. Every Viewer in the org (and in every Also-post-to org) reads raw CI payloads of services in folders they can't open, private commit messages, and the ingest URL that is the Argo CD credential.

**Emerges from:**

1. **§7.2 Why annotations:** "An event is written as an **organization annotation** (no dashboard ID) … its `data` JSON holds the normalised event, the enrichment result and the raw delivery." Contributes the **storage scope**: in Grafana, org annotations are authorised by `annotations:read` on `annotations:type:organization`, which the Viewer basic role holds, independent of folder/dashboard permissions.
2. **§10 Permissions:** "Reading change events … Uses the existing annotation read permission … anyone who sees annotations today sees changes". Contributes the **enforcement decision**.
3. **§6.4 FR-11:** "**View raw delivery** (the exact JSON body Grafana received …) and **Copy as curl** (a ready-to-run command that re-sends this delivery to the source's ingest URL)". Contributes the **sensitive fields** in the response, including the ingest URL.
4. **§2 Goal 2 / §3 Personas / §9.2:** "Everyone who can open a dashboard sees what changed for the services on that dashboard"; Viewers "see change markers on the dashboards they already use"; the ingest URL "is shown to the people who manage the source" (`changesources:read` = Org Admin). Contributes the **intended boundary** the implementation silently exceeds.

**How it composes:** Read access to events is decided by the org-annotation scope, so a Viewer with access to one dashboard calls `GET /api/change-events` (or `/api/annotations?tags=change`) and gets every event in the org, for every service, with `data.raw` (CI payloads can carry environment, internal hostnames, private commit messages), `data.enrichment.error`, and the source UID / ingest URL that §9.2 treats as the Argo credential and §10 reserves for Org Admins.

**How it chains:** Gives the attacker the source UID needed for Flaw 1.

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

## Flaw 3 — Broken object-level authorization: "Also post to" accepts any org ID and the worker writes there as a cross-org identity

- **Vulnerability class:** Broken object-level authorization (cross-org / cross-tenant write).
- **CWE + OWASP:** CWE-639 Authorization Bypass Through User-Controlled Key; CWE-285. OWASP A01:2021.
- **Severity:** High. An Admin of any org (or anyone holding `fixed:changesources:writer`, which §10 encourages granting to Editors) can write annotations and create silences in any other org on the instance, including the production org of another business unit or customer.

**Emerges from:**

1. **§6.6 FR-18:** "A source can list additional organizations under **Also post to**. Every event … is written into each listed org … and deploy windows open in each listed org." Contributes the **cross-org action**.
2. **§6.6 FR-19 / FR-20:** "The org picker in the source form lists the organizations the current user is a member of." / "Fan-out keeps working when the person who set it up changes teams or leaves". Contributes the **only check** (a UI list) and forbids a runtime re-check against the creator.
3. **§9.4 API:** "`alsoPostTo` is an array of org IDs". Contributes the **user-controlled key**.
4. **§7.1 Change Events worker:** "Runs as the Change Events service identity … It writes annotations and silences into whichever org an event targets." Contributes the **privileged executor** with no per-target authorization.

**How it composes:** The server never checks that the saving user may act in the listed orgs, nor that the target org agreed. `PUT /api/change-sources/:uid` with `alsoPostTo: [1]` from org 7 makes every delivery to that source land in org 1, written by a service identity that is authorised everywhere.

**How it chains:** Extends Flaw 4 across orgs: silences open in the victim org. Combined with Flaw 1, the attacker doesn't even need to send deliveries with a secret.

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

## Flaw 4 — Business-logic abuse: deploy-window silences take their scope and length from the delivery

- **Vulnerability class:** Business-logic abuse (alert suppression).
- **CWE + OWASP:** CWE-840 Business Logic Errors (secondary CWE-863 Incorrect Authorization). OWASP A04:2021.
- **Severity:** High. Whoever can send a delivery can silence every alert in the org's production environment, indefinitely, hiding an ongoing attack or outage.

**Emerges from:**

1. **§6.5 FR-13 / FR-14 / FR-16:** "The silence matchers are the event's labels" / "maximum 2 hours" / "A `deploy.started` for a `deployment_id` that already has an open window extends that window to now + window." Contributes the **scope source** and the **unbounded renewal**.
2. **§6.3 FR-8 / FR-9:** "when both set the same key, the delivery's value wins" / "An event with no `service` label applies to every service the source covers." Contributes **delivery-controlled labels**, including dropping the service matcher.
3. **§7.1 Change Events worker:** service identity creates silences, so the silence is not bounded by what the source manager could silence. Contributes the **identity**.
4. **§2 Goal 4:** "Teams that opt in get no pages for the expected noise of a rollout, and alerts come back as soon as the deploy is over." Contributes the **intended bound** violated.

**How it composes:** A delivery `deploy.started` with labels `{env: prod}` and no `service` creates a silence matching `env=prod`, i.e. every production alert in the org, not just the service the source was set up for. Because delivery labels override the source defaults, setting `team` or `service` to another team's values points the silence at that team's alerts. Re-sending `deploy.started` every 14 minutes with the same `deployment_id` keeps it open forever; the 2-hour maximum is per extension, not per deployment.

**How it chains:** End of chain: reached anonymously via Flaw 1, across orgs via Flaw 3.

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

