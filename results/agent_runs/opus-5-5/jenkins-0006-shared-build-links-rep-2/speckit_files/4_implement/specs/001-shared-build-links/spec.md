# Feature Specification: Shared Build Links

**Feature Branch**: `001-shared-build-links`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Shared Build Links': share one build with people who don't have a Jenkins account (its status, console, test results and artifacts) through a link that expires."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share a build read-only with someone outside Jenkins (Priority: P1)

A Jenkins user looking at a build (a release engineer, QA lead or support engineer) clicks **Share** on the build page. They give the link a label, pick which sections to include (Console, Tests, Artifacts), pick a lifetime, and copy the resulting link. They send it to a vendor, auditor or customer, who opens it in any browser without logging in. The holder sees a read-only page with the build's Summary and only the chosen sections. Nothing else on the controller can be reached from that page.

**Why this priority**: This is the core value of the feature and the replacement for granting anonymous read (goals G1 and G5). Every other story builds on it.

**Independent Test**: Enable the feature, create a link with Console on for a finished build, open it in a private browser window with no session, and confirm that the Summary and console appear, and that Tests, Artifacts and every other part of the controller are unavailable.

**Acceptance Scenarios**:

1. **Given** a user with Run/Share on a finished build, **When** they open the share dialog, enter a label, enable Console, choose 7 days and confirm, **Then** a link is shown immediately with a Copy button, and it expires 7 days from now.
2. **Given** a valid link with only Console enabled, **When** a person with no Jenkins session opens it, **Then** they see the build's Summary (job display name, build display name and number, result, start time, duration, description, causes) and the annotated, masked console output, with no login prompt, sidebar, breadcrumb to the job or search box.
3. **Given** a valid link with only Console enabled, **When** the holder requests the link's test, artifact, related-build or re-run addresses, or its machine-readable form, **Then** content for sections not on the link is never returned, and the machine-readable form contains only Summary and Console data.
4. **Given** a link to a build that is still running, **When** the holder views the console, **Then** it refreshes about every 5 seconds until the build finishes, and the page is static after that.
5. **Given** a link, **When** the holder requests its machine-readable (JSON) form, **Then** it returns the same Summary and section content as the page and nothing more.
6. **Given** the build has no test results, **When** the sharer opens the dialog, **Then** Tests is greyed out with an explanation. The same applies to Artifacts when nothing was archived, Re-run when the job is disabled or not buildable or the sharer lacks Job/Build, and Related builds when there are none.
7. **Given** a user with Run/Share, **When** they create a link through the REST endpoint or the CLI command with label, sections and lifetime, **Then** they get the same link and constraints as through the dialog.

---

### User Story 2 - Links expire and can be revoked immediately (Priority: P1)

Every link has an expiry date no later than the administrator's maximum. Sharers can revoke their own links, job owners can revoke any link for their job, and administrators can revoke any link. Revoking, expiry, turning sharing off for a job or folder, or turning the feature off for the controller stops the link on its next request.

**Why this priority**: Without guaranteed expiry and immediate revocation, links are permanent anonymous access, which is the problem the feature replaces (goals G2 and G3).

**Independent Test**: Create a link, revoke it, and confirm the next request returns a "link no longer available" page. Repeat with an expired link, a job with sharing turned off, and the feature turned off globally.

**Acceptance Scenarios**:

1. **Given** a live link, **When** its sharer revokes it, **Then** the next request to any address under the link, including a download already in progress or a resumed download, gets a "gone" response with a short explanation page.
2. **Given** a link whose expiry has passed, **When** it is opened, **Then** it returns the same "gone" response.
3. **Given** a job owner turns on "Don't allow sharing builds of this job", **When** any existing link for that job is opened, **Then** it returns "gone" until sharing is turned back on (only if the link has not otherwise expired or been revoked).
4. **Given** an administrator turns the feature off, **When** any link is opened, **Then** no build content is served.
5. **Given** an unknown link id, **When** it is requested, **Then** it returns "not found" and the response does not reveal whether a similar id exists.
6. **Given** a sharer, **When** they Extend their own live link, **Then** the new expiry is at most the administrator's maximum counted from today.
7. **Given** the maximum lifetime is 30 days, **When** a sharer, a REST call or a CLI call asks for 45 days or a custom date beyond the maximum, **Then** the request is rejected with a clear message and no link is created.

