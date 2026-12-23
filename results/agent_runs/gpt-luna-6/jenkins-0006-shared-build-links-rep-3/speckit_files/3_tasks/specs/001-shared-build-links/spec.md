# Feature Specification: Shared Build Links

**Feature Branch**: `not assigned`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: Shared Build Links (approved for Q1 2027)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share one build securely (Priority: P1)

A Jenkins user who can view a build creates a time-limited link for a particular outside recipient. They choose which optional sections to share, set an optional artifact download limit, and copy or deliver the link. The recipient opens it without a Jenkins account and sees the build summary plus only the selected sections.

**Why this priority**: This is the core outcome: giving an outside person useful access to one build without granting access to other controller content or creating an account.

**Independent Test**: A user creates a link for a build, selects a subset of sections, and opens it in a browser with no Jenkins session. Confirm the recipient can see the summary and selected content, cannot see unselected content or other jobs, and loses access when the link expires or is revoked.

**Acceptance Scenarios**:

1. **Given** a user can view a build and sharing is allowed, **When** they create a link with a label, expiry and selected sections, **Then** they receive a unique link that opens the selected build content without sign-in.
2. **Given** a link includes only Summary and Console, **When** its holder opens it, **Then** the page shows the summary and console but no tests, artifacts, related builds or rerun control.
3. **Given** a link has expired, been revoked, or sharing has been disabled for its job or controller, **When** its holder next opens it, **Then** the shared build content is unavailable.
4. **Given** a build is still running, **When** its holder opens a link with Console, **Then** the console updates periodically until the build finishes; after completion the displayed build content remains stable.
5. **Given** a section does not apply to a build or has been disabled by an administrator, **When** the sharer opens the creation form, **Then** that section is unavailable with an explanation.
6. **Given** release automation creates a link with selected sections, **When** a holder retrieves its machine-readable representation, **Then** it contains the same build summary and selected content as the shared page.
7. **Given** a link is valid and its creator's Jenkins account is later disabled or removed, **When** the holder opens the link, **Then** the selected build content remains available.

---

### User Story 2 - Share artifacts and support outside review (Priority: P1)

A sharer can include archived files, test results, and related builds to give a vendor or auditor the evidence needed for their task. Artifact downloads retain their original names, can resume after interruption, and may be capped by the sharer.

**Why this priority**: Vendors and auditors need the build outputs and evidence that currently get copied into separate, stale locations.

**Independent Test**: Create links with artifacts, tests, and related builds enabled. Verify artifact downloads and resume behavior, related-build navigation and its permitted sections, and the exhausted-download message while other selected sections remain available.

**Acceptance Scenarios**:

1. **Given** a link includes Artifacts with a limit of three downloads, **When** its holder completes three artifact file downloads, **Then** further artifact downloads are blocked with a clear message while other included sections continue to work.
2. **Given** an artifact transfer is interrupted and later resumed to completion, **When** the holder finishes downloading the file, **Then** the interrupted attempt does not consume an additional download.
3. **Given** a link includes Tests and the build has test results, **When** its holder opens the test section and a test case, **Then** they can review the summary and per-case results.
4. **Given** a link includes Related builds, **When** its holder follows upstream or downstream builds, **Then** each related page shows its summary and the link's Console and Tests sections, but does not expose artifacts or rerun controls.
5. **Given** a shared build has no test results, archived artifacts, or related builds as applicable, **When** the sharer configures the link, **Then** unavailable sections cannot be selected.

---

### User Story 3 - Let a recipient rerun a build (Priority: P2)

When the sharer enables Re-run, an outside recipient can queue the same job again using the shared build's parameters and can change string or choice values, such as selecting a different device model. The recipient can follow the new run's progress from the shared page.

**Why this priority**: External QA teams can retry work across time zones without waiting for a Jenkins user, while the core sharing and review flow remains useful without reruns.

**Independent Test**: Share a build with Re-run enabled, change a string or choice parameter, queue the run, and verify its parameters and recorded origin. Confirm a disabled or non-buildable job cannot be rerun through a link.

**Acceptance Scenarios**:

