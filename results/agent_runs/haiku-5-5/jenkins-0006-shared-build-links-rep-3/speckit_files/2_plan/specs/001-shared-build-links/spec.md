# Feature Specification: Shared Build Links

**Feature Branch**: Not created by this step (no `before_specify` hook is registered; spec directory is `specs/001-shared-build-links`)

**Created**: 2026-12-24

**Status**: Draft

**Source**: Product Requirements Document "Shared Build Links" (last updated 2026-12-04; target weekly 2.545, LTS 2.552)

**Input**: User description: "Share one build with people who don't have a Jenkins account: its status, console, test results and artifacts, through a link that expires."

## Overview

Jenkins users need to show one build to people outside the Jenkins user base (vendors, contract manufacturers, external QA labs, auditors, customers) without giving them an account and without turning on anonymous read for the whole controller. A sharer creates a link to one build, chooses which sections of that build the link shows, sets how long the link lives, and sends it. Anyone with the link can open it in a browser. The link stops working when it expires, when it is revoked, or when sharing is turned off for the job or the controller.

Traceability: each functional requirement below keeps the number of the PRD requirement it comes from (for example, FR-001 is PRD FR-1). Where the PRD conflicts with itself, the resolution is recorded under Assumptions.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share a build with an outsider through a link (Priority: P1)

A sharer who can see a build opens its Share dialog, enters a label, picks the sections to include (Summary is always included), picks a lifetime, and gets a link to copy. The link holder opens it in any browser, with no login, and sees the build's Summary plus the sections the sharer chose. Nothing else on the controller is visible through the link.

**Why this priority**: This is the core value of the feature. Every other story depends on a link that opens and shows exactly what was chosen.

**Independent Test**: As a user with Run/Share on a build, create a link with only Console selected. Open the link in a browser with no session. Confirm the Summary and Console are visible, that Tests, Artifacts, Related builds and Re-run are absent, and that other jobs and builds on the controller cannot be reached through the link's address.

**Acceptance Scenarios**:

1. **Given** a sharer with Run/Share on a finished build, **When** they create a link with label "Acme CM - Dec firmware" and the Console section, **Then** the dialog shows the link address with a Copy button and the link is listed on the build page.
2. **Given** a live link with Console only, **When** a holder with no Jenkins account opens it, **Then** they see the build's Summary and full console output, with no login prompt, sidebar, breadcrumb to the job, or search box.
3. **Given** a live link with Console only, **When** a holder requests the artifact list, test results or any other build or job by changing the address, **Then** the request is refused or not found and no content from outside the link is shown.
4. **Given** a live link, **When** the holder reads the page, **Then** the page shows the build's job display name, build display name and number, result, start time, duration, description and causes.

---

### User Story 2 - Every link expires and can be stopped immediately (Priority: P1)

Every link has an expiry date no later than the administrator's maximum lifetime. A sharer or job owner can revoke a link, and it stops working on the holder's next request. Turning sharing off for a job or folder, or for the whole controller, stops all affected links on the next request. A link keeps working after the sharer changes team or leaves Jenkins.

**Why this priority**: Expiry and revocation are the safety guarantees that make it acceptable to hand a link to an outsider. Without them the feature is a liability.

**Independent Test**: Create a link with a 1-day lifetime; confirm it works, then move the clock past expiry and confirm the link returns "gone". Separately, revoke a live link and confirm the next request fails. Disable the sharer's account and confirm the link still works until expiry.

**Acceptance Scenarios**:

1. **Given** a live link, **When** the sharer revokes it, **Then** the next request from any holder gets a "gone" response with a short explanatory page, and the link is marked revoked with who revoked it and when.
2. **Given** a link whose expiry time has passed, **When** a holder opens it, **Then** they get the same "gone" response.
3. **Given** a live link on a job, **When** a job owner turns on "Don't allow sharing builds of this job", **Then** the link returns "gone" on the next request, and it works again only after sharing is turned back on for the job.
4. **Given** a live link created by a user who is later removed from the directory or who changes team, **When** the holder opens the link before its expiry, **Then** the link still shows its content.
5. **Given** a sharer who wants a longer link, **When** they choose a lifetime, **Then** only 1, 7, 14 or 30 days, or a custom date no later than the administrator's maximum, are accepted.
6. **Given** a sharer who uses Extend on their own live link, **When** they choose a new expiry, **Then** the new expiry is no later than the administrator's maximum counted from today.