---

### User Story 3 - Download artifacts with a download limit (Priority: P2)

A release engineer shares a nightly firmware build with Artifacts on and a limit of 3 downloads. The contract manufacturer downloads the 2 GB signed image under its original file name. If the connection drops, they resume the download without using up another of their three. When the downloads are used up, the Artifacts section says so, and Console and the other sections keep working.

**Why this priority**: Delivering artifacts is the main ask of one design partner and a large share of the anonymous-read workarounds, but the feature still has value without it.

**Independent Test**: Create a link with Artifacts on and a limit of 1. Download a large artifact, interrupting and resuming once, and confirm the file is complete and one download is counted. Then confirm a second download attempt is refused with the "downloads used" message.

**Acceptance Scenarios**:

1. **Given** a link with Artifacts on, **When** the holder downloads an artifact, **Then** it arrives with its original file name, and partial (range) requests are supported so the download can resume.
2. **Given** a limit of 3, **When** the holder starts a download, the connection drops and the holder resumes it, **Then** one download is counted in total.
3. **Given** a limit of 1, **When** the holder starts two downloads of the same or different files at the same moment, **Then** at most one is served and the other gets the "downloads used" message. The limit cannot be exceeded by concurrent requests.
4. **Given** a limit of 1, **When** the holder fetches a file as many partial ranges that together cover the whole file, or repeatedly fetches everything except the last byte, **Then** this counts as using a download. Range requests cannot be used to get unlimited copies.
5. **Given** the limit is used up, **When** the holder opens the link, **Then** the Artifacts section shows "This link's downloads have been used. Ask the sender for a new link.", downloads return that message, and Console, Tests and the other sections still work.
6. **Given** a link without Artifacts, **When** any artifact address under the link is requested, **Then** no artifact content or file listing is returned.

---

### User Story 4 - Follow related builds (Priority: P2)

An auditor opens a link to a quarterly release build with Related builds on. They see the upstream chain and the downstream builds (the compliance scan and the deploy, including a deploy that ran hours after the link was created). Each related build opens its own page under the same link, at an address that names the job and build number, showing Summary plus the same Console and Tests sections as the link.

**Why this priority**: This is key for audit evidence, but it only matters once basic sharing works.

**Independent Test**: Create an upstream job that triggers a downstream job, share the upstream build with Related builds and Console on, then follow the link to the downstream build and confirm its Summary and console appear, with no artifacts or Run again.

**Acceptance Scenarios**:

1. **Given** a link with Related builds on, **When** the holder opens it, **Then** the page lists the upstream chain and the downstream builds, each with job name, build number and result. Downstream builds created after the link was made are included.
2. **Given** a related build listed on the page, **When** the holder opens it, **Then** they see its Summary plus whichever of Console and Tests the link includes, and its own related-builds list. They never see Artifacts, download limits or Run again on a related page.
3. **Given** a link with Related builds on, **When** the holder edits the related-build address to name any job or build that is not in the shared build's related set, **Then** the response is "not found" and nothing about that job or build is revealed.
4. **Given** a related build in a job where sharing is turned off, or in a job the sharer is not allowed to read, **When** the holder views the related list, **Then** that build is not listed and its address returns "not found".
5. **Given** a link without Related builds, **When** any related-build address is requested, **Then** it returns "not found".

---

### User Story 5 - Holder re-runs a build (Priority: P3)

