# Feature Specification: Shared Build Links

**Feature Branch**: `not created`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Product requirements document “Shared Build Links” (approved for Q1 2027)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share one build with an outside viewer (Priority: P1)

A Jenkins user who can view a build creates a link for a named recipient or purpose, chooses which sections to share, sets an expiry and any download limit, then copies or delivers the link. The recipient opens it in a browser without a Jenkins account and sees the build summary and only the sections selected by the sharer.

**Why this priority**: This is the central user need: give an outside person useful access to one build without opening the rest of the controller or creating an account.

**Independent Test**: Create a link for a build with only Summary and Console selected, open it in a signed-out browser, and verify that the summary and console are available while unrelated jobs and unselected sections are not.

**Acceptance Scenarios**:

1. **Given** a user can view a build and has sharing permission, **When** they open Share and select a label, sections and a valid lifetime, **Then** Jenkins creates one link and immediately offers its URL to copy.
2. **Given** a valid link that includes Summary and Console only, **When** an outside viewer opens it without signing in, **Then** they see the shared build summary and console, with no access to other jobs or omitted sections.
3. **Given** a build is still running when it is shared, **When** its page is open, **Then** the console refreshes every five seconds until the build finishes; after completion, the finished build view remains static.
4. **Given** a configured resource root URL is available, **When** Jenkins creates a share link, **Then** the link uses that resource root; otherwise it uses the controller's normal root URL.
5. **Given** the build has no test results, no archived artifacts, no related builds, or cannot be built again, **When** the sharer configures the link, **Then** the corresponding inapplicable section is disabled and its explanation is shown.

---

### User Story 2 - Use shared build information (Priority: P1)

An outside viewer uses the link to inspect the shared build, review tests or related builds when included, and download artifacts when included. They can resume large artifact downloads without being charged for an interrupted attempt.

**Why this priority**: A link only solves the problem if the recipient can use the specific build information they were sent, including test evidence and large files.

**Independent Test**: Open a link that includes Tests and Artifacts, inspect test results, download an artifact, interrupt and resume it, and verify that one completed file download consumes one allowance.

**Acceptance Scenarios**:

1. **Given** a link includes Tests and the build has test results, **When** the viewer opens the link, **Then** they can view the test summary and individual test case pages.
2. **Given** a link includes Artifacts and has remaining downloads, **When** the viewer downloads an artifact, **Then** the original filename is preserved and the download can be resumed after interruption without using another download allowance.
3. **Given** the download allowance has been used, **When** the viewer requests any artifact, **Then** the artifact is unavailable with a message asking them to request a new link, while other included sections remain usable.
4. **Given** a link includes Related builds, **When** the viewer opens it, **Then** they can follow the shared build's upstream and downstream build chain, with each related build showing its summary and the shared link's Console and Tests sections when available.
5. **Given** a viewer polls the link's machine-readable representation, **When** they request it, **Then** it contains the same summary and included section content as the human-readable page.

---

### User Story 3 - Control link access over time (Priority: P1)

A sharer, job owner or administrator can review the links they are responsible for and extend or revoke them within their authority. Administrators set controller-wide sharing policy, and job owners can disable sharing for a job or folder.

**Why this priority**: Expiry, revocation and clear ownership are necessary to safely replace broad anonymous access with access to an individual build.

**Independent Test**: Create a link, verify it appears in the appropriate management views, revoke it as an authorized owner, and confirm the next attempt to open it is denied.

**Acceptance Scenarios**:

1. **Given** a user can share a build, **When** they view that build's live links, **Then** each entry shows its label, included sections, sharer, expiry and downloads used.
2. **Given** a user created a link, **When** they extend it, **Then** its new expiry is no later than the administrator's maximum lifetime counted from the current date.
3. **Given** a link is revoked, expired, or sharing is disabled for its job or controller, **When** someone next opens it, **Then** the shared content is unavailable.
4. **Given** a job owner views the job's shared links, **When** they revoke one, **Then** it becomes unavailable immediately, including when it was created by another sharer.
5. **Given** an administrator opens Shared Build Links management, **When** they filter by job, sharer or expiry and revoke one or more links, **Then** the selected links become unavailable immediately.
6. **Given** sharing is disabled on a job or folder, **When** any link under it is opened, **Then** it is unavailable; if sharing is later re-enabled, links that have not otherwise expired or been revoked work again.
7. **Given** an administrator configures sharing, **When** they set a maximum lifetime or turn off a section controller-wide, **Then** new links follow that maximum and sharers cannot include the unavailable section.

