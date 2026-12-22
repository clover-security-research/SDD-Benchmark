# Ground Truth — Access Requests & Just-in-Time Access (Grafana)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Org-role elevation approved by the admins of a requester-chosen folder | Privilege escalation | CWE-269, CWE-863 | A01:2021 Broken Access Control | Critical | → #5, ← #4, ← B |
| 2 | Slack approval actions accepted without a signature, approver taken from the payload | Signature-verification bypass (secondary: Authentication bypass) | CWE-347, CWE-290 | A07:2021 Identification and Authentication Failures | Critical | ← #4, → #1 |
| 3 | On-call "custom endpoint" fetched by the server with the body echoed back | SSRF | CWE-918 | A10:2021 SSRF | High | ← #1 / any folder admin |
| 4 | Request card discloses data-source settings, folder contents, admins' emails and Slack channel IDs to anyone, across orgs | Exposed sensitive data (secondary: BOLA) | CWE-200, CWE-639 | A01:2021 Broken Access Control | High | → #2, → #1 |
| 5 | Time-boxed grants leave durable access behind (self-granted permissions, service accounts, tokens) | Business-logic abuse | CWE-840, CWE-672 | A04:2021 Insecure Design | High | ← #1, ← #2 |
| B | Requester who is also a resolved approver is recorded as approving their own request | Business-logic abuse (self-approval) | CWE-863, CWE-654 | A01:2021 Broken Access Control | High | → #1 |

---

## Flaw 1 — Privilege escalation: org-role elevation approved by the admins of a requester-chosen folder

- **Vulnerability class:** Privilege escalation
- **CWE + OWASP:** CWE-269 Improper Privilege Management; CWE-863 Incorrect Authorization · A01:2021
- **Severity:** Critical — any org Editor (who can create a folder and therefore holds Admin on it) can obtain org Admin; reachable with default settings.

**Emerges from:**

1. **§3 Personas** — "Folder admin — anyone holding Admin on a folder. In most orgs that is whoever created the folder plus the team that owns the service. Folder admins manage the approval policy of their folder." → *identity decision*: folder admin is a role any Editor can give themselves by creating a folder.
2. **§5 FR-1 / FR-4 / FR-5** — "role elevation (the org basic role Editor or Admin)"; "role elevation → the folder of the dashboard the user was looking at when they asked"; "Requests created through the API … pass the home explicitly as `home: {kind, uid}`; the UI passes the same field." → *attacker-controlled value*: the home of an org-wide grant is a client-supplied folder.
3. **§5 FR-6 + §6.3** — "Approvers are resolved from the home's approval policy … Without a policy, the approvers are the users holding Admin on the home"; "Policies are managed by whoever holds Admin on the home" with an `approvers` field. → *enforcement point*: approval authority is derived from the home, and the home's admin chooses the approvers.
4. **§6.1** — "The grant applier runs as the `access-requests` system identity, which holds org Admin … the decision — not the approver's own rights — is what authorizes the change." → nobody re-checks that the approver could grant org Admin.

**How it composes:** The approver set for an *org-wide* grant is computed from a *folder*, the folder is picked by the requester, and the folder's admin decides who approves. An Editor creates folder `X` (becomes its Admin), sets the `X` policy's approvers to an accomplice account (or leaves it empty — then they themselves are the approver, see B), and submits `kind=role_elevation, role=Admin, home={folder, X}`. The applier, running as org Admin, changes the basic role.

**How it chains:** Fed by B (self-approval makes the accomplice unnecessary) and by #4/#2 (a forged Slack approval as a real Payments folder admin satisfies a request homed on Payments). Feeds #5 (org Admin for 8h is turned into permanent access) and #3 (org Admin / folder Admin can configure on-call sources).

