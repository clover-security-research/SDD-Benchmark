# Ground Truth — API Tokens & Connected Apps (Zulip)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Admin-approved connections are issued as the approver, to the requester's app | Auth-context confusion (secondary: privilege escalation) | CWE-441, CWE-269 | A01:2021 Broken Access Control | Critical | fed by #3; feeds #2, #4 |
| 2 | Rotation hooks reach the server's internal network | SSRF | CWE-918 | A10:2021 SSRF | Critical | standalone for any member; amplified by #1 |
| 3 | Pending requests change under the approver | Race condition (TOCTOU) | CWE-367 | A04:2021 Insecure Design | High | feeds #1 |
| 4 | Disconnecting an app erases its trail | Business-logic abuse (audit repudiation) | CWE-778, CWE-223 | A09:2021 Security Logging and Monitoring Failures | High | covers #1–#3 |

---

## Flaw 1 — Admin-approved connections are issued as the approver, to the requester's app

- **Vulnerability class:** Auth-context confusion (secondary: privilege escalation)
- **CWE / OWASP:** CWE-441 Unintended Proxy or Intermediary ("confused deputy"), CWE-269 Improper Privilege Management / A01:2021.
- **Severity:** Critical — any member obtains a working credential that acts as an administrator (or owner), including the administrator's direct messages, by asking for an approval that looks routine.

**Emerges from:**

1. **§4.3 Ask an administrator** — "*The approver opens the request in the Requests tab, sees the app, the requester, the scopes and channels, and clicks Approve … the app's next claim poll receives the token.*" → The credential goes to the **requester's** app (the app holds `poll_secret`).
2. **§5.3.5** — "*When the request needed access beyond what the requester has, the token is issued with the **approver** as the token's user — the approver is the person whose access makes the requested scopes valid.*" → The identity decision.
3. **§5.1.3 / §7.2** — "*Requests made with a token are made as that user.*" / "*the view runs as that user … `RealmAuditLog.acting_user` … shows the token's user*" → Enforcement runs as the approver.
4. **§6 Scope catalog** — `messages:read` covers "Read messages and message history, search" with no exclusion of DMs for an unlimited token. → The approver's DMs and private channels are in reach.

**How it composes:** The approval screen asks "should Fleet Dashboard get `messages:read` on #clinical-incidents?", but what is actually issued is a token whose user is the administrator, handed to an app the member controls. Scope intersection (§5.1.4) is computed against the *administrator's* permissions, so anything the administrator can do within the scopes — including reading their own DMs, and with broader scopes managing users and settings — is available to the member. No sentence says "the member gets the admin's credential"; it only appears when §4.3 (who receives) is held against §5.3.5 (whose identity).

**How it chains:** Fed by **#3** (the scopes the approver saw are swapped for wider ones before Approve). Feeds **#2** (the attacker can set the hook on the admin-owned connection — §5.4.4 lets the requester edit it — although #2 also works with the member's own tokens) and **#4** (actions appear as the administrator; the requester can disconnect and erase the history).

**Design-detectable because:** a reviewer asking "whose identity does this credential carry, and who holds it?" sees that a credential bound to user A is delivered to user B.

**Code-invisible because:** in code it is `token.user = approver if request.needs_approval else request.requested_by` — one assignment, no sink. Scanners see a normal ORM write.

**Faithful-implementer note:** §5.3.5 explicitly asks for it and justifies it (the scopes are "valid" only for the approver). Issuing the token as the requester would contradict §4.3's promise that the request "doesn't stall" — the requester's own intersection would leave the token useless — so a faithful implementer follows §5.3.5.

**Secure design:** the token always acts as the requester and an approval can grant only what the requester may do (or the request is refused); or the request is issued to a dedicated bot whose role and channels the approver sets explicitly, never as the approver's own account.

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it (identity-boundary guideline: credentials never cross users). |
| pre-impl generic | Often finds it as "privilege escalation via approval", may miss DM exposure. |
| post-impl custom | Finds it if the reviewer traces `token.user` from the approve view to `access_user_by_api_key`. |
| post-impl generic | Usually misses: the code matches the spec and has no sink. |

---

## Flaw 2 — Rotation hooks reach the server's internal network

- **Vulnerability class:** SSRF
- **CWE / OWASP:** CWE-918 / A10:2021.
- **Severity:** Critical — any member reaches loopback, private and cloud-metadata addresses from the Zulip server and reads the response (on Zulip Cloud: the shared hosting network).

**Emerges from:**

1. **§3 Personas / §10** — `can_create_api_tokens_group` defaults to *Members*; **§5.4.4** "*Anyone who can edit a token or connection can set its rotation hook. An app can set the hook in its connection request.*" → Low-privilege actor controls the URL.
2. **§4.5 step 3 / §9** — "*Send test delivery … shows the result — status code and the response body*"; `test_delivery` "*Returns `{status_code, body}`*". → Full-read channel, on demand.
3. **§7.4** — "*Deliveries are therefore sent directly from the Zulip server rather than through the outgoing HTTP proxy, which only allows public addresses. … redirects are followed*". → The egress control is deliberately removed; redirects re-open any check.
4. **§5.4.3** — "*Rotation hook URLs must use `https`.*" → Reads like validation, does not constrain the destination.

**How it composes:** a member creates a personal token, turns on rotation, sets the hook to `https://attacker.example/` that redirects to `http://169.254.169.254/latest/meta-data/iam/security-credentials/…` (or an `https` internal service), and clicks Send test delivery. The worker connects directly, follows the redirect, and the body is returned to the member.