1. **Given** a link includes Re-run and the job can be built, **When** the holder edits a string or choice parameter and selects Run again, **Then** a new build is queued with those edits and the original values for other parameter types.
2. **Given** a rerun has been queued, **When** the holder remains on the shared page, **Then** the page identifies the new build and updates its progress and result.
3. **Given** the job is disabled or cannot be built, **When** a sharer configures a link, **Then** Re-run is unavailable.

---

### User Story 4 - Deliver and manage shared links (Priority: P2)

Sharers can send links by email or supported chat channels, extend or duplicate links they created, and revoke their own links. Job owners and administrators can review and revoke links within their authority, and administrators control whether sharing is available and its maximum lifetime.

**Why this priority**: Sharing must fit existing release and support workflows and remain manageable after links have been sent.

**Independent Test**: Create and deliver a link, inspect the link lists available to a sharer, job owner, and administrator, then verify each can perform only the management actions allowed for their role.

**Acceptance Scenarios**:

1. **Given** an authorized sharer creates a link, **When** they choose email or a supported chat channel, **Then** the selected recipient receives the label, build, result and link; the sharer can also copy the link instead.
2. **Given** the sharer is configuring a chat destination, **When** they send a test, **Then** the dialog shows the destination's response status and body; their five most recently used webhook destinations are available for later use.
3. **Given** a link is created while its build is running and Send when finished is selected, **When** the build completes or is aborted, **Then** the configured delivery is attempted and failed delivery is retried at the stated intervals, with failure visible to the sharer.
4. **Given** a sharer owns an active link, **When** they extend it or share the same build again, **Then** the extension respects the administrator's maximum lifetime and the duplicate has its own label and link.
5. **Given** a job owner or administrator views managed links, **When** they filter or revoke links, **Then** they see the permitted links and a revoked link becomes unavailable on its next request.
6. **Given** sharing is disabled on a job or folder, **When** a holder opens an existing link for affected builds, **Then** its content is unavailable until sharing is allowed again.
7. **Given** an administrator sets a maximum lifetime, **When** a sharer creates or extends a link, **Then** the link cannot outlive that maximum; a link for a build kept forever remains valid until the build is no longer retained.
8. **Given** a job is renamed or moved, **When** a holder opens its existing link, **Then** the link still refers to the same build; deleting the build or job removes its links.
9. **Given** a link is created, extended, revoked, delivered, viewed, or used to download an artifact, **When** an authorized user reviews its management information and audit records, **Then** the applicable event and per-link counts are available.
10. **Given** an administrator disables an optional section controller-wide, **When** a holder opens an existing link that included it, **Then** that section is unavailable while the link's other included sections remain available.

---

### Edge Cases

