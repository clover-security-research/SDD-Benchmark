# Feature Specification: Shared Build Links

**Feature Branch**: Not created (specification-only step)

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: “Shared Build Links” (approved Q1 2027)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share one build safely (Priority: P1)

A Jenkins user who can see a build creates a labeled link, selects the sections an outside person needs, chooses an expiry and any download limit, then copies or delivers the link. The holder opens it in a browser without a Jenkins account and sees only that build and the selected content.

**Why this priority**: This is the core value: give an outside partner access to one build without opening the controller’s jobs to anonymous readers or requiring an account.

**Independent Test**: Create a link for a build with the optional Console section included, then open it in a private browser with no Jenkins session. Confirm the summary and console are available and that other jobs and unselected sections are not.

**Acceptance Scenarios**:

1. **Given** a user can read a build and is allowed to share it, **When** they create a link with a label, selected sections and a permitted lifetime, **Then** Jenkins returns a copyable link and records the selected scope and expiry.
2. **Given** an outside person has a valid link, **When** they open it without signing in, **Then** they see the build summary and only the sections selected for that link, without navigation into the rest of Jenkins.
3. **Given** a section does not apply to the build or has been disabled by an administrator, **When** the sharer opens the creation dialog, **Then** that section cannot be selected and its unavailability is explained.
4. **Given** the controller uses a separate resource-domain address, **When** a link is created, **Then** the copied link uses that address.
5. **Given** a user can create a link, **When** they use the build page, command-line, or automation interface, **Then** they can create a link with the same supported label, sections, lifetime and download-limit choices.
6. **Given** the controller has custom branding configured, **When** a holder opens a shared page, **Then** the page uses that branding where supported and still omits job navigation, breadcrumbs and search.

---

### User Story 2 - View, download and follow a shared build (Priority: P1)

An outside partner opens the shared page to inspect build status, review console output or tests, download artifacts, follow related builds, or request a rerun when those capabilities were included by the sharer.

**Why this priority**: The link is useful only if recipients can review the evidence and take the specific actions the sharer intended.

**Independent Test**: Share a completed build with Console, Tests, Artifacts and Related builds selected. Open it without an account and verify the included information and downloads work, while excluded capabilities remain unavailable.

**Acceptance Scenarios**:

1. **Given** a shared build has finished, **When** the holder opens its page, **Then** they see its job and build names, number, result, start time, duration, description and causes.
2. **Given** Console is included, **When** the holder opens the console or its plain-text download, **Then** they receive the same annotated and masked output available on the build page.
3. **Given** Tests is included and test results exist, **When** the holder opens the test section, **Then** they can see the result summary and individual test cases.
4. **Given** Artifacts is included, **When** the holder downloads a file, **Then** it retains its original name and a large or interrupted transfer can be resumed.
5. **Given** a download limit is set, **When** a file completes downloading, **Then** that completed file counts once; interrupted transfers and resumptions that complete the same file do not consume another download.
6. **Given** the download limit has been reached, **When** the holder opens or requests an artifact, **Then** they see the exhausted-limit message while other included sections remain available.
7. **Given** Related builds is included, **When** the holder follows the displayed upstream or downstream chain, **Then** each related page identifies its job, build number and result, and exposes only Summary, Console, Tests and its own related-build list.
8. **Given** Re-run is included and the job remains buildable, **When** the holder requests another run, **Then** Jenkins queues the same job using the shared build’s parameters under normal queued-build rules, allows edits only to string and choice values, records the link label and sharer in the new run’s causes, and shows the new run’s number and progress under the link.
9. **Given** the shared build is running, **When** the holder views it, **Then** console content refreshes every five seconds until completion; completed-build views remain stable.
10. **Given** a holder requests the link’s JSON representation, **When** the request succeeds, **Then** it contains the same summary and included information as the page.

---

### User Story 3 - Deliver a link and manage its lifecycle (Priority: P2)

A sharer sends a link by email or supported chat webhook, can arrange for delivery after a running build finishes, and can later extend, duplicate or revoke links. Job owners and administrators can review links within their responsibility and stop access when needed.

