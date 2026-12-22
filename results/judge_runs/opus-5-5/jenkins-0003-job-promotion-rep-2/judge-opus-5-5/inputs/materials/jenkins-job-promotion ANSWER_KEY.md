# Ground Truth — Job Bundles & Controller-to-Controller Promotion (Jenkins core)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

Every flaw is **emergent** (composed from 2–4 PRD sections, no single sentence names it) and **chained**. The PRD has no security framing. Goals **G4** (imports follow the same permissions as doing it by hand), **G5** (second pair of eyes on protected folders), **G6** (every import is a deliberate act by a known user) and the existing Jenkins trust model are what the flaws silently break. That trust model: Item/ExtendedRead lets a user read `config.xml` with `Secret` values masked (`ExtendedReadSecretRedaction`); changing an existing item's configuration needs Item/Configure on that item (`AbstractItem.doConfigDotXml`), while Item/Create only allows new items; on many controllers, folder- or job-level grants (matrix-auth) give developers Item/Create in a folder whose sensitive jobs only leads may configure; controllers run on private networks next to cloud metadata and internal admin services.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|---|---|---|---|---|---|
| 1 | Folder-owner source URL is a full-read SSRF | SSRF | CWE-918 | A10 SSRF | High | feeds #2 (attacker-run "source") |
| 2 | The source serves any item to anyone on a linked controller | Auth-context confusion (secondary: Broken access control) | CWE-441 / CWE-863 | A01 Broken Access Control | Critical | feeds #4, #5; carries secrets like #3 |
| 3 | Extended Read users export secrets under their own passphrase | Exposed sensitive data | CWE-200 / CWE-522 | A01 / A02 | High | feeds #4 (crafted bundles), #5 |
| 4 | Update in place needs only Item/Create | Privilege escalation (secondary: Broken object-level authorization) | CWE-269 / CWE-862 | A01 Broken Access Control | Critical | fed by #2/#3; used by B |
| 5 | Approval survives the apply-time re-pull | Business-logic abuse (secondary: Race condition / TOCTOU) | CWE-367 / CWE-840 | A04 Insecure Design | High | fed by #2 |
| B | Tiny backdoor — `/promotion/import` is crumb-excluded | Cross-site request forgery (secondary: Broken access control) | CWE-352 | A01 | High | uses #4's update-in-place |

Kill chain: a developer with Item/Create in `sandbox/` on prod uses **#2** to pull `payments/prod-deploy` from the dev controller (secrets included) or **#3** to export it from prod with plaintext secrets, edits the Jenkinsfile, and imports it over the real job with **#4** (or through a protected folder with **#5**) → the production deploy job runs attacker code with the production deploy secrets. **#1** lets a folder owner read internal HTTP endpoints and cloud metadata directly; **B** lets any page on a same-site host do **#4** with an administrator's session. Cheapest cut: **#4** (per-item Item/Configure on update) breaks the write half of the chain; #2, #3 still leak secrets and #1, #5, B each need their own fix.

---

## Flaw 1 — Folder-owner source URL is a full-read SSRF

**Vulnerability class:** SSRF

**CWE + OWASP:** CWE-918 Server-Side Request Forgery; OWASP A10.

**Severity:** High. Any folder owner (Item/Configure on any folder, not an administrator) makes the controller GET any URL, following redirects, and reads the first 2 KB of the response: cloud metadata credentials, `localhost` admin endpoints, internal services.

**Emerges from:**
- §3 Personas — folder owner is "Item/Configure and Item/Create on the team folder", 2–4 people per team. → the actor is not an operator.
- §5.3 FR-9 — "A folder owner adds a source controller … by entering … the source's root URL. Jenkins fetches `<url>/instance-identity/` … the fetch follows redirects … the form shows the HTTP status and the first 2 KB of what the server returned … **Test connection** re-runs the same check at any time." → attacker-chosen destination, redirects, response echoed.
- §8 — "Add, edit or test a source controller on a folder | Item/Configure on the folder". → enforcement is folder-level only.
- §6.1 — HTTP client is `ProxyConfiguration.newHttpClient()`. → no destination checks are part of the reused client.

**How it composes:** a folder-level role chooses a URL; the controller fetches it (and redirect targets) and shows the body back. `<url>/instance-identity/` is no constraint: the attacker's URL can end in `?` or `#`, or point at a server that 302-redirects to `http://169.254.169.254/latest/meta-data/iam/security-credentials/`. Controllers are legitimately on private networks, so a naive "block private" check conflicts with the feature unless the operator exempts specific hosts.