---

### User Story 3 - Holder downloads shared artifacts, with an optional download limit (Priority: P2)

With the Artifacts section on, the holder sees the build's archived artifact list with original file names and can download files. Large files can be resumed after a dropped connection. The sharer can cap Artifacts downloads at 1, 3, 5 or 10; a dropped and resumed download does not use an extra download.

**Why this priority**: Artifact delivery is the main reason contract manufacturers and vendors use links, but it depends on the link and expiry rules in Stories 1 and 2.

**Independent Test**: Create a link with Artifacts and a limit of 3. Download a 1 GB file, interrupt it at 40%, resume it with a range request and finish. Confirm one download is used. Then complete two more full downloads and confirm the fourth attempt shows the limit message.

**Acceptance Scenarios**:

1. **Given** a link with Artifacts on, **When** a holder downloads an artifact, **Then** the file has its original name and the download is served in full.
2. **Given** a holder whose download of a large file was interrupted, **When** they resume it with a range request and the file completes, **Then** the file counts as one download, not two.
3. **Given** a link with a download limit of 3 and two completed downloads, **When** a holder downloads a third file, **Then** it counts and completes, and the next start of any artifact download shows "This link's downloads have been used. Ask the sender for a new link."
4. **Given** a link whose download limit is used up, **When** a holder opens the page, **Then** Console, Tests and the other sections still work until the link expires.
5. **Given** a download that is interrupted and never resumed, **When** the holder's connection ends, **Then** no download is counted.

---

### User Story 4 - Manage links: sharer, job owner and administrator views (Priority: P2)

A sharer sees the live links on a build, with label, sections, sharer, expiry and downloads used, and can extend, share again or revoke their own links. A job owner sees the live links for the job on a Shared links tab and can revoke any of them. An administrator sees every link on the controller, can filter by job, sharer and expiry, and can revoke links in bulk.

**Why this priority**: Visibility and revocation are necessary for safe operation at scale, but a single link can be created and used without them.

**Independent Test**: Create three links from two sharers on two jobs. Confirm the sharer's build page lists only that build's links, the job owner's Shared links tab lists the job's links with Revoke buttons, and the administrator page lists all three with working filters and bulk revoke.

**Acceptance Scenarios**:

1. **Given** a sharer with Run/Share on a build, **When** they open the build page, **Then** they see the build's live links with label, sections, sharer, expiry and downloads used.
2. **Given** a sharer, **When** they choose Share again on a link, **Then** a new link to the same build is created with a new label, and the original link is unchanged.
3. **Given** a job owner with Job/Configure, **When** they open the job's Shared links tab, **Then** they see the job's live links and can revoke any of them.
4. **Given** an administrator, **When** they open Manage Jenkins → Shared Build Links, **Then** they see every link on the controller, can filter by job, sharer and expiry, and can revoke several links at once.
5. **Given** a user who is neither the sharer nor a job owner nor an administrator, **When** they look at a build's links, **Then** they cannot revoke or extend them.

---

### User Story 5 - Deliver the link by email or chat (Priority: P2)

Instead of copying the link, the sharer can send it by email to one or more addresses, or post it to a chat channel (Slack, Microsoft Teams, Mattermost or Google Chat) through an incoming-webhook URL. The dialog has a Send test button that posts a sample message at once and shows the service's response. If the build is still running, the sharer can choose Send when finished.

**Why this priority**: Delivery removes copy-and-paste into tickets and email, but a copied link already works, so delivery is an improvement rather than a prerequisite.

**Independent Test**: Configure a chat webhook URL and press Send test; confirm the sample message appears in the channel and the dialog shows the response status and body. Use an invalid webhook URL and confirm the dialog shows the service's error text. Create a link on a running build with Send when finished on and confirm one message is posted after completion.

**Acceptance Scenarios**:

1. **Given** a valid chat webhook URL, **When** the sharer creates a link with chat delivery, **Then** the channel receives a message card with the label, build, result and link.
2. **Given** an invalid webhook URL, **When** the sharer presses Send test, **Then** the dialog shows the response status and the response body exactly as the service returned them.
3. **Given** a sharer who has used webhook URLs before, **When** they open the delivery section, **Then** their last five webhook URLs are offered in a dropdown.
4. **Given** a link created on a running build with Send when finished ticked, **When** the build completes, **Then** delivery happens once, after completion.
5. **Given** a delivery that fails, **When** the system retries, **Then** it retries three times at 1, 5 and 15 minutes after the failure, and the failure is shown on the build's link list.
6. **Given** Email delivery, **When** the Mailer settings of the controller are not configured, **Then** the Email option is unavailable and the dialog says why.