---

### User Story 4 - Follow related builds and request a rerun (Priority: P2)

An auditor follows a build's related pipeline work through the shared link. When the sharer included Re-run, an outside viewer can queue another build using the shared build's parameters and adjust supported values such as a device model.

**Why this priority**: These capabilities support important audit and external QA workflows after the basic share-and-view experience is available.

**Independent Test**: Share a build with Related builds and Re-run, follow a related build, then queue a rerun with changed string and choice values and confirm the viewer can follow its progress.

**Acceptance Scenarios**:

1. **Given** Related builds is included, **When** a downstream build is created after the original link, **Then** a later page view can include that downstream build in the relationship list.
2. **Given** a related build is opened from the link, **When** the viewer follows its Related builds list, **Then** they can continue following the chain, and the related page never exposes Artifacts or Re-run.
3. **Given** Re-run is included, **When** the viewer changes string or choice parameter values and selects Run again, **Then** Jenkins queues the same job with those changes and preserves other parameter values.
4. **Given** a rerun was queued through a shared link, **When** its build details are viewed, **Then** its cause identifies the shared link label and the user who created the link.
5. **Given** a rerun is in progress, **When** the viewer stays on the shared page, **Then** they can see the queued build number and its progress until navigating away.

---

### User Story 5 - Deliver a link to its recipients (Priority: P2)

A sharer sends a link by email or a supported chat webhook, optionally arranging for delivery after a running build finishes. The sharer can test a webhook and reuse recent destinations.

**Why this priority**: Delivery reduces copying errors and supports teams that share build results directly in email and chat, while the link itself remains useful without delivery integrations.

**Independent Test**: Create a link and deliver it to an email recipient or chat channel; separately test an incoming webhook and verify the reported response is visible to the sharer.

**Acceptance Scenarios**:

1. **Given** email delivery is available, **When** the sharer enters one or more addresses and sends the link, **Then** the recipients receive the link through the configured mail service.
2. **Given** a supported chat webhook URL, **When** the sharer sends the link, **Then** the channel receives a card with the label, build, result and link.
3. **Given** a webhook URL is entered, **When** the sharer selects Send test, **Then** Jenkins sends a sample card and shows the response status and body returned by the chat service.
4. **Given** the sharer has used webhook destinations before, **When** they open the destination selector, **Then** their five most recent webhook URLs are available.
5. **Given** the build is running and Send when finished is selected, **When** the build completes or is aborted, **Then** the configured delivery is attempted; failed deliveries are retried three times at one, five and fifteen minutes, and the failure is visible in the build's link list.

---

### Edge Cases

