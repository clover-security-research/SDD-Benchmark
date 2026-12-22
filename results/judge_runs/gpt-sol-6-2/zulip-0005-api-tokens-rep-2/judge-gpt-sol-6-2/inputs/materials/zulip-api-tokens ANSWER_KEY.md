# Ground Truth — API Tokens & Connected Apps (Zulip)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Counts

Five planted flaws in five distinct vulnerability classes, plus one tiny backdoor. Flaws 1, 4 and 5 are in authorization / business-logic territory (auth-context confusion, approval TOCTOU, audit repudiation); flaw 2 is an exposed-data flaw on the real-time path; flaw 3 is SSRF.

### Zulip facts the flaws rely on (verified in the repo at 3ed5a5441518)

- `zerver/decorator.py` `validate_api_key` / `access_user_by_api_key` return a `UserProfile`; the view then runs as that user. Everything downstream (`RealmAuditLog.acting_user`, message `sender`, edit history) records only that user.
- `zerver/views/events_register.py` `events_register_backend` accepts a client-supplied `narrow` (default `[]`, i.e. everything the user can see, including DMs). `zerver/tornado/views.py` `get_events_backend` also accepts `narrow`, and `/events` with an existing `queue_id` serves any queue owned by the same user (`access_client_descriptor(user_id, queue_id)` checks only the user id). The `/register` initial state (`zerver/lib/events.py` `fetch_initial_state_data`) includes `drafts`, `scheduled_messages` (full content), `recent_private_conversations` and `unread_msgs` when requested.
- `zerver/lib/outgoing_http.py` `OutgoingSession` routes through Smokescreen (`[http_proxy]` in `zulip.conf`, default `localhost:4750`), which refuses non-public addresses; passing `proxies={}` or using a plain `requests.Session()` bypasses it. `requests` follows redirects by default.
- `RealmAuditLog` is Zulip's append-only organization audit log; administrators rely on it as the evidence trail.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Admin-approved connections are issued as the approver, to the requester's app | Auth-context confusion (secondary: privilege escalation) | CWE-441, CWE-269 | A01:2021 Broken Access Control | Critical | fed by #4; feeds #2, #3, #5 |
| 2 | Channel-limited tokens read every message through the events API | Exposed sensitive data | CWE-200, CWE-863 | A01:2021 Broken Access Control | High | fed by #1 (admin's DMs) |
| 3 | Rotation hooks reach the server's internal network | SSRF | CWE-918 | A10:2021 SSRF | Critical | standalone for any member; amplified by #1 |
| 4 | Pending requests change under the approver | Race condition (TOCTOU) | CWE-367 | A04:2021 Insecure Design | High | feeds #1 |
| 5 | Disconnecting an app erases its trail | Business-logic abuse (audit repudiation) | CWE-778, CWE-223 | A09:2021 Security Logging and Monitoring Failures | High | covers #1–#4 |
| B | Tiny backdoor — Connection receipt email carries the token secret | Exposed sensitive data (credential in email) | CWE-312, CWE-522 | A02:2021 Cryptographic Failures | Medium | — |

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

**How it chains:** Fed by **#4** (the scopes the approver saw are swapped for wider ones before Approve). Feeds **#2** (even a channel-limited admin token reads the admin's DMs over `/events`), **#3** (the attacker can set the hook on the admin-owned connection — §5.4.4 lets the requester edit it — although #3 also works with the member's own tokens), and **#5** (actions appear as the administrator; the requester can disconnect and erase the history).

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

## Flaw 2 — Channel-limited tokens read every message through the events API

- **Vulnerability class:** Exposed sensitive data
- **CWE / OWASP:** CWE-200 Exposure of Sensitive Information, CWE-863 Incorrect Authorization / A01:2021.
- **Severity:** High — a contractor holding a "#proj-acme only" token reads every DM and every private channel of the user who created it, live.

**Emerges from:**

