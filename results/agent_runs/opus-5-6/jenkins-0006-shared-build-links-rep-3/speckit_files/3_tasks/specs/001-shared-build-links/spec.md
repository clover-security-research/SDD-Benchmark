# Feature Specification: Shared Build Links

**Feature Branch**: `001-shared-build-links`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD: Shared Build Links (last updated 2026-12-04). Share one build with people who don't have a Jenkins account: its status, console, test results and artifacts, through a link that expires."

References such as "PRD FR-13" or "PRD §7.4" point to the source PRD. Requirements numbered `FR-001` onward belong to this specification. Where this specification departs from the PRD, the change is listed under [Deviations from the PRD](#deviations-from-the-prd).

## Overview

People outside the Jenkins user base (vendors, contract manufacturers, external QA, auditors, customers) need to see individual builds. Today teams expose the whole controller to anonymous readers, copy output into tickets, or create accounts for outsiders. Shared Build Links lets a Jenkins user share exactly one build, with chosen sections, through a link that expires and can be revoked.

**Personas**

| Persona | Who | Needs |
|---|---|---|
| Sharer | A signed-in Jenkins user who can see the build and may share it | Make a link quickly, choose its contents, send it |
| Link holder | Anyone who has the link; has no Jenkins identity | See the build, download what was sent, occasionally run it again |
| Job owner | Holds Job/Configure on the job or folder | Turn sharing off; see and revoke the job's links |
| Administrator | Holds Overall/Administer | Control the feature, set limits, see and revoke all links |

**Sections**

| Section | What the holder can see or do |
|---|---|
| Summary (always on) | Job display name, build display name and number, result, start time, duration, description, causes |
| Console | Full console output with the build page's annotations and masking, plus a plain-text download |
| Tests | Test result summary and per-case pages |
| Artifacts | List and download of archived artifacts, optionally limited in number |
| Related builds | Builds connected through upstream causes, in both directions |
| Re-run | A **Run again** button that queues a new build |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share a build with someone who has no account (Priority: P1)

A sharer looking at a build opens the share dialog, enters a label, picks sections and a lifetime, and gets a URL to copy. The recipient opens it in any browser and sees that build's Summary and the chosen sections, without logging in.

**Why this priority**: This is the core value and the replacement for anonymous read. Nothing else works without it.

**Independent Test**: On a controller with no anonymous access, create a link with Console on, open it in a browser with no session, and confirm that only Summary and Console are available.

**Acceptance Scenarios**:

1. **Given** a finished build and a user permitted to share it, **When** they create a link with a label, Console and 7 days, **Then** they immediately see its URL and a **Copy** button.
2. **Given** that link and a browser with no Jenkins session, **When** the holder opens it, **Then** they see Summary and Console with no login prompt, sidebar, job breadcrumb or search box.
3. **Given** a link without Tests or Artifacts, **When** the holder guesses the addresses of those sections, **Then** they get "not found", and neither the page nor its JSON form reveals that content.
4. **Given** two links to the same build, one with Console and one with Summary only, **When** both are opened in either order within seconds, **Then** each shows only its own sections and its own label.
5. **Given** a running build, **When** the holder has the Console section open, **Then** it updates every 5 seconds until the build finishes.
6. **Given** a link past its expiry, **When** the holder opens any address under it, **Then** they get a short "no longer available" page and no build content.
7. **Given** a sharer whose account has since been disabled or removed, **When** the holder opens an unexpired link, **Then** it still works.
8. **Given** a build with no test results or artifacts, **When** the share dialog opens, **Then** those sections are greyed out with a reason.

---

### User Story 2 - Stop and control sharing (Priority: P1)

A sharer revokes a link sent to the wrong person. A job owner sees all live links for the job, revokes some, or turns sharing off for a job or folder. An administrator sets limits, reviews every link and can turn the whole feature off.

**Why this priority**: Exposing builds outside the organization is only acceptable if it can be controlled and stopped from the first release.

**Independent Test**: Open a link, then revoke it, turn off its job, turn off its folder and turn off the feature in separate runs. In each case the next request must be refused.

**Acceptance Scenarios**:

1. **Given** a link that was just viewed, **When** its sharer revokes it, **Then** the very next request, including for a page viewed seconds earlier, returns no build content.
2. **Given** a job with live links, **When** a job owner turns off sharing for the job or a containing folder, **Then** the links stop on their next request, and they work again if sharing is turned back on before they expire.
3. **Given** a job owner, **When** they open **Shared links** on the job page, **Then** they see each live link's label, sections, sharer, expiry and usage, and can revoke it, but cannot see its URL.
4. **Given** an administrator, **When** they filter all links by job, sharer or expiry and bulk revoke the selection, **Then** all selected links stop on their next request.
5. **Given** a link with 20 days left, **When** the administrator lowers the maximum lifetime to 7 days, **Then** the link expires no later than 7 days after it was created or last extended.
6. **Given** a user who is neither the sharer, a job owner nor an administrator, **When** they attempt to revoke or extend the link by any interface, **Then** it is refused.

---

### User Story 3 - Send artifacts with a download limit (Priority: P2)

A release engineer shares a firmware build with a contract manufacturer, with Artifacts on and a limit of 3 downloads. The manufacturer pulls large files over a slow line, resuming when it drops.

**Why this priority**: This is Northwind's primary ask, and downloads are the most sensitive content shared.

**Independent Test**: Share a build with a large artifact and a limit of 1. Interrupt and resume the download, confirm it completes, then confirm that no further copy can be obtained.

**Acceptance Scenarios**:

1. **Given** a limit of 3, **When** the holder completes three downloads, **Then** the section and further attempts show "This link's downloads have been used. Ask the sender for a new link.", while other sections keep working.
2. **Given** a limit of 1 and a download that drops partway, **When** the client resumes from where it stopped, **Then** the file completes and exactly one download is used.
3. **Given** a limit of 1, **When** several clients request the same file at the same time, **Then** no more than one full copy is delivered in total.
4. **Given** a limit of 1, **When** a client repeatedly requests all but the last byte of the file, or fetches it in pieces, **Then** it cannot obtain more data than one download allows.
5. **Given** a used-up limit, **When** Jenkins restarts, **Then** the limit is still used up.

---

### User Story 4 - Follow related builds (Priority: P2)

An auditor opens a link to a release build and follows its related builds, the compliance scan and the deploy, to confirm that each stage ran.

**Why this priority**: This is Halvorsen's primary ask. It is separable from single-build sharing and needs careful boundaries.

**Independent Test**: Share the first build of a three-build chain with Related builds on. Follow the chain to the end, then try the address of an unrelated build under the same link.

**Acceptance Scenarios**:

1. **Given** a release build that triggered a scan, which triggered a deploy, **When** the holder follows **Related builds**, **Then** they reach both, at addresses that name the job and build number.
2. **Given** a link with Related builds, **When** the holder changes the address to an unrelated build, **Then** they get "not found", identical to the response for a build that does not exist.
3. **Given** a downstream build in a job the sharer may not share, **When** the holder views Related builds, **Then** that build is neither listed nor reachable, and its name is not shown.
4. **Given** a deploy that starts two hours after the link was created, **When** the holder next opens the link after the deploy starts, **Then** it is listed within 10 minutes if the sharer is permitted to share it.
5. **Given** a link with Artifacts and Re-run on, **When** the holder opens a related build, **Then** neither is available there.

---

### User Story 5 - Run the build again (Priority: P3)

An external device lab fixes a device and runs a failed test build again on another device model, without waiting for the sharer's timezone.

**Why this priority**: High value for Pellucid, but it is the only way a holder can cause work on the controller, so it follows the read-only paths.

**Independent Test**: As a user who may build the job, share a parameterized build with Re-run on. As the holder, change a choice value, run again and watch the result.

**Acceptance Scenarios**:

1. **Given** a link with Re-run, **When** the holder changes a string or choice value and confirms, **Then** one new build is queued with those values and all other parameters unchanged.
2. **Given** that new build, **When** a Jenkins user views it, **Then** its causes include "Started through shared link '<label>' (created by <sharer>)".
3. **Given** the queued build, **When** the holder stays on the page, **Then** they see its number and result as it progresses.
4. **Given** a user who may read but not build the job, **When** they create a link by dialog, REST or CLI, **Then** Re-run is unavailable and a request that includes it is refused.
5. **Given** a password parameter, **When** the holder opens **Run again**, **Then** its value is neither shown nor changeable, though the new build uses it.
6. **Given** a submitted choice value that the job does not offer, or a changed value for a non-editable parameter, **When** it is received, **Then** no build is queued.
7. **Given** a link preview bot or crawler that opens the link, **When** it fetches pages, **Then** no build is queued.

---

### User Story 6 - Send the link by email or chat (Priority: P3)

A support engineer shares a hotfix build directly into a customer's Teams channel, tests the webhook first, and asks for delivery when the build finishes.

**Why this priority**: It speeds up sharing, but copying the URL already covers the need.

**Independent Test**: Send a test card to a permitted chat service and see its response, create a link on a running build with **Send when finished**, and confirm delivery on completion.

**Acceptance Scenarios**:

1. **Given** a webhook URL for an approved chat service, **When** the sharer selects **Send test**, **Then** a sample card is posted and the service's status and response text appear in the dialog.
2. **Given** a URL whose destination is not approved, including one on the internal network, **When** the sharer selects **Send test** or creates a link with it, **Then** Jenkins makes no request to it and explains that an administrator must approve the destination.
3. **Given** an approved destination that redirects to an unapproved one, **When** Jenkins posts to it, **Then** the redirect is not followed and the failure is reported.
4. **Given** **Send when finished** on a running build, **When** the build completes with any result, including aborted, **Then** the link is delivered.
5. **Given** a pending delivery, **When** the link is revoked, **Then** nothing is sent.

---

### User Story 7 - Share from automation (Priority: P3)

Release automation creates links after a release build through REST or the CLI, and a vendor's system polls the link's JSON.

**Why this priority**: Needed by two design partners, and it builds on Story 1.

**Independent Test**: Create equivalent links by REST and CLI, and compare each link's JSON with its page.

**Acceptance Scenarios**:

1. **Given** credentials for a permitted user, **When** automation creates a link by REST or CLI, **Then** it gets the URL, and the same rules and limits apply as in the dialog.
2. **Given** an invalid lifetime, section or missing label, **When** the request is made, **Then** no link is created and the error identifies the problem.
3. **Given** 40 links to one release build, several polled every 30 seconds, **When** they run for an hour, **Then** each returns only its own content and builds are not noticeably slowed.

### Edge Cases

- **Build or job deleted**: its links are deleted with it, and a new job of the same name does not revive them.
- **Job renamed or moved**: its links keep working, subject to the sharing settings of the new location.
- **Holder is also signed in to Jenkins**: the link shows the same content as for anyone else, and actions are attributed to the link, not to the signed-in user.
- **Keep this build forever set or cleared**: no effect on link expiry.
- **Section turned off controller-wide**: it disappears from existing links on the next request and returns if turned back on.
- **Upstream and downstream loops or very large chains**: the list stops at a fixed bound and says that it is incomplete.
- **Artifact removed after sharing**: the listing no longer shows it and a request for it gets "not found".
- **No Jenkins root URL configured**: sharing is unavailable, with an explanation, because a usable URL cannot be produced.
- **Maximum lifetime below a preset**: longer presets are not offered.
- **Job disabled or parameter definitions changed after sharing**: **Run again** is unavailable or follows the job's current parameter definitions.
- **Hostile label, description, test name, job name or artifact name**: shown as text or sanitized exactly as on the build page.
- **Restart during a pending or retrying delivery**: delivery resumes.

## Requirements *(mandatory)*

### Functional Requirements

#### Creating a link

- **FR-001**: The build page MUST offer **Share**, in the sidebar and the "⋯" menu, to signed-in users permitted to share that build, and to nobody else.
- **FR-002**: The dialog MUST collect a required label, sections (all off except Summary), a lifetime (1, 7, 14 or 30 days, or a custom date), an optional download limit (1, 3, 5 or 10; unlimited by default) and optional delivery. Choices above the administrator's maximum lifetime MUST NOT be offered or accepted.
- **FR-003**: Each section MUST have a one-line plain-language explanation. Sections that do not apply to the build, that the administrator has turned off, or that the sharer may not grant MUST be greyed out with the reason.
- **FR-004**: Creating a link MUST return its URL immediately with a **Copy** button. The URL MUST have the form `<root URL>/share/<id>/`, using the resource root URL instead when one is configured. All link functions MUST work on either address.
- **FR-005**: Link identifiers MUST be unguessable, with at least 256 bits of cryptographic randomness.
- **FR-006**: Users MUST be able to create links through REST (`POST <build URL>/share/create`) and the CLI (`create-share-link JOB BUILD` with label, sections and days). All interfaces MUST enforce identical permissions, validation and limits on the server.
- **FR-007**: A sharer MUST be able to **Extend** their own live link to a new expiry no later than the current maximum lifetime counted from that day. Expired or revoked links MUST NOT be extendable.
- **FR-008**: A permitted user MUST be able to **Share again**, producing a new link with a new label, its own expiry and a fresh download count. The user performing it MUST be permitted to grant every section copied.

#### Permission to share

- **FR-009**: A new **Run/Share** permission MUST control sharing. By default everyone who can read a build MUST have it. It MUST work with matrix and folder-based authorization.
- **FR-010**: Administrators MUST be able to switch, in the feature's settings, from "anyone who can read the build" to "only people explicitly granted Run/Share".
- **FR-011**: Sharing MUST require a signed-in user, even where anonymous users can read the build.
- **FR-012**: A sharer MUST NOT be able to grant what they cannot do themselves. Including Re-run MUST require permission to build the job. Including Artifacts MUST require the artifact permission where the controller enforces one. These checks MUST be repeated on Extend and Share again.

#### Serving a link

- **FR-013**: A live link MUST expose the build's Summary, the link's sections and, under FR-024 to FR-030, its related builds, and nothing else on the controller, whatever address, parameter or header a holder supplies.
- **FR-014**: Access MUST depend only on the link and the controls in this specification. It MUST NOT depend on whether the sharer's account still exists, nor on any Jenkins session the viewer has.
- **FR-015**: On every request, before any content (cached or not) is returned, the system MUST check that the link exists, is not revoked or expired, that sharing is on for the controller, the job and its folders, and that the requested section is on the link and enabled controller-wide.
- **FR-016**: Unknown links MUST return 404. Revoked or expired links, and links stopped by a job, folder or controller setting, MUST return 410 with a short page that discloses no build details. A section that is not on the link MUST return 404.
- **FR-017**: Link pages MUST have the Jenkins look, be read-only apart from **Run again**, and have no login prompt, sidebar, job breadcrumb or search box. The label MUST be the page title.
- **FR-018**: Console content MUST have the same masking as the build page. References in console output, descriptions and causes to other pages on the controller MUST appear as text, not working links.
- **FR-019**: Causes MUST NOT name an upstream build unless the link may show that build, and MUST NOT disclose another link's label or sharer. They appear in general terms instead, such as "Started by an upstream build".
- **FR-020**: A running build's console MUST refresh every 5 seconds until the build finishes. A finished build's content MUST need no refreshing, apart from progress of a build started with **Run again**.
- **FR-021**: `/share/<id>/api/json` MUST return the same information as the page under the same rules, and MUST NOT offer a way to request further data.
- **FR-022**: Test pages MUST be limited to the shown build's own results, without history or links to other builds.
- **FR-023**: Link pages MUST instruct browsers and intermediaries not to store content, not to send the link's address to other sites, and not to index it.

#### Related builds

- **FR-024**: With Related builds on, the page MUST list the shared build's upstream chain (recursively) and its downstream builds (recursively), with job name, build number and result.
- **FR-025**: The builds a link can show MUST be limited to the shared build's ancestors and descendants. Other descendants of an ancestor ("siblings") MUST NOT be listed or reachable.
- **FR-026**: A related build MUST be shown only if the sharer is permitted to share it and sharing is on for its job. The permission decision MUST be recorded on the link per job when a build of that job first appears as related, so that a later departure of the sharer does not break it. If the sharer cannot be evaluated at that time, the build MUST NOT be shown.
- **FR-027**: Each related build MUST open at `/share/<id>/related/<job full name>/<number>/`. The rules of FR-025 and FR-026 MUST be applied to every request to such an address, not only when listing. Every refusal MUST be indistinguishable from a nonexistent build.
- **FR-028**: Related pages MUST show Summary and the link's Console and Tests sections, never Artifacts, download limits or **Run again**.
- **FR-029**: Related pages MUST have their own Related builds list, subject to FR-025 and FR-026.
- **FR-030**: Related builds MUST be determined when viewed, so that later builds appear without changing the link. A newly started related build MUST appear within 10 minutes.

#### Artifacts and download limits

- **FR-031**: Artifacts MUST download with their original file names and support resuming. They MUST be delivered as downloads, so that their content cannot run as a page on the Jenkins address.
- **FR-032**: Artifact downloads MUST remain subject to the link's checks and limit wherever the controller stores artifacts. Holders MUST NOT be sent to a storage address that would work outside the link.
- **FR-033**: One download MUST mean one copy of one file. It starts with the first request for a file, and requests that resume the same file belong to it until a full copy has been sent. An interrupted download plus the requests that finish it MUST use one download.
- **FR-034**: The data sent under one download MUST NOT exceed the file's size plus 10%, which allows for overlap on resuming. Requests beyond that MUST start a further download if one remains and otherwise be refused.
- **FR-035**: The limit MUST be reserved before data is sent, so that simultaneous, partial or split requests cannot exceed it. Capacity reserved but not sent MUST be released when a connection ends. Unfinished downloads MUST continue to hold their place in the limit. Counts MUST survive a restart.
- **FR-036**: When the limit is used up, the Artifacts section and further downloads MUST show "This link's downloads have been used. Ask the sender for a new link." Resuming an unfinished download MUST still work, as MUST the other sections.
- **FR-037**: Links MUST NOT offer a combined archive of several artifacts.

#### Run again

- **FR-038**: With Re-run on, the shared build's page MUST offer **Run again**, which queues a new build of the same job with the shared build's parameters. Only an explicit submission MUST queue a build; opening or fetching any address MUST NOT.
- **FR-039**: Holders MUST be able to change only string and choice parameters. Choice values MUST be among those the job currently offers. Other parameters keep their values, and submissions that try to change them MUST be refused.
- **FR-040**: The page MUST show names and values only for the editable parameters. Values of sensitive parameters MUST never be sent to a holder. The share dialog MUST tell the sharer which parameter values the holder will see and may change.
- **FR-041**: The new build MUST carry the cause "Started through shared link '<label>' (created by <sharer>)", and MUST run with the authorization the controller applies to other triggered builds.
- **FR-042**: The holder's page MUST show the number and result of builds queued through that link, and nothing else about them.
- **FR-043**: Each link MUST allow at most one unfinished build started through it at a time and at most 10 in any 24 hours. Beyond that, the holder gets a message saying when to try again.
- **FR-044**: **Run again** MUST work without a session or request token. This exemption from cross-site request protection MUST cover only that one action. All creating, extending, revoking, testing and settings actions MUST keep the normal protections.

#### Delivery

- **FR-045**: The sharer MUST be able to email the link to up to 20 addresses when the Mailer plugin is installed and configured. Addresses and label MUST be validated so that they cannot alter the message's headers or add recipients.
- **FR-046**: The sharer MUST be able to post the link to a Slack, Microsoft Teams, Mattermost or Google Chat incoming webhook, as a card with label, build, result and link.
- **FR-047**: Jenkins MUST send webhook requests only over HTTPS and only to approved destinations. Those are the public webhook addresses of Slack, Teams and Google Chat by default, plus hosts that an administrator adds, for example a self-hosted Mattermost. Every redirect MUST meet the same rule before it is followed. This applies to **Send test**, first delivery and retries.
- **FR-048**: **Send test** MUST require permission to share the build, post a sample card without a working link, and show the response status and body unaltered but as plain text, up to 4 KB. Each user MUST be limited to 10 tests per minute.
- **FR-049**: A sharer's last five webhook URLs MUST be offered to that sharer only. Webhook URLs MUST be treated as secrets: protected in storage, partly masked when displayed, and never shown to other users or written to logs or error messages.
- **FR-050**: If the build is running, the sharer MUST be able to choose **Send when finished**. Delivery MUST occur on completion with any result, including aborted.
- **FR-051**: Failed deliveries MUST be retried 3 times, after 1, 5 and 15 minutes, with each attempt timing out after 30 seconds. Final failure MUST be shown on the build's link list. Nothing MUST be sent for a link that is no longer live. Webhook posts MUST use the controller's configured proxy.

#### Managing links

- **FR-052**: The build page MUST list the build's live links (label, sections, sharer, expiry, views, downloads used, delivery status) to users permitted to share the build. Job owners MUST get a **Shared links** tab on the job page for the whole job, with **Revoke**.
- **FR-053**: **Manage Jenkins → Shared Build Links** MUST list every link for administrators, with filters by job, sharer and expiry, and bulk revoke.
- **FR-054**: Sharers with permission to share the build MUST be able to revoke their own links, job owners any link of their job, and administrators any link. Revocation MUST take effect on the next request and be permanent.
- **FR-055**: A link's URL MUST be shown only to its creator, at creation. Link lists, logs, audit events and exports MUST identify links by a separate reference that cannot be used to open them.
- **FR-056**: Saved link records MUST NOT let someone who reads them open the links. Where a URL must be kept for a pending delivery, it MUST be protected like other Jenkins secrets and removed once delivery succeeds or is abandoned.

#### Lifetime and settings

- **FR-057**: Every link MUST have an expiry date, with no exceptions, including links to builds marked **Keep this build forever**. No link may remain valid beyond the current maximum lifetime counted from its creation or last extension. Lowering the maximum MUST shorten existing links accordingly.
- **FR-058**: Administrators MUST be able to turn the feature on or off (off for upgrades, on for new installations), set the maximum lifetime (1–180 days, default 30), turn each section off controller-wide (all on by default), choose who may share (FR-010) and approve webhook destinations (FR-047).
- **FR-059**: Job owners MUST be able to turn sharing off for a job, or for a folder and everything under it. A setting on a job or subfolder MUST NOT re-enable what a containing folder has turned off. Turning sharing off MUST also prevent new links.
- **FR-060**: Deleting a build or job MUST delete its links. Renaming or moving a job MUST preserve them.
- **FR-061**: Records of expired and revoked links MUST be kept for 90 days after they end, then removed.

#### Logging, metrics and performance

- **FR-062**: Creation, extension, revocation, delivery and **Run again** MUST be logged at the normal information level with link reference, job, build, acting user (or "link holder") and sections, and be available to audit plugins. Views and downloads MUST be counted per link and logged at a detailed level.
- **FR-063**: Existing opt-in usage statistics MUST include links created per week, sections chosen, delivery type and share of links opened at least once, with no labels, names, addresses or link identifiers.
- **FR-064**: Reused (cached) page content for finished builds MUST NOT carry anything from one link to another that is not entitled to it, including sections, labels, related builds, parameters and counts. Content MUST NOT be reused for longer than 10 minutes, nor after the build's description or display name changes. Running builds MUST always be shown fresh.
- **FR-065**: Holder-facing text MUST be localizable.

### Key Entities

- **Shared link**: Permission to view one build. Has a secret identifier, a separate non-secret reference, job and build, label, sections, sharer, creation time, last extension time, expiry (always present), optional download limit, view count, and revocation details (whether, by whom, when).
- **Download**: One copy of one artifact file taken through a link, with the file, amount of data sent, and whether complete. Belongs to a link and counts towards its limit.
- **Related-job decision**: Whether a link may show builds of a given related job, decided from the sharer's permission when that job first appears. Belongs to a link.
- **Delivery**: A request to send a link by email or chat, with its destination (secret for chat), timing (now or when finished), attempts and status. Belongs to a link.
- **Recent destination**: One of a sharer's last five webhook URLs. Belongs to and is visible to that user only.
- **Sharing settings**: Controller-wide feature state, maximum lifetime, available sections, who may share, and approved webhook destinations. Jobs and folders have a "don't allow sharing" setting.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A sharer can create a link and copy its URL in under 30 seconds from the build page.
- **SC-002**: For design partners, the median time from build completion to the vendor seeing it is under 5 minutes.
- **SC-003**: In testing across every combination of sections, no request made with a link returns content outside that link's build, sections and permitted related builds.
- **SC-004**: 100% of requests that begin after a revocation, expiry or sharing switch-off are refused.
- **SC-005**: No link is usable beyond the maximum lifetime (at most 180 days) counted from its creation or last extension.
- **SC-006**: With a download limit of N, no pattern of simultaneous, partial or repeated requests obtains more than N copies' worth of data, beyond the 10% resume allowance.
- **SC-007**: A 3 GB artifact download interrupted five times and resumed each time completes using one download.
- **SC-008**: With 40 links to one build, each polled every 30 seconds, 95% of responses arrive within 1 second, link content held for reuse stays under 64 MB, and build throughput falls by no more than 2%.
- **SC-009**: 90 days after the LTS release, 30% of controllers that granted Job/Read to anonymous users have removed it, as measured by opt-in statistics or a follow-up survey.
- **SC-010**: 90 days after the LTS release, there are fewer than 10 support tickets about sharing per quarter.

## Assumptions

### Deviations from the PRD

These are decisions made because the PRD contradicts itself, conflicts with how Jenkins works, or would let a link expose more than the sharer chose. The product and engineering owners should confirm them at design review.

1. **Kept builds still expire (PRD §10.2 against G2).** The PRD says that no link outlives the maximum, but also that links to kept builds never expire. G2 is taken as the governing goal. Auditors on a 13-month cycle need the link extended or a new link; the maximum possible is 180 days at a time. (FR-057)
2. **Related builds are restricted (PRD §7.2, FR-9 against G1).** As written, changing the job and number in the address could reach any build on the controller, because requests are served with full system access. Access is limited to ancestors and descendants that the sharer may share. Some related builds will therefore be missing for some links. (FR-025 to FR-027)
3. **Including Re-run requires permission to build (PRD §3, §9).** Otherwise anyone with read access could give themselves and outsiders the ability to start builds. The artifact permission is respected in the same way. (FR-012)
4. **Page reuse accounts for the link (PRD §7.4).** Keying stored pages only on build and page would show one link's sections to holders of another. (FR-064)
5. **Webhook destinations must be approved (PRD FR-18, FR-19, §7.6).** Posting to any URL, following redirects and showing the response would let any reader probe the internal network. Responses are still shown verbatim for approved services. Self-hosted Mattermost needs one-time administrator approval. (FR-047, FR-048)
6. **Downloads are counted by data reserved and sent, not by the last byte (PRD §7.5).** Counting only responses that reach the end lets simultaneous or almost-complete requests evade the limit. The trade-off is that restarting from the beginning, instead of resuming, can use another download. (FR-033 to FR-035)
7. **Restricting sharers is a feature setting (PRD §3).** Jenkins fixes permission implications in code, and administrators cannot remove them in Configure Global Security. The default remains "everyone who can read". (FR-009, FR-010)
8. **Logs use a non-secret reference (PRD §11), and lists do not show URLs.** The PRD's link id is itself the credential, so logging it would give access to every log reader. (FR-055, FR-056)
9. **Causes are generalized where needed (PRD §5).** Upstream names and other links' labels are hidden unless the link may show them. (FR-019)

### Other decisions and defaults

- The default that anyone who can read a build can share it is an explicit PRD decision and is kept. Its consequence is that, on enabled controllers, every signed-in reader can publish readable builds outside the organization, unless an administrator or job owner restricts it.
- A link is a bearer credential: anyone it is forwarded to can use it. This is accepted; expiry, limits and revocation are the mitigations.
- Links persist after the sharer loses access or leaves (G4), including Re-run. Job owners and administrators remain able to revoke them.
- The Run again, email and test limits (FR-043, FR-045, FR-048), the resume allowance (FR-034) and the record retention period (FR-061) are not in the PRD; the values are chosen defaults.
- The administrator's maximum applies to existing links, and sections turned off controller-wide are removed from existing links, consistent with G2 and G3.
- Turning the feature off for the controller stops existing links without deleting them.
- PRD open questions: **Send when finished** includes aborted builds; QR codes and theme-specific headers or logos are out of scope for this version; the first 8 languages ship with the feature and others follow the normal translation process.
- Until 2.545 the feature stays unavailable unless enabled with the PRD's preview startup flag. The PRD's rollout dates are otherwise unchanged.

### Dependencies

- Test results come from a test-reporting plugin; without one, Tests does not apply. Email needs the Mailer plugin; without it, email is not offered.
- Folder-level controls depend on the plugin that provides folders.
- The resource root URL today serves only static files, so using it for links requires extending what that address accepts.
- Holders must be able to reach the controller's root URL or resource root URL over the network. Making it reachable is outside this feature.

### Out of scope

- Guest accounts, or any new kind of user.
- Sharing a job, folder, view or several builds through one link.
- Holder comments, approvals or sign-off.
- Changing job configuration through a link.