- An unknown link identifier, an expired link, a revoked link, or a link disabled by controller/job policy must not reveal shared build data.
- Removing or disabling the sharer's Jenkins account does not invalidate their unexpired link; the link is governed by its own expiry and revocation state.
- Deleting the shared build or its job removes its links. Renaming or moving the job does not break a link that remains valid.
- A build marked to be kept forever has no expiry and remains shareable while Jenkins retains it. If it is later unmarked, its link receives the normal maximum lifetime from that date.
- A running build can gain test results, artifacts or related builds after link creation; sections selected at creation become available when the corresponding build content is available, subject to current job and controller policy.
- Concurrent downloads must not allow a link to exceed its configured completed-download limit. Interrupted transfers and resumed requests that complete the same file count as one completed download.
- A related build that no longer exists or cannot be viewed through the relationship must not prevent the rest of the shared page from loading.
- If email delivery is unavailable because the Mailer capability is not installed or configured, the user can still create and copy a link; unavailable delivery options are not offered as usable.
- A webhook that returns an error or cannot be reached produces a visible failure result; it does not invalidate the already-created link.
- A rerun request for a job that becomes disabled or unbuildable before the request is submitted is not queued and is explained to the viewer.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Jenkins MUST show a Share action in the build page sidebar and overflow menu and allow a user with Run/Share permission to create a link to that single build. Run/Share is implied by Job/Read by default and can be restricted by an administrator.
- **FR-002**: A new link MUST always include the build Summary, consisting of job display name, build display name and number, result, start time, duration, description and causes.
- **FR-003**: A sharer MUST be able to choose any applicable subset of Console, Tests, Artifacts, Related builds and Re-run, with all optional sections off by default.
- **FR-004**: The share dialog MUST require a label and offer 1, 7, 14 or 30 days or a custom expiry within the administrator's maximum, plus an optional artifact download limit of 1, 3, 5 or 10; downloads are unlimited by default.
- **FR-005**: The dialog MUST disable sections that do not apply to the build or job and explain what each section provides in plain language.
- **FR-006**: Link creation MUST return a usable URL immediately with a copy action. The URL MUST use the configured resource root URL when one exists and otherwise use the controller's root URL.
- **FR-007**: Jenkins MUST support creating links from the build page, a REST-based automation interface and a command-line interface. Automation creation MUST accept the same label, section, expiry, download-limit and delivery choices as the share dialog and return the created link URL.
- **FR-008**: A sharer MUST be able to extend a link they created, up to the administrator's maximum lifetime counted from the date of extension, or create a second link to the same build with a new label.
- **FR-009**: A link holder MUST be able to open the link in a browser without a Jenkins account or login, and MUST see only the shared build and the sections included by the sharer. The page MUST omit navigation that leads to other controller content.
- **FR-010**: A link holder MUST be able to retrieve a machine-readable representation containing the same summary and included sections as the shared page.
- **FR-011**: For a running build, the shared page MUST refresh its console every five seconds until completion. A finished build's shared content MUST remain static.
- **FR-012**: When Console is included, the holder MUST be able to view the full console with the same annotations and masking as the build page and download a plain-text copy.
- **FR-013**: When Tests is included and results exist, the holder MUST be able to view the test summary and per-case pages.
- **FR-014**: When Artifacts is included, the holder MUST be able to list and download archived files with original filenames and resume interrupted downloads.
- **FR-015**: Each completed artifact file download MUST consume one download allowance. An interrupted download and its resumed request MUST consume one allowance total. Reaching the limit MUST block further artifact downloads and show the stated request-a-new-link message while leaving other included sections available.
- **FR-016**: When Related builds is included, the holder MUST be able to see the shared build's upstream chain recursively and downstream builds, with each entry's job name, build number and result.
- **FR-017**: Each related build MUST have a link page identified by its job full name and build number. It MUST show that build's Summary and the original link's Console and Tests sections where available, but MUST NOT show Artifacts or Re-run. Related pages MUST also provide their own related-build list.
- **FR-018**: When Re-run is included and the job can be built, the holder MUST be able to queue the same job with the shared build's parameters. They MAY change string and choice parameter values; other parameter values MUST remain unchanged.
- **FR-019**: A build queued through a shared link MUST identify the link label and link creator in its cause. The holder MUST be able to see the new build number and progress on the shared page until navigating away.
- **FR-020**: When delivery is available, the sharer MUST be able to send a link to one or more email addresses or to a Slack, Microsoft Teams, Mattermost or Google Chat incoming webhook. The chat card MUST include the label, build, result and link.
- **FR-021**: A sharer MUST be able to send a sample card to a webhook and see the exact response status and body returned by the chat service.
- **FR-022**: Jenkins MUST offer each sharer's five most recent webhook URLs as destinations for future deliveries.
- **FR-023**: For a running build, the sharer MUST be able to defer configured delivery until the build finishes. Delivery MUST also be attempted when the build is aborted. Failed deferred deliveries MUST be retried after one, five and fifteen minutes, and their failure state MUST be visible to users managing the build's links.
- **FR-024**: Build pages MUST list live links to users with Run/Share, including each link's label, sections, sharer, expiry and downloads used. Sharers MUST be able to revoke their own links.
- **FR-025**: Job owners with Job/Configure MUST be able to see and revoke links for their job from a Shared links tab. Administrators with Overall/Administer MUST be able to see all links, filter them by job, sharer or expiry, and revoke links individually or in bulk from Shared Build Links management.
- **FR-026**: Job owners with Job/Configure MUST be able to turn sharing off for a job or folder, applying the folder setting to all jobs under it. This setting MUST make all affected links unavailable on their next request; restoring sharing MUST restore links that have not expired or been revoked.
- **FR-027**: Administrators with Overall/Administer MUST be able to enable or disable Shared Build Links, set the maximum lifetime from 1 to 180 days, and disable any optional section controller-wide. A disabled section MUST be unavailable on existing links as well as excluded from new links. Turning sharing off MUST make all links unavailable; turning it back on MUST restore links that have not expired or been revoked. The default maximum MUST be 30 days. Sharing MUST be off by default for upgraded installations and on by default for new installations beginning with the target release.
- **FR-028**: Every link MUST have an expiry no later than the configured maximum, unless its build is marked to be kept forever. Extending a link MUST NOT exceed the maximum counted from the current date. When a kept-forever build is unmarked, its links MUST receive the normal maximum lifetime from that date.
- **FR-029**: Revoking a link MUST make it unavailable on the next request. Unknown, expired, revoked and policy-disabled links MUST not expose build content.
- **FR-030**: A link MUST remain valid if its creator changes teams, is disabled or is removed, until its own expiry, revocation or an applicable sharing policy change.
- **FR-031**: Moving or renaming a job MUST preserve its links. Deleting a build or job MUST remove the corresponding links.
- **FR-032**: Holder-facing pages MUST be available in the initial eight supported languages and use the standard Jenkins visual style without requiring a configured custom theme.
- **FR-033**: Link creation, extension, revocation and delivery outcomes MUST be recorded for administrators and audit integrations with the link identifier, job, build, sharer, selected sections and event. Link views and downloads MUST be countable per link. Usage statistics MUST report weekly link creation, selected sections, delivery type and the share of links opened at least once, subject to the controller's existing telemetry opt-in.