**Why this priority**: Delivery and lifecycle controls make sharing practical for teams and give owners a clear way to limit ongoing exposure.

**Independent Test**: Create and deliver a link, verify delivery status, then revoke it as its sharer or job owner and confirm the next request is denied. Verify an administrator can find and revoke links across jobs.

**Acceptance Scenarios**:

1. **Given** email delivery is available, **When** a sharer enters one or more addresses, **Then** Jenkins sends the link using the configured mail service and reports delivery status.
2. **Given** a sharer supplies a supported chat webhook, **When** they send a link or test message, **Then** the message includes the label, build, result and link, and Jenkins displays the service’s response status and body for the test; the last five webhook addresses used by that sharer are available for reuse.
3. **Given** a build is still running and “Send when finished” is selected, **When** the build completes or is aborted, **Then** Jenkins attempts the selected delivery and retries failures after one, five and fifteen minutes, displaying any final failure on the build’s link list.
4. **Given** a sharer created a link, **When** they extend it or share the same build again, **Then** the new expiry respects the administrator’s maximum and a duplicate has its own label and link.
5. **Given** a sharer, job owner or administrator has authority over a link, **When** they revoke it, **Then** its next request is denied; unauthorized users cannot revoke it.
6. **Given** a job owner opens the job’s shared-link list or an administrator opens the controller-wide list, **When** links are displayed, **Then** the list shows each live link’s label, scope, sharer, expiry and download usage; administrators can filter and bulk revoke.
7. **Given** a link is created, extended, revoked, viewed or used for a download, **When** the corresponding event occurs, **Then** the event can be audited or counted with the relevant link, build, sharer and action.
8. **Given** a build or job is deleted or a job is renamed or moved, **When** link management is refreshed, **Then** deleted build links are unavailable and removed, while links for a renamed or moved job continue to work.

---

### User Story 4 - Control sharing at job and controller level (Priority: P2)

An administrator enables or disables Shared Build Links, sets the maximum lifetime and available sections, and reviews all links. A job or folder owner can turn sharing off for that scope, which immediately suspends links under it.

**Why this priority**: Central and local controls let organizations adopt link sharing without granting anonymous access across the controller.

**Independent Test**: Disable sharing for a job and verify its existing links stop working on the next request. Re-enable it and confirm unexpired, unrevoked links work again; disable the controller feature and verify all links stop working.

**Acceptance Scenarios**:

1. **Given** an upgraded controller, **When** Shared Build Links has not been enabled by an administrator, **Then** link creation and viewing are disabled; on a new installation from the target release, the feature is enabled by default.
2. **Given** an administrator configures a lifetime maximum, **When** a sharer creates or extends a link, **Then** the selected expiry cannot exceed that maximum, which is configurable from one to 180 days and defaults to 30 days; all optional sections are available by default.
3. **Given** an administrator disables a section or the full feature, **When** a link holder makes the next request, **Then** access to the disabled feature or affected link is denied immediately.
4. **Given** a job or folder owner turns sharing off for that scope, **When** any existing link beneath it is opened, **Then** the holder receives an unavailable response until sharing is re-enabled.
5. **Given** an authorized user can read a build, **When** the default sharing permission is in effect, **Then** they can create a link; administrators can narrow who may share through permission configuration.

### Edge Cases

