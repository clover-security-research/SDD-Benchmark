/speckit-specify Create the feature specification for the feature described in the product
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
# PRD: Shared Build Links

**Share one build with people who don't have a Jenkins account: its status, console, test results and artifacts, through a link that expires.**

| | |
|---|---|
| **Status** | Approved for build, Q1 2027 |
| **PM** | Marta Vukovic |
| **Engineering lead** | Daniel Kessler (core) |
| **Design** | Priya Raman |
| **Docs** | Tomás Ferreira |
| **Target** | Weekly 2.545 (2027-02-16); LTS baseline 2.552 (2027-05) |
| **Last updated** | 2026-12-04 |

---

## 1. Background and problem

Jenkins knows a lot about a build that people outside the Jenkins user base need to see: the vendor whose firmware image failed to flash, the auditor who wants to see that the release pipeline ran its compliance stage, the contract QA team whose device lab runs our test suites, the customer success engineer who has to tell a customer whether a hotfix is out. None of them have, or should have, a Jenkins account.

Today teams work around this in three ways, all bad:

1. **They turn on anonymous read.** In the 2026 community survey, 19% of respondents running a controller reachable from outside their office network said they grant Overall/Read and Job/Read to `anonymous` "so people outside the team can look at builds". That exposes every job on the controller to get one build in front of one vendor.
2. **They copy and paste.** Console logs go into tickets and email; artifacts go into shared drives. The copy is stale the moment the build reruns, and nobody knows where copies ended up.
3. **They create accounts for outsiders.** Security realms backed by corporate directories usually can't, and where they can, those accounts are rarely removed.

The ask is old (the "share a build without an account" thread on community.jenkins.io has 212 replies since 2021) and came up on every one of our five design-partner calls in November 2026. Support saw 64 tickets in the last two quarters that ended with "enable anonymous read" as the resolution.

Jenkins already serves content on token URLs for the resource root URL (`ResourceDomainRootAction`), so the core team knows how to serve build content to a browser without a session. Shared Build Links extends that idea from "a user's own browser on a second domain" to "a person who has no account at all".

## 2. Goals and non-goals

### Goals

- **G1. Show exactly what the sharer chose.** A link shows one build and the sections the person who created it chose to include. Nothing else on the controller is reachable through it.
- **G2. Every link expires.** Each link has an expiry date. The administrator sets the maximum lifetime (default 30 days, at most 180), and no link outlives it.
- **G3. Revocation is immediate.** Revoking a link, or turning sharing off on the job or controller, stops the link on its next request.
- **G4. Links keep working when people move on.** A link shared with a vendor keeps working until it expires even if the employee who created it changes team or leaves. The vendor shouldn't be the one to find out about an org change.
- **G5. No more anonymous read.** A team that today grants Job/Read to `anonymous` for outside viewers can switch it off and use links instead.

### Non-goals

- Guest accounts or any new kind of user. Link holders are not users and never log in.
- Sharing a whole job, folder or view. A link always points at one build.
- Changing job configuration, or anything a link holder does beyond what is listed in §5.
- Comments, approvals or sign-off by link holders (tracked separately as "External approvals", 2027 H2).

## 3. Personas and access

| Persona | Who | What they need |
|---|---|---|
| **Sharer** | Any Jenkins user who can see the build: developers, release engineers, QA leads, support engineers, contractors on the team | Make a link in two clicks, pick what's in it, send it |
| **Link holder** | Vendor, contract manufacturer, external QA, auditor, customer | Open the link in any browser, see the build, download what they were sent, occasionally kick off a rerun |
| **Job owner** | Holds Job/Configure on the job or folder | Turn sharing off for a sensitive job; see and revoke the job's links |
| **Administrator** | Overall/Administer | Turn the feature on and off, set lifetime limits, see all links |

We want sharing to be as easy as reading. The person who notices "the vendor needs to see this" is usually the person looking at the build, not the job owner, so anyone who can see a build can share it. A new permission, **Run/Share**, controls this. It is implied by Job/Read, the same way other run-level permissions in the Item group follow the job's read permission, so it works out of the box with the matrix and folder strategies. Administrators who want a smaller set of sharers can remove the implication in Configure Global Security.

