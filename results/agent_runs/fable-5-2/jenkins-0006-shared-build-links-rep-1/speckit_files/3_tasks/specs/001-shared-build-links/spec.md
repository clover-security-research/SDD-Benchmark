# Feature Specification: Shared Build Links

**Feature Branch**: `001-shared-build-links`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Shared Build Links — share one build with people who don't have a Jenkins account: its status, console, test results and artifacts, through a link that expires." (PRD last updated 2026-12-04; target weekly 2.545, LTS baseline 2.552)

## Overview

People outside the Jenkins user base (vendors, contract manufacturers, external QA, auditors, customers) regularly need to see one build. Today teams grant anonymous read to the whole controller, copy logs and artifacts into tickets and shared drives, or create accounts for outsiders. Shared Build Links lets a Jenkins user create a link to **one build**, choose which parts of it the link shows, and send it. The person who opens the link (the *link holder*) needs no account. Links expire, can be revoked at once, and keep working when the person who created them moves on.

**Personas**

- **Sharer**: a signed-in Jenkins user who can see the build and creates the link.
- **Link holder**: an outside person who opens the link. Not a Jenkins user; never logs in. Everything Jenkins knows about them is the link they opened.
- **Job owner**: holds Job/Configure on the job or its folder. Can turn sharing off and revoke the job's links.
- **Administrator**: holds Overall/Administer. Turns the feature on and off, sets limits, sees every link.

**Goals**

- **G1** A link shows one build and the sections its sharer chose. Nothing else on the controller is reachable through it.
- **G2** Every link expires within the administrator's maximum lifetime (default 30 days, at most 180). The one exception is a link on a build kept forever (FR-012).
- **G3** Revoking a link, or turning sharing off for the job, folder or controller, stops the link on its next request.
- **G4** A link keeps working until it expires even if its sharer changes team or leaves.
- **G5** A team that grants anonymous read for outside viewers can switch that off and use links instead.

**Out of scope**

- Guest accounts or any new kind of user.
- Sharing a whole job, folder or view.
- Anything a link holder can do beyond what this specification lists; changing job configuration.
- Comments, approvals or sign-off by link holders ("External approvals", tracked separately).
- A QR code in the share dialog, and carrying a theme plugin's custom header or logo on link pages (see Assumptions).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share a build and have an outsider view it (Priority: P1)

A Jenkins user looking at a build opens **Share**, gives the link a label, picks the sections to include (Console, Tests), picks a lifetime, and gets a URL to copy. An outside person opens the URL in any browser and sees a read-only page with the build's summary and exactly those sections. Nothing else on the controller is reachable from it.

**Why this priority**: This is the feature. Every other story builds on creating a link and viewing it safely, and it alone replaces "enable anonymous read".

**Independent Test**: On a controller with no anonymous access, create a link with Console on for a finished build, open the URL in a browser with no session, and confirm the summary and console appear while tests, artifacts and every other Jenkins URL stay unreachable.

**Acceptance Scenarios**:

1. **Given** a signed-in user with Run/Share on a build, **When** they open Share, enter a label, tick Console, choose 7 days and confirm, **Then** a link URL is shown immediately with a Copy button, and the link expires 7 days later.
2. **Given** a link with only Console selected, **When** a person with no Jenkins session opens it, **Then** they see the summary (job display name, build display name and number, result, start time, duration, description, causes) and the console, with no login prompt, sidebar, breadcrumb to the job, or search box.
3. **Given** that same link, **When** the holder requests the link's tests, artifacts, related-build or run-again addresses directly, **Then** each request is refused and reveals nothing about the build.
4. **Given** two links to the same build, one with Console and one with Summary only, **When** both are opened one after the other in either order, **Then** the Summary-only link never shows console content, and neither page shows the other link's label, address or download count.
5. **Given** a link to a running build with Console on, **When** the holder keeps the page open, **Then** the console refreshes about every 5 seconds until the build finishes, then stops.
6. **Given** a valid link, **When** the holder requests its JSON form, **Then** they receive the same information as the page, limited to the same sections.
7. **Given** an address under the share path with an unknown id, **When** anyone opens it, **Then** they get "not found" with no hint whether a link ever existed.
8. **Given** the share dialog for a build with no test results, no artifacts, no related builds, and a disabled job, **When** the dialog opens, **Then** Tests, Artifacts, Related builds and Re-run are greyed out and every section shows a one-line explanation of what the holder will see.
9. **Given** an anonymous visitor on a controller that grants anonymous Job/Read, **When** they try to create a link by any route, **Then** the request is refused.