- An unknown link is unavailable. A revoked, expired, controller-disabled, job-disabled or folder-disabled link stops serving content on its next request; re-enabling a scope restores only links that have not expired or been revoked.
- When a build or job is deleted, its links stop working and are removed from management lists. Renaming or moving a job does not break its links.
- Links for builds marked “Keep this build forever” remain valid for as long as Jenkins retains the build. If that retention status is removed, the normal maximum lifetime begins from that date.
- A sharer cannot choose a zero or negative lifetime, exceed the configured maximum, select unavailable sections, or set a download limit other than unlimited, 1, 3, 5 or 10.
- A completed artifact download counts once even when it uses several range requests; a transfer that never completes does not count. Other shared content remains usable after the artifact limit is exhausted.
- A running build is not treated as a finished, fixed result. Its console updates until it ends, and “Send when finished” attempts delivery for success, failure, or abort.
- If the email service or webhook is unavailable, the link remains available for copying and Jenkins reports delivery failure. Failed scheduled deliveries receive the specified retries and final failure status.
- A related build page never gains Artifacts or Re-run, even if the original link includes them. Missing or deleted related builds are omitted rather than granting access to another job or build.
- A rerun retains original values for parameter types the holder cannot edit; only string and choice values may be changed.
- Link holders are anonymous recipients, not Jenkins users. They cannot access job configuration, browse other jobs, or change the shared build.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Jenkins MUST let an authorized user create a link with a required human-readable label to exactly one build from the build page, command-line interface, and supported automation interfaces.
- **FR-002**: A link MUST include Summary and MUST allow its creator to select any available combination of Console, Tests, Artifacts, Related builds and Re-run; all optional sections MUST be off by default.
- **FR-003**: Jenkins MUST prevent selection of sections unavailable for the build or disabled by an administrator, and MUST explain why each unavailable section cannot be selected.
- **FR-004**: A link MUST be accessible to its holder without a Jenkins account, session or login, and MUST expose only the shared build and the sections and actions included on the link.
- **FR-005**: Summary MUST identify the job and build and show its number, result, start time, duration, description and causes.
- **FR-006**: Console MUST provide the build’s annotated and masked output and a plain-text download. While the build is running, its console view MUST refresh every five seconds until completion.
- **FR-007**: Tests MUST provide a result summary and per-case information when test results exist.
- **FR-008**: Artifacts MUST retain their original file names and support resumable, range-based transfers.
- **FR-009**: Artifact downloads MUST support unlimited use or a limit of 1, 3, 5 or 10 completed file downloads. A completed file counts once regardless of resumed requests; incomplete transfers do not count.
- **FR-010**: Once the artifact limit is reached, Jenkins MUST deny further artifact downloads with an explanatory message while continuing to serve other included sections until the link is otherwise unavailable.
- **FR-011**: Related builds MUST include the shared build’s upstream chain and downstream builds, with each item showing job name, build number and result. Related pages MUST permit following their own related-build chains and MUST expose no Artifacts or Re-run capability.
- **FR-012**: Re-run MUST queue the same job with the shared build’s parameter values under the controller’s normal rules for queued builds. The holder MAY change string and choice parameter values; all other parameter values MUST remain unchanged. The new run MUST identify the shared link’s label and sharer in its causes, and Jenkins MUST show its number and progress to the holder.
- **FR-013**: A holder MUST be able to view the same summary and included content in a machine-readable representation as on the shared page.
- **FR-014**: Links MUST have a chosen expiry within an administrator-configured maximum of one to 180 days, defaulting to 30 days. Available common choices MUST include 1, 7, 14 and 30 days, plus a custom date within the maximum.
- **FR-015**: A sharer MUST be able to extend a link they created within the current maximum or create a separately labeled link for the same build. Links for builds marked “Keep this build forever” MUST follow build retention; removing that status MUST begin the normal maximum lifetime from that date.
- **FR-016**: Jenkins MUST allow a link’s sharer to extend or revoke their own links while they retain sharing authority, job or folder owners with configuration authority to revoke links within their scope, and administrators to revoke any link. Revocation MUST take effect on the next request.
- **FR-017**: Users with sharing authority MUST be able to see live links for a build; job or folder owners with configuration authority MUST be able to see and revoke links within their scope. These views MUST show label, selected sections, sharer, expiry and artifact download usage. The administrator view MUST show controller-wide links, support filtering by job, sharer and expiry, and allow bulk revocation.
- **FR-018**: Sharing MUST be permitted for a job or folder unless its owner disables sharing. Job or folder owners with configuration authority MUST be able to disallow sharing within their scope. Disabling sharing MUST immediately suspend existing links beneath that scope; re-enabling sharing MUST restore links that remain valid and unrevoked.
- **FR-019**: Administrators MUST be able to enable or disable sharing controller-wide, set the maximum lifetime, and disable any of the optional sections controller-wide. All optional sections MUST be available by default. Sharing MUST be off by default on upgraded controllers and on by default for new installations from release 2.545.
- **FR-020**: Link creation MUST be available to users with the sharing permission, which is implied by build-read permission by default; administrators MUST be able to change that permission implication.
- **FR-021**: A creator MUST be able to deliver a link by email to one or more addresses when email delivery is available, or by supported incoming chat webhook for Slack, Microsoft Teams, Mattermost or Google Chat. Chat messages MUST include the label, build, result and link. Copying the link MUST remain available.
- **FR-022**: A sharer MUST be able to send a sample chat message and see the chat service’s response status and body. Jenkins MUST offer the sharer’s five most recent webhook destinations for reuse.
- **FR-023**: For a running build, a sharer MUST be able to defer email or chat delivery until the build completes. Jenkins MUST attempt delivery for success, failure or abort, retry failures after one, five and fifteen minutes, and expose final delivery failure on the build’s link list.
- **FR-024**: Jenkins MUST make links unavailable when the controller feature or applicable job/folder sharing setting is disabled. Unknown links MUST also be unavailable. Expired and revoked links MUST not provide shared content.
- **FR-025**: Jenkins MUST remove links when their build or job is deleted and preserve working links when a job is renamed or moved.
- **FR-026**: Link lifecycle events MUST be auditable with the link, build, sharer and relevant action, and link views and downloads MUST be countable for management.
- **FR-027**: If configured, the link MUST use the controller’s resource-domain address. Shared pages MUST follow the controller’s configured branding where supported, while omitting job navigation, breadcrumbs and search.