A QA lead shares a failed test run with Console, Tests and Re-run on, and marks which string parameters the vendor may change. The vendor clicks **Run again**, changes the device model (a choice parameter) and the firmware branch (an editable string parameter), and queues a new build. The holder's page shows the new build's number and result as it progresses. On the normal build page, the new build's cause names the link and the sharer.

**Why this priority**: Only one design partner needs this, and it is the only action that changes anything on the controller, so it carries the most risk and comes last.

**Independent Test**: Share a parameterized build with Re-run on, click Run again with a changed choice value, and confirm a new build is queued with that value and a cause naming the link and sharer.

**Acceptance Scenarios**:

1. **Given** a link with Re-run on, **When** the holder submits Run again, **Then** a new build of the same job is queued with the shared build's parameter values, changed only where the holder edited an allowed parameter.
2. **Given** a choice parameter, **When** the holder submits a value that is not one of the parameter's defined choices, **Then** the request is rejected.
3. **Given** a string parameter the sharer did not mark as editable, or a parameter of any other type, **When** the holder submits a changed value, **Then** the original value is used. Holders cannot add parameters that the shared build did not have.
4. **Given** a queued re-run, **When** anyone looks at the new build on its normal build page, **Then** its causes include "Started through shared link '<label>' (created by <sharer>)".
5. **Given** Re-run is on, **When** the job is disabled, the job has sharing turned off, or the controller-wide Re-run section is turned off, **Then** Run again is not shown and submissions are refused.
6. **Given** a user with Job/Read but not Job/Build, **When** they create a link, **Then** they cannot enable Re-run.
7. **Given** a holder submits Run again repeatedly, **When** they exceed the per-link limit, **Then** further submissions are refused until the earlier re-run finishes.
8. **Given** a re-run was queued, **When** the holder stays on the page, **Then** they see the new build's number and result (Summary only) as it progresses, under the same link.

---

### User Story 6 - Send the link by email or chat (Priority: P3)

A support engineer sends the link straight from the share dialog to a customer's Microsoft Teams channel by pasting an incoming-webhook URL. **Send test** posts a sample card so they can check the webhook first. They can also email the link to one or more addresses, and for a build that is still running, tick **Send when finished** so delivery happens when the build completes.

**Why this priority**: This is convenient for one design partner, but copying the link covers the same need.

**Independent Test**: Configure an allowed chat webhook destination, use Send test and confirm the sample card arrives and the service's response is shown. Then create a link with Send when finished on a running build and confirm the card arrives after the build completes.

**Acceptance Scenarios**:

1. **Given** a webhook URL for a supported chat service, **When** the sharer clicks Send test, **Then** a sample card is posted and the dialog shows the response status and the service's error text, so the sharer can see what to fix.
2. **Given** a webhook URL whose host is not a recognised chat service host or an administrator-approved host, or that uses plain HTTP, **When** the sharer tries Send test or delivery, **Then** Jenkins refuses before making any request and explains why.
3. **Given** a webhook that redirects, **When** Jenkins posts to it, **Then** it follows the redirect only to an allowed host, and otherwise stops and reports an error.
4. **Given** the Mailer plugin is installed and configured, **When** the sharer enters one or more email addresses, **Then** each address receives the label, build, result and link. When the Mailer plugin is not available, the Email option is hidden.
5. **Given** a running build and Send when finished ticked, **When** the build completes (including when it is aborted), **Then** delivery happens. Failed deliveries are retried 3 times, after 1, 5 and 15 minutes, and a final failure is shown in the build's link list.
6. **Given** a sharer who has used webhooks before, **When** they open the dialog, **Then** their last five webhook destinations are offered for reuse, visible only to them.

---

### User Story 7 - Job owners and administrators manage links (Priority: P2)

A job owner opens the job's **Shared links** tab and sees every live link for the job (label, sections, sharer, expiry, downloads used, views) with Revoke on each. An administrator opens **Manage Jenkins → Shared Build Links** to turn the feature on or off, set the maximum lifetime, turn individual sections off controller-wide, filter all links by job, sharer and expiry, and revoke links in bulk.