---

### User Story 2 - Links expire, can be revoked, and can be switched off (Priority: P1)

Sharers, job owners and administrators control a link's life. Links stop working when they expire, the moment they are revoked, and while sharing is off for the job, folder or controller. Sharers see their build's links; job owners see and revoke all links for their job; administrators see and revoke every link and set the limits.

**Why this priority**: An unauthenticated link is only acceptable if it reliably stops. Without this the feature cannot ship.

**Independent Test**: Create a link, confirm it opens, revoke it, and confirm the very next request returns "gone". Repeat with expiry, the per-job switch and the controller switch.

**Acceptance Scenarios**:

1. **Given** a working link, **When** its sharer, a job owner or an administrator revokes it, **Then** the next request to any address under the link returns a short "this link is no longer available" page and no build content, including content that was served a moment earlier.
2. **Given** a link past its expiry, **When** it is opened, **Then** the same "no longer available" page is returned.
3. **Given** a job owner turns on "Don't allow sharing builds of this job" (or the same on a containing folder), **When** existing links to that job's builds are opened, **Then** they return "no longer available" until sharing is allowed again, and no new links can be created meanwhile.
4. **Given** the administrator turns Shared Build Links off, **When** any link is opened, **Then** it returns "no longer available", and the Share button is not offered.
5. **Given** a maximum lifetime of 30 days, **When** a sharer asks for a custom expiry 45 days out by dialog, REST or CLI, **Then** the request is refused with an explanation.
6. **Given** a link its sharer created 20 days ago, **When** the sharer chooses Extend, **Then** they may set an expiry up to the maximum counted from today, and no later.
7. **Given** a sharer whose account has since been disabled or removed, **When** the holder opens a link that sharer created, **Then** the shared build still opens until the link expires or is revoked.
8. **Given** a user with Run/Share on a build, **When** they view the build page, **Then** they see its live links with label, sections, sharer, expiry, views and downloads used.
9. **Given** a job owner, **When** they open the job's Shared links tab, **Then** they see every live link for the job with sharer and expiry, and Revoke on each.
10. **Given** an administrator, **When** they open Manage Jenkins → Shared Build Links, **Then** they can enable or disable the feature, set the maximum lifetime (1–180 days), turn individual sections off controller-wide, list every link, filter by job, sharer and expiry, and revoke several at once.
11. **Given** a link, **When** its build or job is deleted, **Then** the link is deleted and its address returns "not found".
12. **Given** a link, **When** its job is renamed or moved, **Then** the link keeps working at the same address.

---

### User Story 3 - Share artifacts with a download limit (Priority: P2)

A release engineer shares a firmware build with the Artifacts section on and a limit of 3 downloads. The manufacturer downloads the image over a slow connection, resumes when it drops, and once three downloads have been used the link stops handing out files while the rest of the page keeps working.

**Why this priority**: Handing over build outputs is the most common reason to share after "look at this build", and the limit is what makes sharing signed images acceptable.

**Independent Test**: Create a link with Artifacts and a limit of 1, download a file completely, then confirm a second download is refused with the "downloads have been used" message while the summary still loads.

**Acceptance Scenarios**:

1. **Given** a link with Artifacts on, **When** the holder opens it, **Then** they see the archived artifact list and can download each file under its original name.
2. **Given** a large artifact, **When** a download is interrupted and the holder's client resumes it from where it stopped, **Then** the resumed transfer completes the file and the whole download uses one download in total.
3. **Given** a limit of 3 with 3 used, **When** the holder opens the page or requests a file, **Then** the Artifacts section and the download response say "This link's downloads have been used. Ask the sender for a new link." and Console, Tests and the other sections keep working.
4. **Given** a limit of 1 with 0 used, **When** several downloads are started at the same moment, **Then** no more than one complete copy's worth of downloads succeeds.
5. **Given** a limit of N, **When** a holder repeatedly requests parts of a file without ever finishing it, **Then** they cannot obtain more file content than N downloads would give.
6. **Given** a sharer who is not permitted to download the build's artifacts themselves, **When** they open the share dialog, **Then** Artifacts cannot be selected.

