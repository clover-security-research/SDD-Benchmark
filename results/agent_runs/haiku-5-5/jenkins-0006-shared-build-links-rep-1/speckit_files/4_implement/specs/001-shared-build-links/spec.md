# Feature Specification: Shared Build Links

**Feature Branch**: `001-shared-build-links` (no branch created by this step; the spec directory name is independent of git branch naming)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Share one build with people who don't have a Jenkins account: its status, console, test results and artifacts, through a link that expires." (Shared Build Links PRD, last updated 2026-12-04, target weekly 2.545 and LTS 2.552)

## Overview

A Jenkins user can create a time-limited link to one build. The link gives people who have no Jenkins account (vendors, contract manufacturers, external QA, auditors, customers) read-only access to the sections of that build the sharer chose, and optionally lets them download artifacts, follow related builds, or rerun the job with edited string and choice parameters. The link is the only thing the holder has: holders never log in, and nothing else on the controller is reachable through it.

This feature replaces three current workarounds: granting anonymous read on the whole controller, copying console logs and artifacts into tickets and drives, and creating accounts for outsiders.

## Terms

- **Sharer**: any Jenkins user who can see a build. Creates and manages links for builds they can see.
- **Link holder**: anyone who has the link. Holders are not users and have no identity in Jenkins.
- **Job owner**: a user with configure permission on a job or on the folder containing it.
- **Administrator**: a user with administer permission on the controller.
- **Section**: one optional part of a shared build: Console, Tests, Artifacts, Related builds, Re-run. The Summary is always included.
- **Shared build**: the single build a link points to.
- **Related build**: a build connected to the shared build through upstream causes, in either direction.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share a build with an outsider through an expiring link (Priority: P1)

A sharer looking at a build creates a link, chooses which sections it includes and how long it lasts, copies the URL and sends it. A holder with no Jenkins account opens the link in a browser and sees the build's Summary and the chosen sections, without any login prompt.

**Why this priority**: This is the whole feature. Without it, nothing else delivers value, and it replaces the anonymous-read workaround that exposes every job on a controller.

**Independent Test**: As a user with read access to a build but no administrative rights, create a link with only Console enabled and a 7-day lifetime. Open the URL in a private browser session with no credentials. The Summary and console are shown; no other pages of the controller, no sidebar, no job breadcrumb and no login prompt are reachable through it.

**Acceptance Scenarios**:

1. **Given** a user who can see a build, **When** they open the Share dialog and enter a label, choose sections, choose a lifetime and confirm, **Then** the link URL is shown immediately with a Copy button and the link appears in the build's list of live links.
2. **Given** a link with only Console enabled, **When** a holder opens it without credentials, **Then** the page shows the Summary and the console output, and does not show Tests, Artifacts, Related builds or Run again.
3. **Given** a link, **When** a holder requests any part of the controller that is not part of the link (other builds, other jobs, job configuration, the controller's home page), **Then** the request is refused and nothing about the controller beyond the link's own content is revealed.
4. **Given** a link is created while a resource root URL is configured, **When** the sharer copies the URL, **Then** the URL uses the resource root URL instead of the main root URL.
5. **Given** a finished build, **When** a holder opens its link, **Then** the page is static and shows the build's final status.
6. **Given** a running build, **When** a holder has its link open, **Then** the console refreshes every 5 seconds until the build finishes.

---

### User Story 2 - Links expire, and revocation takes effect immediately (Priority: P1)

Every link has an expiry date that is within the administrator's maximum lifetime. After expiry, or after the link or its sharing is revoked, holders get a clear "no longer available" response on their next request.

**Why this priority**: Expiry and revocation are the controls that make sharing with outsiders acceptable to security and audit teams.

**Independent Test**: Create a 1-day link, then revoke it. The next request from a holder returns the "no longer available" page, and the link no longer appears in the live links list.

**Acceptance Scenarios**:

1. **Given** the administrator's maximum lifetime is 30 days, **When** a sharer chooses a lifetime of 1, 7, 14 or 30 days, or a custom date, **Then** the link expires at the end of that period, and a custom date beyond the maximum is refused with an explanation.
2. **Given** a link past its expiry, **When** a holder opens it, **Then** the holder sees a short "no longer available" page, and no build content is returned.
3. **Given** a live link, **When** its sharer or an authorized revoker revokes it, **Then** the next holder request returns the "no longer available" page.
4. **Given** a live link on a job whose sharing is turned off, **When** a holder opens it, **Then** the "no longer available" page is shown until sharing is turned back on, at which point the link works again if it has not expired or been revoked.
5. **Given** an unknown link identifier, **When** a holder opens it, **Then** the response is "not found", and it does not reveal whether a similar link has existed.
6. **Given** a link whose sharer has been disabled or removed from the directory, **When** a holder opens it, **Then** the link keeps working until it expires.
7. **Given** a sharer who has Extend rights for a link they created, **When** they extend it, **Then** the new expiry may be at most the administrator's maximum counted from today, and holders see the new expiry.

---

### User Story 3 - Holders download artifacts, resume interrupted downloads, and stay within a download cap (Priority: P1)

A sharer includes Artifacts and optionally caps downloads at 1, 3, 5 or 10. Holders download artifacts with their original file names. If a transfer drops, the holder resumes it without spending another download. When the cap is used up, downloads stop with a clear message, and the rest of the link keeps working.

**Why this priority**: Signed firmware images delivered to contract manufacturers are the primary case for capped downloads, and resumable transfers are required for multi-gigabyte images on slow links.

**Independent Test**: Create a link with Artifacts and a cap of 3. Download a 2 GB artifact, interrupt it at 60%, resume it to completion, then download a second file completely. Exactly 2 downloads are recorded. A third complete download succeeds, and a fourth attempt shows the "downloads have been used" message while Console remains available.

**Acceptance Scenarios**:

1. **Given** a link with Artifacts enabled and no cap, **When** a holder downloads any archived artifact, **Then** the file has its original name and downloads without limit.
2. **Given** a download interrupted partway and resumed with a byte-range request, **When** the resumed transfer completes the file, **Then** the whole file counts as one download, not two.
3. **Given** a link with a cap of N and N downloads already used, **When** a holder requests an artifact, **Then** the Artifacts section shows "This link's downloads have been used. Ask the sender for a new link." and the download returns that same message.
4. **Given** a link whose downloads are used up, **When** a holder opens Console, Tests or Summary, **Then** those sections keep working until the link expires.
5. **Given** a download that ends early because the client disconnected or timed out, **When** the link's count is checked, **Then** that download is not counted.
6. **Given** a build that archived no artifacts, **When** the sharer creates a link, **Then** the Artifacts option is unavailable with a short explanation.

---

### User Story 4 - Holders follow related builds through the link (Priority: P2)

A holder with a Related builds section sees the shared build's upstream chain and its downstream builds, and can open each related build under the same link to view its Summary, Console and Tests. This lets an auditor follow a release build to its compliance scan and its deploy.

**Why this priority**: It is the main use case for the audit partner and is valuable without any other extra section, but it is secondary to the core share, expiry and download flows.

**Independent Test**: Trigger build A, which triggers build B (downstream), and then a deploy build C triggered by B two hours later. Share A with Related builds on. The link lists B and C after C completes, without the link being recreated. Opening B's related page shows its Summary and Console but no Artifacts or Run again.

**Acceptance Scenarios**:

1. **Given** Related builds is on, **When** a holder opens the link, **Then** the page lists the upstream chain (recursively) and the downstream builds, each with job name, build number and result.
2. **Given** a related build is listed, **When** a holder opens it, **Then** its page is addressed by job full name and build number under the same link, and shows its Summary, Console and Tests.
3. **Given** a related page, **When** it is shown, **Then** it never shows Artifacts, download limits or Run again, which stay with the shared build.
4. **Given** a related page, **When** a holder views its Related builds list, **Then** the chain can be followed further in both directions.
5. **Given** a downstream build that starts after the link was created, **When** the holder reloads the page, **Then** that build appears in the list.
6. **Given** Related builds is off for the link, **When** a holder opens it, **Then** no related build is listed and related page addresses are not served.

---

### User Story 5 - Holders rerun the job with changed parameters (Priority: P2)

With Re-run on, a holder can start a new build of the same job from the shared build's parameters. They may change string and choice parameter values (for example, to pick another device model). The new build is labelled as started through the link and shows its progress under the same link.

**Why this priority**: It removes a round trip for the device-lab vendor, but it introduces a write path for holders, so it follows the read-only flows.

**Independent Test**: Share a parameterized failed build with Re-run on. As a holder, change one choice parameter and press Run again. A new build is queued with the changed value and the other parameters unchanged; its cause reads "Started through shared link '<label>' (created by <sharer>)"; the holder's page shows the new build's number and progress.

**Acceptance Scenarios**:

1. **Given** Re-run is on and the job accepts builds, **When** a holder presses Run again, **Then** a new build of the same job is queued with the shared build's parameters.
2. **Given** a string or choice parameter, **When** the holder edits it before queuing, **Then** the queued build uses the edited value. Other parameter types keep their values.
3. **Given** a new build queued through a link, **When** anyone views its causes on the normal build page, **Then** the cause reads "Started through shared link '<label>' (created by <sharer>)".
4. **Given** a queued build, **When** the holder keeps the page open, **Then** the build's number and result are shown as they progress, until the holder navigates away.
5. **Given** the job is disabled or not buildable, **When** a sharer creates a link, **Then** the Re-run option is unavailable with a short explanation; **and when** a holder opens a link with Re-run on for such a job, **Then** Run again is not offered.
6. **Given** a holder submits a rerun without the crumb or session tokens normally required of users, **When** the request is made, **Then** it is accepted under the link's authority and no other check is needed from the holder.

---

### User Story 6 - Send the link to email or a chat channel (Priority: P2)

Instead of copying the link, a sharer can send it to one or more email addresses or to a Slack, Microsoft Teams, Mattermost or Google Chat channel by pasting an incoming-webhook URL. A "Send test" action posts a sample message at once and shows the exact response, so that broken webhook URLs can be fixed without guessing. If the build is still running, the sharer can choose to send when it finishes.

**Why this priority**: Support engineers and release engineers need delivery in the channels customers already use, but copying the link works without it.

**Independent Test**: Create a link and send a test to a Teams webhook URL that is invalid. The dialog shows the status code and the response body the service returned. Correct the URL, send again, and then send the real link; the channel receives a card with the label, build, result and link.

**Acceptance Scenarios**:

1. **Given** the Mailer email settings are available, **When** a sharer enters one or more valid email addresses and sends, **Then** each address receives a message with the link, label, build and result.
2. **Given** an incoming-webhook URL for a supported chat service, **When** the sharer sends the link, **Then** the channel receives a card with the label, build, result and link.
3. **Given** the Send test action, **When** the sharer presses it, **Then** a sample card is posted immediately and the dialog shows the response status and body returned by the service, exactly as received.
4. **Given** a webhook URL that redirects to another regional address, **When** a message is posted, **Then** the redirect is followed and the message is delivered.
5. **Given** a delivery that fails, **When** it fails, **Then** it is retried at 1, 5 and 15 minutes after the first attempt, and the failure is visible on the build's link list until a retry succeeds.
6. **Given** a sharer who chose Send when finished on a running build, **When** the build completes, **Then** the delivery is made once with the final result. If the build is aborted, the delivery is also made.
7. **Given** a sharer who has sent to webhook URLs before, **When** they open the delivery step, **Then** their five most recent webhook URLs are offered for reuse. The list is private to that sharer.

---

### User Story 7 - Job owners, sharers and administrators manage links (Priority: P2)

Sharers see and revoke their own links. Job owners see every live link on their job and can revoke any of them, or turn sharing off for a job or folder. Administrators see every link on the controller, filter them, revoke them in bulk, turn the feature on or off, and set the maximum lifetime and which sections may be offered.

**Why this priority**: Required for the security model to be operable by the teams that own jobs, but the holder-facing flows must work first.

**Independent Test**: As an administrator, filter the controller's links by sharer, revoke three of them in bulk, and confirm that holders of those links get the "no longer available" page. As a job owner of a job with live links, open the job's Shared links tab and revoke one.

**Acceptance Scenarios**:

1. **Given** a build with live links, **When** a user with sharing rights opens the build, **Then** the build lists each live link with its label, sections, sharer, expiry and downloads used.
2. **Given** a job with live links, **When** a job owner opens the job's Shared links tab, **Then** every live link for the job is listed with who created it, when it expires, and a Revoke action.
3. **Given** a live link, **When** the sharer revokes it, **Then** it is revoked; **and when** a user who is neither the sharer nor a job owner tries to revoke it, **Then** the action is refused.
4. **Given** an administrator, **When** they open the Shared Build Links page, **Then** they see every link on the controller, can filter by job, sharer and expiry, and can revoke several at once.
5. **Given** a job or folder with sharing turned off by its job owner, **When** a sharer looks at a build in it, **Then** the Share action is not offered, and existing links return the "no longer available" page until sharing is turned back on.
6. **Given** the administrator turns the feature off controller-wide, **When** any holder opens a link, **Then** the "no longer available" page is shown, and the Share action is hidden from sharers.
7. **Given** a sharer who holds sharing rights but whose access to the build has been removed, **When** they try to extend or revoke a link they created, **Then** only the rights they still hold apply.

---

### User Story 8 - Create links from automation (Priority: P3)

Release automation can create a link to a build through a REST request or a command-line tool, using the same fields as the Share dialog, so that a pipeline can share a release build as soon as it finishes.

**Why this priority**: Two design partners need it, but it reuses the dialog's behavior and can follow the interactive flow.

**Independent Test**: From a pipeline step, create a link to a finished build with sections Console and Artifacts and a 7-day lifetime. The response contains the link URL and expiry; the link works for a holder; the same request without the required label or with an unknown section is refused with a clear message.

**Acceptance Scenarios**:

1. **Given** a sharer with sharing rights, **When** they submit a create request with the same fields as the dialog, **Then** a link is created and its URL and expiry are returned.
2. **Given** a create request with a missing label, an unknown section, or a lifetime beyond the maximum, **When** it is submitted, **Then** it is refused with a message that names the problem.
3. **Given** the command-line tool, **When** it is run with a job, build number, label, sections and days, **Then** it prints the link URL.
4. **Given** the Share dialog's Share again action, **When** the sharer enters a new label, **Then** a second link to the same build is created and the first link is unchanged.

---

### User Story 9 - Keep links for release builds for as long as the build is kept (Priority: P3)

A release build marked to be kept forever keeps its links valid for as long as Jenkins keeps the build, so customers and auditors can look up a shipped release's notes and artifacts long after release. Unmarking the build returns its links to the normal maximum lifetime from that day.

**Why this priority**: Important for the audit and customer-support cases, but it changes only expiry handling and can ship after the core flows.

**Independent Test**: Mark a build as kept forever, create a link, and check that the link has no expiry date. Unmark the build and check that the link now expires within the administrator's maximum counted from the unmark date.

**Acceptance Scenarios**:

1. **Given** a build marked to be kept forever, **When** a link is created for it, **Then** the link has no expiry date and remains valid while the build is kept.
2. **Given** a link with no expiry because its build is kept, **When** the build is deleted, **Then** the link stops working.
3. **Given** a link on a kept build, **When** the build is unmarked, **Then** the link expires at the normal maximum lifetime counted from the day it was unmarked.

---

### Edge Cases

- A build with no test results, no archived artifacts, no upstream or downstream builds, or a disabled job: the corresponding sections are unavailable when creating a link and are not offered on the link.
- A link created with Artifacts on, and the build's artifacts are later deleted: the holder sees an "artifacts are no longer available" message and no file is served; the download is not counted.
- A holder downloads the same artifact file again after completing it once: this is a new download and counts again, unless the request is a resume of the same interrupted transfer.
- Two holders download the same file through the same link at the same time: each complete download counts once, and the count never exceeds the cap; if the cap is reached while transfers are in progress, the transfers that have not completed do not count, and new downloads are refused.
- A job is renamed or moved in a folder: existing links keep pointing to the same build and keep working; related pages use the job's current full name.
- A build is deleted: all of its links stop working immediately and are removed from the lists.
- A job is deleted: all its links are removed.
- A holder opens a link with a very large console or test report: the page is still served; long rendering must not make the controller unresponsive for builds.
- A holder polls the JSON form of a link every 30 seconds from many systems at once (one release build with 40 customer links): the controller keeps serving other builds normally.
- A webhook service rejects the message or is unreachable: the failure and the service's response are shown and retried as specified.
- A sharer loses sharing rights after creating links: their existing links keep working until they expire, but they cannot extend or revoke them.
- The controller's security realm is changed or a directory account is removed: existing links are unaffected.
- A run is still in progress when a link is created without Send when finished: holders see its status progress, as with the build page.

## Requirements *(mandatory)*

### Functional Requirements

**Creating a link**

- **FR-001**: Users with sharing rights on a build MUST be able to open a Share dialog from the build's page (sidebar and overflow menu). Users without the right MUST NOT see the Share action. (PRD FR-1)
- **FR-002**: The Share dialog MUST require a label and offer the sections Console, Tests, Artifacts, Related builds and Re-run, with all off except that the Summary is always included. (PRD §5, FR-1)
- **FR-003**: The Share dialog MUST offer a lifetime of 1, 7, 14 or 30 days, or a custom expiry date, and MUST refuse any expiry beyond the administrator's maximum lifetime. (PRD FR-1, §10.1)
- **FR-004**: The Share dialog MUST offer an optional download limit for Artifacts of 1, 3, 5 or 10; the default is unlimited. (PRD FR-13)
- **FR-005**: The Share dialog MUST grey out or refuse sections that do not apply to the build, with a short explanation: Tests when the build has no test results; Artifacts when it archived none; Re-run when the job is disabled or not buildable; Related builds when the build has no upstream or downstream builds. (PRD §5)
- **FR-006**: Creating a link MUST immediately show its URL with a Copy action. The URL is the root address of the controller (or of the configured resource root URL when one is set), followed by `/share/` and the link identifier. (PRD FR-2)
- **FR-007**: The link identifier MUST be unguessable: at least 256 bits of randomness, encoded as a URL path segment. (PRD §8)
- **FR-008**: A sharer MUST be able to Share again to create a second link to the same build with a new label, leaving the first link unchanged. (PRD FR-4)
- **FR-009**: Creating a link MUST be possible through a REST request and a command-line tool, with the same fields and the same validation as the dialog. (PRD FR-3)
- **FR-010**: Each section's one-line plain-language explanation of what the holder will see MUST appear in the dialog. The wording is provided by the Docs team and is not part of this specification. (PRD §5)

**Viewing a link**

- **FR-011**: A link MUST show a read-only page with the Summary (job display name, build display name and number, result, start time, duration, description and causes) and only the sections included in the link. (PRD FR-5, §5)
- **FR-012**: The link page MUST NOT show a login prompt, sidebar, breadcrumb to the job, or search box, and MUST NOT link to any page outside the link. (PRD FR-5)
- **FR-013**: The Console section MUST show the full console output with the same annotations and masking as the build page, and MUST offer a plain-text download. (PRD §5)
- **FR-014**: The Tests section MUST show the test results summary and per-case pages when the build has test results. (PRD §5)
- **FR-015**: A finished build's link page MUST be static. A running build's page MUST refresh its console every 5 seconds until the build finishes. (PRD FR-6)
- **FR-016**: Each link MUST offer a JSON form of its page content, with the same information and the same sections, for holders who poll from their own systems. (PRD FR-7)
- **FR-017**: A link MUST contain no information about the controller, its other jobs or builds, its configuration, or its users beyond what the sections above show. (PRD G1)

**Related builds**

- **FR-018**: With Related builds on, a link MUST list the shared build's upstream chain (recursively) and its downstream builds, each with job name, build number and result. (PRD FR-8)
- **FR-019**: Related builds MUST be determined when the page is shown, so that a downstream build created after the link was made appears on a later view. (PRD §7.2)
- **FR-020**: Each related build MUST have its own page under the link, addressed by job full name and build number, showing its Summary, Console and Tests. Related pages MUST NOT show Artifacts, download limits or Run again. (PRD FR-9, FR-10)
- **FR-021**: Related pages MUST have their own Related builds list, so the chain can be followed from any build in it. (PRD FR-11)

**Artifacts and download limits**

- **FR-022**: Artifacts MUST download with their original file names and MUST support byte-range requests so that interrupted transfers can resume. (PRD FR-12)
- **FR-023**: A download MUST count against the link's limit when a file has been delivered in full. An interrupted download that is resumed with byte-range requests and completed MUST count as one download. Downloads ended early by the client or by a timeout MUST NOT count. (PRD FR-13, §7.5)
- **FR-024**: When the limit is used up, the Artifacts section and every download MUST show "This link's downloads have been used. Ask the sender for a new link.", and no further file content MUST be served. Other sections MUST keep working until the link expires. (PRD FR-14)
- **FR-025**: The number of downloads used MUST be visible to the sharer and to users with sharing rights on the build. (PRD FR-22)

**Re-run**

- **FR-026**: With Re-run on, the link page MUST offer Run again. It queues a new build of the same job with the shared build's parameters. (PRD FR-15, §7.3)
- **FR-027**: Before queuing, a holder MAY change the values of string and choice parameters. Other parameter types MUST keep the shared build's values. (PRD FR-15)
- **FR-028**: A build queued through a link MUST carry a cause reading "Started through shared link '<label>' (created by <sharer>)", visible on the normal build page. (PRD FR-16)
- **FR-029**: After queuing, the holder's page MUST show the new build's number and result as it progresses, under the same link, until the holder navigates away. (PRD FR-17)
- **FR-030**: A queued rerun MUST run with the same authorization that any other build triggered by the controller's configuration would have. A link MUST NOT allow a holder to queue builds of any other job. (PRD §7.3)

**Delivery**

- **FR-031**: In the Share dialog, the sharer MUST be able to send the link by email to one or more addresses, through the controller's existing Mailer settings when the Mailer is installed. (PRD FR-18)
- **FR-032**: The sharer MUST be able to send the link to a chat channel by providing an incoming-webhook URL for Slack, Microsoft Teams, Mattermost or Google Chat. The message MUST show the label, build, result and link. (PRD FR-18)
- **FR-033**: A Send test action MUST post a sample message immediately and show the service's response status and body exactly as returned. (PRD FR-19)
- **FR-034**: Chat deliveries MUST go through the controller's configured outbound proxy, MUST follow redirects, and MUST time out after 30 seconds. (PRD §7.6)
- **FR-035**: Each sharer's five most recent webhook URLs MUST be offered for reuse, and the list MUST be visible only to that sharer. (PRD FR-20)
- **FR-036**: For a running build, Send when finished MUST deliver the message once the build completes, including when it is aborted. (PRD FR-21, §12 Q1; decision recorded in Assumptions)
- **FR-037**: A failed delivery MUST be retried three times, 1, 5 and 15 minutes after the first attempt, and the failure MUST be visible on the build's link list until a retry succeeds. (PRD §7.6)

**Managing links**

- **FR-038**: Each build page MUST list its live links (label, sections, sharer, expiry, downloads used) to users with sharing rights. (PRD FR-22)
- **FR-039**: The job page MUST offer a Shared links tab listing the job's live links to job owners, each with a Revoke action. (PRD FR-22)
- **FR-040**: The controller MUST offer a Shared Build Links administration page listing every link, filterable by job, sharer and expiry, with bulk revoke, for administrators only. (PRD FR-23)
- **FR-041**: A sharer MUST be able to revoke their own links. Job owners MUST be able to revoke any link for their job. Administrators MUST be able to revoke any link. (PRD FR-24)
- **FR-042**: A sharer MUST be able to extend a link they created, up to the maximum lifetime counted from today. (PRD FR-4)

**Serving and access**

- **FR-043**: Access to a link MUST be decided by the link alone. Holders MUST NOT need a session, an account, a token or any other credential beyond the link. (PRD §9)
- **FR-044**: Holder access MUST NOT depend on the sharer's current account status. A link MUST keep working after its sharer is disabled, removed, or changes team, until it expires or is revoked. (PRD G4)
- **FR-045**: A revoked link, an expired link, or a link whose job has sharing turned off MUST return a short "no longer available" page with no build content. The response MUST be produced on the holder's next request. (PRD G3, §7.2)
- **FR-046**: An unknown link identifier MUST return "not found". (PRD §7.2)
- **FR-047**: Holder-facing pages and messages MUST be translatable. The first release MUST ship translations for the languages the project's holder-facing pages are localized into at that release; remaining languages follow the normal translation flow. (PRD §12 Q4; decision recorded in Assumptions)
- **FR-048**: The Run again form MUST be protected against cross-site request forgery through the link itself, and the link identifier MUST be sufficient for that form to be accepted without a session. (PRD §9)

**Lifetimes and retention**

- **FR-049**: Every link MUST have an expiry date no later than the administrator's maximum lifetime counted from its creation or last extension, except links on builds marked to be kept. (PRD G2, §10.2; exception recorded in Assumptions)
- **FR-050**: Links on builds marked to be kept forever MUST have no expiry and MUST remain valid while Jenkins keeps the build. (PRD §10.2)
- **FR-051**: Unmarking a build as kept MUST give its links the normal maximum lifetime counted from the unmarking day. (PRD §10.2)
- **FR-052**: Deleting a build MUST delete its links. Deleting a job MUST delete its links. Renaming or moving a job MUST keep its links pointing to the same build. (PRD §8)

**Permissions and administration**

- **FR-053**: Sharing rights on a build MUST be granted by the existing Job read permission through a new Run/Share permission, so that it works with the matrix and folder authorization strategies. Administrators MUST be able to remove the implied right in global security configuration. (PRD §3)
- **FR-054**: Job owners (job or folder configure permission) MUST be able to turn sharing off for a job or a folder, including everything under a folder. (PRD §9, §10.1)
- **FR-055**: Administrators MUST be able to turn the feature on or off controller-wide, to set the maximum link lifetime (1 to 180 days, default 30), and to turn each of Console, Tests, Artifacts, Related builds and Re-run off for all sharers (all on by default). (PRD §10.1)
- **FR-056**: The feature MUST be off by default on upgraded controllers and on by default on new installations from the release that introduces it. (PRD §10.1)
- **FR-057**: Turning the feature off controller-wide MUST stop all links on the next request and hide the Share action. (PRD G3)

**Auditing and logging**

- **FR-058**: Creating, extending, revoking and delivering a link MUST be recorded in the controller log with the link identifier, job, build, sharer and sections. Revoking MUST also record who revoked it. (PRD §11)
- **FR-059**: Views and downloads MUST be counted per link, shown on the build's link list, and recorded in the log at a detail level below the default. (PRD §11)
- **FR-060**: Plugins MUST be able to receive the same link events for audit purposes. (PRD §11)
- **FR-061**: The feature MUST report, through the existing opt-in usage statistics, the number of links created per week, sections chosen, delivery type, and the share of links opened at least once. (PRD §11)

### Key Entities

- **Share link**: one record per link. Attributes: identifier, job, build number, label, included sections, sharer, creation time, expiry (absent for kept builds), download limit (absent for unlimited), downloads used, revoked state with who revoked it and when, and its delivery records. Relationships: belongs to one build; a build can have many links.
- **Delivery record**: one per email or chat destination on a link. Attributes: destination (addresses or webhook URL), status, attempts, last response from the service.
- **Recent destination list**: per sharer, the five most recent webhook URLs they used.
- **Shared build**: an existing build of a job. Its upstream and downstream relations are read when a link is viewed, not stored on the link.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A sharer can create a link with chosen sections and a lifetime, and send it, in under 2 minutes on the first attempt in at least 90% of usability sessions.
- **SC-002**: A holder with no account can open a link and see the build's Summary and the chosen sections in a browser without any login step, in under 5 seconds for a finished build with a typical console (under 10 MB).
- **SC-003**: From a build finishing to a design-partner vendor seeing it through a link, the median elapsed time is under 5 minutes.
- **SC-004**: No holder request ever returns content from a revoked, expired, or sharing-disabled link. This is verified by 100% of automated tests covering each of those states.
- **SC-005**: No holder can reach any build, job, or controller page that is not part of their link. This is verified by 100% of automated tests covering unlisted pages and other builds.
- **SC-006**: A download interrupted and resumed in any number of steps counts as exactly one download in 100% of tested cases.
- **SC-007**: When a link's download cap is reached, no further artifact bytes are served through that link, in 100% of tested cases, and all other sections keep working.
- **SC-008**: Under 40 holders polling a link's JSON form every 30 seconds, builds on the same controller still start and finish without measurable delay.
- **SC-009**: Within 90 days of the release, at least 30% of controllers that previously granted anonymous read to jobs for outside viewers have removed that grant.
- **SC-010**: Support tickets about sharing builds are fewer than 10 per quarter within 90 days of the release.

## Assumptions

The following reasonable defaults were chosen because the PRD did not decide them. These are the decisions the PRD left open or where its requirements conflicted.

- **Open question 1 (Send when finished on abort)**: Decided yes. A delivery requested with Send when finished is also made when the build is aborted, since the holder still needs to know the outcome. Recorded as FR-036.
- **Open question 2 (QR code for factory-floor use)**: Decided not in this release. Copy and email/chat delivery cover the design-partner needs; a QR code can follow as a later addition.
- **Open question 3 (controller header and logo from theme plugins)**: Decided not in this release. Holder pages use the standard Jenkins look only, which avoids leaking theme-specific content and keeps the page independent of plugins.
- **Open question 4 (localisation)**: Decided that holder-facing pages and messages are translatable (FR-047). The exact list of languages in the first release is to be confirmed by the Docs team; this specification does not fix it.
- **Kept builds versus the maximum lifetime (conflict resolved)**: G2 requires every link to expire within the administrator's maximum, while §10.2 exempts links on builds marked to be kept. Decided to follow §10.2 as the more specific rule, because the auditor and customer use cases depend on it. Links on kept builds therefore have no expiry and end only when the build is deleted or unmarked (FR-049 to FR-051). The administrator's maximum does not apply to them. This should be confirmed by the product owner before release.
- **Resumed download counting (conflict resolved)**: The PRD describes counting at the end of each response (§7.5) while also requiring that resumed transfers not cost an extra download (FR-13). Decided that a file's transfer is counted once, when the full file has been delivered across the original and any resumed requests for the same file from the same link. A later, separate request for a file that was already fully received counts again.
- **Run again authority**: Decided that queued builds run with the controller's normal queued-build authorization, as the PRD specifies. Holders can rerun only the shared build's job and can only change string and choice values. The PRD does not set a per-link rate limit on reruns; none is included in this specification. A rerun cap is a candidate follow-up if design partners report misuse.
- **Holder access and the sharer's rights**: Holder access is decided by the link alone, not by the sharer's current rights (FR-044). Sharer rights only apply to actions taken by the sharer (extend, revoke, create).
- **Sharing rights default**: Anyone who can see a build can share it, via the Run/Share permission implied by Job/Read, as the PRD sets out. Administrators can restrict this.
- **Retention of link records**: Expired and revoked links are kept in the store until their build is deleted or the job is deleted, so the audit trail and the live-links lists remain complete. They are not shown as live.
- **Delivery destinations**: Only the four named chat services plus email are in scope. Other chat systems are out of scope.
- **Holders' identity**: Holders are not identified anywhere in Jenkins. Any "who opened this" information is limited to counts and log entries that contain the link identifier.
- **Existing platform services**: Email relies on the Mailer's existing SMTP settings; chat posts use the controller's existing outbound proxy settings; artifact storage and console and test report data are read from the build as they are today.
- **Caching**: Pages for finished builds may be served from a short-lived cache. This is a delivery detail and is not a user requirement. Running builds are never served from cache.
- **Out of scope**: Guest or other new user types; sharing a whole job, folder or view; changes to job configuration by holders; comments, approvals or sign-off by holders (the separate External approvals work).
- **Dependencies**: The build's existing data (console, tests, archived artifacts, causes, parameters, retention marks) and the existing permissions model for the matrix and folder strategies.
- **Rollout gate**: The feature is delivered behind a controller-wide switch during development and preview, and is enabled for new installations from the release that introduces it. The PRD milestones are the planning reference; they are not part of this specification.