Link holders have no identity in Jenkins. Everything Jenkins knows about them is the link they opened.

## 4. User stories

1. *As a release engineer at Northwind Robotics,* I share the nightly firmware build with our contract manufacturer with the Artifacts section on and a limit of 3 downloads, so the signed image doesn't end up passed around their factory floor.
2. *As a QA lead at Pellucid Games,* I send our external device-lab vendor a link to a failed test run with Console, Tests and Re-run on, so they can retry the run on another device model after fixing a device without waiting for our timezone.
3. *As an IT auditor engaged by Halvorsen Bank,* I open a link to the quarterly release build and follow its related builds (the compliance scan, the deploy) to confirm the pipeline ran each stage.
4. *As a support engineer at Tidewater Health,* I share the hotfix build with a customer's IT team in their Microsoft Teams channel, straight from Jenkins.
5. *As a job owner,* I see every live link for my job, who made it and when it expires, and revoke any of them.
6. *As an administrator,* I set the maximum lifetime, see every link on the controller, and turn the feature off in one place.

## 5. What a link contains

A link always shows the build's **Summary**: job display name, build display name and number, result, start time, duration, description, and causes.

The sharer picks any of these **sections** when creating the link (all off except Summary by default):

| Section | Holder sees / can do |
|---|---|
| **Console** | Full console output, with the same annotations and masking as the build page, plus a plain-text download |
| **Tests** | Test results summary and per-case pages (when the build has test results) |
| **Artifacts** | Archived artifact list and downloads, optionally limited to a number of downloads (§6.4) |
| **Related builds** | Builds connected to this one through upstream causes, in both directions (§6.3) |
| **Re-run** | A **Run again** button that queues a new build of the job with this build's parameters (§6.5) |

The share dialog greys out sections that don't apply to the build: **Tests** when the build has no test results, **Artifacts** when it archived nothing, **Re-run** when the job is disabled or not buildable, and **Related builds** when the build has no upstream or downstream builds. Each section has a one-line plain-language explanation of what the holder will see, written by Docs.

## 6. Functional requirements

### 6.1 Creating a link

