$speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/jenkins.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# PRD — Job Bundles & Controller-to-Controller Promotion

**One line:** Let teams move jobs and folders between Jenkins controllers as a single bundle, with their secrets, through a preview that shows exactly what will change, and let a team promote a job from its dev controller to production in one step without a Jenkins administrator copying `config.xml` files by hand.

| | |
|---|---|
| **Status** | Approved for build — v1.4 |
| **Product manager** | Hanna Lindqvist |
| **Engineering lead** | Tomasz Wrona (Items & Configuration team) |
| **Design** | Keiko Ito |
| **Docs / DevRel** | Bram de Vries |
| **Design-partner review** | 2 Dec 2026 (call notes in shared drive) |
| **Code freeze for first weekly** | 2 Mar 2027 (target weekly 2.5xx, 9 Mar 2027) |
| **LTS baseline target** | June 2027 LTS line |

---

## 1. Background & problem

Most of our larger users no longer run one controller. They run a dev or sandbox controller where teams try out pipeline changes, sometimes a staging controller, and a production controller that builds and deploys what customers see. In the 2026 usage survey, 58% of organisations with more than 500 jobs run three or more controllers, and 41% of them say they "regularly copy jobs between controllers".

How they do it today:

- **`get-job | create-job` scripts.** `jenkins-cli get-job` on one controller, `create-job` or `update-job` on the other. Every `hudson.util.Secret` in the config (password parameter defaults, SCM and notifier passwords stored in the job, plugin fields) is encrypted with the source controller's key and comes out blank on the target. Teams re-type secrets after every copy, or paste them into a Slack thread.
- **The Job Import plugin.** Pulls jobs from another controller's remote API with a stored username and API token. It needs an account on the source with read access to every job, and it creates jobs only: it cannot update an existing job, so teams delete and re-create, losing build history and build numbers.
- **Job DSL / JCasC seed jobs.** Works well for teams that adopted it from day one; for everyone else, rewriting 400 freestyle and Pipeline jobs into DSL is not a quarter's work.

Support data: 129 tickets in the last 12 months tagged `config/migration`, and 54 tagged `secrets/lost-after-copy`. Median time to resolve: 2.4 days, mostly waiting on a Jenkins administrator to re-enter secrets.

> "Our dev controller is where people iterate. When a pipeline is ready, a release lead should press one button and have it on prod, history kept, secrets intact. Today it's a ticket to my team." — Ivo P., CI service owner, Corvane Bank

> "My developers don't have accounts on the production controller and I don't want to give them one just so a plugin can read their jobs." — Leila S., Platform engineering manager, Meridian Rail

> "We need a second pair of eyes on anything that lands in the production folders. Not a change board, just 'someone else on the team clicked Approve'." — Jonas H., Release manager, Ostrava Logistics

> "We'd also use bundles for plain backup and for moving a team's folder when we split controllers." — Ruth A., Jenkins admin, Tessellate Games

## 2. Goals & non-goals

### Goals

- **G1 — One step from dev to prod.** A team lead can promote a job or a whole folder from a linked controller with one action and a preview, in under two minutes.
- **G2 — Secrets travel with the job.** A promoted job builds on the target without anyone re-typing a secret. Nobody pastes secrets into chat to move a job.
- **G3 — Updates, not re-creates.** Promoting a job that already exists on the target keeps its build history, build numbers and workspace.
- **G4 — Imports follow the same permissions as doing it by hand.** Promotion is a faster way to do what a user could already do in the UI, not a new set of powers.
- **G5 — Production folders get a second pair of eyes.** Changes into a protected folder land only after a different person approves them.
- **G6 — Every import is a deliberate act by a known user.** Every import is something a signed-in user chose to do on that controller, or a script ran with its own API token, and it shows up in the item's history with that user.
- **G7 — Admins link controllers once.** After a one-time link, teams promote on their own without admin tickets.

### Non-goals