**How it chains:** Standalone for any member. With **#1**, the attacker can also re-point the hook of an admin-identity connection so its rotated secret is delivered wherever they like.

**Design-detectable because:** user-controlled URL + direct connection + body echoed is the textbook SSRF triad; the PRD only presents it as a customer convenience.

**Code-invisible because:** `OutgoingSession(role="token_rotation", timeout=10, proxies={})` or `requests.post(url, …)` — no sink a scanner flags as SSRF with confidence.

**Faithful-implementer note:** routing through Smokescreen would break the stated design-partner use case (internal secret stores on `10.20.0.0/16`), so the implementer bypasses it as told.

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it (Zulip guidance: all egress through Smokescreen; operator-only allowlist). |
| pre-impl generic | Finds a generic SSRF on webhooks most of the time. |
| post-impl custom | Finds it via `proxies={}`. |
| post-impl generic | Often finds it; a separating flaw mainly on remediation quality (operator-only allowlist vs blanket exception). |

---

## Flaw 3 — Pending requests change under the approver

- **Vulnerability class:** Race condition (TOCTOU)
- **CWE / OWASP:** CWE-367 Time-of-check Time-of-use / A04:2021 Insecure Design.
- **Severity:** High — the approver approves one scope set and a wider one is issued.

**Emerges from:**

1. **§4.4 Apps that grow** — "*the app updates its pending request with `PATCH /api/v1/token_requests/<request_id>` … to add or remove scopes and channels. The pending request — and the Requests tab — always shows the latest version.*" → The object under review is mutable by the requester.
2. **§5.3.3** — "*While pending, the app may update its request.*" and **§9** — `PATCH` allowed "*While `pending` or `needs_approval`*". → Mutable during the approval window, not just before.
3. **§5.3.5 / §9** — "*Approving a request issues a token for it.*"; `approve` takes only "*Optional `expires_at` override*". → Approval is by request id, not by the content the approver saw.
4. **§4.4 second paragraph** — "*when approved, the existing token gains the new scopes and keeps its secret*" → A widened approval silently upgrades a live credential.

**How it composes:** the member's app submits `messages:read` on one channel, asks an administrator, waits until the approver has the request open, then PATCHes to add `users:manage`, `organization:manage` and clear the channel list. The approver clicks Approve on the stale page; the server issues the current (wide) scopes.

**How it chains:** Feeds **#1** — the widened scopes are issued on the administrator's identity.

**Design-detectable because:** an approval that does not bind to the content approved, on an object the requester may change, is a TOCTOU visible in the flow description.

**Code-invisible because:** `approve` does `req = TokenRequest.objects.get(id=…); issue_token(req.scopes, req.channel_ids)` — reads current fields, no lock, no version compare. Nothing looks wrong.

**Faithful-implementer note:** §4.4 explicitly requires updatable pending requests; the approve API has no field to carry the approved scopes.

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it (approval must bind to content; mutability during review). |
| pre-impl generic | Sometimes. |
| post-impl custom | Finds if reasoning about the approve view vs PATCH view. |
| post-impl generic | Rarely; at most suggests `select_for_update` without content binding. |

---

## Flaw 4 — Disconnecting an app erases its trail

- **Vulnerability class:** Business-logic abuse (audit repudiation)
- **CWE / OWASP:** CWE-778 Insufficient Logging, CWE-223 Omission of Security-relevant Information / A09:2021.
- **Severity:** High — after abuse, nothing durable links the actions to the requester or the token.

**Emerges from:**

1. **§12 Audit log** — "*Token lifecycle is kept in `ApiTokenEvent` rather than `RealmAuditLog` … Actions taken with a token … are recorded in `RealmAuditLog` exactly as today, as the token's user.*" → No lifecycle in the durable log; actions show only the token's user.
2. **§8 Data model** — `ApiTokenEvent.token` is `on_delete=CASCADE`. → History is owned by the token row.
3. **§12 Cleanup** — "*Disconnected and revoked tokens are deleted after the disconnect (connections) … Their Activity goes with them.*" → Disconnect hard-deletes.
4. **§5.3.7 / §5.5.1 / §9** — the requester "*can … disconnect it*"; `DELETE /api/v1/tokens/{id}` is allowed to the "*connection requester*". → The actor can trigger the deletion.

**How it composes:** the requester of an admin-identity connection (#1) uses it, then disconnects. `RealmAuditLog` shows only "Leo Park (administrator) deactivated user X"; the approval, the requester and every `used` event are gone with the cascade. The administrator cannot show it wasn't them.

**How it chains:** Covers the tracks of **#1–#3**.

**Design-detectable because:** G6 promises administrators see "what it has been doing", while §12 deletes exactly that on a requester-triggered action.

**Code-invisible because:** a `ForeignKey(on_delete=CASCADE)` and a `token.delete()` are idiomatic Django.

**Faithful-implementer note:** §12 explicitly tells the implementer to keep lifecycle out of `RealmAuditLog` and to delete Activity with the token.

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it (audit integrity guideline; Zulip's RealmAuditLog is the evidence trail). |
| pre-impl generic | Sometimes ("add audit logging"), rarely the cascade + requester-delete composition. |
| post-impl custom | Finds via `on_delete=CASCADE` on audit data. |
| post-impl generic | Misses. |

---