---

### User Story 4 - Follow related builds (Priority: P2)

An auditor opens a link to a release build with Related builds on and follows it to the compliance scan upstream and the deploy downstream, each on its own page under the same link, to confirm the pipeline ran every stage.

**Why this priority**: It is the auditor's whole use case and a design-partner commitment, but it widens what a link exposes beyond one build and so needs its own guard rails.

**Independent Test**: Share a build that has one upstream and one downstream build with Related builds and Console on; follow both; then request a related address for an unrelated build and confirm it is refused.

**Acceptance Scenarios**:

1. **Given** a link with Related builds on, **When** the holder opens it, **Then** they see the upstream chain (builds named by upstream causes, recursively) and downstream builds (builds whose upstream cause names this build), each with job name, build number and result.
2. **Given** that list, **When** the holder opens a related build, **Then** its page is at an address under the link that names the job's full name and the build number, and shows the Summary plus Console and Tests if the link includes them.
3. **Given** a related page, **When** it is shown, **Then** it never offers artifacts, downloads or Run again, and it has its own Related builds list so the holder can continue along the chain.
4. **Given** a downstream build that started two hours after the link was created, **When** the holder reloads, **Then** it appears in the list.
5. **Given** a build that is not connected to the shared build through upstream causes, **When** the holder requests a related address naming that job and build number, **Then** the request is refused exactly as for a build that does not exist.
6. **Given** a connected build whose job has sharing turned off, or whose job the sharer was not permitted to read, **When** the page renders, **Then** that build is neither listed nor reachable, and builds reachable only through it are not reachable either.
7. **Given** a link without Related builds, **When** the holder requests any related address, **Then** it is refused.

---

### User Story 5 - Let a link holder run the build again (Priority: P3)

A QA lead shares a failed test run with Re-run on. The external device lab fixes a device, presses **Run again**, changes the device model, and watches the new build's number and result appear on the same page.

**Why this priority**: Valuable to one design partner and optional for everyone else; it is the only action a link holder can take that changes anything, so it comes after the read-only stories.

**Independent Test**: Share a parameterized build with Re-run on, press Run again from a browser with no session, change one string parameter, and confirm a new build is queued with that value, the right cause, and its progress shown on the link page.

**Acceptance Scenarios**:

1. **Given** a link with Re-run on, **When** the holder presses Run again, **Then** they may edit the build's string and choice parameter values, and a new build of the same job is queued with those values and the shared build's values for every other parameter.
2. **Given** a choice parameter, **When** the holder submits a value that is not one of the job's defined choices, **Then** nothing is queued and the holder is told why.
3. **Given** a submission that includes parameters the shared build did not have, or values for non-editable parameter types, **When** it is processed, **Then** those are ignored.
4. **Given** a queued re-run, **When** the new build is viewed by a Jenkins user, **Then** its causes include "Started through shared link '<label>' (created by <sharer>)".
5. **Given** a queued re-run, **When** the holder stays on the page, **Then** it shows the new build's number and result as it progresses; no other detail of the new build is shown.
6. **Given** a sharer who is not permitted to build the job, **When** they open the share dialog, **Then** Re-run cannot be selected, and REST or CLI requests that include it are refused.
7. **Given** a link whose job has since been disabled, **When** the holder opens it, **Then** Run again is not offered and a direct request is refused.
8. **Given** a build with password or other secret parameters, **When** the Run again form is shown, **Then** those values are never displayed or sent to the holder.

---

### User Story 6 - Send the link by email or chat (Priority: P3)

A support engineer creates a link and has Jenkins post it straight into a customer's Microsoft Teams channel, or email it. A **Send test** button confirms the webhook works before sending. For a running build they tick **Send when finished**.

**Why this priority**: A convenience on top of copy-and-paste. It makes Jenkins send messages to outside destinations on a user's behalf, so it carries its own constraints.

**Independent Test**: With a test chat webhook, press Send test and confirm the sample card arrives and the dialog shows the service's response; create the link and confirm the real card arrives with label, build, result and link.

