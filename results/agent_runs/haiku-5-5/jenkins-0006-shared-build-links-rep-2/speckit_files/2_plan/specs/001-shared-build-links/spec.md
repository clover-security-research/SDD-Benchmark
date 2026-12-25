# Feature Specification: Shared Build Links

**Feature Branch**: `001-shared-build-links` (spec directory name; no git branch created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Share one build with people who don't have a Jenkins account: its status, console, test results and artifacts, through a link that expires." (Source: Shared Build Links PRD, last updated 2026-12-04)

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE.
-->

### User Story 1 - Share a build with an outsider through a link (Priority: P1)

A Jenkins user who can see a build (a sharer, for example a release engineer or support engineer) creates a link to that build from the build page. They give the link a label, choose which sections the outsider may see (Console, Tests, Artifacts, Related builds, Re-run; Summary is always included), choose how long it lasts, and copy the resulting URL to send to the outsider by any means.

**Why this priority**: This is the core value of the feature. Without link creation, no other story is possible, and it replaces the three workarounds (anonymous read, copy-paste, outsider accounts) that the PRD identifies as the problem.

**Independent Test**: Sign in as a user who can see a build, create a link with Console and Artifacts selected and a 7-day lifetime, then open the returned URL in a private browser window with no Jenkins session. The build's Summary, Console and Artifacts are visible; nothing else on the controller is reachable.

**Acceptance Scenarios**:

1. **Given** a signed-in user with permission to see a build, **When** they open the build page and choose Share, enter a label, select sections and a lifetime, and confirm, **Then** the system shows the link URL immediately with a Copy control, and the link appears in the build's list of live links.
2. **Given** a link was just created, **When** someone with no Jenkins account opens it in any browser, **Then** they see the build's Summary and only the sections selected on that link, with no login prompt, sidebar, breadcrumb to the job, or search box.
3. **Given** a user without permission to see a build, **When** they try to create a link to it, **Then** the system does not offer the Share action and refuses direct requests to create one.
4. **Given** a build that has no test results, **When** a sharer opens the share dialog, **Then** the Tests section is shown greyed out with its explanation and cannot be selected.

---

### User Story 2 - Link holders view and download a build (Priority: P1)

A link holder (a vendor, contract manufacturer, external QA team, auditor or customer) opens a link and reads the build: its status, the full console output, test results and per-case pages, and the archived artifacts, which they download under their original file names. Large downloads can be paused and resumed.

**Why this priority**: This is the outcome the outsider needs. Without it, the link is only a placeholder.

**Independent Test**: Create a link with Console, Tests and Artifacts selected for a build with test results and a 1 GB artifact. Open the link without signing in, read the console and a test case page, start downloading the artifact, interrupt it, and resume it using a range request. The download completes with its original file name.

**Acceptance Scenarios**:

1. **Given** a finished build and a link that includes Console, **When** the holder opens the console section, **Then** they see the full console output with the same annotations and masking as the build page, and can download it as plain text.
2. **Given** a link that includes Tests and a build with test results, **When** the holder opens the Tests section, **Then** they see the results summary and can open per-case pages.
3. **Given** a link that includes Artifacts, **When** the holder downloads an artifact, **Then** the file arrives with its original file name, and an interrupted download can be resumed from where it stopped.
4. **Given** a build that is still running, **When** the holder has the page open, **Then** the console refreshes about every 5 seconds until the build finishes, after which the page stops refreshing and is static.
5. **Given** a holder who requests `api/json` for the link, **When** the response is returned, **Then** it contains the same content as the page, in JSON, limited to the link's sections.

---

### User Story 3 - Links stop working when revoked, expired or switched off (Priority: P1)

A sharer, job owner or administrator can revoke a link, and a link stops working on the holder's next request. Every link has an expiry date no later than the administrator's maximum lifetime, and it stops working at expiry. A job owner can turn sharing off for a job or folder, and an administrator can turn the feature off for the whole controller; in both cases existing links stop working until sharing is turned back on.

**Why this priority**: Without reliable revocation and expiry, sharing creates an ungoverned permanent exposure, which the security reviewers and auditors in the PRD would reject.

**Independent Test**: Create a link, confirm it opens, revoke it, and confirm the next request for the link is refused. Separately, create a link with a 1-day lifetime and confirm it is refused after expiry. Turn sharing off for its job and confirm refusal; turn it back on and confirm access returns.

**Acceptance Scenarios**:

1. **Given** a live link, **When** its sharer, a job owner or an administrator revokes it, **Then** the next request to the link is refused with a page that says the link is no longer available.
2. **Given** a link whose expiry time has passed, **When** a holder opens it, **Then** the request is refused with the same unavailable page.
3. **Given** a live link for a job, **When** a job owner turns sharing off for that job or for a folder containing it, **Then** the link is refused on the next request and links are not deleted; turning sharing back on restores them if they have not expired or been revoked.
4. **Given** the administrator has turned Shared Build Links off, **When** a holder opens any link, **Then** the request is refused with the unavailable page until the feature is turned back on.
5. **Given** a link that was not revoked, **When** an unknown link identifier is requested, **Then** the system returns a not-found response.

---

### User Story 4 - Administrators set limits and turn the feature on or off (Priority: P1)

An administrator turns the feature on or off in one place, sets the maximum link lifetime (default 30 days, allowed range 1 to 180), and decides which sections sharers may offer controller-wide. The administrator can see every link on the controller, filter them by job, sharer and expiry, and revoke them in bulk.

**Why this priority**: Administrators must be able to keep sharing within policy from the first release; the PRD requires this for G2 and FR-23.

**Independent Test**: Set the maximum lifetime to 14 days and confirm the share dialog offers no lifetime above 14 days. Disable Re-run controller-wide and confirm it is no longer offered. Open the administration page, filter by job, select several links and revoke them in bulk.

**Acceptance Scenarios**:

1. **Given** the maximum lifetime is set to N days, **When** a sharer creates or extends a link, **Then** no link can expire more than N days from the moment it is created or extended.
2. **Given** a section is turned off controller-wide, **When** a sharer opens the share dialog, **Then** that section is not offered.
3. **Given** many live links on the controller, **When** an administrator filters by job, sharer or expiry and selects some of them for bulk revocation, **Then** only the selected links are revoked and they stop working on the next request.
4. **Given** a non-administrator, **When** they try to reach the administration page, **Then** access is refused.

---

### User Story 5 - Holders re-run a build with edited parameters (Priority: P2)

A link holder who was given the Re-run section sees a Run again button on the shared build. They may change the values of string and choice parameters before queuing a new build of the same job. Other parameter types keep their values. The new build records that it was started through the shared link.

**Why this priority**: It lets a vendor retry a failed run on different hardware without waiting for the sender, a documented design-partner need, but the sender can still share without it.

**Independent Test**: Share a parameterized failed build with Re-run on. As the holder, change a choice parameter, press Run again, and confirm a new build is queued with the changed value and a cause that names the link's label and sharer.

**Acceptance Scenarios**:

1. **Given** a link with Re-run on and an enabled job, **When** the holder presses Run again, **Then** a new build of the same job is queued with the shared build's parameters, with the holder's edits to string and choice parameters applied.
2. **Given** a parameter of a type other than string or choice, **When** the holder re-runs, **Then** that parameter keeps the value from the shared build.
3. **Given** a new build queued through a link, **When** anyone views its causes on the normal build page, **Then** they see "Started through shared link '<label>' (created by <sharer>)".
4. **Given** a re-run was queued, **When** the holder's page is open, **Then** it shows the new build's number and result as it progresses, until the holder leaves the page.
5. **Given** the job is disabled or cannot be built, **When** a sharer opens the share dialog, **Then** Re-run is greyed out; if a link already has it on, the Run again button is hidden or disabled and direct requests are refused.

---

### User Story 6 - Holders follow related builds (Priority: P2)

With Related builds on, a holder sees the chain of builds connected to the shared build through upstream causes (in both directions: what triggered it and what it triggered), and can open each related build under the same link. Each related page has its own related list, so the holder can follow a release build to its compliance scan to its deploy.

**Why this priority**: It serves the auditor persona who needs to confirm that each pipeline stage ran. It is valuable but a link is useful without it.

**Independent Test**: Create a release build that triggers a compliance build and a later deploy build. Share the release build with Related builds on. Open the link, see both related builds, open the compliance build's page at its own URL and follow its related list.

**Acceptance Scenarios**:

1. **Given** a link with Related builds on, **When** the holder opens the page, **Then** they see the upstream chain and the downstream builds, each with job name, build number and result.
2. **Given** a downstream build that was scheduled after the link was created, **When** the holder next opens the page, **Then** that build appears in the list.
3. **Given** a related build, **When** the holder opens it, **Then** its URL identifies the job's full name and build number, and the page shows its Summary and the Console and Tests sections the link includes.
4. **Given** a related page, **When** it is shown, **Then** it never shows Artifacts, download controls or Run again, even if the link includes them.
5. **Given** a related build that belongs to a job whose sharing is turned off, **When** the holder views the related list, **Then** that build is not listed.

---

### User Story 7 - Send a link through email or chat (Priority: P2)

When creating a link, a sharer may send it instead of copying it: by email to one or more addresses, or to a chat channel by pasting an incoming-webhook URL for Slack, Microsoft Teams, Mattermost or Google Chat. Before the real send, they can press Send test to check the webhook, and the dialog shows exactly what the chat service returned. A sharer who creates a link for a running build may ask for delivery when the build finishes.

**Why this priority**: It removes the copy-and-paste step and enables the Teams-channel case in the PRD, but holders can receive a copied link in the meantime.

**Independent Test**: Enter a webhook URL, press Send test, and see the service's status and body in the dialog. Send a real link to a test channel and see the message card with label, build, result and link. Create a link for a running build with Send when finished ticked and confirm the card is posted after the build completes.

**Acceptance Scenarios**:

1. **Given** a valid chat webhook, **When** the sharer presses Send test, **Then** a sample card is posted and the response status and body are shown in the dialog.
2. **Given** an invalid webhook, **When** the sharer presses Send test, **Then** the dialog shows the service's error response unchanged (for example "Invalid webhook URL" or "channel_not_found").
3. **Given** the sharer enters one or more email addresses, **When** they send the link, **Then** each address receives the label, build, result and link. If the mail server is not configured, the dialog says so and does not claim success.
4. **Given** a link with Send when finished ticked for a running build, **When** the build completes or is aborted, **Then** the message is posted or emailed once.
5. **Given** a delivery fails, **When** it is retried, **Then** retries happen at 1, 5 and 15 minutes after the first failure, and after the final failure the failure is shown on the build's link list.
6. **Given** a sharer has sent to several webhooks before, **When** they open the share dialog, **Then** their five most recent webhook URLs are offered in a dropdown.

---

### User Story 8 - Sharers and job owners manage links (Priority: P2)

A sharer sees the live links on each build they can see, including label, sections, sharer, expiry and downloads used. They can extend a link they created (up to the maximum from today), share the same build again under a new label, and revoke their own links. A job owner sees the job's Shared links tab, listing the live links with who made them and when they expire, and can revoke any of them.

**Why this priority**: Visibility and control support G3 and the job-owner persona. Core sharing works without these actions, but they are needed before wide rollout.

**Independent Test**: Create a link, extend it, duplicate it under another label, and revoke the original. As a job owner, open the Shared links tab for the job, see the links and revoke one.

**Acceptance Scenarios**:

1. **Given** a live link created by the signed-in user, **When** they extend it, **Then** its expiry moves to the chosen date, which may not be later than the administrator's maximum counted from today.
2. **Given** a live link, **When** a sharer chooses Share again and enters a new label, **Then** a second link to the same build appears with its own identifier, label and expiry, and the original link is unchanged.
3. **Given** a live link created by someone else, **When** a sharer without job configuration permission tries to revoke it, **Then** the request is refused.
4. **Given** a job owner, **When** they open the job's Shared links tab, **Then** they see all live links for the job with label, sharer, sections, expiry and downloads used, and can revoke any of them.

---

### User Story 9 - Download limits (Priority: P2)

A sharer may limit the Artifacts section of a link to 1, 3, 5 or 10 completed downloads (default: unlimited). When the limit is used up, the Artifacts section explains that downloads have been used and asks the holder to ask the sender for a new link, while the other sections keep working until the link expires.

**Why this priority**: It limits the exposure of signed firmware images to a contract manufacturer, a design-partner requirement, but an unlimited link still serves the purpose.

**Independent Test**: Create a link with Artifacts on and a limit of 3. Download a 1 GB file three times, including one download that is interrupted and resumed. Confirm the fourth attempt is refused with the stated message while Console remains readable.

**Acceptance Scenarios**:

1. **Given** a link with a limit of 3, **When** a holder completes three downloads of artifact files, **Then** a fourth download is refused with "This link's downloads have been used. Ask the sender for a new link."
2. **Given** a download interrupted before its final byte and later resumed to completion, **When** the resumed download finishes, **Then** the file counts as one download, not two.
3. **Given** a download that a holder abandons before its final byte, **When** the count is checked, **Then** it has not increased.
4. **Given** the limit is reached, **When** the holder opens Console, Tests or Summary, **Then** those sections still work.
5. **Given** two downloads in progress at the same time when only one use remains, **When** they complete, **Then** the total number of completed downloads does not exceed the limit.

---

### Edge Cases

- **Build still running when the link is created**: Summary and Console are visible immediately and refresh as described; Tests and Artifacts appear when the build has produced them; the holder never sees a stale "not available" for sections that will exist later.
- **Build deleted**: All of its links are removed, and their URLs return not found.
- **Job renamed or moved**: Links keep working and continue to point at the same build; the job's full name in the link's data is updated.
- **Job deleted**: All of its links are removed.
- **Sharer's account disabled, deleted or moved to another team**: Their links keep working until they expire or are revoked (G4). The sharer's name still appears on the link as the creator.
- **Sharer loses Run/Share after creating a link**: The link keeps working; the sharer can no longer create, extend or share-again, and can still see their links if they can see the build.
- **Job or folder sharing turned off**: Existing links are refused with the unavailable page; they are not deleted and return when sharing is turned back on if still valid.
- **Feature turned off controller-wide**: Existing links are refused and not deleted; they return when the feature is turned back on if still valid.
- **Downstream build appears after the link is created**: It appears in the related list on the next page view, not at creation time.
- **Cycles in the build chain** (a build reached again through its own causes): Each related build is listed once and the walk terminates.
- **Related build in a job with sharing turned off**: It is hidden from the related list (see Assumptions).
- **Related build whose link section for Console or Tests is off**: Its page shows only the sections the link includes.
- **Run again with a password or other non-string, non-choice parameter**: The parameter keeps its value from the shared build; the holder is not asked for it.
- **Run again when the queue refuses the new build** (for example a queue limit or a disabled job): The holder sees the reason; no build is recorded as started through the link.
- **Chat webhook redirects to a regional endpoint**: The post is followed to its final destination; a 30-second timeout applies to each post.
- **Chat or email delivery fails repeatedly**: After the third retry, the failure remains visible on the link list; the link itself is unaffected.
- **Holder's connection drops during the page or console load**: Reloading the same link works; it does not consume a download.
- **Artifact limit reached during an in-progress download that started before the limit was reached**: Rule of FR-021 applies; the count never exceeds the limit.
- **Anonymous (unauthenticated) user with Job/Read on a job**: Cannot create links (see Assumptions).
- **Very large console or many test cases on a busy controller**: Page responses for a finished build are served from cache for 10 minutes; running builds are never cached.
- **Forty holders polling `api/json` every 30 seconds for the same release build**: Served without measurably slowing builds (see SC-007).
- **Localized holder pages**: Holder-facing text is shown in the first wave of supported languages; in other languages the English text is shown.

## Requirements *(mandatory)*

### Functional Requirements

**Creating a link**

- **FR-001**: The build page MUST offer a Share action, from the sidebar and from the page's overflow menu, to any user who has Run/Share on that build.
- **FR-002**: The share dialog MUST require a label and MUST let the sharer select any of the sections Console, Tests, Artifacts, Related builds and Re-run (Summary is always included), choose a lifetime of 1, 7, 14 or 30 days or a custom expiry date within the administrator's maximum, optionally set an artifact download limit, and optionally choose delivery.
- **FR-003**: On creation, the system MUST return the link URL immediately, with a Copy control. The URL MUST have the form `<root URL>/share/<id>/`, and when a resource root URL is configured, the links MUST use it instead of the main root URL.
- **FR-004**: The dialog MUST grey out and not allow selection of any section that does not apply to the build: Tests when the build has no test results; Artifacts when it archived nothing; Re-run when the job is disabled or cannot be built; Related builds when the build has no upstream or downstream builds. Each section MUST show a one-line plain-language explanation of what the holder will see.
- **FR-005**: The system MUST offer creation of links through a REST request on the build and through a command-line command, accepting the same fields as the dialog. A request asking for a section that does not apply to the build MUST be refused with an error naming that section.
- **FR-006**: A sharer MUST be able to extend a link they created to a later expiry, not beyond the administrator's maximum counted from today.
- **FR-007**: A sharer MUST be able to Share again, which creates a second link to the same build with a new label and its own identifier.
- **FR-008**: Link identifiers MUST be unguessable (at least 256 bits of randomness) and MUST be the only thing needed to open a link.

**Viewing a link**

- **FR-009**: A link MUST show a read-only page with the build's Summary (job display name, build display name and number, result, start time, duration, description and causes) and only the sections the link includes. The page MUST have no login prompt, sidebar, breadcrumb to the job or search box.
- **FR-010**: A finished build's page MUST be static. A running build's page MUST refresh its console about every 5 seconds until the build finishes.
- **FR-011**: The link MUST offer a JSON representation at `/share/<id>/api/json` with the same content as the page, limited to the link's sections.
- **FR-012**: The Console section MUST show full console output with the same annotations and masking as the build page, and MUST offer a plain-text download.
- **FR-013**: The Tests section MUST show the test results summary and per-case pages when the build has test results.

**Related builds**

- **FR-014**: With Related builds on, the page MUST list the build's upstream chain (builds named by its upstream causes, recursively) and its downstream builds (builds whose upstream cause names this build), each with job name, build number and result.
- **FR-015**: Each related build MUST have its own page under the link at `/share/<id>/related/<job full name>/<number>/`.
- **FR-016**: A related page MUST show the Summary and the Console and Tests sections that the link includes. It MUST NOT show Artifacts, download controls or Run again.
- **FR-017**: Related pages MUST have their own Related builds list, allowing the holder to follow the chain.
- **FR-018**: The related list MUST be computed when the page is shown, not stored when the link is created.

**Artifacts and download limits**

- **FR-019**: Artifacts MUST download with their original file names and MUST support resumable (HTTP range) downloads.
- **FR-020**: The sharer MUST be able to limit the Artifacts section to 1, 3, 5 or 10 completed downloads; the default is unlimited.
- **FR-021**: A download of an artifact file MUST count as one use when its final byte is delivered. A download that is interrupted and then resumed MUST count as one use in total, not one for each request. Abandoned downloads MUST NOT count. The number of counted uses MUST NEVER exceed the link's limit, including when downloads run concurrently.
- **FR-022**: When the limit is used up, the Artifacts section and every artifact download MUST show "This link's downloads have been used. Ask the sender for a new link." Other sections MUST keep working until the link expires.

**Run again**

- **FR-023**: With Re-run on, the shared build's page MUST show a Run again action that queues a new build of the same job with the shared build's parameters.
- **FR-024**: Before queuing, the holder MUST be able to change the values of string and choice parameters. Parameters of other types MUST keep their values from the shared build.
- **FR-025**: A build queued through a link MUST record a cause reading "Started through shared link '<label>' (created by <sharer>)", visible in the build's causes on the normal build page.
- **FR-026**: After queuing, the holder's page MUST show the new build's number and result as it progresses, under the same link, until the holder leaves the page.
- **FR-027**: A Run again request MUST be refused when the job is disabled or cannot be built, or when the link does not include Re-run.

**Delivery**

- **FR-028**: The sharer MUST be able to send a link by email to one or more addresses, using the mail settings of the controller. If mail is not configured, the dialog MUST say so and MUST NOT report a successful send.
- **FR-029**: The sharer MUST be able to send a link to a chat channel by providing an incoming-webhook URL for Slack, Microsoft Teams, Mattermost or Google Chat. The message MUST show the label, build, result and link.
- **FR-030**: A Send test action MUST post a sample message immediately and show the chat service's response status and body exactly as returned.
- **FR-031**: The system MUST remember each sharer's five most recent webhook URLs and offer them in a dropdown.
- **FR-032**: For a running build, the sharer MUST be able to ask for delivery when the build finishes; the delivery MUST happen once when the build completes or is aborted.
- **FR-033**: Failed deliveries MUST be retried three times, at 1, 5 and 15 minutes after the failure, and the failure MUST be shown on the build's link list.
- **FR-034**: Chat posts MUST follow redirects and MUST use the controller's configured outbound proxy, with a 30-second timeout.

**Managing links**

- **FR-035**: Each build page MUST list its live links (label, sections, sharer, expiry, downloads used) to users with Run/Share on the build.
- **FR-036**: Each job MUST have a Shared links tab, visible to job owners, listing the job's live links with a Revoke action on each.
- **FR-037**: An administrator MUST have a page listing every link on the controller, with filters by job, sharer and expiry and bulk revocation.
- **FR-038**: A sharer MUST be able to revoke their own links. A job owner MUST be able to revoke any link for their job. An administrator MUST be able to revoke any link.
- **FR-039**: A revoked link MUST be refused on the holder's next request, and the revocation MUST record who revoked it and when.

**Serving and access control**

- **FR-040**: Opening a link MUST NOT require a Jenkins account, session, crumb or API token. The link itself MUST be the only credential needed.
- **FR-041**: A request for an unknown link identifier MUST return not found. A request for a revoked or expired link, for a link whose job has sharing turned off, or while the feature is off MUST return a "gone" response with a short page saying the link is no longer available.
- **FR-042**: A link holder MUST only see content of the build the link was created for, and of its related builds when Related builds is on. Holders MUST NOT see any other build, job, folder, view or configuration of the controller.
- **FR-043**: A link's content MUST be produced under the controller's system identity, so that the link keeps working when the sharer's account is disabled or removed (G4). The sharer's name MUST still appear as the creator.
- **FR-044**: The only state-changing action a link holder can take is Run again (FR-023 to FR-027). Requests for it MUST be accepted without a Jenkins crumb, and MUST be limited to the parameters and actions described in this specification.

**Permissions and administration**

- **FR-045**: Run/Share MUST be implied by Job/Read, so it works with the matrix and folder authorization strategies. Administrators MUST be able to remove the implication in global security configuration.
- **FR-046**: Job owners (users with Job/Configure on a job or folder) MUST be able to turn sharing off for that job or for a folder and everything under it, with the setting under the job's configuration.
- **FR-047**: Administrators (Overall/Administer) MUST be able to turn Shared Build Links on or off, set the maximum lifetime (default 30 days, allowed range 1 to 180 days), and turn each of Console, Tests, Artifacts, Related builds and Re-run off controller-wide (all on by default).
- **FR-048**: Shared Build Links MUST be off by default for upgraded controllers and on by default for new installations from release 2.545.
- **FR-049**: No link may expire later than the maximum lifetime counted from when it was created or last extended, except links described in FR-050.
- **FR-050**: A link on a build marked "Keep this build forever" MUST have no expiry of its own and remain valid for as long as the build is kept. When the build is unmarked, the normal maximum lifetime applies from that day.

**Lifecycle and data**

- **FR-051**: Deleting a build MUST delete its links. Deleting a job MUST delete its links.
- **FR-052**: Renaming or moving a job MUST keep its links working and update them to point to the same build.
- **FR-053**: Links and their state (label, sections, creator, creation time, expiry, download limit and count, revocation, delivery status) MUST survive a controller restart.
- **FR-054**: Each sharer's recent webhook URLs (FR-031) MUST be stored per user and MUST NOT be visible to other users.

**Logging, audit and telemetry**

- **FR-055**: Link creation, extension, revocation and delivery MUST be recorded in the controller log at information level with the link identifier, job, build, sharer and sections. Each of these events MUST also be published so that audit extensions can subscribe to it.
- **FR-056**: Link views and downloads MUST be counted per link and shown on the build's link list, and logged at a detailed level.
- **FR-057**: If usage statistics collection is enabled, the system MUST report the number of links created per week, the sections chosen, the delivery type, and the share of links opened at least once. Nothing identifying the controller's users or their projects is to be sent.

**Performance**

- **FR-058**: The rendered page and JSON of a finished build MUST be cached for 10 minutes and shared by all links to that build. Running builds MUST NOT be cached.
- **FR-059**: Holder traffic MUST NOT slow down running builds or the build pages of the controller by more than 5% (see SC-007).

### Key Entities

- **Shared Build**: The build a link points to, identified by its job's full name and build number. A build can have many links.
- **Share Link**: One record per link. Holds: identifier, label, the shared build, the set of included sections, the creator, creation time, expiry (or none, for kept builds), optional download limit and count of completed downloads, revocation details, and delivery records.
- **Section**: One of Console, Tests, Artifacts, Related builds or Re-run. Summary is always included.
- **Related Build Relation**: A derived relationship between builds through upstream causes (both directions). It is computed when a page is shown, not stored.
- **Delivery Record**: For a link, one email or chat delivery attempt or set of attempts, with recipients (email addresses or webhook destination), status, response shown to the sharer, and retry state.
- **Recent Destinations**: A sharer's last five webhook URLs, private to that sharer.
- **Controller Settings**: Feature on/off, maximum lifetime, controller-wide section availability, and the job or folder sharing settings.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A sharer can create a link to a build, with a label, chosen sections and a lifetime, in no more than two actions from the build page.
- **SC-002**: A holder with no account can open a link and read the build's Summary and selected sections without any sign-in step, in every browser the controller supports.
- **SC-003**: 100% of requests for content the link does not include (sections not selected, other builds, other jobs, configuration) are refused, in the acceptance tests for this feature.
- **SC-004**: 100% of requests made after a link is revoked, expired, or switched off for its job or the controller are refused on the first request after the change.
- **SC-005**: For any link with a download limit N, the number of completed downloads never exceeds N, including with concurrent downloads and with interrupted and resumed downloads.
- **SC-006**: For design partners, the median time from a build finishing to the outside party seeing it through a link is under 5 minutes.
- **SC-007**: With 40 holders polling a release build's JSON every 30 seconds, the controller's build pages and running builds show no more than a 5% slowdown compared with no link traffic.
- **SC-008**: 100% of chat test sends display the service's response status and body in the dialog.
- **SC-009**: Among controllers that grant anonymous read access to jobs today, 30% have removed it within 90 days of the LTS release.
- **SC-010**: Support tickets resolved by "enable anonymous read" for outside viewing fall, and fewer than 10 tickets about sharing are raised per quarter within 90 days of the LTS release.

## Assumptions

The PRD left the following points open or in tension. Each is decided here; the decisions are the basis for the plan.

- **Open question 1 (abort)**: "Send when finished" also delivers when a build is aborted, following the PRD's stated lean.
- **Open question 2 (QR code)**: Not in this feature. Out of scope for release 2.545.
- **Open question 3 (custom header/logo from a theme plugin)**: Not in this feature. Holder pages use the standard Jenkins look only.
- **Open question 4 (localisation)**: Holder-facing text is localised in the first eight languages designated by the project's translation process; others fall back to English and follow the normal translation flow.
- **Tension: "every link expires" (G2) vs. "Keep this build forever" (§10.2)**: The specific rule in §10.2 wins. Links on kept builds have no expiry of their own, as FR-050 states. Revoking them and unmarking the build remain the controls.
- **Tension: download counting (FR-13 vs. §7.5)**: The PRD's design says a range response that reaches the end of a file increments the count, which would charge a resumed download a second time. The requirement says a resumed download is not an extra use. Decision: the requirement wins; a file's completion counts once per link, and a resumed download that completes it is that one use (FR-021).
- **Tension: concurrent downloads and limits**: The PRD counts at completion, which could allow concurrent downloads to exceed a limit. Decision: the limit is enforced so the count never exceeds it (FR-021, SC-005).
- **Anonymous principal and Run/Share**: The PRD says Run/Share is implied by Job/Read. If a controller grants Job/Read to the anonymous user, that implication would let anonymous visitors create links, which works against G5. Decision: only authenticated users can create, extend, share again or revoke links; anonymous users can open links but cannot create them. Administrators can still remove the implication as the PRD describes. This needs confirmation from the PM.
- **Related builds and job visibility**: The PRD does not say whether related builds from other jobs can expose their console and test results through a link. Decision: the sharer's choice of Related builds (with Console and Tests) is the consent for those sections on related builds, and related builds of jobs with sharing turned off are hidden (User Story 6, scenario 5).
- **Section not applicable at creation via REST or CLI**: Refused with an error rather than silently dropped, so that automation gets a clear failure (FR-005).
- **Controller-wide feature off**: Links are refused and kept, not deleted, so turning the feature back on restores valid links.
- **Deleted build**: Its links are removed and return not found, not "gone" (FR-041, FR-051).
- **Holder's re-run authorization**: The new build runs with the same authorization the controller applies to any triggered build (PRD §7.3); the holder does not gain any other permission.
- **Preview gate**: During preview, a controller may enable the feature with a deployment-time switch (`-Djenkins.share.ShareLinks.enabled=true`) before it is on by default; this switch is an operator setting, not a user setting, and is removed when the feature becomes default.
- **Keep-forever links and the maximum lifetime**: The administrator's maximum does not apply to kept builds (FR-050).
- **Email and chat**: Email uses the controller's existing mail settings; chat posts use the controller's configured outbound proxy. No new outbound destinations are added by default.
- **Usage telemetry**: Only when the controller's existing opt-in usage statistics are enabled.
- **Design-partner preview**: Preview before the 2.545 default is a rollout matter and does not add requirements.
- **Scope**: A link always points at one build. Sharing whole jobs, folders or views, comments, approvals and sign-off by holders, guest accounts and any new kind of user are out of scope (PRD §2).
- **Defaults**: Lifetime default 30 days; maximum 180 days; all sections available by default; no download limit by default; delivery off by default.