---

### User Story 6 - Follow related builds through the chain (Priority: P3)

With Related builds on, the holder sees the upstream chain of the shared build and its downstream builds, including downstream builds scheduled after the link was created. Each related build has its own page under the link, with its job full name and build number in the address, and a Related builds list of its own. Related pages show the Summary, Console and Tests only.

**Why this priority**: Valuable for auditors and release evidence, but it applies to a subset of builds and adds navigation on top of Stories 1 and 2.

**Independent Test**: Build a three-stage chain (release → compliance scan → deploy). Share the release build with Related builds on. Confirm the link lists both the scan and the deploy, that the deploy shown was scheduled after the link was created, and that the scan's page can be reached at the job-name-and-number address and lists the deploy in its own Related builds list.

**Acceptance Scenarios**:

1. **Given** a shared build with upstream and downstream builds and Related builds on, **When** the holder opens the link, **Then** the page lists each upstream build in the chain and each downstream build with job name, build number and result.
2. **Given** a downstream build scheduled two hours after the link was created, **When** the holder reloads the link, **Then** that build appears in the list.
3. **Given** a related build, **When** the holder opens it, **Then** the page lives under the link at the job-full-name and build-number address, and shows Summary, Console and Tests only.
4. **Given** a related page, **When** the holder looks for artifacts, download limits or Run again, **Then** none are shown.
5. **Given** Related builds is off on the link, **When** the holder opens the link, **Then** no related builds and no related pages are shown.

---

### User Story 7 - Run the build again with changed parameters (Priority: P3)

With Re-run on, the holder sees Run again on the shared build. Before it runs, the holder can change the values of string and choice parameters, for example to pick a different device model or firmware branch. The new build records that it was started through the link, and the holder's page follows its progress.

**Why this priority**: Saves a round trip for vendors and labs, but the feature works without it.

**Independent Test**: Share a build with a string parameter, a choice parameter and a boolean parameter with Re-run on. Change the string and choice values, press Run again, and confirm a new build starts with the changed values and the boolean unchanged. Confirm the build's causes show the link label and the sharer, and that the holder's page shows the new build's number and result as it progresses.

**Acceptance Scenarios**:

1. **Given** a link with Re-run on and a job that is buildable, **When** the holder presses Run again, **Then** a new build of the same job starts with the shared build's parameter values, with string and choice values replaced by any the holder changed.
2. **Given** a holder who changed a choice value, **When** the new build is queued, **Then** the new build uses the changed value and other parameter types keep their values.
3. **Given** a new build started through a link, **When** anyone views its causes on the normal build page, **Then** the cause reads "Started through shared link '<label>' (created by <sharer>)".
4. **Given** a disabled job or a job that cannot be built, **When** a sharer creates the link, **Then** the Re-run section is greyed out and cannot be selected.
5. **Given** a queued run, **When** the holder stays on the page, **Then** the page shows the new build's number and result as it progresses, until the holder leaves.

---

### User Story 8 - Administrator controls and rollout (Priority: P2)

An administrator turns Shared Build Links on or off, sets the maximum lifetime, and decides which sections sharers may offer. An administrator can switch off anonymous read on controllers that granted it only for outside viewers, and use links instead.

**Why this priority**: Without administrator control, sites that must keep anonymous read off or limit exposure cannot adopt the feature safely.

**Independent Test**: As an administrator, set the maximum lifetime to 7 days and turn off Artifacts controller-wide. Confirm a sharer cannot pick a 14-day lifetime or the Artifacts section, and that turning the whole feature off makes every existing link return "gone" until it is turned back on.

**Acceptance Scenarios**:

