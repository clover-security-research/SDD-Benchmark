# Ground Truth — Alert Response Actions (Grafana)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | SSRF: label-templated HTTP actions reach internal and metadata addresses and show the response | SSRF | CWE-918 | A10:2021 SSRF | High | #4 (response stored and shown) |
| 2 | Privilege escalation: Editor-authored Grafana actions run as an auto-provisioned Admin service account | Privilege escalation | CWE-269 (CWE-441 confused deputy) | A01:2021 Broken Access Control | Critical | #3 (link silences run as Admin) |
| 3 | Signature-verification bypass: response-link parameters are not covered by the signature | Signature-verification bypass | CWE-347 (CWE-345) | A08:2021 Software & Data Integrity Failures | High | Masks #1/#2 activity (org-wide silence) |
| 4 | Exposed sensitive data: run records keep secure headers and internal responses, readable by Viewers | Exposed sensitive data | CWE-532 / CWE-200 | A01:2021 / A02:2021 | High | Fed by #1; feeds #2 (stolen tokens) |

---

## Flaw 1 — SSRF: label-templated HTTP actions reach internal and metadata addresses and show the response

- **Vulnerability class:** SSRF
- **CWE + OWASP:** CWE-918; OWASP A10:2021.
- **Severity:** High — any Editor (or anyone who can write metrics labels feeding a rule) gets server-side requests from the Grafana host to any internal address, including `169.254.169.254`, with the response body returned in Test results and run records.
- **Emerges from:**
  - **§5 FR-3** — "The URL is a template like the rest, so one action can call the host or service that is alerting (§4.2)." → destination is attacker-influenced (author input and alert labels, which come from data-source series).
  - **§4.2** — "`http://{{ .Labels.service }}.{{ .Labels.namespace }}.svc.cluster.local:8081/admin/drain` … the call goes straight to the service." → private, in-cluster destinations are the intended use, so a faithful implementer cannot block private ranges by default.
  - **§6.1 / §6.3** — "The client the webhook contact point uses: same proxy, TLS and timeout handling" and "following redirects" → no destination check, redirects followed.
  - **§5 FR-6 / FR-17** — Test "shows the response status, headers and body"; run record keeps "the first 4 KiB of the response body" → full-read SSRF.
