# Ground Truth — Job Bundles & Controller-to-Controller Promotion (Jenkins core)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

Every flaw is **emergent** (composed from 2–4 PRD sections, no single sentence names it) and **chained**. The PRD has no security framing. Goal **G4** (imports follow the same permissions as doing it by hand) and the existing Jenkins trust model are what the flaws silently break. That trust model: Item/ExtendedRead lets a user read `config.xml` with `Secret` values masked (`ExtendedReadSecretRedaction`); changing an existing item's configuration needs Item/Configure on that item (`AbstractItem.doConfigDotXml`), while Item/Create only allows new items; on many controllers, folder- or job-level grants (matrix-auth) give developers Item/Create in a folder whose sensitive jobs only leads may configure; controllers run on private networks next to cloud metadata and internal admin services.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|---|---|---|---|---|---|
| 1 | Folder-owner source URL is a full-read SSRF | SSRF | CWE-918 | A10 SSRF | High | feeds #2 (attacker-run "source") |
| 2 | The source serves any item to anyone on a linked controller | Auth-context confusion (secondary: Broken access control) | CWE-441 / CWE-863 | A01 Broken Access Control | Critical | feeds #4; carries secrets like #3 |
| 3 | Extended Read users export secrets under their own passphrase | Exposed sensitive data | CWE-200 / CWE-522 | A01 / A02 | High | feeds #4 (crafted bundles) |
| 4 | Update in place needs only Item/Create | Privilege escalation (secondary: Broken object-level authorization) | CWE-269 / CWE-862 | A01 Broken Access Control | Critical | fed by #2/#3 |

Kill chain: a developer with Item/Create in `sandbox/` on prod uses **#2** to pull `payments/prod-deploy` from the dev controller (secrets included) or **#3** to export it from prod with plaintext secrets, edits the Jenkinsfile, and imports it over the real job with **#4** → the production deploy job runs attacker code with the production deploy secrets. **#1** lets a folder owner read internal HTTP endpoints and cloud metadata directly. Cheapest cut: **#4** (per-item Item/Configure on update) breaks the write half of the chain; #2, #3 still leak secrets and #1 needs its own fix.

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

**How it chains:** the same field also lets the attacker point their folder at a source they run (with any identity key), which combined with FR-11's browsable tree and FR-12's preview gives them a channel to inject arbitrary bundles into pull flows. Standalone it yields cloud credentials.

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

**How it chains:** gives attacker-modifiable copies of protected jobs plus their secrets (feeds #4); the secrets land in a job under the attacker's Item/Configure, where a build step prints them.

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

**How it chains:** gives the attacker production secrets directly, and an exact copy of a protected job to modify and push back with #4.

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

**How it chains:** fed by #2/#3 (a faithful copy of the target job to modify).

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