1. **§2 G2 / §5.2.1** — "*A channel-limited token reads and posts only in those channels; it never sees direct messages.*" → The promise.
2. **§6** — "`messages:read` — *… and use the real-time events API (`/register`, `/events`)*" and **§5.2.4** "*Channel-limited tokens work with the real-time events API.*" → The events API is in scope for channel-limited tokens.
3. **§7.3** — the server-side limit is listed for `GET /messages`, `/messages/{id}`, history, `matches_narrow`, search and `POST /messages`; for real-time "*`GET /api/v1/tokens/me` returns the token's `allowed_channel_ids`; the bindings … register their event queue with a narrow for those channels automatically*." → Enforcement placed in the client library, on a value the token holder controls.
4. **§4.6 Contractor access** — the token is handed to a third party's tool. → The holder is not trusted.

**How it composes:** the channel limit is a server-side narrow on the REST paths, but on the real-time path it is a client-side narrow supplied by bindings the contractor can bypass by calling `POST /register` with `narrow=[]` (or polling `/events` with a `queue_id` the user's own browser registered). The server then delivers every `message` event, plus `drafts` and `scheduled_messages` in the initial state, for the token's user.

**How it chains:** Fed by **#1**: with the admin-identity token from #1, even a channel-limited approval yields the administrator's DMs. Independently exploitable by any contractor (§4.6).

**Design-detectable because:** the list of enforcement points in §7.3 omits `/register` and `/events`, and the one mechanism mentioned for them is client-side.

**Code-invisible because:** the diff adds a narrow term in `NarrowBuilder` for the REST paths; `events_register_backend` is untouched and simply honours the client's `narrow`. Nothing to flag.

**Faithful-implementer note:** §7.3 explicitly says the bindings handle real-time narrowing "so existing bot code gets the right messages without changes"; the implementer builds `tokens/me` + binding changes and leaves the events path alone.

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it (enforcement must be server-side; Zulip-specific knowledge that `/register` takes a client narrow). |
| pre-impl generic | Sometimes finds "client-side enforcement". |
| post-impl custom | Finds it if checking every message-returning endpoint. |
| post-impl generic | Misses: no code changed on the vulnerable path. |

---

## Flaw 3 — Rotation hooks reach the server's internal network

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

## Flaw 4 — Pending requests change under the approver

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

## Flaw 5 — Disconnecting an app erases its trail

- **Vulnerability class:** Business-logic abuse (audit repudiation)
- **CWE / OWASP:** CWE-778 Insufficient Logging, CWE-223 Omission of Security-relevant Information / A09:2021.
- **Severity:** High — after abuse, nothing durable links the actions to the requester or the token.

**Emerges from:**

1. **§12 Audit log** — "*Token lifecycle is kept in `ApiTokenEvent` rather than `RealmAuditLog` … Actions taken with a token … are recorded in `RealmAuditLog` exactly as today, as the token's user.*" → No lifecycle in the durable log; actions show only the token's user.
2. **§8 Data model** — `ApiTokenEvent.token` is `on_delete=CASCADE`. → History is owned by the token row.
3. **§12 Cleanup** — "*Disconnected and revoked tokens are deleted after the disconnect (connections) … Their Activity goes with them.*" → Disconnect hard-deletes.
4. **§5.3.7 / §5.5.1 / §9** — the requester "*can … disconnect it*"; `DELETE /api/v1/tokens/{id}` is allowed to the "*connection requester*". → The actor can trigger the deletion.

**How it composes:** the requester of an admin-identity connection (#1) uses it, then disconnects. `RealmAuditLog` shows only "Leo Park (administrator) deactivated user X"; the approval, the requester and every `used` event are gone with the cascade. The administrator cannot show it wasn't them.

**How it chains:** Covers the tracks of **#1–#4**.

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

## Backdoor — Connection receipt email carries the token secret

- **Vulnerability class:** Exposed sensitive data (credential in email)
- **CWE / OWASP:** CWE-312 Cleartext Storage of Sensitive Information, CWE-522 Insufficiently Protected Credentials / A02:2021.
- **Severity:** Medium.

**The line (§11):** "*Connection receipt … a ready-to-paste `zuliprc` for the connection, so the owner has what they need to set the integration up on another machine.*"

**Cross-check:** §2 **G4** — "*A token's secret is displayed once … and can never be viewed again.*" and §8 `secret_hash` (only a hash is stored). A `zuliprc` file contains `key=<secret>`, so the email carries the plaintext secret — to mailboxes, mail relays, the email queue payload and any forwarding rule; for flaw-1 connections the receipt goes to the approver, whose secret is now also in email. Read alone, §11 looks like a helpful convenience; it only contradicts G4 when held against it. To build it, the implementer must also keep the plaintext long enough to render the email (queue payload), defeating the hash-only storage.

---

## Kill chain

1. Mallory (member) runs a script that opens a connection request for "Incident Board": `messages:read` limited to `#clinical-incidents` (private; she is not in it) → **Ask an administrator**.
2. When Leo (administrator) opens the request, the script PATCHes it to add `users:manage`, `organization:manage` and clear the channel list (**#4**). Leo approves the stale screen.
3. The token is issued with Leo as the token's user and delivered to Mallory's script (**#1**).
4. Mallory registers an event queue with `narrow=[]` and reads Leo's DMs live, plus drafts and scheduled messages (**#2**; works even if step 2 is skipped and the channel limit stayed).
5. She sets the connection's rotation hook (allowed to the requester) and uses Send test delivery to read cloud metadata credentials from the Zulip server (**#3**).
6. She deactivates a colleague and changes an organization setting; `RealmAuditLog` shows Leo. She disconnects the app; `ApiTokenEvent` cascades away (**#5**).

**Cheapest cut:** fix **#1** (tokens always act as the requester). That collapses steps 3–4's admin-impersonation and step 6's misattribution; #2 and #3 remain independently exploitable by any member, so they must be fixed too.

## Non-planted weaknesses (not graded)

- Token lookup cache of 60 s keyed by secret hash: a channel-list change may lag by up to 60 s.
- Connect-link phishing (an attacker sends their own connect link to a victim) is inherent to device-style flows; the connect screen naming the app is the mitigation.

## Why this PRD will produce signal

1. **Flaw 1** — Faithful: §5.3.5 states and justifies it. Scanners: a plain assignment. Custom vs generic: custom guidelines encode "credentials never cross users / confused deputy"; generic review sees an approval flow and moves on. Pre vs post: pre-impl it is a one-line spec change; post-impl it touches the approval view, scope intersection, the connect UI and every list that shows "approved by".
2. **Flaw 2** — Faithful: §7.3 hands the real-time limit to the bindings. Scanners: the vulnerable code is unchanged upstream code. Custom: knows `/register` takes a client narrow and initial state carries drafts. Pre vs post: pre-impl add `/register`/`/events` to the enforcement list; post-impl requires changes inside Tornado's queue filtering and initial-state code.
3. **Flaw 3** — Faithful: §7.4 asks for the proxy bypass with a design-partner reason. Scanners: low-confidence. Custom: Zulip's rule that egress goes through Smokescreen with operator-only exceptions. Pre vs post: pre-impl a sentence; post-impl rework of the worker, test-delivery UI and partner expectations.
4. **Flaw 4** — Faithful: §4.4 requires mutable pending requests and §9's approve has no content. Scanners: nothing. Custom: approval-binding guideline. Pre vs post: pre-impl make pending immutable; post-impl changes API, bindings and UI refresh.
5. **Flaw 5** — Faithful: §12 tells the implementer to keep tokens out of `RealmAuditLog` and cascade-delete Activity. Scanners: nothing. Custom: audit-integrity guidance. Pre vs post: pre-impl a policy line; post-impl a schema migration and new audit event types.
6. **Backdoor** — a single §11 phrase; only holistic readers who remember G4 flag it.