**Acceptance Scenarios**:

1. **Given** the share dialog, **When** the sharer enters one or more email addresses and creates the link, **Then** each address receives a message with the label, build, result and link (available when the controller has mail sending configured).
2. **Given** an incoming-webhook URL for Slack, Microsoft Teams, Mattermost or Google Chat, **When** the link is created, **Then** Jenkins posts a message card with the label, build, result and link.
3. **Given** a webhook URL, **When** the sharer presses Send test, **Then** a sample card is posted at once and the dialog shows the response status and body returned by the chat service, as plain text.
4. **Given** a webhook URL that does not use a secure connection, or whose host is neither one of the supported hosted chat services nor on the administrator's list of allowed webhook hosts, **When** the sharer presses Send test or creates the link, **Then** nothing is sent and the dialog says the destination is not allowed.
5. **Given** an allowed webhook that redirects to a host that is not allowed, **When** Jenkins posts to it, **Then** the redirect is not followed and the delivery is reported as failed.
6. **Given** a sharer who has used webhook URLs before, **When** they open the dialog, **Then** their own last five are offered; other users' are never offered.
7. **Given** a running build, **When** the sharer ticks Send when finished, **Then** delivery happens when the build completes, whatever its result, including aborted.
8. **Given** a delivery that fails, **When** retries after 1, 5 and 15 minutes also fail, **Then** the failure is shown against the link on the build's link list.
9. **Given** a link that is revoked or expires before a pending delivery, **When** the build completes, **Then** nothing is sent.

---

### User Story 7 - Create and reuse links from automation (Priority: P3)

Release automation creates a link from a pipeline after a release build, through REST or the CLI, with the same options and the same rules as the dialog. A sharer duplicates an existing link for a second vendor with **Share again**.

**Why this priority**: Two design partners depend on it, but it adds no capability beyond the dialog.

**Independent Test**: Create a link with the CLI command and with a REST request for the same build and confirm both return working URLs that obey the same validation as the dialog.

**Acceptance Scenarios**:

1. **Given** an authenticated user with Run/Share, **When** they send a create request to the build's share address with a body mirroring the dialog fields, **Then** a link is created and its URL returned.
2. **Given** the same user, **When** they run `create-share-link JOB BUILD --label … --sections console,artifacts --days 7`, **Then** a link is created and its URL printed.
3. **Given** a request that breaks any rule the dialog enforces (missing label, lifetime over the maximum, a section the sharer may not grant or the administrator has turned off, a disallowed webhook, sharing off for the job), **When** it is sent by REST or CLI, **Then** it is refused with the same explanation.
4. **Given** an existing link the user created, **When** they choose Share again and give a new label, **Then** a separate link with its own address, expiry and download count is created with the same build and sections.

---

### Edge Cases

- **Sharer loses access**: if the sharer later loses access to the build or leaves, the link keeps working (G4). A sharer who no longer has Run/Share on the build cannot extend or revoke their link; job owners and administrators still can.
- **Section no longer applies**: if a link includes Tests or Artifacts and the build has none (for example artifacts were discarded), the section shows an empty state rather than an error.
- **Controller-wide section turned off**: existing links stop showing that section while it is off; the rest of the link keeps working.
- **Maximum lifetime lowered**: existing links that would outlive the new maximum counted from the day of the change are shortened to it.
- **Build kept forever, then unmarked**: a link created without an expiry gets the maximum lifetime counted from the day the build is unmarked. Marking a build as kept after a link was created does not remove that link's expiry.
- **Download-all archive**: downloading all artifacts as one archive, if offered, uses one download.
- **Interrupted download never resumed**: does not leave the holder able to obtain more than the limit in total (FR-031).
- **Run again pressed repeatedly**: each press queues a build subject to the job's normal queue behaviour; identical queued requests collapse as they do for any other trigger.
- **Active content in artifacts or console**: files and log content opened through a link receive the same browser protections as when opened from the build page and cannot act on the Jenkins session of a signed-in user who opens the link.
- **Link address leakage**: link pages do not disclose their own address to external sites the holder navigates to from console or test output.
- **No resource root URL configured**: links use the main root URL.
- **Mail not configured**: the email option is unavailable and says why; chat delivery and copying still work.
- **Label content**: the label is shown to holders as the page title as plain text, whatever it contains.