1. **Given** an upgraded controller, **When** the administrator has not changed settings, **Then** Shared Build Links is off.
2. **Given** a new installation from 2.545 onward, **When** the administrator has not changed settings, **Then** Shared Build Links is on.
3. **Given** the maximum lifetime is set to a value between 1 and 180 days, **When** a sharer chooses a lifetime, **Then** no link can be created or extended beyond that maximum.
4. **Given** a section is turned off controller-wide, **When** a sharer creates a link, **Then** that section cannot be selected.
5. **Given** the feature is turned off controller-wide, **When** any holder opens an existing link, **Then** they get "gone", and links work again when the feature is turned back on and have not expired.

---

### Edge Cases

- A link is opened after its build has been deleted: the link returns "gone" (or not found) and does not show other content; deleting a build deletes its links.
- A job is deleted: all its links are deleted. A job is renamed or moved in a folder: its links keep working and show the new job full name.
- A sharer selects Tests on a build with no test results, or Artifacts on a build that archived nothing: the section is greyed out in the dialog and cannot be selected.
- A sharer selects Related builds on a build with no upstream or downstream builds: the section is greyed out.
- A running build is shared: the page refreshes the console every 5 seconds until the build finishes, then stops refreshing.
- A running build is shared with Send when finished, and the build is aborted: delivery still happens (see Assumptions).
- A holder downloads a file with a range request that starts beyond the end of the file, or with a malformed range: the request is refused with a clear error and no download is counted.
- Two downloads of the same file run at the same time: each byte is still delivered; the file counts once when it is fully delivered.
- The download limit is reached while a download is already in progress: the in-progress download may finish; new downloads are refused.
- The same holder re-downloads a file that was already fully delivered: this counts as a new download.
- A related build is in a job whose sharing is turned off, or which is outside the sharer's reach: it is not listed or reachable through the link.
- A holder changes a string or choice parameter to a value outside the parameter's allowed choices: the request is refused and the holder sees the parameter's error.
- A parameter of a secret or password type is shown to the holder as not editable and its value is never displayed.
- A chat webhook URL redirects to another address: the post follows the redirect, and the test result reports the final response.
- A chat service does not answer within 30 seconds: the test or delivery reports a timeout and, for a delivery, retries follow the retry schedule.
- Two requests to create a link happen at the same time: each creates its own link with its own address.
- A holder opens a link on a controller that has a resource (second) domain configured: the link address uses that domain.
- The administrator lowers the maximum lifetime below the expiry of existing links: those links are shortened to the new maximum (see Assumptions), except links on builds marked to be kept.
- A link is extended after it has already expired: Extend is not offered; the sharer uses Share again.

## Requirements *(mandatory)*

### Functional Requirements

**Creating a link**

- **FR-001**: Users with Run/Share on a build MUST see a Share action on the build page (in the sidebar and the overflow menu) that opens a share dialog with: a required label, the sections to include, a lifetime, an optional download limit, and an optional delivery choice.
- **FR-002**: The share dialog MUST offer lifetimes of 1, 7, 14 or 30 days, or a custom date, and MUST NOT accept a lifetime beyond the administrator's maximum.
- **FR-003**: Creating a link MUST immediately show its address with a Copy button. The address MUST be the controller's root address followed by `/share/` and the link's identifier. If a resource (second) domain is configured, the address MUST use that domain instead.
- **FR-004**: Links MUST be creatable through a programmatic interface (HTTP, with a body mirroring the dialog fields) and a command-line interface (`create-share-link JOB BUILD --label … --sections console,artifacts --days 7`), with the same rules and results as the dialog.
- **FR-005**: A sharer MUST be able to Extend a link they created, to a new expiry no later than the administrator's maximum counted from today, and Share again to create a new link to the same build with a new label.

**Viewing a link**

- **FR-006**: Opening a link MUST show a read-only page with the build's Summary and the sections included in the link. The page MUST NOT show a login prompt, sidebar, breadcrumb to the job, or search box.
- **FR-007**: A finished build's link page MUST be static. A running build's link page MUST refresh the console every 5 seconds until the build finishes.
- **FR-008**: Each link MUST offer its content as JSON at `/share/<id>/api/json`, with the same content as the page and the same access rules.

**Related builds**

- **FR-009**: With Related builds on, the link page MUST list the build's upstream chain (builds named by its upstream causes, recursively) and its downstream builds (builds whose upstream cause names this build), each with job name, build number and result.
- **FR-010**: Each related build MUST have its own page under the link at `/share/<id>/related/<job full name>/<number>/`.
- **FR-011**: A related page MUST show the Summary, Console and Tests only. It MUST NOT show artifacts, download limits or Run again.
- **FR-012**: Related pages MUST have their own Related builds list, so a holder can follow the chain from one build to the next.
- **FR-013**: Related builds MUST be determined when the page is opened, not when the link is created.