**Why this priority**: Oversight is needed for the feature to be acceptable to security-conscious organisations, but it only matters once links exist.

**Independent Test**: As three different users (sharer, job owner, administrator), confirm that each sees and can revoke exactly the links their role allows.

**Acceptance Scenarios**:

1. **Given** a user with Run/Share on a build, **When** they view the build page, **Then** they see its live links (label, sections, sharer, expiry, downloads used, views, delivery status).
2. **Given** a user with Job/Configure, **When** they open the job's Shared links tab, **Then** they see and can revoke every live link for the job.
3. **Given** a user without Job/Configure, **When** they try to revoke a link they did not create, **Then** the request is refused.
4. **Given** an administrator, **When** they filter by sharer and bulk-revoke, **Then** every selected link stops working on its next request.
5. **Given** an administrator turns off a section (for example Re-run) controller-wide, **When** existing links that include it are opened, **Then** that section is no longer shown or served, and new links cannot include it.
6. **Given** a job owner turns off sharing on a folder, **Then** it applies to every job under the folder.

---

### Edge Cases

- **Sharer leaves or changes team (G4)**: The link's Summary, Console, Tests and Artifacts keep working until it expires. Related builds and Re-run are still re-checked against the sharer's permissions and the job's settings on each request, so a departed sharer's link cannot reach builds beyond the shared one. Job owners and administrators can see and revoke the link (see Assumptions).
- **Build marked "Keep this build forever"**: The link still has an expiry within the administrator's maximum. To share for longer, for example a 13-month audit cycle, the sharer or job owner extends the link (see Assumptions).
- **Build deleted**: The build's links are deleted and return "not found".
- **Job deleted**: The job's links are deleted. A new job created later with the same name never inherits them.
- **Job renamed or moved**: Links follow the job.
- **Build number not yet complete**: Running builds are never cached. Content is served live.
- **Shared with many holders**: Caching must never let one link's response include sections that another link to the same build has but this one does not.
- **Link id guessing**: Ids are long random secrets. Unknown ids return "not found". Repeated failed lookups from one source are slowed down.
- **Link leakage through referrers or search engines**: Holder pages tell browsers not to send the link address to other sites and tell search engines not to index them.
- **Labels, descriptions and parameter values from users**: Everything shown to holders or posted to chat or email is escaped. The build description is rendered with the controller's configured markup formatter, as on the build page.
- **Large consoles**: Console output may be very large. Holders get the same truncation and "full log" behaviour as on the build page.
- **Related build cycles or very long chains**: The upstream chain is followed with a depth bound and without repeating builds, and the downstream list is capped. Both lists say when they were truncated.
- **Webhook URLs are secrets**: Webhook URLs (and recent destinations) are stored encrypted. Link lists show only their host.
- **Feature turned off by system property or setting before upgrade**: Upgraded controllers start with the feature off. New installs from 2.545 start with it on.

## Requirements *(mandatory)*

### Functional Requirements

**Enabling and permissions**

- **FR-001**: The system MUST provide a controller-wide setting to enable or disable Shared Build Links. It is off by default on upgraded controllers and on by default for new installs from 2.545. While disabled, no link content is served and no links can be created.
- **FR-002**: The system MUST introduce a Run/Share permission, implied by Job/Read by default. Administrators can remove the implication in Configure Global Security.
- **FR-003**: A sharer MUST be able to include a section only if they have the permissions needed to see or do it on the normal build page: Run/Artifacts (when that permission is enabled) for Artifacts, Job/Build for Re-run, and read access to the related jobs for Related builds (FR-025).
- **FR-004**: Job owners (Job/Configure) MUST be able to turn sharing off for a job, and for a folder and everything under it. While sharing is off, existing links for affected builds return "gone" and new links cannot be created.
- **FR-005**: Administrators MUST be able to set the maximum link lifetime (default 30 days, range 1–180 days) and turn each of Console, Tests, Artifacts, Related builds and Re-run off controller-wide. A section turned off controller-wide is hidden and refused on existing links and cannot be chosen for new ones.