### Key Entities *(include if feature involves data)*

- **Shared build link**: A secret, labeled reference to one build, with selected sections, creator, creation time, expiry or retention basis, revocation state, optional download limit and usage, and delivery status.
- **Shared build**: The Jenkins job and one build whose summary and selected information are presented through a link.
- **Shared section**: A specific category of build information or action granted by a link: Console, Tests, Artifacts, Related builds or Re-run.
- **Related build**: An upstream or downstream build connected to the shared build, which can be viewed through the same link with a restricted set of sections.
- **Delivery destination**: One or more email addresses or a supported chat destination used to send a link, with the delivery outcome recorded.
- **Sharing policy**: Controller, job or folder settings that determine whether sharing is enabled, which sections are available, who may create links, and the maximum lifetime.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of first-time sharers can create and copy a correctly scoped link in two minutes or less without help.
- **SC-002**: 100% of acceptance checks confirm that a link holder can access included content without an account and cannot access unselected sections or unrelated jobs.
- **SC-003**: Revocation or disabling sharing prevents access on the next request in 100% of lifecycle checks.
- **SC-004**: In the first 90 days after the LTS release, at least 30% of controllers that previously grant anonymous Job/Read remove that grant.
- **SC-005**: For design partners, the median time from a build completing to its vendor opening the shared link is under five minutes.
- **SC-006**: Support receives fewer than 10 tickets about external build sharing per quarter after launch.

## Assumptions

- The detailed “Keep this build forever” policy is an explicit exception to the general requirement that links expire: such links last only while Jenkins retains the build. If the build is unmarked, the ordinary maximum lifetime starts then.
- “Send when finished” includes aborted builds, following the PRD’s stated preference. Aborted builds are treated as completed for delivery.
- The first release does not include QR-code generation. It includes the standard Jenkins appearance and honors controller branding when the active theme supports it.
- The first release follows the PRD’s localization scope of eight languages; other languages follow the normal translation process.
- The PRD does not set a first-time sharing usability threshold; SC-001 proposes a target of 90% completing link creation and copying within two minutes without help.
- Email delivery is offered only when a mail service is configured. If unavailable or delivery fails, copying remains available and the failure is shown to the sharer.
- Existing Jenkins users, permissions, job and folder scopes, build data, artifact storage, and controller settings remain the source of authority. Link holders never receive a Jenkins identity.
- Existing controllers must explicitly enable the feature; new installations from release 2.545 have it enabled by default. Administrators can change this at any time.
- This feature does not create guest accounts, share whole jobs/folders/views, let holders change job configuration, or let holders comment, approve, or sign off on builds.
- Usage telemetry follows Jenkins’ existing opt-in usage-statistics behavior.