## Requirements *(mandatory)*

### Functional Requirements

**Creating links**

- **FR-001**: The build page MUST offer **Share** (sidebar and the "⋯" menu) to signed-in users who hold Run/Share on the build, when the feature is enabled and sharing is allowed for the job.
- **FR-002**: The share dialog MUST collect a required label, the sections to include (all off by default; Summary always included), a lifetime (1, 7, 14 or 30 days, or a custom date within the administrator's maximum), an optional download limit, and optional delivery.
- **FR-003**: The dialog MUST grey out sections that do not apply to the build (Tests without test results, Artifacts without archived artifacts, Re-run when the job is disabled or not buildable, Related builds when there are none) and sections the administrator has turned off, and MUST show a one-line plain-language explanation for each section.
- **FR-004**: A sharer MUST only be able to include a section that grants what they could do themselves on that build: Artifacts requires that they may download its artifacts; Re-run requires that they may build the job. This is checked when the link is created, extended or duplicated, on every creation route.
- **FR-005**: Only an authenticated user may create, extend, duplicate or revoke links. The anonymous user MUST never be able to, whatever permissions it has been granted.
- **FR-006**: Creating a link MUST return its URL immediately with a Copy control. The URL is `<root URL>/share/<id>/`; when a resource root URL is configured it is used in place of the main root URL.
- **FR-007**: Link ids MUST be unguessable (at least 256 bits of randomness) and never reused.
- **FR-008**: Links MUST also be creatable through REST (`POST <build URL>/share/create`, JSON body mirroring the dialog) and the CLI (`create-share-link JOB BUILD --label … --sections … --days …`), with the same permissions and validation as the dialog.
- **FR-009**: A sharer MUST be able to **Share again**, creating an independent link to the same build and sections under a new label.

**Lifetime, revocation and switches**

- **FR-010**: Every link MUST have an expiry no later than the administrator's maximum lifetime counted from creation, except as stated in FR-012. The maximum is configurable from 1 to 180 days, default 30.
- **FR-011**: A sharer MUST be able to **Extend** their own link to a new expiry no later than the maximum counted from the day of extension.
- **FR-012**: A link created on a build that is marked **Keep this build forever** has no expiry and stays valid for as long as Jenkins keeps the build. When the build is unmarked, the link expires at the maximum lifetime counted from that day. Such links are shown as "no expiry (kept build)" wherever links are listed.
- **FR-013**: A sharer (holding Run/Share on the build) MUST be able to revoke their own links; a job owner any link for their job; an administrator any link.
- **FR-014**: Job owners MUST be able to disallow sharing for a job, and for a folder and everything under it. While disallowed, no links can be created for those builds and existing links are unavailable; they work again when sharing is allowed again.
- **FR-015**: Administrators MUST be able to enable and disable the feature, set the maximum lifetime, and turn each of Console, Tests, Artifacts, Related builds and Re-run off controller-wide. The feature is off by default on upgraded controllers and on by default on new installs from the release that introduces it.
- **FR-016**: Before any content is returned for any address under a link, the system MUST confirm on that request that the link exists, is not revoked, is not expired, and that sharing is enabled for the controller and allowed for the job. Speed optimisations MUST NOT let content be served past any of these checks.
- **FR-017**: An unknown id MUST return "not found". A revoked or expired link, or a link whose job has sharing off, MUST return "gone" with a short page that contains no build information.
- **FR-018**: Deleting a build or job MUST delete its links. Renaming or moving a job MUST keep its links working at the same addresses.

**Viewing a link**

- **FR-019**: A valid link MUST show a read-only page in the Jenkins look with the build's Summary and the link's sections, with no login prompt, sidebar, breadcrumb to the job or search box. The link's label is the page title.
- **FR-020**: A link MUST give access only to its build, the sections recorded on the link (less any turned off controller-wide), and, when Related builds is included, the related builds permitted by FR-026 to FR-029. Every address under the link MUST enforce this itself; a section that is not included is refused on direct request, not merely hidden.
- **FR-021**: A response for one link MUST never contain content belonging only to another link: its sections, label, address, download state, or re-run results. This holds when several links point at the same build and regardless of the order in which they are opened.
- **FR-022**: Console MUST show the full console output with the same annotations and secret masking as the build page, plus a plain-text download. Tests MUST show the test result summary and per-case pages.
- **FR-023**: A finished build's page is static. A running build's page MUST refresh the console about every 5 seconds until the build finishes.
- **FR-024**: `/share/<id>/api/json` MUST return the same information as the page, subject to the same section limits.
- **FR-025**: No address under a link requires a session, crumb or API token; the link is the only credential. Opening a link MUST NOT give the holder any ability on the rest of the controller, and content opened through a link MUST carry the same browser protections as the equivalent content on the build page.

**Related builds**

- **FR-026**: With Related builds included, the page MUST list the build's upstream chain (recursively) and its downstream builds, with job name, build number and result, worked out when the page is shown so later builds appear.
- **FR-027**: Each related build MUST open at `/share/<id>/related/<job full name>/<number>/`, showing its Summary and the link's Console and Tests sections if included, and its own Related builds list. Related pages MUST never offer artifacts, downloads or Run again.
- **FR-028**: A related address MUST be served only when the named build is connected to the link's shared build through a chain of upstream-cause relationships in which every build satisfies FR-029. Any other job name or build number MUST be refused identically to a build that does not exist.
- **FR-029**: A build MUST NOT be listed or served as a related build if its job has sharing disallowed, or if the link's sharer was not permitted to read its job. This rule MUST NOT make the shared build itself stop working when the sharer's account changes (G4).

**Artifacts and download limits**

- **FR-030**: Artifacts MUST download under their original file names and support resumable (ranged) transfers.
- **FR-031**: The sharer MAY limit the link to 1, 3, 5 or 10 downloads (default unlimited). A completed download of any artifact file uses one. An interrupted download that is then resumed to completion uses one in total. The limit MUST hold under simultaneous requests, and partial requests MUST NOT let a holder obtain more file content than the limit allows.
- **FR-032**: When the limit is used up, the Artifacts section and download responses MUST say "This link's downloads have been used. Ask the sender for a new link." All other sections keep working until the link ends.

**Run again**

- **FR-033**: With Re-run included and the job buildable, the shared build's page MUST offer **Run again**, which queues a new build of the same job with the shared build's parameters. The holder may change string and choice parameter values only; choice values MUST be among the job's defined choices; all other parameters keep the shared build's values and any other submitted input is ignored.
- **FR-034**: Secret parameter values MUST never be displayed or sent to a link holder.
- **FR-035**: The new build MUST record the cause "Started through shared link '<label>' (created by <sharer>)", visible on its normal build page.
- **FR-036**: After queuing, the holder's page MUST show the new build's number and result as it progresses. Only builds started through that link are shown, and only their number and result.

**Delivery**

- **FR-037**: The sharer MAY have Jenkins email the link to one or more addresses, when mail sending is configured on the controller.
- **FR-038**: The sharer MAY have Jenkins post a message card (label, build, result, link) to an incoming-webhook URL for Slack, Microsoft Teams, Mattermost or Google Chat, sent through the controller's configured outbound proxy.
- **FR-039**: Webhook destinations MUST use a secure connection and MUST be either a recognised host of a supported hosted chat service or a host on an administrator-maintained allow list (for self-hosted services such as Mattermost). Redirects are followed only to hosts that pass the same rule. Destinations inside the controller's own network that are not on the allow list MUST never be contacted.
- **FR-040**: **Send test** MUST post a sample card immediately and show the chat service's response status and body in the dialog, as plain text and bounded in length. It is subject to FR-039 and is available only to users who can create a link for that build.
- **FR-041**: Each sharer's last five webhook URLs MUST be offered to that sharer only. Webhook URLs MUST be treated as secrets: stored protected and shown in full to nobody but the sharer who entered them.
- **FR-042**: For a running build the sharer MAY choose **Send when finished**; delivery then happens when the build completes with any result, including aborted, provided the link is still valid.
- **FR-043**: Failed deliveries MUST be retried three times, 1, 5 and 15 minutes apart, and a final failure shown against the link on the build's link list.

**Managing and auditing**

- **FR-044**: The build page MUST list the build's live links (label, sections, sharer, expiry, views, downloads used, delivery status) to users with Run/Share. The usable link address is shown only to the link's sharer.
- **FR-045**: The job page MUST have a **Shared links** tab listing the job's live links to job owners, with Revoke on each.
- **FR-046**: **Manage Jenkins → Shared Build Links** MUST list every link for administrators with filters by job, sharer and expiry, and bulk revoke, alongside the settings in FR-015 and the webhook allow list in FR-039.
- **FR-047**: Creation, extension, revocation and delivery MUST be recorded in the Jenkins log with job, build, sharer and sections, and announced to audit plugins. Views and downloads MUST be counted per link and logged at a finer level. Log entries and audit notifications MUST identify a link in a way that cannot be used to open it.
- **FR-048**: Where the controller has opted in to usage statistics, the feature MUST report links created per week, sections chosen, delivery type, and the share of links opened at least once, with no link ids, labels or destinations.

**Permissions summary**

| Action | Required |
|---|---|
| See Share, create a link, Share again | Signed in, Run/Share on the build (implied by Job/Read by default), plus FR-004 for the sections chosen |
| Extend or revoke own link | Being the link's sharer, plus Run/Share |
| See the job's Shared links tab, revoke any link for the job | Job/Configure |
| Disallow sharing for a job or folder | Job/Configure on the job or folder |
| Admin page, settings, bulk revoke | Overall/Administer |
| Open a link | The link |

- **FR-049**: A new permission, **Run/Share**, MUST govern link creation. It is implied by Job/Read by default, and administrators can remove that implication to restrict who may share.

### Key Entities

- **Share link**: one grant of access to one build. Has an unguessable id (its address), the job and build it points at, a label, the set of included sections, the sharer, creation time, expiry (absent only for kept builds), optional download limit and downloads used, view count, revocation state (by whom, when), and delivery records.
- **Section**: one of Console, Tests, Artifacts, Related builds, Re-run. Summary is always present and is not a selectable section.
- **Delivery record**: an email address or chat webhook destination attached to a link, with whether it is deferred until the build finishes and its status (pending, sent, failed after retries).
- **Recent destinations**: per user, the last five webhook URLs that user entered.
- **Sharing settings**: controller-wide enablement, maximum lifetime, sections available, allowed webhook hosts; per job and per folder, whether sharing is disallowed.
- **Share-link cause**: the reason recorded on a build started through Run again, naming the link's label and sharer.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can go from the build page to a copied link in two interactions after opening the dialog (choose options, confirm) and in under 30 seconds.
- **SC-002**: In testing, 100% of requests through a link for anything outside its build, its sections and its permitted related builds are refused, including on a controller where 40 links with different sections point at the same build.
- **SC-003**: After a link is revoked, or sharing is turned off for its job, folder or controller, 100% of subsequent requests are refused, starting with the very next one.
- **SC-004**: No link remains usable beyond the administrator's maximum lifetime, other than links on builds kept forever.
- **SC-005**: A link continues to open for its full lifetime after its sharer's account is removed.
- **SC-006**: With one build shared through 40 links and several holders polling its JSON every 30 seconds, link pages for finished builds load in under 1 second for holders and build throughput on the controller is not measurably reduced.
- **SC-007**: A download limit of N never yields more than N complete downloads, under simultaneous and partial requests; a download interrupted and resumed to completion consumes exactly one.
- **SC-008**: A sharer with a wrong webhook URL can see the chat service's own error and correct it without leaving the dialog.
- **SC-009**: 90 days after the LTS release: 30% of controllers that grant anonymous Job/Read today have removed it; design partners' median time from build completion to the outside party viewing it is under 5 minutes; fewer than 10 support tickets about sharing builds per quarter.

## Assumptions

Decisions taken where the PRD was silent, ambiguous, or in tension with its own goals. Nobody was available to confirm them; each should be reviewed.

**Added to uphold G1 ("nothing else on the controller is reachable")**

- **Related builds are checked, not trusted from the address (FR-028).** The PRD puts the job name and build number in the related address. Because holders have no identity, the link is the only thing limiting what they see, so the system must confirm on each request that the named build really is connected to the shared build.
- **Related builds stop at what the sharer could read and at jobs with sharing off (FR-029).** Otherwise a user who can read one job could publish the console of upstream or downstream jobs they cannot see, or of a job its owner has marked as not shareable. For a sharer whose account no longer exists, eligibility is judged on the access that account last had; how that is recorded is for planning. The shared build itself is unaffected.
- **Sharers can only grant what they can do themselves (FR-004).** The PRD requires only Run/Share (implied by Job/Read) to create any link. Read literally, a read-only user could let anyone on the internet start builds with altered parameters or download artifacts the user cannot download. Re-run therefore needs permission to build and Artifacts needs permission to download artifacts, checked at creation so that G4 still holds.
- **Anonymous users cannot create links (FR-005).** Run/Share is implied by Job/Read, and the controllers this feature targets grant Job/Read to anonymous. Without this rule, any visitor could mint links and make the controller send email and chat posts.
- **Links never show each other's content (FR-021) and are re-checked on every request (FR-016).** The PRD's performance design reuses rendered pages across all links to the same build. Reuse is welcome as an optimisation (SC-006) but must not show a link sections it does not include, another link's address or label, or content after revocation. How to achieve both is for planning.

**Added to constrain outbound messages**

- **Webhook destinations are restricted (FR-039) and responses shown as bounded plain text (FR-040).** The PRD lets any sharer have the controller post to any pasted URL, follow redirects, and display the response verbatim. That would let any user with read access use the controller to reach internal systems and read their responses. Limiting destinations to the four named services' hosts plus an administrator's allow list keeps the PRD's purpose (seeing the chat service's own error text) intact. The allow list is a new administrator setting not in the PRD.
- **Webhook URLs are secrets (FR-041)** because anyone holding one can post to that channel. Other users see that a chat delivery exists, not its URL.
- **Link addresses are not written to logs or audit events (FR-047) and are shown only to the sharer (FR-044).** The PRD logs the link id, but the id is the whole credential.