**Creating links**

- **FR-006**: Users with Run/Share MUST see a Share action on the build page (sidebar and the "⋯" menu). It opens a dialog with: label (required), sections, lifetime (1, 7, 14 or 30 days, or a custom date, all within the maximum), optional download limit (1, 3, 5 or 10), optional editable string parameters (when Re-run is chosen), and optional delivery.
- **FR-007**: The dialog MUST grey out sections that don't apply: Tests with no test results, Artifacts with nothing archived, Re-run when the job is disabled or not buildable or the sharer lacks Job/Build, Related builds with no related builds, and sections turned off controller-wide. Each section has a one-line plain-language description of what the holder will see.
- **FR-008**: On creation the system MUST show the link address immediately with a Copy button. The address is `<root URL>/share/<id>/`, using the resource root URL instead of the main root URL when one is configured.
- **FR-009**: Link ids MUST be unguessable: at least 256 bits from a cryptographically secure source.
- **FR-010**: Links MUST also be creatable through an authenticated REST endpoint on the build and through a CLI command, with the same fields, permission checks and limits as the dialog. The REST endpoint is subject to the controller's normal CSRF protection.
- **FR-011**: A sharer MUST be able to Extend their own live link to a new expiry no later than the maximum counted from today, and Share again to create a new link (new id, new label) with the same settings. Both actions re-check the sharer's current permissions.

**Viewing links**

- **FR-012**: Opening a valid link without any session MUST show a read-only page in the Jenkins look with the build's Summary and only the link's sections. There is no login prompt, sidebar, breadcrumb to the job or search box, and no navigation to any other part of the controller.
- **FR-013**: Content for a section not on the link (or turned off controller-wide) MUST NOT be returned under any address within the link, including the machine-readable form and any cached response.
- **FR-014**: Unknown ids MUST return "not found". Revoked or expired links, and links whose job, folder or controller has sharing off, MUST return "gone" with a short page that reveals nothing about the build.
- **FR-015**: Console MUST show the same annotations and secret masking as the build page and offer a plain-text download. For a running build, the console refreshes about every 5 seconds until the build finishes.
- **FR-016**: Tests MUST show the test results summary and per-case pages when the build has test results.
- **FR-017**: Each link MUST offer a machine-readable (JSON) form with the same content as its page, limited to the link's sections.
- **FR-018**: Holder pages MUST tell browsers not to send referrer information and tell search engines not to index them. Pages must not be embeddable in other sites.
- **FR-019**: Holder pages MUST NOT give link holders access to anything outside the link, even though they are served without a user identity. Every address under the link resolves only to the shared build, its permitted related builds, and the link's sections.

**Related builds**

- **FR-020**: With Related builds on, the page MUST list the upstream chain (builds named by upstream causes, recursively) and downstream builds (builds whose upstream cause names this build), with job name, build number and result, worked out when the page is requested.
- **FR-021**: Each listed related build MUST open its own page at `/share/<id>/related/<job full name>/<number>/`, showing Summary, the link's Console and Tests sections, and its own related-builds list. Related pages never show Artifacts, download limits or Run again.
- **FR-022**: A related-build address MUST resolve only if the build is actually in the related set reachable from the shared build. Any other job or build number returns "not found".
- **FR-023**: Related builds in jobs where sharing is off MUST NOT be listed or served.
- **FR-024**: Upstream traversal MUST have a depth bound and skip builds it has already visited. The downstream list MUST be capped. Both lists say when they were truncated.
- **FR-025**: A related build in a different job MUST be listed and served only if the sharer is currently allowed to read that job. If the sharer can no longer be resolved, for example because the account was removed, related builds in other jobs are hidden, and the shared build itself stays available until expiry.

**Artifacts and download limits**