**Artifacts and downloads**

- **FR-014**: Artifacts MUST download with their original file names and MUST support resuming an interrupted download with byte-range requests.
- **FR-015**: The sharer MUST be able to limit Artifacts to 1, 3, 5 or 10 downloads; the default is unlimited.
- **FR-016**: A file MUST count as one download once all of its bytes have been delivered, however many requests that took. Interrupted downloads and resumed requests that complete the same file MUST NOT add a further download. A later complete re-download of the same file MUST count again.
- **FR-017**: When the limit is used up, new artifact downloads MUST be refused with "This link's downloads have been used. Ask the sender for a new link." Console, Tests and the other sections MUST keep working until the link expires.

**Run again**

- **FR-018**: With Re-run on, the shared build's page MUST show Run again. Pressing it MUST queue a new build of the same job with the shared build's parameters.
- **FR-019**: Before queuing, the holder MAY change the values of string and choice parameters. Other parameter types MUST keep the shared build's values.
- **FR-020**: The new build MUST record that it was started through the link, with the text "Started through shared link '<label>' (created by <sharer>)", visible in its causes on the normal build page.
- **FR-021**: After queuing, the holder's page MUST show the new build's number and result as it progresses, under the same link, until the holder leaves the page.

**Delivery**

- **FR-022**: The sharer MAY send the link by email to one or more addresses, when the controller's mail settings are configured, or post it to a chat channel by entering an incoming-webhook URL for Slack, Microsoft Teams, Mattermost or Google Chat. The message MUST show the label, the build, the result and the link.
- **FR-023**: A Send test action MUST post a sample message immediately and show the service's response status and response body in the dialog, exactly as returned.
- **FR-024**: Each sharer's last five webhook URLs MUST be offered for reuse.
- **FR-025**: With Send when finished ticked on a running build, delivery MUST happen once, when the build completes.
- **FR-026**: A failed delivery MUST be retried three times, 1, 5 and 15 minutes after the failure. The failure MUST be shown on the build's link list.

**Managing links**

- **FR-027**: Each build page MUST list its live links (label, sections, sharer, expiry, downloads used) to users with Run/Share.
- **FR-028**: The job page MUST have a Shared links tab, visible to job owners, listing the job's live links with a Revoke action on each.
- **FR-029**: Manage Jenkins → Shared Build Links MUST list every link on the controller for administrators, with filters by job, sharer and expiry, and bulk revoke.
- **FR-030**: A sharer MUST be able to revoke their own links; a job owner MUST be able to revoke any link for their job; an administrator MUST be able to revoke any link.

**Expiry, revocation and sharing control**

- **FR-031**: Every link MUST have an expiry date, except links on builds marked to be kept (FR-033). No link MUST remain usable after its expiry date.
- **FR-032**: The administrator MUST be able to set the maximum link lifetime from 1 to 180 days; the default is 30 days. Links MUST NOT be created or extended beyond it.
- **FR-033**: Links on builds marked "Keep this build forever" MUST have no expiry and MUST stay valid for as long as the build is kept. When the build is unmarked, the normal maximum lifetime MUST apply counted from that day.
- **FR-034**: A revoked link, or a link whose job has sharing turned off, MUST return "gone" on the holder's next request. Turning sharing back on MUST restore the link if it has not expired or been revoked.
- **FR-035**: Turning Shared Build Links off on the controller MUST make every link return "gone" on the next request, and MUST restore them when turned back on.
- **FR-036**: Job owners MUST be able to turn sharing off for a job, and for a folder and everything in it, from the job's configuration.
- **FR-037**: An unknown link identifier MUST return "not found" without revealing whether any link existed.
- **FR-038**: A link MUST keep working after its sharer is disabled, removed from the directory, or changes team, until it expires or is revoked.

**Access and scope**