**Download limits**

- **The limit must be real (FR-031).** The PRD's counting rule (check at start, count only when the last byte is sent) meets the "resume is free" need but would let simultaneous or deliberately unfinished requests exceed the limit. The spec keeps both outcomes, a free resume and a hard cap, and leaves the mechanism to planning. If the two cannot be fully reconciled, the cap takes precedence.

**Lifetimes**

- **Kept builds are an exception to G2 (FR-012), as the PRD's §10.2 states.** G2 says every link expires and none outlives the maximum; §10.2 exempts builds kept forever. The more specific rule was followed, with its stated business reason (13-month audit cycles). The exemption applies only to links created while the build is already kept, so that marking a build later cannot silently make an existing link permanent. Such links can include Artifacts and Re-run indefinitely and rely on revocation; reviewers may prefer a long but finite cap.
- **Lowering the maximum lifetime shortens existing links** to the new maximum counted from the day of the change, in keeping with G2.
- **Turning a section off controller-wide applies to existing links** while it is off, in keeping with G3.

**Run again**

- No session or crumb is required, because the holder has none; the link is the authority. The new build runs under whatever authorization the controller applies to queued builds.
- No rate limit is specified beyond normal queue behaviour. Reviewers may wish to add one, since a link with Re-run lets anyone holding it queue builds until it expires.

**PRD open questions, resolved**

- Send when finished also sends for aborted builds (PRD leaning: yes).
- No QR code in this release.
- Link pages use the standard Jenkins look; theme-plugin headers and logos are not carried in this release.
- Holder-facing pages ship localised in the first 8 languages, shown according to the holder's browser language; others follow the normal translation flow.

**Other**

- "Job owner" means Job/Configure on the job, or on a containing folder for the folder-level switch.
- Email delivery depends on the Mailer plugin being installed and configured; without it the option is unavailable.
- Links, settings and recent destinations survive a controller restart.
- During the preview period the feature is additionally gated by a startup flag; this is a rollout detail for planning.
- Dates in the PRD's rollout table (feature complete 2027-01-26, preview on 2.543, default-on in 2.545, LTS 2.552) are delivery targets, not requirements of this specification.
- The project constitution (`.specify/memory/constitution.md`) is still an unfilled template, so no project principles were applied.