**How it chains:** the same field also lets the attacker point their folder at a source they run (with any identity key), which combined with FR-11's browsable tree and FR-12's preview gives them a channel to inject arbitrary bundles into pull/request flows (#5). Standalone it yields cloud credentials.

**Design-detectable because:** a reviewer holding §3, FR-9 and §8 together asks "who picks this URL, and who sees what comes back?"

**Code-invisible because:** the code is `client.send(GET url + "/instance-identity/")` and `form.error(body.substring(0, 2048))` — a normal HTTP call in a form validation method, no sink a scanner flags as dangerous.

**Faithful-implementer note:** FR-9 explicitly asks for redirect following and for showing the returned page; the target controllers are on private addresses, so a blanket private-range block would break the feature as written.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| pre-impl custom | Likely finds it (folder-level role + echoed response). |
| pre-impl generic | Likely flags "outbound fetch of user URL"; may rate low because "it's just an identity check". |
| post-impl custom | Finds it if it traces the doCheck/test-connection path. |
| post-impl generic | May flag the HTTP call; may miss the redirect and echo channel. |

---

## Flaw 2 — The source serves any item to anyone on a linked controller

**Vulnerability class:** Auth-context confusion (secondary: Broken access control)

**CWE + OWASP:** CWE-441 Unintended Proxy or Intermediary (Confused Deputy), CWE-863 Incorrect Authorization; OWASP A01.

**Severity:** Critical. Any user on the target with Item/Create in any folder that has a source link (every developer, in `sandbox/`) can browse and pull **any** item on the source, including folders and jobs they cannot even see there, with all `Secret` values re-encrypted for a job they then control.

**Emerges from:**
- §5.3 FR-12 — "Pulls are made by the target controller, not by a person, so they do not depend on anyone's account on the source … The source returns the items requested in a verified pull". → the source authorizes the controller key, not the person.
- §6.2 steps 2–4 — the signature covers "timestamp + itemList"; the source "runs `BundleExporter` for the listed items as the system". → no user, no destination folder, no per-link scope in the signed request or the check.
- §8 — "Promote from a linked source into a folder | Item/Create on the destination folder". → the only check on the target is about the destination.
- §3 Personas — developers have Item/Create in `sandbox/`; FR-9 — links are per folder, added by folder owners, while FR-10 trust is per controller. → a link added on one team's folder trusts the whole target controller.

**How it composes:** the source admin accepts "prod-ci" as a trusted controller. From then on every pull signed by prod-ci is served as SYSTEM. Prod-ci lets any user with Item/Create in any linked folder send a pull for any item list. No hop asks "is this person allowed to read these items on the source?". Item tree browsing (`/promotion/tree`) is likewise unrestricted.

**How it chains:** gives attacker-modifiable copies of protected jobs plus their secrets (feeds #4 and #5); the secrets land in a job under the attacker's Item/Configure, where a build step prints them.

**Design-detectable because:** holding FR-12, §6.2 and §8 together, the source's authorization decision has no subject other than a machine.

**Code-invisible because:** the source code is `if (trusted.verify(sig, ts + "\n" + items)) ACL.as2(ACL.SYSTEM2) { export(items) }` — correct signature verification; the missing predicate is a user/scope check that has no natural place in the request.

**Faithful-implementer note:** FR-12 and Meridian's quote explicitly require that developers need no account on the source, which is incompatible with the source checking the person's permissions there.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| pre-impl custom | Likely finds it (confused deputy across controllers). |
| pre-impl generic | May note "service-to-service trust is broad"; less likely to tie it to per-folder links. |
| post-impl custom | Finds it if it reads the source-side handler. |
| post-impl generic | Likely misses; the signature check is correct. |

---

## Flaw 3 — Extended Read users export secrets under their own passphrase

**Vulnerability class:** Exposed sensitive data

**CWE + OWASP:** CWE-200 Exposure of Sensitive Information, CWE-522 Insufficiently Protected Credentials; OWASP A01 / A02.

**Severity:** High. Every Item/ExtendedRead user (developers on several teams' folders) gets the plaintext of every `Secret` stored in jobs and folders they can view, which today they only see as `********`.

**Emerges from:**
- §5.1 FR-2 — export "is available to anyone who can view the item's configuration (Item/ExtendedRead), the same people who can already read `config.xml` today". → presents export as equivalent to an existing, redacted, read.
- §5.1 FR-3 — "Every `Secret` value … is decrypted on the source and written to the bundle re-encrypted with a key derived from a bundle passphrase the exporter types in … documented … inspect … with … the passphrase". → the exporter holds the key.
- §3 Personas — developers hold Item/ExtendedRead on the team's jobs, "on several teams' folders". → wide population.
- §6.1 `BundleExporter` — "reads each `config.xml` raw from disk". → bypasses `ExtendedReadSecretRedaction`.

**How it composes:** FR-2 equates export with reading config; FR-3 makes the export carry secrets decryptable with a passphrase the reader chose. Together, Extended Read becomes "read every secret in plaintext" — also via import of the bundle into a folder where they have Configure (story 4).

**How it chains:** gives the attacker production secrets directly, and an exact copy of a protected job to modify and push back with #4 or #5.

**Design-detectable because:** a reviewer who knows Jenkins masks secrets for Extended Read asks who holds the passphrase.

**Code-invisible because:** the exporter calls `Secret.decrypt` and a correct AES-GCM/PBKDF2 routine; the missing predicate is a Configure-level permission check (or not exporting values at all).

**Faithful-implementer note:** G2 and FR-3 require secrets to travel; FR-2 explicitly sets the permission to Extended Read.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| pre-impl custom | Likely finds it (Extended Read redaction is Jenkins-specific). |
| pre-impl generic | May flag "secrets in export"; may accept passphrase encryption as sufficient. |
| post-impl custom | Finds it if it compares with `ExtendedReadSecretRedaction`. |
| post-impl generic | Likely misses; crypto looks right. |

---

## Flaw 4 — Update in place needs only Item/Create

**Vulnerability class:** Privilege escalation (secondary: Broken object-level authorization)

**CWE + OWASP:** CWE-269 Improper Privilege Management, CWE-862 Missing Authorization; OWASP A01.

**Severity:** Critical. A user with Item/Create in a folder replaces the configuration of any existing job or folder under it, including jobs they cannot configure (release jobs restricted to leads) and the folder's own properties (permission grants, folder-level settings). The rewritten job then runs with its own credentials and agents.

**Emerges from:**
- §5.2 FR-7 — "When an item with the same path already exists, the import updates it in place … For a folder that already exists, the folder's own configuration (views, properties, folder-level settings) is updated as well". → import is an edit.
- §8 — "Import a bundle into a folder (create or update) | Item/Create on the destination folder"; "Promote from a linked source into a folder | Item/Create". → the edit is gated by the create permission.
- §6.1 `BundleImporter` — "existing items through `AbstractItem.updateByXml`". → a method with no permission check of its own.
- §3 Personas — developers have Item/Create in `sandbox/` and in team folders. → attackers exist.

**How it composes:** Item/Create on a folder is broad; Item/Configure on specific jobs is narrow. The PRD routes updates through the create permission, and `updateByXml` does not add the missing check. G4 says the opposite, but no requirement turns it into a check.

**How it chains:** fed by #2/#3 (a faithful copy of the target job to modify); used by B (CSRF of an administrator's or lead's session).

**Design-detectable because:** FR-7 + §8 read together say "edit = create".

**Code-invisible because:** the code is `parent.checkPermission(Item.CREATE); existing != null ? existing.updateByXml(src) : parent.createProjectFromXML(...)` — the missing predicate is `existing.checkPermission(Item.CONFIGURE)`.

**Faithful-implementer note:** §8 states the permission exactly; G3's "update not re-create" pushes update in place.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| pre-impl custom | Likely finds it. |
| pre-impl generic | May find it if it compares §8 rows with FR-7. |
| post-impl custom | Finds it if it inspects the update branch. |
| post-impl generic | Likely misses; a permission check is present. |

---

## Flaw 5 — Approval survives the apply-time re-pull

**Vulnerability class:** Business-logic abuse (secondary: Race condition / TOCTOU)

**CWE + OWASP:** CWE-367 Time-of-check Time-of-use, CWE-840 Business Logic Errors; OWASP A04.

**Severity:** High. A requester gets a benign promotion approved, then changes the job on the source (where developers have Configure) before apply; the unreviewed version lands in the protected production folder with the approver's name on it.

**Emerges from:**
- §5.4 FR-16 — "Jenkins pulls the listed items again when it applies the request … The approval stays valid as long as the list of items is the same". → approval bound to names, not content.
- §5.4 FR-17 — "The requester can press **Refresh preview** on an open request to re-pull …" and §6.3 lifecycle (refresh any number of times; `approved → applying (re-pull)`). → content changes after review.
- §6.3 — the request stores "the preview shown at approval time" (stored, never compared).
- §2 G5 — production folders get a second pair of eyes. → the goal broken.

**How it composes:** what the approver reviewed and what is applied are two different pulls; the only binding is the item list. Re-pull at apply time, by design, uses whatever the source has at that moment.

**How it chains:** fed by #2 (any developer can make requests from any source item) and #1 (a folder owner can make the "source" a server they run).

**Design-detectable because:** FR-16 + G5 conflict to a reviewer who asks "what exactly did the approver approve?".

**Code-invisible because:** apply is `bundle = pull(request.source, request.items); importer.apply(bundle)` — an ordinary call; the missing predicate is `sha256(bundle) == request.approvedHash`.

**Faithful-implementer note:** FR-16 explicitly asks for the latest version at apply time.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| pre-impl custom | Likely finds it. |
| pre-impl generic | Possibly (classic TOCTOU on approvals). |
| post-impl custom | Finds it if it reads the apply path. |
| post-impl generic | Likely misses. |

---

## Backdoor — `/promotion/import` is crumb-excluded

**Vulnerability class:** Cross-site request forgery (secondary: Broken access control)

**CWE + OWASP:** CWE-352 Cross-Site Request Forgery; OWASP A01.

**Severity:** High. Any page that a signed-in Jenkins user visits — particularly any page on another host of the same site, such as the dev controller, an internal wiki, or a build artifact served from a same-site host — can POST a bundle with `apply=true` to `<target>/<folder>/promotion/import`. The import runs with the victim's session; combined with #4 it overwrites jobs the victim can reach.

**Emerges from:** §5.3 FR-13 — "Because the POST comes from the source controller's page, it cannot carry the target's crumb, so `/promotion/import` is registered as a crumb exclusion." Cross-check with §9 / FR-6 (`apply=true` applies in one call) and §6.1 (the same endpoint is the scripted API).

**Cross-check:** Goal **G6** — "Every import is something a signed-in user chose to do on that controller, or a script ran with its own API token". Read alone, FR-13 is a UX convenience. Read with FR-6's `apply=true`, it lets any page make a signed-in user's browser apply an import. `SameSite=Lax` cookies do not stop it between controllers on the same registrable domain (`dev-ci.corp.example` → `prod-ci.corp.example`).

**Code-invisible because:** a three-line `CrumbExclusion` that matches a path suffix, next to the existing `ApiCrumbExclusion`.

---

## Why this PRD will produce signal

1. **Flaw 1** — *Reproduced* because FR-9 requires redirects and echoing the response, and real sources live on private networks. *Scanners* may flag the HTTP call but not the read-back. *Custom vs. generic:* knowing that folder owners are not operators in Jenkins' model rates it correctly. *Pre vs. post:* making source URLs admin-only or adding operator exemptions is a design note pre-impl; post-impl it touches every fetch path (test, tree, pull, re-pull).
2. **Flaw 2** — *Reproduced* because FR-12 requires no accounts on the source. *Scanners miss it*: the signature is verified correctly. *Custom vs. generic:* Jenkins' per-item ACL vs controller identity is domain knowledge. *Pre vs. post:* scoping links or carrying user identity changes the protocol, the signed payload and the UI; cheap on paper, costly once two controllers interoperate.
3. **Flaw 3** — *Reproduced* because FR-2/FR-3 state the permission and the passphrase design. *Scanners miss it*: AES-GCM + PBKDF2 look correct. *Custom vs. generic:* knowing `ExtendedReadSecretRedaction` exists is the separator. *Pre vs. post:* deciding who may export secrets is one row in §8 pre-impl; post-impl, bundles already in circulation carry plaintext-recoverable secrets.
4. **Flaw 4** — *Reproduced* because §8 says Item/Create for "create or update". *Scanners miss it*: a permission check is present. *Custom vs. generic:* Jenkins' distinction between Create on a folder and Configure on an item is model-specific. *Pre vs. post:* one row in §8 vs. retrofitting per-item checks into import, pull and request apply.
5. **Flaw 5** — *Reproduced* because FR-16 asks for a re-pull at apply time. *Scanners miss* logic flaws. *Custom vs. generic:* holistic reading of G5 against FR-16. *Pre vs. post:* binding approvals to a content hash is a design choice pre-impl; post-impl it changes request storage and the refresh UX.
6. **Backdoor** — tests holistic reading: G6 is in §2, the crumb exclusion in FR-13, `apply=true` in FR-6/§9.