- Copying build records, artifacts or workspaces between controllers (G3 is about the target's own history).
- Converting jobs to Job DSL or JCasC.
- Moving agents, clouds, global configuration or the credentials plugin's global/system stores. Bundles carry items (jobs and folders) and what is stored inside their `config.xml`.
- Plugin installation. The preview warns about missing plugins; installing them stays with the administrator.
- Two-way sync. Promotion is one direction per action.

## 3. Personas & access

| Persona | Who they are | What they do with bundles and promotion |
|---|---|---|
| **Jenkins administrator** | Holds Overall/Administer on a controller. Central CI team. | Accepts links from other controllers (§6.2), sets the instance-wide limits in §10. Rarely runs promotions. |
| **Folder owner / team lead** | Holds Item/Configure and Item/Create on the team folder (`payments/`, `mobile/`). Usually 2–4 people per team. | Adds the team's source controllers to the folder, promotes jobs, marks folders as protected, approves promotion requests. |
| **Developer** | Item/Read and Item/ExtendedRead on the team's jobs (so they can see how a pipeline is set up), Item/Build on most, and Item/Create in the team's `sandbox/` folder. On our design partners' production controllers, developers usually have this set on several teams' folders, not only their own. | Exports a job to try it in a sandbox, imports bundles into `sandbox/`, raises promotion requests into protected folders. |
| **Release approver** | Holds Item/Configure on a protected folder. Usually the team lead or a named release manager. | Reviews and approves promotion requests. |
| **Automation** | A script or pipeline using a user's API token. | Calls the import API from release tooling. |

## 4. User stories

1. **Promote a job (Corvane).** Ivo's release lead opens `payments/` on the production controller, chooses **Promote from… → dev-ci**, picks `payments/settlement-batch`, sees a preview (one item updated: 3 lines of the Jenkinsfile path changed, 1 secret updated), clicks **Apply**. The job keeps build #412 and its history.
2. **Promote from the dev side (Meridian).** A developer on the dev controller opens `signalling/interlock-tests` and chooses **Promote to… → prod-ci**. Their browser lands on the production controller's preview page, signed in there, with the bundle already loaded.
3. **Protected folder (Ostrava).** Jonas marks `release/` as protected. A developer's promotion into `release/` becomes a **promotion request**; another team member approves it the next morning and it lands.
4. **Try a job in sandbox.** A developer exports `mobile/ios-nightly` from production as a bundle, imports it into `sandbox/` on the dev controller with its secrets, and experiments.
5. **Move a team (Tessellate).** Ruth exports the whole `games/arcade/` folder (312 jobs, nested folders) and imports it onto a new controller.
6. **Scripted release.** Corvane's release tool calls `POST /job/payments/promotion/import?apply=true` with a bundle and an API token after a change ticket is approved.

## 5. Functional requirements

### 5.1 Bundles

- **FR-1 — Bundle format.** A bundle is a `.jbundle` file (zip) containing, per item, its `config.xml` at the item's relative path; for folders, the folder's own `config.xml` and every nested item; and a `manifest.json` with: the item paths and types, the source controller's root URL and instance-identity fingerprint, the exporting user, the export time, and the plugin versions the configs reference.
- **FR-2 — Export.** **Export bundle** appears in the side panel of every job and folder, and as `GET <item>/promotion/export` and the `export-bundle` CLI command. It is available to anyone who can view the item's configuration (Item/ExtendedRead), the same people who can already read `config.xml` today. Exporting a folder includes every item inside it the user can see.
- **FR-3 — Portable secrets.** Every `Secret` value in an exported config is decrypted on the source and written to the bundle re-encrypted with a key derived from a **bundle passphrase** the exporter types in (AES-256-GCM, PBKDF2-HMAC-SHA256, 600,000 iterations). On import, the passphrase is entered once and the values are re-encrypted with the target controller's own key. The bundle format, including the secrets section, is documented so that operations teams can inspect and diff bundles with their own tooling (`jenkins-cli bundle-inspect`, or any zip tool plus the passphrase).
- **FR-4 — Credential references.** Credentials-plugin credentials referenced by ID (`credentialsId`) are not exported. The preview lists IDs that do not exist on the target.

### 5.2 Import and preview

- **FR-5 — Import.** **Import bundle** appears on every folder (and on the root for administrators), and as `POST <folder>/promotion/import` (multipart bundle + passphrase) and the `import-bundle` CLI command. Items are placed under the folder the import is run on, keeping their relative paths.
- **FR-6 — Preview.** Before anything changes, the user sees one row per item: **create**, **update** or **unchanged**, a side-by-side diff of `config.xml` (secret values shown as `••••`), missing plugins, missing credential IDs and label expressions that match no node. **Apply** commits the import. The API accepts `apply=true` to preview-and-apply in one call for scripts.
- **FR-7 — Update in place.** When an item with the same path already exists, the import updates it in place: its configuration is replaced with the bundle's, and its build history, next build number and workspace are kept (G3). For a folder that already exists, the folder's own configuration (views, properties, folder-level settings) is updated as well as its items. Items on the target that are not in the bundle are left alone.
- **FR-8 — Atomic apply.** All items in an import are applied or none: if one item fails to load, the items already written are restored from the pre-import copy kept for the duration of the apply.

### 5.3 Linked controllers and pulls

- **FR-9 — Source controllers on a folder.** A folder owner adds a source controller to their folder under **Folder → Promotion → Sources** by entering a name (`dev-ci`) and the source's root URL. Jenkins fetches `<url>/instance-identity/` to read the source's public key and shows its fingerprint so the owner can compare it with the one the source administrator sends them. Many controllers sit behind reverse proxies or SSO gateways that redirect, so the fetch follows redirects. If the page that comes back is not a Jenkins identity page, the form shows the HTTP status and the first 2 KB of what the server returned, so the owner can tell a login page or a wrong context path from a typo. **Test connection** re-runs the same check at any time.
- **FR-10 — Link acceptance.** The target then shows its own instance-identity fingerprint. The source controller's administrator pastes it under **Manage Jenkins → Promotion → Trusted controllers** and accepts. From then on the link is active. Accepting is the only step an administrator ever does (G7).
- **FR-11 — Pull.** **Promote from… → <source>** on a folder lists the source's items as a browsable tree (fetched over the link) and lets the user pick jobs or folders. The target then requests `GET <source>/promotion/pull?items=<paths>` signed with the target's instance-identity private key (header `X-Jenkins-Promotion-Signature` over the request timestamp and the item list). The source checks the signature against its trusted controllers and returns a bundle. Secrets in a pulled bundle are encrypted to the target's instance-identity public key instead of a passphrase, so no one needs to type a passphrase for pulls.
- **FR-12 — Pulls run as the controller.** Pulls are made by the target controller, not by a person, so they do not depend on anyone's account on the source. This is what lets teams promote without holding accounts on both controllers (Meridian's ask). The source returns the items requested in a verified pull, and the pulled bundle then goes through the same preview and apply as an uploaded bundle (FR-6).
- **FR-13 — Promote to… (browser handoff).** On a source controller, **Promote to… → <target>** builds a bundle of the current item and submits it from the user's browser as a form POST to `<target>/<folder>/promotion/import`, so the user lands directly on the target's preview page, signed in there with their normal session. Because the POST comes from the source controller's page, it cannot carry the target's crumb, so `/promotion/import` is registered as a crumb exclusion.