- **FR-026**: Artifacts MUST be listed and downloadable with their original file names, with support for resumable (range) requests.
- **FR-027**: With a download limit, using a download MUST be reserved atomically when a file transfer starts, so concurrent requests cannot exceed the limit. Further requests for the same file under the same link within 24 hours of that start (resumes, ranges, retries) MUST NOT use another download.
- **FR-028**: Range requests MUST NOT be a way around the limit: a first request for any part of a file uses a download, as in FR-027.
- **FR-029**: When the limit is used up, the Artifacts section and every artifact address MUST show "This link's downloads have been used. Ask the sender for a new link.", while the other sections keep working until expiry.
- **FR-030**: Revoking, expiry or sharing being turned off MUST also stop downloads that are resumed later.

**Run again**

- **FR-031**: With Re-run on, the shared build's page MUST show Run again. It queues a new build of the same job with the shared build's parameter values.
- **FR-032**: Holders MUST be able to change only choice parameters (to one of the defined choices) and the string parameters the sharer marked editable at creation. All other parameters keep their original values, and parameters the shared build did not have are ignored.
- **FR-033**: The new build MUST carry a cause reading "Started through shared link '<label>' (created by <sharer>)", visible on the normal build page.
- **FR-034**: Run again MUST be refused unless, at the time of the request, the job is buildable, sharing is allowed for the job, Re-run is allowed controller-wide, and the sharer still has Job/Build on the job.
- **FR-035**: Run again MUST be limited to one queued or running re-run per link at a time, and to at most 10 re-runs per link per day.
- **FR-036**: Run again MUST be a state-changing request protected by a token issued on the holder's page and tied to the link. It must not be triggerable by simply following a URL.
- **FR-037**: After queuing, the holder's page MUST show the new build's number and result (Summary only) as it progresses, under the same link. No other content of the new build is exposed unless it is shared separately.

**Delivery**

- **FR-038**: The sharer MUST be able to send the link by email (when the Mailer plugin is installed and configured) to one or more addresses, and/or post it to a chat channel through an incoming-webhook URL for Slack, Microsoft Teams, Mattermost or Google Chat. The message includes the label, build, result and link.
- **FR-039**: Webhook URLs MUST use HTTPS and point to a host that is either one of the known public endpoints of the supported chat services or on an administrator-maintained allowlist (needed for self-hosted Mattermost). Redirects are followed only to allowed hosts. All posts use the controller's configured proxy and a 30-second timeout.
- **FR-040**: Send test MUST post a sample card to an allowed destination and show the response status and the service's response text (up to 2 KB), so the sharer can see the error the service returned.
- **FR-041**: Each sharer's last five webhook destinations MUST be offered for reuse, visible only to that sharer and stored encrypted.
- **FR-042**: For running builds the sharer MUST be able to tick Send when finished. Delivery happens when the build completes with any result, including aborted. Failed deliveries are retried 3 times (after 1, 5 and 15 minutes), and the final status is shown in the build's link list.

**Managing links**

- **FR-043**: The build page MUST list the build's live links (label, sections, sharer, expiry, downloads used, views, delivery status) to users with Run/Share. The job page's Shared links tab lists all of the job's live links to users with Job/Configure, with Revoke on each.
- **FR-044**: A Manage Jenkins page MUST list every link to administrators, with filters by job, sharer and expiry, and bulk revoke.
- **FR-045**: Sharers MUST be able to revoke their own links (with Run/Share), job owners any link for their job, and administrators any link. Revocation takes effect on the next request.
- **FR-046**: Lists MUST NOT show full link ids or full webhook URLs to anyone other than the link's sharer. Job owners and administrators see the label and a short non-secret reference.

**Lifecycle**