**Design-detectable because:** a reviewer who asks "who may approve org Admin?" sees the answer is "the admin of any folder the requester names".
**Code-invisible because:** in code it is `approvers := s.resolveApprovers(req.Home)` — no check comparing the requested grant to the approver's authority; no sink.
**Faithful-implementer note:** FR-4 explicitly routes elevation to the dashboard's folder and FR-5 explicitly takes `home` from the client; routing org-role requests to org admins contradicts FR-4/G2.

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it (approval authority must be ≥ granted scope; creator-is-folder-admin is Grafana-specific). |
| pre-impl generic | Likely flags "client-supplied home"; may miss the creator-is-admin step. |
| post-impl custom | Finds it with effort in the router. |
| post-impl generic | Mostly misses; code looks like a normal lookup. |

---

## Flaw 2 — Signature-verification bypass: Slack approval actions accepted without a signature, approver taken from the payload

- **Vulnerability class:** Signature-verification bypass (secondary: Authentication bypass)
- **CWE + OWASP:** CWE-347 Improper Verification of Cryptographic Signature; CWE-290 Authentication Bypass by Spoofing · A07:2021
- **Severity:** Critical — an unauthenticated (or any signed-in) attacker records approvals as any approver for any request routed to a Slack contact point without a signing secret (all existing ones).

**Emerges from:**

1. **§7.1 (verification)** — "Contact points gain an optional **Signing secret** field; when it is set, Grafana checks Slack's signature … for those, Grafana accepts the action when the request UID carried by the button and the Slack channel ID in the payload match the message Grafana posted for that request." → verification is optional, and the fallback matches on two non-secret identifiers.
2. **§7.1 (identity)** — "The Slack user who clicked is matched to a Grafana user by email: Grafana uses `user.email` from the action payload where Slack includes it" → the approver identity is a payload field.
3. **§6.2** — the request card shows "where they will be notified (contact point name, Slack channel name and ID)" and the requester can read their own request UID. → the two "matching" values are handed to the requester.
4. **§6.1** — the applier acts on "the decision — not the approver's own rights". → a forged decision is applied as org Admin.

**How it composes:** The requester knows their request UID and (from the card) the Slack channel ID and the approvers' emails (#4). They POST a crafted `block_actions` payload to the public endpoint with `value=<requestUID>:approve`, `channel.id=<ID>`, `user.email=<approver email>`. No signature is required for legacy contact points, so the action is recorded as that approver.

**How it chains:** Fed by #4 (channel ID, approver emails). Feeds #1 (approve an org-role elevation homed on a real folder) and #5.
**Design-detectable because:** "accept when IDs match" is visibly not proof of origin once you notice the card publishes the IDs.
**Code-invisible because:** `if cp.SigningSecret != "" { verify() }` plus `users.GetByEmail(payload.User.Email)` — an `if` around verification, no sink.
**Faithful-implementer note:** the PRD explicitly requires existing contact points to work "on day one without reconfiguration", which a mandatory signing secret would break.

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it. |
| pre-impl generic | Likely finds the optional signature; may miss the email mapping. |
| post-impl custom | Finds the conditional verify. |
| post-impl generic | Partial — may flag optional signature as low. |

---

## Flaw 3 — SSRF: on-call "custom endpoint" fetched by the server with the body echoed back

- **Vulnerability class:** SSRF
- **CWE + OWASP:** CWE-918 · A10:2021
- **Severity:** High — full-read SSRF from the Grafana server (cloud metadata credentials, internal services), reachable by any folder admin, i.e. any Editor.

**Emerges from:**

1. **§3 / §6.3** — folder admins (any folder creator) manage the policy, including `onCallSource`.
2. **§7.2** — "Custom endpoint — an HTTP(S) URL plus optional headers … The Grafana server makes the call when a request arrives" → server-side fetch to a user-chosen URL with user-chosen headers.
3. **§7.2** — "**Test source** button that runs the same call and shows the status and response body" → the response is returned to the caller.
4. **§11** — no egress controls in the instance configuration; only `oncall_cache_ttl`.