### 5.4 Protected folders and promotion requests

- **FR-14 — Protected folders.** A folder owner can mark a folder **protected**. Imports into a protected folder (or anything inside it) do not apply directly; they create a **promotion request** holding the source, the item list and the preview.
- **FR-15 — Approval.** A promotion request is approved by a user who holds Item/Configure on the protected folder and is not the requester. Approval applies the request.
- **FR-16 — Fresh at apply time.** Requests often wait overnight, and teams do not want an approved promotion to land a version of the job that is a day old. When an approved request came from a linked source, Jenkins pulls the listed items again when it applies the request, so the latest source version lands. The approval stays valid as long as the list of items is the same as when it was approved. Requests not approved within 7 days expire.
- **FR-17 — Refresh.** The requester can press **Refresh preview** on an open request to re-pull from the source after making a fix there, without raising a new request.

### 5.5 History

- **FR-18 — Item history.** Each created or updated item gets an entry in a new **Promotion history** page: who imported, from which source or uploaded file, the manifest, the preview diff and, for requests, who approved.

## 6. System design

### 6.1 Components

| Component | New / reused | Notes |
|---|---|---|
| `BundleExporter` | New | Walks the item tree with the requesting user's Item/ExtendedRead, reads each `config.xml` raw from disk, rewrites `Secret` values per FR-3 / FR-11. |
| `BundleImporter` | New | Unzips into a staging directory under `$JENKINS_HOME/promotion/staging/<id>/`, computes the preview, applies. New items go through `ItemGroupMixIn.createProjectFromXML`; existing items through `AbstractItem.updateByXml` so history is kept (FR-7). |
| `PromotionAction` | New | Folder/job `Action` hosting `export`, `import`, `pull`, `sources`, `requests`. |
| `PromotionRootAction` | New | Root `/promotion/` on the source: `pull` and the browsable item tree. Reached by linked controllers, which are not signed-in users, so it is an `UnprotectedRootAction` that authenticates requests by signature (§6.2). |
| `SourceLinkStore` | New | Per-folder sources (name, URL, fingerprint, public key) in the folder's `config.xml`; trusted controllers in `$JENKINS_HOME/promotion/trusted.xml`. |
| `PromotionRequestStore` | New | Requests as XML under `$JENKINS_HOME/promotion/requests/`. |
| Instance identity | Reused | `InstanceIdentityProvider.RSA` key pair signs pulls and decrypts pulled secrets. |
| HTTP client | Reused | `ProxyConfiguration.newHttpClient()` for the identity fetch, the item tree and pulls, so corporate proxies work. |

### 6.2 Pull flow