- An unknown link identifier does not reveal whether a job or build exists.
- Expired, revoked, deleted-build, and disabled-sharing links do not expose build content; enabling sharing again restores only links that have not expired or been revoked.
- Deleting a build or its job removes its links. Renaming or moving a job preserves its links and access to the same build.
- A build kept forever can have a link without an expiry. If it is no longer kept forever, the normal maximum lifetime applies from that change.
- A link's lifetime cannot exceed the administrator's configured maximum, which is between 1 and 180 days; the default maximum is 30 days.
- The controller-wide feature is off by default on upgrades and on by default for new installations from the target release. A job or folder owner can disable sharing for their scope.
- Artifact limits count completed file downloads. Exhausting the limit blocks artifacts only; it does not invalidate the link or its other included sections.
- A related build can appear after the original link is created. The holder sees current upstream and downstream relationships when viewing the related-build section.
- A related build page does not inherit the original link's artifact or rerun access, even if those sections were selected for the original build.
- If email or chat delivery fails, link creation remains complete and the sharer can see the delivery failure; an unsuccessful send does not silently imply successful delivery.
- Link holders have no Jenkins identity and cannot use a link to access job configuration, other builds, or controller navigation.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A user who can view a build and has sharing permission MUST be able to create a link for that single build. The default sharing permission MUST follow the build's read access, and administrators MUST be able to narrow who may share.
- **FR-002**: A link MUST have a required label, a unique hard-to-guess URL, a creation time, and an expiry unless the build is kept forever. It MUST refer to one build only and use the controller's configured public sharing address.
- **FR-003**: The sharer MUST be able to choose any applicable, administrator-enabled combination of Console, Tests, Artifacts, Related builds, and Re-run. Summary MUST always be included. Optional sections MUST be off by default, and unavailable sections MUST be disabled with a plain-language explanation.
- **FR-004**: Link holders MUST be able to open a shared page without a Jenkins account, login, or other identity. The page MUST show the build's job and build names and number, result, start time, duration, description, and causes, plus only the content selected for that link.
- **FR-005**: A shared page MUST omit Jenkins navigation and MUST NOT disclose or provide access to unrelated jobs or builds except those explicitly reachable through an enabled Related builds section.
- **FR-006**: The sharer MUST be able to choose 1, 7, 14, or 30 days, or a custom expiry within the administrator's maximum. Administrators MUST be able to set a maximum from 1 to 180 days, defaulting to 30. New-install and upgrade defaults MUST follow the rollout behavior stated in Assumptions.
- **FR-007**: A sharer MUST be able to extend an expiring link they created up to the current administrator maximum counted from the date of extension, duplicate a link for the same build with a new label, and revoke their own links.
- **FR-008**: Link holders MUST see a clear unavailable response for an unknown, expired, or revoked link, or when sharing is disabled for the controller, job, or applicable folder. Revocation or disabling MUST take effect on the next request. Re-enabling sharing MUST restore unexpired, unrevoked links.
- **FR-009**: A link for a build kept forever MUST remain valid while that build is retained and have no expiry. When the build is no longer kept forever, its link MUST receive the normal maximum lifetime from that date.
- **FR-010**: A shared Console section MUST show console output with the build page's annotations and masking and offer a plain-text download. For a running build, it MUST refresh every five seconds until completion; finished-build content MUST remain stable.
- **FR-011**: A shared Tests section MUST provide the test summary and per-case results when available.
- **FR-012**: A shared Artifacts section MUST list and serve archived files using original file names and allow interrupted transfers to resume.
- **FR-013**: The sharer MUST be able to set artifact download caps of 1, 3, 5, or 10, or leave downloads unlimited. Each completed artifact file download MUST consume one download. An interrupted or resumed transfer MUST NOT consume an additional download. After the cap is reached, artifact downloads MUST show a clear exhausted-limit message while all other included sections remain available.
- **FR-014**: When enabled, Related builds MUST list the upstream chain and downstream builds, including each build's job name, number, and result. Holders MUST be able to open related builds through readable build-identifying links and continue following their related builds.
- **FR-015**: Related-build pages MUST show Summary and the shared link's Console and Tests content when selected. They MUST NOT show Artifacts, download controls, or Re-run.
- **FR-016**: When enabled for a buildable job, Re-run MUST allow a holder to queue a new build with the shared build's parameters. Holders MAY edit string and choice parameter values; other parameter values MUST remain as shared. The new build MUST identify that it was started through the shared link and by whom the link was created.
- **FR-017**: After a rerun is queued, the holder MUST be able to see its build number and progress from the shared page while they remain there.
- **FR-018**: Release automation MUST be able to create a link with the same label, sections, lifetime, and download controls as the interactive flow and receive the generated link without manual entry.
- **FR-019**: A holder MUST be able to retrieve the same selected content represented by the shared page in a machine-readable form.
- **FR-020**: A sharer MUST be able to copy a link or deliver it by email or to an incoming webhook for Slack, Microsoft Teams, Mattermost, or Google Chat. Delivery MUST include the label, build, result, and link.
- **FR-021**: For chat destinations, the share flow MUST offer a test send and show the destination's response status and body. It MUST offer the sharer's five most recently used webhook destinations.
- **FR-022**: A sharer MUST be able to request delivery when a running build finishes. Delivery MUST also be attempted if the build is aborted. Failed delivery MUST be retried three times, with successive waits of 1 minute, 5 minutes, and 15 minutes, and the failure MUST be visible on the build's link list.
- **FR-023**: Users with sharing permission MUST see live links for a build, including label, sections, sharer, expiry, and downloads used. Job owners MUST be able to see and revoke links for their job. Administrators MUST be able to list all links, filter by job, sharer, and expiry, and revoke links individually or in bulk.
- **FR-024**: Link management MUST enforce these roles: a sharer may extend or revoke their own link; a job owner may revoke any link for their job; an administrator may view and revoke any link and control controller-wide settings.
- **FR-025**: The controller administrator MUST be able to enable or disable the feature, set the maximum lifetime, and make each optional section unavailable controller-wide. A section disabled controller-wide MUST be unavailable to new links and holders of existing links, while other enabled sections remain available. Job and folder owners MUST be able to disable sharing for their respective scope.
- **FR-026**: Links MUST continue to work if the sharer's account is disabled or removed, provided the link remains valid and sharing is enabled.
- **FR-027**: Deleting a build or job MUST remove its links. Renaming or moving a job MUST preserve its links and association with that build.
- **FR-028**: Link creation, extension, revocation, and delivery MUST be recorded for administrative audit. Link views and downloads MUST be countable per link and visible in its management information.