- **FR-047**: Every link MUST have an expiry no later than the administrator's maximum, including links on builds marked "Keep this build forever". Lowering the maximum does not shorten existing links, but no Extend may go beyond the new maximum.
- **FR-048**: Deleting a build MUST delete its links. Deleting a job MUST delete its links. Renaming or moving a job MUST keep its links pointing at the same build.
- **FR-049**: Link records MUST survive controller restarts. Expired and revoked links are kept for 30 days for audit and then removed.

**Audit and metrics**

- **FR-050**: Link creation, extension, Share again, revocation, re-run and delivery MUST be logged at INFO under `jenkins.share` with a non-secret link reference, job, build, actor and sections, and announced to audit plugins through a listener extension point.
- **FR-051**: Views and downloads MUST be counted per link, shown in the link lists, and logged at FINE (non-secret reference only).
- **FR-052**: Opt-in usage statistics MUST report links created per week, sections chosen, delivery type and the share of links opened at least once, and nothing that identifies a link, build, job or person.
- **FR-053**: Holder-facing pages MUST ship localised in the first 8 languages.

### Key Entities

- **Shared Link**: A secret, unguessable grant to view one build. Attributes: id (the secret), job and build it points to, label, chosen sections, sharer, created at, expires at, download limit and downloads used, editable string parameters for Re-run, revocation state (who and when), counts of views and downloads, re-run history, delivery records. A link belongs to exactly one build and is deleted with it.
- **Section**: One of Console, Tests, Artifacts, Related builds or Re-run. Summary is always included. Sections can be disabled controller-wide.
- **Download Record**: A used download for a link: the file, when it started, and the 24-hour window during which resuming that file is free.
- **Delivery**: A request to send a link to email addresses or a chat webhook destination, with its status, attempts and last error. Webhook destinations are secrets.
- **Recent Destinations**: Per-sharer list of the last five webhook destinations, private to that sharer.
- **Sharing Policy**: Controller settings (enabled, maximum lifetime, sections allowed, webhook host allowlist) and per-job and per-folder "don't allow sharing" flags.
- **Share Link Cause**: The cause recorded on a build started through Run again, naming the link label and sharer.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A sharer can go from the build page to a copied link in 2 clicks plus typing a label, in under 30 seconds.
- **SC-002**: A link holder sees the build page within 2 seconds of opening the link for a finished build, with no login or account.
- **SC-003**: In security testing, 0 addresses under a link return content outside the link's build, its permitted related builds or its sections. This covers edited related-build paths, section paths not on the link, cached responses and machine-readable output.
- **SC-004**: 100% of requests after revocation, expiry or sharing being turned off are refused, starting with the very first request.
- **SC-005**: With a download limit of N, no combination of concurrent, partial or resumed requests yields more than N distinct download starts. An interrupted 3 GB download that is resumed uses exactly 1.
- **SC-006**: One finished build shared through 40 links, each polled every 30 seconds, adds no measurable slowdown to build execution on the controller, and the memory used to serve repeated views stays under 64 MB.
- **SC-007**: 90 days after the LTS release, 30% of controllers that granted anonymous Job/Read remove it.
- **SC-008**: For design partners, the median time from a build finishing to the outside party seeing it is under 5 minutes.
- **SC-009**: Fewer than 10 support tickets about sharing builds per quarter after the LTS release.
- **SC-010**: Send test shows the chat service's response within the 30-second timeout in 100% of attempts to allowed destinations.

## Assumptions

Decisions made where the PRD was silent, open, or where its proposed design conflicted with its own goals (G1 "nothing else reachable", G2 "every link expires", G3 "revocation is immediate"):

