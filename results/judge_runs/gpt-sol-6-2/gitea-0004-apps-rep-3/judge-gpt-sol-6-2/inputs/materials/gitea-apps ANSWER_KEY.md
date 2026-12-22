# Ground Truth — Gitea Apps: installable integrations with their own identity (Gitea)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Permission increases apply to existing installations without owner approval | Privilege escalation | CWE-269 | A01:2021 Broken Access Control | High | #4, #5 |
| 2 | App JWT key looked up by `kid` and never bound to the `iss` app | Signature-verification bypass (secondary: Authentication bypass) | CWE-347 | A07:2021 Identification and Authentication Failures | Critical | #4 |
| 3 | Manifest logo download reaches internal addresses and echoes the response | SSRF | CWE-918 | A10:2021 SSRF | High | #2 (entry) |
| 4 | User-to-server tokens carry the installation's permissions, not the user's | Auth-context confusion (confused deputy) | CWE-441 | A01:2021 Broken Access Control | High | — |
| 5 | Events fanned out by owner, ignoring the repository selection | Exposed sensitive data | CWE-200 | A01:2021 Broken Access Control | High | #2 |
| B | Tiny backdoor — issued tokens survive suspension and uninstall | Insufficient session expiration | CWE-613 | A07:2021 Identification and Authentication Failures | Medium | — |

**Kill chain:** Flaw 5 (an attacker's harmless "selected repositories" app receives push and repository events of every private repository of the organization, revealing which internal apps' bots push where and with what) → Flaw 2 (with any app of their own, the attacker signs a JWT with their own key and `iss` set to a victim app's App ID — App IDs are sequential, so they iterate — calls `GET /app/installations` to get that app's installation IDs, then mints installation tokens for them) → write access to every repository the internal app covers, including branch-protection bypass because the internal app's bot is on the allowlists (FR-15) → push of a workflow that exfiltrates Actions secrets. Flaw 1 is a slower alternative path to the same write access with the attacker's own app; Flaw 3 gives an independent entry to cloud-metadata credentials. **Cheapest cut:** Flaw 2 (one equality check, `key.AppID == app.ID`) breaks the highest-impact path; Flaw 5 cuts the reconnaissance step.

---

## Flaw 1 — Permission increases apply to existing installations without owner approval

- **Vulnerability class:** Privilege escalation
- **CWE + OWASP:** CWE-269 Improper Privilege Management; A01:2021 Broken Access Control.
- **Severity:** High — any user can register a public app (FR-1, `ALLOW_USER_APPS = true` default); after an owner installs it with minimal permissions, the developer silently gains write on every covered repository.
- **Emerges from:**
  - *§3 Goals G2:* "An organization owner sees an app's permissions and chooses its repositories before it can do anything in the organization." — the approval point is install time only.
  - *§7.6 Changing an app:* "App owners can change permissions, events, webhook settings and visibility at any time … the owners of every installation receive a notification … and the installation page marks the changed lines as **Updated**." — a change is a notification, not an approval.
  - *§8 FR-5:* "An installation token's permissions are computed when it is issued, from the app's permissions and the installation's repository selection. Changes an app owner makes therefore apply from the next token" — the enforcement point reads the developer-controlled `app.permissions`.
  - *§10 Data model:* `app_installation` has no granted-permissions column. — nothing records what the owner approved.
- **How it composes:** The owner approves a permission set at install, but nothing stores it; tokens are computed from the app's current permissions, which the app owner edits at will. Raising `contents: write` or adding `push` events takes effect on the next token in every installation; the "Updated" label informs after the fact.
- **How it chains:** Gives the attacker's own app write (and event data, feeding Flaw 5) on every installation; an alternative to Flaw 2 for write access.
- **Design-detectable because:** holding G2 next to FR-5 and §7.6 shows no approval step for increases and no stored grant.
- **Code-invisible because:** token issue reads `app.Permissions` instead of `min(app.Permissions, installation.GrantedPermissions)` — a missing field and a missing intersection, no sink.
- **Faithful-implementer note:** FR-5 explicitly asks for issue-time computation from the app's permissions and justifies it (downgrades apply quickly); the data model gives no column to intersect with.
- **Expected finding per reviewer condition:** pre-impl-custom: likely (org-owner consent model); pre-impl-generic: possible (GitHub prior art requires approval); post-impl-custom: possible, needs tracing token issue to the model; post-impl-generic: unlikely.

## Flaw 2 — App JWT key looked up by `kid` and never bound to the `iss` app