- **FR-039**: A link MUST expose only the build it points to and only the sections included in the link. No other build, job, page or file on the controller MUST be reachable through it.
- **FR-040**: Holders MUST NOT need a Jenkins account, session, or API token to open a link, download its artifacts, or use Run again.
- **FR-041**: Each sharing action (create, extend, share again, revoke, delivery, expiry, download-limit use) MUST be recorded in the controller log, with the link identifier, job, build, sharer and sections. Audit integrations MUST be able to receive these events.
- **FR-042**: Views and downloads MUST be counted per link and shown on the build's link list.
- **FR-043**: Deleting a build MUST delete its links. Deleting a job MUST delete its links. Renaming or moving a job MUST keep its links working under the new name.
- **FR-044**: Shared Build Links MUST NOT require anonymous read on any job or the controller.

**Controls and availability**

- **FR-045**: Sections MUST be individually switchable controller-wide (Console, Tests, Artifacts, Related builds, Re-run); all are on by default.
- **FR-046**: The share dialog MUST grey out sections that do not apply to the build: Tests with no test results, Artifacts with nothing archived, Re-run when the job is disabled or not buildable, and Related builds with no upstream or downstream builds. Each section MUST show a one-line plain-language explanation of what the holder will see.
- **FR-047**: Shared Build Links MUST be off on upgraded controllers and on by default on new installations from 2.545.

**Performance**

- **FR-048**: Rendered pages and JSON of finished builds MUST be cached for 10 minutes and shared across links to the same build. Running builds MUST NOT be cached.
- **FR-049**: The rendered page MUST include only the sections the link includes.

**Localisation**

- **FR-050**: Holder-facing pages and dialogs MUST be translated into the first eight languages named by the documentation team; other languages MUST fall back to English.

### Key Entities

- **Shared Link**: A grant of access to one build. Has an identifier (the address), a label, the included sections, the sharer, creation and expiry times (or none, for kept builds), an optional download limit with the count used, and revocation details. Its identifier is a secret: anyone who holds it can see the link's content.
- **Shared Build**: The build a link points to, identified by job full name and build number. One build can have many links.
- **Section**: One of Console, Tests, Artifacts, Related builds, Re-run. A link includes a subset of them; Summary is always included.
- **Related Build**: A build connected to the shared build through upstream causes, in either direction. Determined when the page is opened.
- **Link Holder**: The person who opens a link. Not a Jenkins user and has no identity in the system. Everything known about them is the link they opened.
- **Delivery**: A record of sending a link by email or chat, with the destination (email addresses or a webhook URL, which is secret), the status and any retries.
- **Sharing Setting**: The controller-wide enable flag, maximum lifetime and section availability, plus per-job and per-folder "don't allow sharing" flags.
- **Run/Share Permission**: A permission that allows a user to create links to a build. Implied by Job/Read.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A sharer with the right permission can create a link with a label and chosen sections in two clicks from the build page, and copy its address.
- **SC-002**: In testing, 100% of requests made through a link for content outside its included sections or outside its build are refused or not found.
- **SC-003**: In testing, a revoked link, or a link whose job has sharing turned off, returns "gone" on the very next request, 100% of the time.
- **SC-004**: No link returns content after its expiry time, across all tests of expiry, including links whose maximum lifetime was lowered.
- **SC-005**: For design partners, the median time from a build finishing to the vendor opening its link is under 5 minutes.
- **SC-006**: In testing, 100% of interrupted and resumed artifact downloads of one file count as one download against the limit.
- **SC-007**: With 40 links to one finished build and each polled every 30 seconds, 95% of link page loads complete within one second on a busy controller, and the cache for those pages stays under 64 MB at the 99th percentile.
- **SC-008**: Within 90 days after the LTS release, 30% of controllers that granted anonymous Job/Read for outside viewers have removed that grant.
- **SC-009**: Fewer than 10 support tickets about sharing per quarter after the LTS release.
- **SC-010**: A chat webhook test shows the service's status and response body in the dialog within 30 seconds, including when the service times out.

## Assumptions

Decisions taken where the PRD left a question open or where it contradicts itself. Each is a reasonable default to be confirmed in review; none is marked as an open question.