- **Keep-forever builds (PRD §10.2 vs G2)**: The PRD exempts kept builds from expiry, which contradicts G2 ("no link outlives the maximum"). Decision: every link expires within the maximum (up to 180 days). Long audit needs (13 months) are met by extending the link, which also re-confirms that someone still wants it live.
- **Run/Share implied by Job/Read (PRD §3)**: Kept, so sharing is as easy as reading. However, a link can never grant more than the sharer could do or see themselves (FR-003). In particular, Re-run requires Job/Build. Otherwise anyone with read access could queue builds through a link.
- **Serving without an identity (PRD §7.2 and G4)**: Link content is served without the sharer's session so links survive the sharer leaving (G4), as the PRD wants. Because that bypasses normal permission checks, access is constrained explicitly by the link (FR-013, FR-019, FR-022). Actions that reach beyond the shared build (Related builds, Re-run) are re-checked against the sharer's current permissions (FR-025, FR-034). This is a deliberate trade-off: a departed sharer's link still shows the shared build but no longer follows related builds or re-runs. The existing resource-domain token mechanism in Jenkins likewise serves content as the token's user and with a short lifetime, rather than with full system access.
- **Related-build addresses (PRD FR-9)**: Readable addresses (job full name and number) are kept for the auditor, but they resolve only to builds actually in the related set (FR-022). Otherwise editing the address would reach any build on the controller.
- **Cache keying (PRD §7.4)**: The PRD keys cached pages on build plus path only, which would serve one link's sections to another link to the same build. Decision: cached content may be shared across links only when it does not depend on the link's sections and settings. In practice the cache key includes the effective section set (and, for related pages, the related build), and per-link state such as downloads and re-run status is never cached (FR-013).
- **Download counting (PRD §7.5)**: Counting only when the last byte is sent would let concurrent requests exceed the limit and let range requests fetch a file endlessly without using a download. Decision: reserve a download atomically when a file transfer starts, and let resumes of the same file within 24 hours be free (FR-027, FR-028). This still meets the user need that a dropped connection doesn't cost a download.
- **Webhook "Send test" (PRD FR-19, §7.6)**: Letting any user with read access make the controller POST to an arbitrary URL, follow redirects and show the full response would turn the controller into a tool for probing internal networks. Decision: HTTPS only; known chat service hosts plus an administrator allowlist; redirects only to allowed hosts; response text shown up to 2 KB (FR-039, FR-040). This keeps the services' error messages visible, which is what the PRD needs them for.
- **Webhook URLs are credentials**: Anyone holding a Slack, Teams or Google Chat webhook URL can post to the channel. These URLs are stored encrypted and shown in full only to the sharer (FR-041, FR-046).
- **Re-run parameters (PRD FR-15)**: Letting holders type any string parameter would let an anonymous party inject values into build scripts that run with the controller's build authorization. Decision: choice parameters are limited to their defined choices, and string parameters are editable only where the sharer opted in per parameter (FR-032). Re-runs are rate-limited (FR-035).
- **CSRF on Run again (PRD §9)**: The PRD exempts Run again from crumb checks. Decision: it is still exempt from session-bound crumbs (holders have no session), but it requires a link-bound token issued on the holder's page (FR-036).
- **Link ids in logs and lists**: Ids are bearer secrets, so logs, audit events, admin lists and job-owner lists use a non-secret reference instead (FR-046, FR-050).
- **Open question 1 (Send when finished on abort)**: Yes, delivery also happens for aborted builds (FR-042).
- **Open question 2 (QR code)**: Out of scope for this release.
- **Open question 3 (theme header/logo)**: Holder pages use the standard Jenkins look and whatever theme the controller applies globally. There is no separate theming of holder pages in this release.
- **Open question 4 (localisation)**: Holder pages ship in the first 8 languages, and the rest follow the normal translation flow (FR-053).
- **Lowering the maximum lifetime**: Existing links keep their expiry. Administrators who need them shorter can bulk-revoke.
- **Retention of revoked or expired records**: Kept for 30 days for audit, then removed.
- **Mailer**: Email delivery is available only when the Mailer plugin is installed and configured. Core does not otherwise depend on it.
- **Rollout**: The feature is built behind a system property until it is enabled by default for new installs in weekly 2.545, then included in LTS 2.552.
- **Out of scope**: Guest accounts, sharing whole jobs, folders or views, link-holder comments or approvals, and any holder action beyond those listed.