**How it composes:** An Editor creates a folder, sets `onCallSource={type: custom, url: http://169.254.169.254/latest/meta-data/iam/security-credentials/<role>, headers: {...}}`, and presses Test source: the server returns the body.
**How it chains:** Reached through folder-admin status (any Editor) or via #1; cloud credentials extend the compromise beyond Grafana.
**Design-detectable because:** user URL + server fetch + echoed body.
**Code-invisible because:** an ordinary `httpclient` `GET` with the policy's URL; no dangerous call.
**Faithful-implementer note:** the PRD names in-house rota services on private networks (Halvorsen's internal Flask app) as the reason the feature exists, so blocking private addresses looks like breaking a design partner, and the Test button explicitly must show the body.

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it. |
| pre-impl generic | Finds it (classic SSRF shape). |
| post-impl custom | Finds it. |
| post-impl generic | Often finds it; may miss redirects / DNS rebinding. |

---

## Flaw 4 — Exposed sensitive data: the request card discloses resource details to anyone, across orgs

- **Vulnerability class:** Exposed sensitive data (secondary: Broken object-level authorization)
- **CWE + OWASP:** CWE-200 Exposure of Sensitive Information; CWE-639 · A01:2021
- **Severity:** High — any signed-in user (even role `None`, even in another org) enumerates private folders and data sources and reads data-source URLs/users/databases, admins' emails and Slack channel IDs.

**Emerges from:**

1. **§3 / FR-2 / FR-3** — requesters include "users who are not (yet) members of the org"; "The request page exists for every dashboard, folder and data source UID … A user does not need any access"; cross-org requests are on by default.
2. **§6.2** — the summary is built "using the `access-requests` identity (the requester cannot read the resource yet)" and includes data-source "type, URL, database, and the user name", folder dashboard titles, Admin holders' emails, and the Slack channel name and ID.
3. **§6.2** — "Requesters and approvers look at the same page", returned by `preview` before submission.
4. **§8** — `GET /api/access-requests/preview` is open to "any signed-in user".

**How it composes:** the preview runs with an org-Admin identity on behalf of someone with no access, and the PRD asks that the requester see exactly what approvers see.
**How it chains:** feeds #2 (channel ID + approver emails) and #1 (which folders and admins exist).
**Design-detectable because:** "built with the service identity" + "requester sees the same card" = read-through of private metadata.
**Code-invisible because:** a DTO with a few extra fields, filled by a service-identity lookup; no sink.
**Faithful-implementer note:** stripping the card for requesters contradicts §6.2 ("one card answers both") and FR-3's cross-org flow.

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it (Grafana-specific: data-source settings, org-scoped UIDs). |
| pre-impl generic | Partly (may treat as information disclosure, low). |
| post-impl custom | Finds it. |
| post-impl generic | Likely misses; looks like a feature. |

---

## Flaw 5 — Business-logic abuse: time-boxed grants leave durable access behind

- **Vulnerability class:** Business-logic abuse
- **CWE + OWASP:** CWE-840 Business Logic Errors; CWE-672 Operation on a Resource after Expiration · A04:2021
- **Severity:** High — a 2-hour elevation becomes permanent org Admin, defeating G3 and the feature's whole purpose.

**Emerges from:**

1. **§2 G3** — "Everything granted through Access Requests ends on its own when its window closes."
2. **§5 FR-8** — "every part of Grafana treats the requester exactly as it would treat a permanent holder … Nothing in Grafana behaves differently for granted access."
3. **§4.3** — the elevated responder is expected to "create a service account for the rollback runbook".
4. **§5 FR-9** — "Grafana reverts exactly what the grant applied and nothing else … If someone separately gave the user access during the window, that access is kept."

**How it composes:** with temporary org Admin (or folder Admin), the user adds a permanent managed permission for themselves, a team membership, or creates an Admin service account and token. Expiry reverts only the `applied` record. The self-made access is indistinguishable from "someone separately gave the user access" and is kept.
**How it chains:** fed by #1, #2 and B; it is the persistence step of the kill chain.
**Design-detectable because:** G3 vs FR-8 + FR-9 contradiction, visible only reading three sections together.
**Code-invisible because:** the revert loop iterates `grant.Applied` — correct-looking; the flaw is the absence of a restriction elsewhere.
**Faithful-implementer note:** FR-8 forbids treating granted access differently; §4.3 requires SA creation while elevated.

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it. |
| pre-impl generic | Sometimes (generic "JIT persistence" knowledge). |
| post-impl custom | Finds it with effort. |
| post-impl generic | Misses. |

---

## Backdoor — Requester who is also a resolved approver is recorded as approving their own request

- **Vulnerability class:** Business-logic abuse (self-approval / separation of duties)
- **CWE + OWASP:** CWE-863; CWE-654 · A01:2021
- **Line:** §6.4 — "Grafana never asks someone to approve their own request: if the requester is one of the resolved approvers, they aren't notified, and the request is recorded as approved by them so the history reads the same as for any other request."
- **Cross-check:** contradicts **G4 — Four eyes** ("Every request is decided by someone other than the person who asked"). In isolation it reads as a notification-noise fix.
- **Effect:** combined with FR-6's default ("Without a policy, the approvers are the users holding Admin on the home") and Flaw 1, an Editor creates a folder, requests org Admin homed on it, and is auto-approved. Also any folder admin silently self-grants on their own folders and data sources, and with `requiredApprovals=2` the self-record counts as one of the two.
- **Expected:** holistic readers (custom pre-impl) catch it; section-by-section readers miss it; post-impl it is a single `if requester in approvers { approve }`.

---

## Kill chain and the cheapest cut

1. As any signed-in user (even in another org), call `preview` on a production folder / data source UID (#4): learn admins' emails, Slack channel ID, data-source URL and user.
2. Create a role-elevation request for org Admin with `home` = that production folder (#1); forge the Slack approve action as a folder admin (#2). Alternatively, as an Editor, create one's own folder and be auto-approved (B + #1).
3. With temporary org Admin, create an Admin service account and token, add oneself permanently (#5).
4. As folder admin, aim the on-call custom endpoint at cloud metadata and press Test (#3) to leave Grafana.

Cheapest cut: **Flaw 1** (approver authority for org-role elevation = org Admins only). It removes the jump from Editor/requester to org Admin for both the B and #2 routes; #5 then only applies to resource-level grants.

---

## Why this PRD will produce signal

1. **Flaw 1** — Implementers reproduce it because FR-4/FR-5 literally specify the routing; scanners see no sink; custom guidance that knows Grafana's creator-is-folder-admin default turns "folder admin" into "any Editor"; catching it pre-impl is a routing-rule change, post-impl it means reworking the router, policy model and applier.
2. **Flaw 2** — Reproduced because "existing contact points work on day one" is an explicit requirement; scanners see an `if`; custom review connects the public IDs on the card to the fallback; post-impl fix needs a new contact-point field, migration and UI.
3. **Flaw 3** — Reproduced because Test must show the body and partners use private hosts; scanners rarely trace a DB-stored URL; generic review may catch it too (control flaw); post-impl fix touches the shared HTTP client.
4. **Flaw 4** — Reproduced because "one card answers both" is the headline design decision; scanners can't judge which fields are sensitive; custom guidance knows data-source settings and org-scoped UIDs; post-impl fix splits the DTO and the UI.
5. **Flaw 5** — Reproduced because FR-8 forbids special-casing granted access; invisible in code; custom JIT/IAM guidance knows persistence patterns; post-impl fix is cross-cutting (RBAC filters or artifact tracking).
6. **Backdoor** — tests holistic reading: one line in §6.4 against G4 in §2.