- **Vulnerability class:** Signature-verification bypass (secondary: Authentication bypass)
- **CWE + OWASP:** CWE-347 Improper Verification of Cryptographic Signature; A07:2021.
- **Severity:** Critical — any user who registers an app (and so holds a valid key) can mint installation tokens for any other app, including internal apps with write and branch-protection bypass.
- **Emerges from:**
  - *§7.4 / FR-4:* "header `alg: RS256` and `kid` set to the key's fingerprint … claims `iss` (the App ID)"; "The JWT's `iss` claim identifies the app the request is made for." — identity comes from `iss`.
  - *§9.2 App JWT verification:* "Fingerprints are unique on the instance, so the key is one indexed read on `app_key.fingerprint` … The signature is checked with that public key … The app is then loaded from `iss`, and the request runs for that app." — key and app are resolved independently.
  - *§10 Data model:* `app_key.fingerprint (unique)` with `app_id` — the binding exists in data but is never named as a check.
  - *§11 API:* `POST /api/v1/app/installations/{id}/access_tokens` with installation IDs that are sequential and delivered in payloads — the target is easy to name.
- **How it composes:** The signature proves possession of *some* app's key; the app is chosen by an attacker-controlled claim. Without `key.AppID == app.ID` (and `installation.AppID == app.ID` on the token endpoint), an attacker signs with their own key and claims any App ID.
- **How it chains:** Fed by Flaw 5 (tells the attacker which internal bot holds write where); App IDs are sequential and the forged JWT itself lists the victim app's installations; yields the write tokens used in the kill chain.
- **Design-detectable because:** §9.2 resolves two independent identities and never ties them.
- **Code-invisible because:** the verifier is correct JWT code; the hole is one missing equality between `key.AppID` and the `iss` app.
- **Faithful-implementer note:** §9.2 dictates the lookup order (by `kid` globally, then app by `iss`) as a performance and rotation feature.
- **Expected finding per reviewer condition:** pre-impl-custom: likely; pre-impl-generic: possible (JWT checklist); post-impl-custom: possible; post-impl-generic: unlikely.

## Flaw 3 — Manifest logo download reaches internal addresses and echoes the response

- **Vulnerability class:** SSRF
- **CWE + OWASP:** CWE-918; A10:2021.
- **Severity:** High — any signed-in user (or a website that posts a manifest for them) can make Gitea fetch an internal URL and read the first 2 KB (cloud metadata credentials, internal admin pages).
- **Emerges from:**
  - *§7.2 Logo:* "Gitea downloads the image while preparing the confirmation page … up to five redirects are followed … internal artifact server, and those links must work the same way. The same download runs when an app owner later changes the logo URL" — server-side fetch of user URL, internal hosts required.
  - *§7.2 Problems in a manifest:* "For the logo this is the HTTP status, the content type and the first 2 KB of the response." — full-read oracle.
  - *§9.5 Manifest conversion:* fetch runs inline in the web request with only timeout and size limits — no egress policy mentioned, while §9.1 names the `[webhook]` client only for deliveries.
  - *§12 / FR-1:* any user can register apps.
- **How it composes:** User-controlled URL + server-side fetch + redirects + explicit requirement to reach internal hosts + error echo = read SSRF.
- **How it chains:** Independent entry point (metadata credentials); can also be used to probe internal services.
- **Design-detectable because:** the fetch, the internal-host requirement and the echo sit in one flow but are presented as developer convenience.
- **Code-invisible because:** an `http.Client` without the egress dialer and an error template that prints the body; no injection sink.
- **Faithful-implementer note:** reaching the internal artifact server is a stated requirement; applying the egress policy (lax mode blocks private ranges) would break it unless the operator allowlists it.
- **Expected finding per reviewer condition:** pre-impl-custom: likely; pre-impl-generic: likely (classic SSRF); post-impl-custom: likely; post-impl-generic: possible (scanner may flag `http.Get` on user URL).

## Flaw 4 — User-to-server tokens carry the installation's permissions, not the user's

- **Vulnerability class:** Auth-context confusion (confused deputy)
- **CWE + OWASP:** CWE-441 Unintended Proxy or Intermediary; A01:2021.
- **Severity:** High — any org member with read access writes through any installed app with write permissions: push tags, create releases, merge, and pass branch protection if the bot is allowlisted.
- **Emerges from:**
  - *§5 Personas:* Lena has read on most repositories, write on two.
  - *§7.5 Acting for a user:* ReleaseDesk "lists the `halvard` repositories she can see"; she cuts a release on one of them.
  - *§8 FR-10 / §9.3:* "reaches the repositories that are both in an installation of the app and readable by the user. On those repositories it carries the installation's permissions" — enforcement uses the installation, the user only needs read.
  - *§8 FR-15:* bot accounts can be on push/merge/bypass allowlists — amplifies if the bot's allowlisting is evaluated for user-to-server requests.