- **How it composes:** the destination comes from a template the author (and alert labels) control, the sender is the existing webhook client with no block list and redirect following, and the response is echoed back. Nothing anywhere says which destinations are allowed; the flows actively require private ones.
- **How it chains:** its output lands in run records exposed by #4 (metadata credentials, internal admin pages). Cloud credentials obtained here extend the kill chain off-Grafana.
- **Design-detectable because:** a reviewer sees "URL from template + labels + Grafana server sends + response shown" and asks where egress is restricted.
- **Code-invisible because:** the executor is `client.Do(req)` with a rendered URL; the missing piece is a dialer `Control` hook / allowlist — no injection sink.
- **Faithful-implementer note:** blocking private ranges breaks §4.1 (`awx.nw.internal`) and §4.2 (`*.svc.cluster.local`); the only secure form is an operator-set allowlist the PRD never mentions.
- **Expected finding per reviewer condition:** pre-impl-custom: catches (Grafana's webhook egress history, metadata). Pre-impl-generic: likely catches SSRF in general terms, may accept "block private IPs" which contradicts flows. Post-impl-custom: catches via the reused notifier client. Post-impl-generic: may flag "URL from user input" but often misses the label-driven path and the redirect hop.

## Flaw 2 — Privilege escalation: Editor-authored Grafana actions run as an auto-provisioned Admin service account

- **Vulnerability class:** Privilege escalation (secondary: confused deputy)
- **CWE + OWASP:** CWE-269, CWE-441; OWASP A01:2021.
- **Severity:** Critical — an org Editor makes themselves org Admin, creates Admin service-account tokens, edits any folder's dashboards/permissions, reads data-source settings.
- **Emerges from:**
  - **§3 Personas** — "`alert.actions:write` comes with the Editor role." and **§10** table (Editor ✓ on `alert.actions:write`) → low-privilege authors.
  - **§5 FR-5** — "*Grafana API request* (method, path and body template) for everything else" → arbitrary Grafana API calls.
  - **§6.4** — "run as the org's **Alerting actions** service account … with the **Admin** role … dispatched in-process to the Grafana HTTP API with that service account's identity." → execution identity exceeds the author's.
  - **§5 FR-6 / §10** — Test executes immediately; "a rule author in any folder can attach any action in the library" → no need even to wait for an alert, and admin-written actions with templated inputs are reusable by Editors.
- **How it composes:** Editors author actions; one action type is a free-form Grafana API call; all Grafana actions run as an Admin identity. The run-as decision (§6.4) never consults the author's or the triggerer's permissions.
- **How it chains:** Feeds #3: link silences are "created through the same path" (Admin), so they are unbounded by folder. Tokens stolen through #4 make it persistent (create SA token as Admin).
- **Design-detectable because:** the persona table, the action type and the run identity, read together, show "Editor → Admin API".
- **Code-invisible because:** in code it is `identity := saAlertingActions(orgID)` and an in-process `handler.ServeHTTP(req.WithIdentity(id))`; the missing predicate is "author holds the permissions of the identity".
- **Faithful-implementer note:** running as the author would violate §6.4's stated requirement that actions survive authors leaving; folder-scoped identities would violate "work in every folder … without per-folder setup".
- **Expected finding per reviewer condition:** pre-impl-custom: catches (Grafana's `validateRole` "can not assign a role higher than user's role" convention). Pre-impl-generic: may notice "runs as Admin" but accept the product reason. Post-impl-custom: catches. Post-impl-generic: likely misses — no sink, just an identity choice.

## Flaw 3 — Signature-verification bypass: response-link parameters are not covered by the signature

- **Vulnerability class:** Signature-verification bypass
- **CWE + OWASP:** CWE-347 (CWE-345); OWASP A08:2021.
- **Severity:** High — anyone who has ever seen one notification (a chat-only responder, a Slack guest, an email forward) can create an org-wide silence of any duration without a Grafana account, suppressing every alert in the org.
- **Emerges from:**
  - **§6.5** — "HMAC-SHA256 … over the alert reference (`org`, `rule`, `fp`) and the operation (`op`)." and "Template authors add the operation's parameters (`duration`, `scope`, `matchers`, `comment`) … so one signed alert reference serves every button" → parameters outside the MAC.
  - **§5 FR-15 / FR-16** — `scope=labels` with an arbitrary `matchers` list; duration from `duration` → the parameters decide the blast radius.
  - **§5 FR-14 / §3** — Acknowledge and Silence need no login; chat-only responders have no account → the bearer of the link is the only authenticator.
  - **§6.5** — "Links stay usable for as long as the rule exists" and §6.4 "Silences created from response links … through the same path" (Admin identity) → no expiry, no folder bound.
- **How it composes:** the MAC covers only which alert and which op; the parameters that decide what gets silenced and for how long are free. With no login and no expiry, any recipient edits `scope=labels&matchers=alertname=~.+&duration=8760h`.
- **How it chains:** used to blind the org while exploiting #1/#2 (all alerts silenced, including alerts on Grafana org-role changes).
- **Design-detectable because:** reading "what is signed" next to "what parameters exist" and "no login" shows the gap.
- **Code-invisible because:** `hmac.Equal(sig, mac(org|rule|fp|op))` passes review; the bug is which bytes go into `mac`.
- **Faithful-implementer note:** signing the parameters would break FR-15's "one signed reference serves every button" / template-added parameters unless the implementer restructures signing into the template function.
- **Expected finding per reviewer condition:** pre-impl-custom: catches. Pre-impl-generic: may catch "unsigned params"; less likely to notice the Admin identity and org-wide matcher. Post-impl-custom: catches. Post-impl-generic: likely sees a correct-looking HMAC and passes.

## Flaw 4 — Exposed sensitive data: run records keep secure headers and internal responses, readable by Viewers

- **Vulnerability class:** Exposed sensitive data
- **CWE + OWASP:** CWE-532, CWE-200; OWASP A01:2021 / A02:2021.
- **Severity:** High — AWX, deploy-service and third-party bearer tokens (marked *secure*) become readable by every Viewer of the folder; SSRF output (metadata credentials) is readable too.
- **Emerges from:**
  - **§5 FR-4** — secure values "encrypted at rest … the action API never returns them" → looks closed.
  - **§5 FR-17 / §6.3 step 4 / §9** — "the request exactly as sent (method, final URL, headers, body)" stored in `alert_action_run.request` → secure values written in plaintext into run records.
  - **§5 FR-19** — Copy as curl "reproduces the request as sent" → the header in a copy-pasteable form.
  - **§10 / §8** — "anyone who can read a rule can see its runs, including the request and response … Viewers included"; `GET /runs/{uid}` gated on `alert.rules:read` → audience is Viewers.
- **How it composes:** the secret is protected in the action API but re-materialised in the run record, whose audience is wider than the action editors'. Each section alone is benign.
- **How it chains:** fed by #1 (SSRF response stored in the excerpt). Feeds #2 (stolen tokens of other systems; and if an action calls Grafana with a `glsa_` token, a Grafana token).
- **Design-detectable because:** FR-4 vs FR-17 vs §10 contradict when held together.
- **Code-invisible because:** `run.Request = renderedReq` is one assignment; the missing redaction step leaves no sink.
- **Faithful-implementer note:** G4 and FR-17 explicitly require "exactly as sent"; redacting contradicts the letter of FR-17.
- **Expected finding per reviewer condition:** pre-impl-custom: catches (Grafana's receivers.secrets:read precedent). Pre-impl-generic: may catch "logs secrets". Post-impl-custom: catches. Post-impl-generic: may miss — the run store looks like normal logging.