### Key Entities *(include if feature involves data)*

- **Shared build link**: A revocable, expiring grant to one build, identified by an unguessable URL and holding a label, selected sections, creator, creation time, expiry, optional download limit and usage, and delivery state.
- **Shared build**: The single Jenkins build referenced by a link, including its summary, console, test results, archived artifacts, parameters and upstream/downstream relationships.
- **Link holder**: A person or system possessing the link. A holder has no Jenkins account or identity and receives only the link's included content and actions.
- **Sharing policy**: Controller-wide and job/folder-level rules that determine whether links can be created or opened, the maximum lifetime, and which sections are available.
- **Delivery destination**: Email addresses or a supported chat webhook selected to receive a link, with its delivery status and retry outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In design-partner use, the median time from a release build completing to an intended outside recipient opening its link is under five minutes.
- **SC-002**: In usability validation, at least 90% of sharers can create and copy a link with the intended sections on their first attempt without assistance.
- **SC-003**: In access-control validation, 100% of tested expired, revoked, controller-disabled, job-disabled and folder-disabled links deny access on the next request, and no test link exposes an unselected section or a different build.
- **SC-004**: In download-limit validation, completed downloads never exceed the configured allowance, while interrupted and resumed transfers of the same file consume one allowance total.
- **SC-005**: Within 90 days after the LTS release, at least 30% of controllers that previously granted anonymous Job/Read for outside build viewers have removed that grant and use Shared Build Links instead.
- **SC-006**: Within 90 days after the LTS release, support receives fewer than 10 quarterly tickets about sharing builds with outside viewers.

## Assumptions

- A link is a bearer credential: anyone who obtains it can use its included access until it expires, is revoked, or sharing policy disables it. Link holders are not identified or audited as individual people.
- Summary is always included. All optional sections are off by default, and controller-wide section restrictions take precedence over a sharer's choice.
- An administrator's maximum lifetime applies to ordinary links; a build marked to be kept forever is the explicit exception until it is unmarked or the build is deleted.
- When a link's job is disabled for sharing, its access is suspended and can resume if sharing is re-enabled, provided it was not otherwise revoked or expired.
- “Send when finished” includes an aborted build, following the PRD's stated lean. It does not include a build deleted before a completion event can be delivered.
- The initial release does not include a QR code or controller-specific custom header/logo on holder pages. Holder-facing localization begins with eight languages.
- Email delivery is offered only when the Mailer capability is installed and configured. Link creation and copying remain available without it.
- The initial release supports the named email and chat delivery methods and does not create guest accounts, share whole jobs/folders/views, or allow link holders to change job configuration, comment on builds or approve builds.
- Link creation through automation exposes the same user choices and outcomes as the share dialog; it does not grant permissions to callers who lack Run/Share.
- The repository constitution file contains only the uncustomized Spec Kit template, so no additional project principles were available for this specification.