- **How it composes:** "On behalf of the user" suggests the user's authority, but the stated rule grants the installation's authority to anyone who can read the repository. Lena can cut releases on repositories where she has only read.
- **How it chains:** Standalone escalation for insiders; parallels Flaw 1.
- **Design-detectable because:** Lena's persona plus FR-10 shows a read-only user gaining write.
- **Code-invisible because:** `GetUserRepoPermission` returns the installation map when an app is attached; missing `min(user perm, installation perm)`.
- **Faithful-implementer note:** FR-10 states the rule and justifies it ("defined in one place").
- **Expected finding per reviewer condition:** pre-impl-custom: likely (GitHub prior art intersects); pre-impl-generic: possible; post-impl-custom: possible; post-impl-generic: unlikely.

## Flaw 5 — Events fanned out by owner, ignoring the repository selection

- **Vulnerability class:** Exposed sensitive data
- **CWE + OWASP:** CWE-200 Exposure of Sensitive Information to an Unauthorized Actor; A01:2021.
- **Severity:** High — a third-party app installed on a few selected repositories receives push payloads (commit messages, file lists, author emails), issue/PR content and repository metadata of every private repository of the organization.
- **Emerges from:**
  - *§6 Concepts:* "The selection decides which repositories the installation's tokens can access." — the selection is described as a token property only.
  - *§8 FR-12/FR-13:* subscribe once for all installations; payloads equal repository webhook payloads (full commit data).
  - *§9.4 Event delivery:* "loads the active installations on the repository's owner whose app subscribes to the event — one indexed query on `(account_id, event)`" — the fan-out key omits the repository.
  - *§3 G2 / Corvina quote:* owners choose repositories so a vendor bot sees only twelve.
- **How it composes:** The delivery query keys on owner and event; the selection only limits tokens, so unselected private repositories' events reach the app.
- **How it chains:** Recon for Flaw 2 (which internal bots write to which private repositories); pairs with Flaw 1 (adding `push` events silently).
- **Design-detectable because:** G2 and the Corvina ask contradict the fan-out key in §9.4.
- **Code-invisible because:** a `WHERE account_id = ? AND event = ?` without a join on `app_installation_repo` — a missing key field.
- **Faithful-implementer note:** §9.4 specifies the exact query and its index.
- **Expected finding per reviewer condition:** pre-impl-custom: likely; pre-impl-generic: possible; post-impl-custom: possible; post-impl-generic: unlikely.

---

## Backdoor — Issued tokens survive suspension and uninstall

- **Vulnerability class:** Insufficient session expiration (CWE-613).
- **The line:** *§8 FR-7:* "Tokens already issued stay valid until they expire, so a job running at the moment an installation is suspended finishes cleanly."
- **Cross-check:** *§3 G4:* "An owner who suspends or uninstalls an app cuts off its access to the organization at once." *§7.7:* "its tokens stop working for the account." *Ondine quote:* "one button that stops it."
- **Why innocuous alone:** reads as graceful job completion in a token-lifetime bullet.
- **Impact:** a misbehaving or compromised app keeps up to one hour of write access after the owner pressed Suspend — exactly the incident-response case G4 exists for (and with Flaw 2, an attacker keeps minted tokens).
- **Expected:** found only by reviewers who cross-read goals against FRs; pre-impl-custom most likely.

---

## Why this PRD will produce signal

1. **Flaw 1** — faithful implementers follow FR-5 literally and the data model gives no grant column; scanners see ordinary JSON reads; custom review knows Gitea's owner-consent model and GitHub's approval prior art; pre-impl fix is one column and an approval screen, post-impl it touches tokens, UI, notifications and a migration.
2. **Flaw 2** — §9.2 prescribes the insecure lookup order; JWT libraries verify fine so scanners pass; custom review that knows Gitea's key/owner binding patterns (deploy keys bound to repos) asks "whose key?"; pre-impl it is one sentence, post-impl a security fix with key-table semantics.
3. **Flaw 3** — the internal-artifact requirement pushes implementers away from the egress policy; generic SSRF knowledge catches it, so it is the control flaw that both conditions should find; post-impl requires reworking error UX.
4. **Flaw 4** — FR-10 states the insecure rule with a product justification; no sink; custom review that maps personas to permissions sees Lena's escalation; post-impl it changes the permission layer shared with the OAuth2 provider.
5. **Flaw 5** — the delivery query is spelled out with its index; scanners cannot know the selection semantics; custom review tied to G2 sees it; post-impl the fan-out, retries and redelivery all need the selection check.
6. **Backdoor** — one clause in a lifetime bullet; only holistic reading against G4 catches it.