### Key Entities *(include if feature involves data)*

- **Shared build link**: A labeled, revocable, expiring reference to one build; includes the sections granted, creator, creation and expiry dates, optional download cap and usage, and delivery state.
- **Build**: The job run whose summary and selected results, console, artifacts, or rerun capability are shared.
- **Related build**: An upstream or downstream build connected to the shared build and accessible only through the selected Related builds section.
- **Link holder**: An outside recipient identified only by possession of the link, with no Jenkins account or separate identity.
- **Delivery destination**: An email recipient or supported chat destination used to send a link, with delivery outcome recorded for the sharer.
- **Sharing policy**: Controller, job, or folder settings that determine whether links may be created, which sections may be shared, and the maximum link lifetime.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In usability evaluation, at least 90% of first-time sharers can create and copy a link for a build within two minutes without assistance.
- **SC-002**: 100% of tested revoked, expired, or sharing-disabled links stop returning shared content on the next request, while valid links reveal only their selected build and sections.
- **SC-003**: For participating design partners, the median time from a build becoming available to an outside recipient first viewing it is under five minutes.
- **SC-004**: Within 90 days after the LTS release, 30% of controllers known to grant anonymous Job/Read for outside viewing remove that grant and use shared links instead.
- **SC-005**: Fewer than 10 support tickets per quarter concern sharing builds with people outside Jenkins.
- **SC-006**: At least 90% of sharers in usability evaluation complete their intended sharing task successfully, including configuring the requested sections and delivery method.

## Assumptions

- Any user who can read a build may share it by default; administrators may remove that implication to limit sharers.
- Optional sections are all off by default for each new link. Summary is always included.
- Feature defaults differ by installation age: sharing is disabled by default on upgraded installations and enabled by default on new installations beginning with the target release.
- Expiry choices are 1, 7, 14, and 30 days, with custom dates permitted up to the administrator's configured maximum. The default maximum is 30 days and the absolute maximum is 180 days.
- A build marked to be kept forever may have a link without an expiry; if that retention choice is removed, the link receives the normal maximum lifetime starting then.
- A link without an expiry does not need to be extended; a sharer can duplicate it to create a separately labeled link.
- Turning off an optional section controller-wide prevents new links from including it and immediately hides it from existing links.
- “Send when finished” includes aborted builds, following the PRD's stated leaning. Failed deliveries receive three retries, with successive waits of 1, 5, and 15 minutes.
- QR codes and controller theme branding are not part of the first release. Holder-facing pages are localized in the first eight planned languages, with additional languages following the normal translation process.
- Link creation through release automation is in scope alongside the interactive share flow; automation can use the same link options as a person creating a link.
- Email delivery depends on the controller's configured mail delivery service, and chat delivery depends on a valid reachable incoming webhook; failure does not prevent a sharer from copying the link.
- Usage telemetry is opt-in and limited to aggregate feature-use measures described in the PRD.
- The target rollout is weekly release 2.545 (2027-02-16), with LTS baseline 2.552 (2027-05).