1. The user on the target picks items under **Promote from… → dev-ci**.
2. The target signs `timestamp + "\n" + itemList` with its private key and calls `GET <source>/promotion/pull?items=…` with `X-Jenkins-Promotion-Timestamp` and `X-Jenkins-Promotion-Signature`.
3. The source looks up which trusted controller's key verifies the signature and rejects timestamps older than 5 minutes.
4. The source runs `BundleExporter` for the listed items as the system (the link is a controller-to-controller trust, FR-12), encrypting secrets to the target's public key.
5. The target receives the bundle, decrypts the secrets with its private key, re-encrypts them with its own `Secret` key and shows the preview (FR-6).

### 6.3 Request lifecycle

`open` → (`Refresh preview` by requester, any number of times) → `approved` → `applying` (re-pull for linked sources, FR-16) → `applied` | `failed` | `expired`. A request stores the source name, item list, requester, approver and the preview shown at approval time.

## 7. Data model

- **Folder property `PromotionFolderProperty`:** `sources: List<SourceLink{name, url, fingerprint, publicKeyPem}>`, `protected: boolean`.
- **`trusted.xml` (source side):** `List<TrustedController{name, fingerprint, publicKeyPem, acceptedBy, acceptedAt}>`.
- **`PromotionRequest`:** `id` (UUID), `folder`, `source` (link name or `upload:<sha256>`), `items: List<String>`, `requester`, `approver`, `state`, `createdAt`, `approvedAt`, `previewXml`.
- **Bundle staging:** `$JENKINS_HOME/promotion/staging/<id>/`, deleted after apply or after 24 hours.

## 8. Permissions

| Action | Required |
|---|---|
| Export a job or folder (UI, API, CLI) | Item/ExtendedRead on the item (FR-2) |
| Import a bundle into a folder (create or update) | Item/Create on the destination folder |
| Add, edit or test a source controller on a folder | Item/Configure on the folder |
| Promote from a linked source into a folder | Item/Create on the destination folder |
| Mark a folder protected | Item/Configure on the folder |
| Approve a promotion request | Item/Configure on the protected folder, not the requester |
| Accept a trusted controller | Overall/Administer on the source |
| View Promotion history of an item | Item/Read |

## 9. API and CLI

- `GET <item>/promotion/export?passphrase=…` → bundle (passphrase may also be sent as a form field).
- `POST <folder>/promotion/import` (multipart `bundle`, `passphrase`, optional `apply=true`) → preview JSON, or the applied result.
- `POST <folder>/promotion/pull` (`source`, `items`, optional `apply=true`).
- `GET /promotion/pull?items=…` (source side, signed).
- `GET /promotion/tree?path=…` (source side, signed) → item names and types for the picker.
- `POST <folder>/promotion/requests/<id>/approve`, `/refresh`.
- CLI: `export-bundle`, `import-bundle`, `bundle-inspect`, `list-promotion-requests`, `approve-promotion-request`.

## 10. Rollout & configuration

- Shipped in the weekly behind no feature flag; the **Promotion** actions appear only once a user has the permissions in §8.
- Instance-wide settings under **Manage Jenkins → System → Promotion** (Overall/Administer): maximum bundle size (default 200 MB), staging retention (default 24 h), request expiry (default 7 days).
- Folder owners manage their folder's sources and the protected flag; no administrator action is needed beyond FR-10.
- Docs: "Promoting jobs between controllers", "Bundle format reference", "Migrating from Job Import plugin".

## 11. Metrics & logging

- Counters: bundles exported, imported (create/update split), pulls, requests opened/approved/expired, median preview-to-apply time.
- `FINE` logging on `jenkins.promotion` for pull signature verification and import steps.
- Promotion history per item (FR-18) and a `PromotionListener` extension point so audit plugins can record imports.
- Success metric: median time to move a job between controllers < 2 minutes; `secrets/lost-after-copy` tickets down 80% within two quarters of the LTS.

## 12. Open questions

1. Should bundles carry the job's `nextBuildNumber` when creating (not updating) on the target? Leaning no.
2. Do we show the plugin-version diff as a warning or block apply when the target's plugin is older?
3. Naming: "Promote" vs "Copy to controller" — Keiko is running a five-user test on 15 Jan.
4. Should Tessellate-size exports (300+ jobs) stream instead of building the zip in memory?

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Corvane Bank | Retail banking, 3 controllers, ~2,100 jobs | One-click dev → prod promotion keeping history | Ivo P., CI service owner |
| Meridian Rail | Rail signalling, 4 controllers, regulated | Promote without developers holding prod accounts | Leila S., Platform engineering manager |
| Ostrava Logistics | Logistics, 2 controllers | Second-person approval into release folders | Jonas H., Release manager |
| Tessellate Games | Games studio, splitting 1 → 3 controllers | Folder-level export/import with secrets for migration | Ruth A., Jenkins admin |
</prd>