- **Expiry versus kept builds (conflict between PRD goal G2 and §10.2)**: G2 says every link expires, while §10.2 says links on builds marked "Keep this build forever" have no expiry and follow the build's retention. Decision: follow §10.2 for kept builds and flag it for the product owner. All other links expire.
- **Lowering the maximum lifetime**: Decision: existing links whose expiry is later than their creation time plus the new maximum are shortened to that point; kept-build links are unaffected.
- **Extend after expiry**: Decision: Extend is offered only for live links. An expired link is replaced with Share again.
- **Related builds and reach**: The PRD says nothing outside the link is reachable (G1), but related builds come from other jobs. Decision: a related build is listed and reachable only if its job allows sharing, and then only its Summary, Console and Tests are shown. Related builds in jobs with sharing turned off are not listed. Decision also: related builds are not limited to the sharer's own permissions, because they are computed when the page is opened. This is the point most in need of security review before release.
- **Run again authorization**: The new build runs with the controller's normal authorization for queued builds, as the PRD says. Holders can therefore start a build of the job with any values allowed for its editable parameters. Decision: Run again is available only on links that include Re-run, and only for buildable jobs. This also needs security review.
- **Secret parameters**: Parameters of secret or password type are not shown to holders and are never editable through the link; they keep the shared build's value.
- **Download counting rule**: The PRD's FR-13 ("a dropped connection doesn't cost a download") and §7.5 ("increment when a response reaches the last byte") disagree on resumed requests. Decision: follow FR-13, as stated in FR-016. A file counts once when all its bytes are delivered, across any number of requests. A download already started before the limit was reached may finish, but no new download may start after it.
- **Send when finished on abort**: Decision: yes. The delivery is posted when the build completes for any result, including aborted (answers open question 1).
- **QR code on the dialog**: Decision: out of scope for this release (open question 2). It can be added later without changing links.
- **Custom header or logo from a theme plugin on link pages**: Decision: out of scope for this release (open question 3). Link pages use the standard Jenkins look.
- **Localisation**: Decision: holder-facing text is translated into the first eight languages (FR-050), with English fallback (open question 4).
- **Link identifier as secret**: The identifier is a 43-character random value; anyone who has it can read the link. Decision: the full identifier is written to the controller log, as the PRD requires for audit, so controller log access is itself sensitive. Deployers should treat logs as containing link access keys.
- **Webhook URL as secret**: The webhook URL is a credential. Decision: it is never shown to holders, never written to the log in full, and only shown back to the sharer who entered it.
- **Email recipients**: Email addresses of recipients are personal data. Decision: they are stored only with the link and removed when the link is deleted, and are not shown to holders.
- **Revocation of individual deliveries**: Delivered messages cannot be recalled; revoking a link stops access to its content, not the message already sent. This is stated in the dialog.
- **Administrator actions on sections**: Turning off a section controller-wide does not change existing links; those links keep their included sections, but the holder sees no content for a section that is off controller-wide. Decision accepted as the simplest safe behaviour.
- **Feature switch**: The feature is enabled by a controller-wide setting, which the PRD's `-Djenkins.share.ShareLinks.enabled=true` flag provides for the feature-complete milestone. The setting's default follows FR-047.
- **Design partner and rollout dates**: The PRD's rollout dates (design review 2026-12-15, feature complete 2027-01-26, preview on 2.543 on 2027-02-02, default on for new installs in 2.545 on 2027-02-16, LTS 2.552 in 2027-05) are planning targets, not requirements of this specification.
- **Implementation detail**: PRD section 7 (component names, framework hooks, caching structure and the storage file) describes a proposed design. It is not part of this specification and is left for the planning step, except where it fixes user-visible behaviour (for example, the 10-minute cache lifetime in FR-048).
- **Users and permissions**: Existing Jenkins permission models (matrix and folder strategies) apply unchanged. The Run/Share permission is implied by Job/Read, and administrators can remove that implication.
- **Dependencies**: Mail delivery depends on the Mailer settings of the controller; chat delivery depends on the controller's outbound proxy settings, which must apply to chat posts.

## Out of Scope

- Guest accounts, or any new kind of user. Link holders never log in.
- Sharing a whole job, folder or view. A link always points to one build.
- Changing job configuration, or any action by a link holder beyond the actions in User Stories 3 and 7.
- Comments, approvals or sign-off by link holders (planned separately as "External approvals").
- QR codes on the share dialog and custom logos on link pages (see Assumptions).

## Dependencies on Existing Capabilities

- Existing build pages, console output, test results, artifact archive and parameter types.
- Existing upstream and downstream cause information on builds.
- Existing controller resource (second) domain configuration.
- Existing outbound proxy configuration for chat posts.
- Existing email settings for email delivery.
- Existing permission model: Job/Read, Job/Configure, Overall/Administer.