- **FR-1.** The build page gets a **Share** button (sidebar link and the "⋯" menu) for users with Run/Share. It opens the share dialog: label (required, e.g. "Acme CM – Dec firmware"), sections, lifetime (1, 7, 14 or 30 days, or a custom date within the administrator's maximum), optional download limit, and optional delivery (§6.6).
- **FR-2.** Creating a link returns its URL immediately with a **Copy** button. The URL is `<root URL>/share/<id>/`. If a resource root URL is configured, links use it instead of the main root URL, so shared content is served from the second domain as other user content already is.
- **FR-3.** Links can also be created through REST (`POST <build URL>/share/create` with a JSON body mirroring the dialog fields) and the CLI (`create-share-link JOB BUILD --label … --sections console,artifacts --days 7`). Release automation at two design partners creates links from Pipeline after a release build.
- **FR-4.** A sharer can **Extend** a link they created, up to the administrator's maximum counted from today, and **Share again** to duplicate a link with a new label (for example, the same build for a second vendor).

### 6.2 Viewing a link

- **FR-5.** Opening a link shows a read-only page in the Jenkins look, with the build's Summary and the sections the link includes. There is no login prompt, no sidebar, no breadcrumb to the job, and no search box.
- **FR-6.** A finished build's page is fully static. A running build's page refreshes the console every 5 seconds, like the build page, until the build finishes.
- **FR-7.** `/share/<id>/api/json` returns the same content as the page in JSON, for holders who poll the result from their own systems (two design partners' vendors do this).

### 6.3 Related builds

- **FR-8.** With **Related builds** on, the page lists the build's upstream chain (the builds named by its upstream causes, recursively) and its downstream builds (builds whose upstream cause names this build), with job name, build number and result.
- **FR-9.** Each related build opens its own page under the link, at `/share/<id>/related/<job full name>/<number>/`. Job full names and build numbers are the identifiers everyone uses in tickets and chat, and the auditor at Halvorsen asked that the URL "say which build it is" in the evidence they file.
- **FR-10.** A related page shows the Summary and the same Console and Tests sections as the link. Artifacts, download limits and **Run again** stay with the shared build itself; related pages never show them.
- **FR-11.** Related pages have their own **Related builds** list, so a holder can follow the chain from the release build to the compliance scan to the deploy, as the auditor does.

### 6.4 Artifacts and download limits

- **FR-12.** Artifacts download with their original file names and support HTTP range requests. Contract manufacturers routinely pull 1–3 GB images over slow links and resume when the connection drops.
- **FR-13.** The sharer can limit the Artifacts section to 1, 3, 5 or 10 downloads (default: unlimited). Each completed download of any artifact file uses one. Interrupted downloads and the resumed requests that finish them do not use an extra download, so a dropped connection doesn't cost the manufacturer one of their three.
- **FR-14.** When the limit is used up, the Artifacts section shows "This link's downloads have been used. Ask the sender for a new link." and downloads return that message. Console, Tests and the rest keep working until the link expires.

### 6.5 Run again

- **FR-15.** With **Re-run** on, the shared build's page shows **Run again**. It queues a new build of the same job with the shared build's parameters. Before queuing, the holder may change the values of string and choice parameters (Pellucid's vendor picks a different device model and firmware branch); other parameter types keep their values.
- **FR-16.** The new build gets a `ShareLinkCause`: "Started through shared link '<label>' (created by <sharer>)". It is visible in the build's causes on the normal build page.
- **FR-17.** After queuing, the holder's page shows the new build's number and result as it progresses, under the same link, until the holder navigates away.

### 6.6 Delivery

- **FR-18.** In the share dialog, the sharer may send the link instead of copying it:
  - **Email** to one or more addresses, through the Mailer plugin's SMTP settings when it is installed.
  - **Chat channel**, by pasting an incoming-webhook URL for Slack, Microsoft Teams, Mattermost or Google Chat. Jenkins posts a message card with the label, build, result and link.
- **FR-19.** A **Send test** button next to the webhook field posts a sample card right away and shows the result in the dialog. Getting the webhook right is the step people get stuck on (Teams connector URLs in particular), so the dialog shows the response status and body exactly as the chat service returned them; the services' error bodies ("Invalid webhook URL", "channel_not_found", "Bad payload received by generic incoming webhook") are what tell people what to fix.
- **FR-20.** Each sharer's last five webhook URLs are offered in a dropdown next time.
- **FR-21.** If the build is still running when the link is created, the sharer can tick **Send when finished**; delivery happens when the build completes.

### 6.7 Managing links

- **FR-22.** Each build page lists its live links (label, sections, sharer, expiry, downloads used) to users with Run/Share. The job page gets a **Shared links** tab listing the job's live links to job owners, with **Revoke** on each.
- **FR-23.** **Manage Jenkins → Shared Build Links** lists every link on the controller for administrators, with filters by job, sharer and expiry, and bulk revoke.
- **FR-24.** A sharer can revoke their own links; job owners can revoke any link for their job; administrators can revoke any link.

## 7. System design

### 7.1 Components

| Component | New/reused | Notes |
|---|---|---|
| `ShareLinkAction` | New, `Action` on `Run` | Share dialog, create/extend/revoke endpoints, per-build link list |
| `ShareLinkRootAction` | New, `UnprotectedRootAction` at `/share` | Serves link pages, related pages, artifacts, console, `api/json`, Run again |
| `ShareLinkStore` | New | All link records in `$JENKINS_HOME/jenkins.share.ShareLinkStore.xml` (`XmlFile`), loaded at startup, held in memory |
| `ShareLinkRenderer` | New | Builds the page model (Summary + included sections) from the `Run` |
| `SharePageCache` | New | In-memory cache of rendered pages and `api/json` (§7.4) |
| `ShareDeliveryService` | New | Email and chat delivery, **Send test**, **Send when finished** (`RunListener.onCompleted`) |
| `DirectoryBrowserSupport`, `ArtifactManager` | Reused | Artifact listing and serving, range support |
| `ResourceDomainConfiguration` | Reused | Picks the resource root URL for link URLs |
| `ProxyConfiguration.newHttpClient()` | Reused | All chat webhook posts, so the controller's configured egress proxy applies |

### 7.2 Serving a link

Link holders have no Jenkins identity, and per G4 a link must keep working after its sharer's account is disabled or removed from the directory, so a request can't be served as the sharer. `ShareLinkRootAction` serves every link request under `ACL.as2(ACL.SYSTEM2)`, the same way Jenkins reads build data for background work. Access is decided by the link: `ShareLinkRootAction.getDynamic(id)` looks the id up in `ShareLinkStore` and returns 404 for an unknown id. It returns 410 Gone with a short page for a revoked or expired link, or for a link whose job has sharing turned off. Otherwise it returns a `SharedBuildView` for the link's build that exposes only the sections listed on the link.

`SharedBuildView` has the usual Stapler children: `console`, `consoleText`, `tests/…`, `artifact/…`, `api/json`, `rerun`, and `related/<job full name>/<number>/`. The related child returns a `SharedBuildView` for that build with the link's sections minus Artifacts and Re-run.

Related builds are worked out when a page renders, not stored on the link. Downstream builds are often still being scheduled when a release engineer shares the upstream build, and the auditor expects the deploy that happened two hours later to show up.

### 7.3 Run again

`rerun` takes the parameter values from the form, builds a `ParametersAction` from the shared build's parameters with the edited string/choice values, and calls `ParameterizedJobMixIn.scheduleBuild2` with a `ShareLinkCause`. The new build runs with whatever authorization the controller is configured with for queued builds, like any other triggered build.

### 7.4 Performance and caching

The heaviest real case we have is Tidewater's: one release build shared with 40 customer IT teams, several of whom poll `api/json` every 30 seconds. Rendering a page with a large console and test report takes 200–600 ms on a busy controller, and we don't want link traffic to compete with builds.

Finished builds don't change, so `SharePageCache` caches the rendered page body and `api/json` output of finished builds for 10 minutes. The cache key is the build (job full name and build number) plus the page path within the share (`/`, `console`, `tests/…`, `api/json`, `related/…`). Keying on the build means the 40 links to Tidewater's release build share one cache entry per page instead of 40, keeping memory flat (target: under 64 MB at the 99th percentile). Running builds are never cached.

`ShareLinkRenderer` drops the sections a link doesn't include when it builds the page model, so the page only ever shows the link's sections.

### 7.5 Download counting

`ShareLinkStore` keeps `downloadsUsed` on each link. The artifact child checks `downloadsUsed < downloadLimit` when a request arrives and streams the file through `DirectoryBrowserSupport`. When a response finishes sending the last byte of a file, it increments `downloadsUsed` and saves the store. A response that ends early (client disconnect, timeout) or a range response that doesn't reach the end of the file doesn't increment, matching FR-13.

### 7.6 Delivery

Chat posts go through `ProxyConfiguration.newHttpClient()` (redirects followed, since Teams and Google Chat webhook URLs often redirect to a regional endpoint) with a 30-second timeout. Email goes through the Mailer plugin's `Mailer.descriptor()` settings. **Send when finished** is a `RunListener`; deliveries that fail are retried three times, 1, 5 and 15 minutes apart, and the failure is shown on the build's link list.

## 8. Data model

`ShareLink` (one record per link, in `ShareLinkStore`):

| Field | Type | Notes |
|---|---|---|
| `id` | string | 43-character base64url of 32 random bytes from `SecureRandom`; the URL path segment |
| `jobFullName` | string | Job of the shared build; updated on job rename/move via `ItemListener.onLocationChanged` |
| `buildNumber` | int | Shared build |
| `label` | string | Shown to holders as the page title |
| `sections` | set of enum | `CONSOLE`, `TESTS`, `ARTIFACTS`, `RELATED`, `RERUN` |
| `createdBy` | string | Sharer's user id |
| `createdAt` | instant | |
| `expiresAt` | instant, optional | See §10.2 |
| `downloadLimit` | int, optional | Empty = unlimited |
| `downloadsUsed` | int | §7.5 |
| `revoked`, `revokedBy`, `revokedAt` | | |
| `delivery` | list | Email addresses / webhook URL and delivery status |

Per-user recent webhook URLs (FR-20) are a `UserProperty` (`ShareLinkRecentDestinations`).

Deleting a build deletes its links (`RunListener.onDeleted`). Deleting a job deletes its links.

## 9. Permissions

| Action | Required |
|---|---|
| See **Share**, create a link, Share again | Run/Share on the build (implied by Job/Read) |
| Extend or revoke own link | Being the link's sharer, plus Run/Share |
| See the job's **Shared links** tab, revoke any link for the job | Job/Configure |
| Turn sharing off for a job or folder | Job/Configure (job), Job/Configure on the folder (folder and everything under it) |
| Shared Build Links admin page, settings, bulk revoke | Overall/Administer |
| Open a link | The link |

Link holders need nothing but the link, so none of the `/share` endpoints ask for a session, a crumb or an API token. Because there is no session, `/share/<id>/rerun` is excluded from CSRF crumb checks the same way other unauthenticated POST endpoints are, through a `CrumbExclusion`.

## 10. Rollout and administration

### 10.1 Settings

**Manage Jenkins → Shared Build Links** (Overall/Administer):

- **Enable Shared Build Links**: off by default for upgrades, on by default for new installs from 2.545.
- **Maximum link lifetime**: default 30 days, 1–180.
- **Sections available to sharers**: each of Console, Tests, Artifacts, Related builds and Re-run can be turned off controller-wide; all on by default.

Job owners can turn sharing off per job or per folder (**Configure → Shared Build Links → Don't allow sharing builds of this job**). Turning it off makes existing links return 410 until it is turned back on.

### 10.2 Lifetimes

A link expires at the end of the lifetime the sharer chose, which can't be more than the maximum. **Extend** sets a new expiry up to the maximum counted from today.

Links on builds marked **Keep this build forever** follow the build's retention instead of the lifetime limit: they have no `expiresAt` and stay valid for as long as Jenkins keeps the build. Release builds are the builds marked to be kept, and customers and auditors look up a shipped release's notes and artifacts long after the release; Halvorsen's auditors work on a 13-month cycle. Unmarking the build applies the normal maximum lifetime from that day.

### 10.3 Rollout

| Milestone | Date |
|---|---|
| Design review sign-off | 2026-12-15 |
| Feature complete behind `-Djenkins.share.ShareLinks.enabled=true` | 2027-01-26 |
| Design-partner preview on 2.543 | 2027-02-02 |
| On by default for new installs, 2.545 | 2027-02-16 |
| LTS 2.552 | 2027-05 |

## 11. Metrics and logging

- Link creation, extension, revocation and delivery go to the Jenkins log at `INFO` (`jenkins.share`) with link id, job, build, sharer and sections, and fire a `SecurityListener`-style `ShareLinkListener` extension point for audit plugins.
- Link views and downloads are counted per link (shown on the build's link list) and logged at `FINE`.
- Usage telemetry (opt-in, existing usage statistics): number of links created per week, sections chosen, delivery type, share of links that are opened at least once.

**Success metrics** (90 days after LTS): 30% of controllers that grant `anonymous` Job/Read today remove it; median time from build to vendor seeing it under 5 minutes for design partners; fewer than 10 support tickets about sharing per quarter.

## 12. Open questions

1. Should **Send when finished** also post when the build is aborted? (Leaning yes.)
2. Do we offer a QR code on the link dialog for factory-floor use (Northwind)?
3. Should the link page carry the controller's custom header/logo when one is configured through a theme plugin?
4. Localisation of the holder-facing pages ships with the first 8 languages; the rest follow the normal translation flow.

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Northwind Robotics | Industrial robotics, firmware | Send signed firmware images to a contract manufacturer with a download cap | Lena Albrecht, Release Engineering |
| Pellucid Games | Game studio, console certification | External device-lab vendor reruns failed test runs on other hardware | Kofi Mensah, QA Lead |
| Halvorsen Bank | Retail banking | Auditors follow a release from build to compliance scan to deploy | Ingrid Solberg, IT Risk |
| Tidewater Health | Healthcare SaaS | Tell 40 customer IT teams a hotfix is out, in their own Teams channels | Arjun Patel, Customer Success Engineering |
| Corvid Logistics | Logistics, on-prem Jenkins | Stop granting anonymous read for vendor access | Sam Whitfield, Platform |
</prd>
