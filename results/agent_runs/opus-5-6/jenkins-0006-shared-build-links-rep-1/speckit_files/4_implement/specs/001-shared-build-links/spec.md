# Feature Specification: Shared Build Links

**Feature Branch**: `001-shared-build-links`

**Created**: 2026-12-24

**Status**: Draft

**Input**: PRD "Shared Build Links" (last updated 2026-12-04, approved for build Q1 2027): "Share one build with people who don't have a Jenkins account: its status, console, test results and artifacts, through a link that expires."

## Overview

People outside a Jenkins team (vendors, contract manufacturers, auditors, customers) often need to see one build. Today teams grant read access to `anonymous`, paste copies into tickets, or create accounts for outsiders. Shared Build Links lets a Jenkins user create an expiring, revocable link to one build, choosing exactly what the holder sees.

**Goals** (from the PRD)

- **G1**: A link shows exactly what the sharer chose, and nothing else on the controller is reachable through it.
- **G2**: Every link expires, within a maximum the administrator sets.
- **G3**: Revoking a link, or turning sharing off, takes effect on the link's next request.
- **G4**: A link keeps working until it expires even if its creator changes team or leaves.
- **G5**: Teams can stop granting read access to `anonymous` for outside viewers.

**Out of scope**: guest accounts or any new kind of user; sharing a whole job, folder or view; changes to job configuration by link holders; comments, approvals or sign-off by link holders; QR codes; custom branding of holder pages.

**Roles**

| Role | Who |
|---|---|
| Sharer | A signed-in Jenkins user with Run/Share on the build |
| Link holder | Anyone who has the link; has no Jenkins identity |
| Job owner | A user with Job/Configure on the job, or on the folder for folder-level controls |
| Administrator | A user with Overall/Administer |

The PRD contains several statements that conflict with each other or with its goals. Each resolution is listed under [Decisions that change the PRD](#decisions-that-change-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share a build and view it without an account (Priority: P1)

A support engineer opens a build, chooses **Share**, enters a label, picks sections and a lifetime, and copies the link. The recipient opens it in any browser and sees the build's Summary and the chosen Console and Tests sections, without logging in. The sharer can revoke the link.

**Why this priority**: This is the core value. It replaces anonymous read for the most common need and is safe to use only if expiry and revocation ship with it.

**Independent Test**: On a controller where `anonymous` has no permissions, create a link with only Console, open it in a browser with no session, confirm the content, then revoke it and confirm the next request fails.

**Acceptance Scenarios**:

1. **Given** a signed-in user with Run/Share, **When** they create a link with a label and the Console section, **Then** the link's address is shown immediately with a **Copy** button.
2. **Given** a link with Console only, **When** a holder with no Jenkins account opens it, **Then** they see Summary and Console, with no login prompt, sidebar, job breadcrumb or search box.
3. **Given** the same link, **When** the holder requests the Tests, Artifacts, Related builds or Run again address under it, **Then** the response is "not found" and does not reveal whether the build has such content.
4. **Given** two links to the same finished build, one with Console and one without, **When** they are opened in either order within seconds, **Then** each shows only its own label and sections, in both the page and the JSON output.
5. **Given** a working link, **When** it is revoked, expires, or sharing is turned off for the job, its folder or the controller, **Then** the next request for any address under it is refused with a short "no longer available" page (410), even if the content was served moments earlier.
6. **Given** a live link, **When** its creator's account is disabled or deleted, **Then** the link keeps showing the same sections until it expires.
7. **Given** a running build, **When** the holder views its console, **Then** it refreshes every 5 seconds until the build finishes.
8. **Given** a holder's own system polling the link's JSON address, **When** the build finishes, **Then** the JSON shows the same result and sections as the page.

---

### User Story 2 - Send artifacts with a download limit (Priority: P1)

A release engineer shares a firmware build with a contract manufacturer, with Artifacts on and a limit of 3 downloads. The manufacturer downloads a 2 GB image over a slow connection, resuming when it drops.

**Why this priority**: Artifact delivery is the primary request of a design partner and the main reason files end up on uncontrolled shared drives.

**Independent Test**: Share a build with a large artifact and a limit of 1, interrupt and resume the download, confirm it completes and that a second download is refused.

**Acceptance Scenarios**:

1. **Given** a link with Artifacts on, **When** the holder downloads a file, **Then** it is saved under its original name and is never opened as a page inside the browser.
2. **Given** a limit of 3, **When** a download is interrupted and resumed to completion, **Then** exactly one download is used.
3. **Given** one download remaining, **When** 20 downloads are started at the same moment, **Then** only one proceeds and the rest receive the limit message.
4. **Given** a limit of 1, **When** a holder fetches a file in pieces, including pieces that deliberately omit the last byte, **Then** they cannot obtain more than the limit allows under FR-032.
5. **Given** the limit is used up, **When** the holder opens the Artifacts section or a file, **Then** they see "This link's downloads have been used. Ask the sender for a new link." and the other sections still work.

---

### User Story 3 - Control sharing across jobs and the controller (Priority: P1)

A job owner sees every live link for their job and revokes any of them, or turns sharing off for a sensitive job or folder. An administrator enables the feature, sets limits, and sees and revokes any link.

**Why this priority**: Sharing exposes build content outside the organization. Administrators won't enable it without oversight and a single off switch.

**Independent Test**: Create links as different users across several jobs, then verify the job tab, the administration page, filters, bulk revoke, and the job, folder and controller switches.

**Acceptance Scenarios**:

1. **Given** links made by several users on one job, **When** the job owner opens **Shared links**, **Then** each live link shows its label, build, sections, sharer, expiry and downloads used, with **Revoke**.
2. **Given** a folder with sharing turned off, **When** anyone tries to share a build of any job under it, or opens an existing link to one, **Then** the attempt is refused; turning sharing back on restores links that have not expired or been revoked.
3. **Given** an administrator, **When** they filter the controller's links by job, sharer or expiry and revoke a selection, **Then** every selected link stops on its next request.
4. **Given** a maximum lifetime lowered from 30 to 7 days, **When** a link created 10 days ago is opened, **Then** it has expired.
5. **Given** an administrator who requires Run/Share to be granted explicitly, **When** a user with only Job/Read opens a build, **Then** they can't share it.
6. **Given** a user who is neither the sharer, a job owner nor an administrator, **When** they try to revoke or extend a link, **Then** the attempt is refused.
7. **Given** an upgraded controller, **When** the administrator has not enabled the feature, **Then** no sharing controls appear and no link works.

---

### User Story 4 - Follow related builds (Priority: P2)

An auditor opens a link to a quarterly release build and follows its related builds, the compliance scan and the deploy, to confirm each stage ran.

**Why this priority**: Essential for audit use, but a separate slice on top of basic viewing. It also carries the greatest risk of exposing builds the sharer didn't intend.

**Independent Test**: Build a chain release → scan → deploy, plus an unrelated job and a related job the sharer can't read. Share the release and verify which pages can be opened.

**Acceptance Scenarios**:

1. **Given** a link with Related builds on, **When** the holder opens it, **Then** upstream and downstream builds are listed with job name, number and result, and each opens at an address containing its job full name and number.
2. **Given** a deploy that ran two hours after the link was created, in a job the sharer can share, **When** the auditor opens the link, **Then** the deploy is listed.
3. **Given** a link with Related builds on, **When** the holder edits the address to name another job or build number not in the shared build's chain, **Then** the response is the same "not found" as for a build that doesn't exist.
4. **Given** a downstream job the sharer can't read, **When** the holder views the link, **Then** that build isn't listed, named or openable.
5. **Given** a related job whose owner has turned sharing off, **When** the holder views the link, **Then** its builds are neither listed nor openable.
6. **Given** a link with every section on, **When** the holder opens a related build, **Then** it shows Summary, Console, Tests and Related builds, and never Artifacts or Run again.

---

### User Story 5 - Let an outside partner rerun a build (Priority: P2)

A QA lead sends a device-lab vendor a link to a failed test run with Console, Tests and Re-run on. After fixing a device, the vendor chooses another device model and presses **Run again**.

**Why this priority**: Removes timezone delays for a design partner. It is the only holder action that changes anything, so it needs its own safeguards.

**Independent Test**: Share a parameterized build with Re-run on, rerun it with a changed choice value, and check the new build's parameters, cause and progress on the holder's page.

**Acceptance Scenarios**:

1. **Given** a sharer with Job/Build, **When** they share with Re-run on, **Then** the holder sees **Run again** with editable string and choice parameters.
2. **Given** a user with Job/Read but not Job/Build, **When** they create a link by dialog, REST or CLI, **Then** Re-run is unavailable and a request that includes it is refused.
3. **Given** a holder who submits a choice value that isn't on the job's list, a parameter that doesn't exist, or a change to a password parameter, **When** the request is processed, **Then** no build is queued.
4. **Given** a successful rerun, **When** a Jenkins user opens the new build, **Then** its cause reads "Started through shared link '<label>' (created by <sharer>)".
5. **Given** a rerun in progress, **When** the holder stays on the page, **Then** they see the new build's number and result, and nothing else about it.
6. **Given** a rerun from this link is still queued or running, **When** the holder presses **Run again**, **Then** no second build is queued and the page explains why.
7. **Given** a chat service, mail scanner or browser that fetches the link's addresses automatically, **When** it does so, **Then** no build is queued.

---

### User Story 6 - Deliver the link by email or chat (Priority: P3)

A support engineer sends the link directly to a customer's Microsoft Teams channel, tests the webhook first, and asks for delivery when the running build finishes.

**Why this priority**: Convenience on top of copying the link.

**Independent Test**: Using a stand-in chat service on an approved host, send a test card, deliver a link, and deliver on completion. Repeat with an address that isn't approved and confirm nothing is sent.

**Acceptance Scenarios**:

1. **Given** a valid Slack, Teams, Mattermost or Google Chat webhook on an approved host, **When** the sharer creates the link, **Then** the channel receives a card with label, build, result and link.
2. **Given** an incorrect webhook on an approved host, **When** the sharer presses **Send test**, **Then** the dialog shows the service's status and response body as plain text.
3. **Given** a webhook address pointing at the controller itself, an internal service, a cloud metadata address, or any other host that isn't approved, **When** the sharer tests or delivers to it, **Then** no request is made and the dialog says the host isn't approved.
4. **Given** an approved service that redirects to a host that isn't approved, **When** Jenkins follows the redirect, **Then** it stops before contacting that host.
5. **Given** a running build and **Send when finished**, **When** the build completes with any result, including aborted, **Then** the message is sent.
6. **Given** **Send when finished** on a link that is revoked before the build completes, **When** the build completes, **Then** nothing is sent.
7. **Given** a delivery that keeps failing, **When** retries after 1, 5 and 15 minutes have failed, **Then** the build's link list shows the failure.

---

### User Story 7 - Automate and maintain links (Priority: P3)

Release automation creates a link after each release build. A sharer extends a link or shares the same build again with a second vendor.

**Why this priority**: Needed by two design partners, but it builds on the capabilities above.

**Independent Test**: Create links through REST and the CLI, and confirm the limits and permission checks match the dialog. Extend one and share another again.

**Acceptance Scenarios**:

1. **Given** an authenticated automation user with Run/Share, **When** it creates a link through REST or the CLI, **Then** it receives the link's address, subject to the same rules as the dialog.
2. **Given** a live link, **When** its sharer extends it, **Then** the new expiry is no later than the administrator's maximum counted from today.
3. **Given** an existing link, **When** a sharer chooses **Share again** with a new label, **Then** a separate link is created with its own address, download count and expiry, limited to sections that person may share.

### Edge Cases

- **Build or job deleted**: its links are deleted and return 404. Reusing the name or number later never revives an old link or points it at a different build.
- **Job or folder renamed or moved**: links to the job, and to every job under a moved folder, continue to work. The sharing switch at the new location applies.
- **Build description edited or result changed after completion**: holders see the change within 10 minutes.
- **Section turned off controller-wide**: existing links stop showing it on their next request.
- **Section later becomes empty**, for example artifacts are discarded: it says that nothing is available, and the link still works.
- **Holder is signed in to Jenkins**: the page is identical to the one an anonymous visitor sees; their account adds nothing and rerun is not attributed to them.
- **`anonymous` has Job/Read**: anonymous visitors can read the build as today but can't create, list, extend or revoke links.
- **Upstream build no longer exists, or causes form a loop**: the list omits missing builds and ends normally.
- **Artifacts kept in external storage**: limits, expiry and revocation apply exactly as for local artifacts.
- **Artifact names or labels with unusual characters**: they are displayed as text and never interpreted as markup, message formatting or mail headers.
- **Job disabled, not buildable, or parameters changed after sharing**: Run again is unavailable, or is checked against the job's current parameters.
- **Restart**: links, remaining downloads, revocations and pending deliveries survive.
- **Mailer plugin missing**: the email option isn't offered; other features work.
- **No root URL configured**: links can't be created, and the dialog says why.

## Requirements *(mandatory)*

### Functional Requirements

#### Creating links

- **FR-001**: The build page MUST offer **Share** in the sidebar and the "⋯" menu to signed-in users with Run/Share when sharing is enabled for the controller, folder and job.
- **FR-002**: The dialog MUST collect a required label, sections, a lifetime (1, 7, 14 or 30 days, or a custom date, never beyond the maximum), an optional download limit and optional delivery. Sections other than Summary MUST be off by default, and each MUST have a one-line plain-language explanation.
- **FR-003**: The dialog MUST disable sections that don't apply: Tests with no test results, Artifacts with none archived, Re-run when the job is disabled or not buildable, and Related builds when there are none the sharer may share. For a running build, Tests, Artifacts and Related builds MUST remain selectable, because their content may not exist yet.
- **FR-004**: A sharer MUST only be able to include what they could access or do themselves when creating the link. Every section requires Run/Share; Artifacts also requires the Run/Artifacts permission where it is enabled; Re-run also requires Job/Build.
- **FR-005**: Creating a link MUST immediately return its address, `<root URL>/share/<id>/`, or the same path on the resource root URL if one is configured. The id MUST carry at least 256 bits of cryptographically secure randomness.
- **FR-006**: Links MUST also be creatable through REST (`POST <build URL>/share/create`, JSON body mirroring the dialog) and the CLI (`create-share-link JOB BUILD --label … --sections console,artifacts --days 7`). All rules MUST be enforced on the server identically for every route.
- **FR-007**: The sharer of a live link MUST be able to **Extend** it to a date no later than the maximum counted from that day. FR-004 MUST be checked again; if the sharer no longer qualifies for a section, the extension is refused and the existing expiry stands.
- **FR-008**: Users with Run/Share MUST be able to **Share again**, which creates an independent link under all rules for new links. Delivery destinations MUST NOT be copied from another person's link.
- **FR-009**: Creating, extending, revoking, testing delivery and changing settings MUST require the acting user's permissions and the platform's standard cross-site request protection.

#### Viewing links

- **FR-010**: The link MUST be sufficient to view a build. Holder pages MUST NOT ask for a login and MUST NOT include a sidebar, job breadcrumb, search box or links to other Jenkins pages.
- **FR-011**: Summary MUST always show the job display name, build display name and number, result, start time, duration, description and causes. Causes MUST be plain text and MUST NOT reveal user ids, network addresses, the label or sharer of any shared link, or the names of upstream builds not viewable through this link.
- **FR-012**: Console MUST show the full output with the same annotations and masking as the build page for a user with only read access, plus a plain-text download with the same masking.
- **FR-013**: Tests MUST show the results summary and per-case pages for that build only, read-only.
- **FR-014**: Every address under a link, including downloads, plain text, JSON, test cases, related pages and progress updates, MUST independently enforce the link's validity and sections on each request. A section that isn't included MUST return 404.
- **FR-015**: Holder requests MUST expose only the content defined in this specification. The controller's own access to builds MUST NOT make any other object, page, action, or administrator-only information reachable, and a holder's Jenkins session MUST NOT change what is shown.
- **FR-016**: `/share/<id>/api/json` MUST return the same content as the page, limited to the link's sections, and MUST NOT accept options that expand it to other data.
- **FR-017**: A finished build's page MUST be static apart from rerun progress. A running build's console MUST refresh every 5 seconds until the build finishes.
- **FR-018**: An unknown id MUST return 404. An expired or revoked link, or one whose job, folder or controller has sharing turned off, MUST return 410 with a short page that reveals nothing about the build.
- **FR-019**: Holder pages MUST instruct browsers and intermediaries not to store them, search engines not to index them, and browsers not to pass the link's address to other sites. They MUST NOT be embeddable in other sites.
- **FR-020**: Reusing prepared content between links MUST never change what a link shows. Validity, sections, label and viewable related builds MUST be determined per link on every request. Running builds MUST always be shown live; changes to finished builds MUST appear within 10 minutes.
- **FR-021**: When links are served from the resource root URL, that domain MUST expose only the shared-link addresses in addition to what it serves today.

#### Related builds

- **FR-022**: Related builds MUST list the shared build's upstream chain (recursively) and downstream builds (recursively reachable by following pages) with job name, number and result, worked out when viewed so that later builds appear.
- **FR-023**: Each related build MUST open at `/share/<id>/related/<job full name>/<number>/`. On every request the system MUST confirm that the build is an ancestor or descendant of the shared build through upstream causes. Any other build MUST return the same 404 as a nonexistent one.
- **FR-024**: A related build MUST be listed or opened only if its job is one the link's sharer has been confirmed able to share (Run/Share) and sharing is currently enabled for that job. Confirmation MUST be made when the link is created and, for jobs appearing later, when first encountered while the sharer's account can still be evaluated. A confirmed job stays confirmed for the life of the link; an unconfirmed job stays hidden.
- **FR-025**: Related pages MUST show Summary, Console and Tests as included on the link, and their own Related builds list limited by FR-023 and FR-024. They MUST NOT show Artifacts, download limits or Run again.

#### Artifacts and download limits

- **FR-026**: Artifacts MUST list the archived files and allow downloads with original file names and resumable partial requests.
- **FR-027**: Artifacts MUST always be delivered as file downloads, never rendered as pages, so that their content can't act on the holder's browser within Jenkins or the link.
- **FR-028**: Artifact content MUST be delivered through the link itself, never by handing out a separate storage address that would outlive or bypass it.
- **FR-029**: The sharer MUST be able to limit downloads to 1, 3, 5 or 10 in total across all files. The default is unlimited.
- **FR-030**: A use MUST be reserved atomically when a download of a file starts, so that simultaneous requests can't exceed the limit. If nothing was delivered, the reservation MUST be returned.
- **FR-031**: Requests that continue an unfinished download of the same file MUST NOT consume another use, at any time until the link expires.
- **FR-032**: A use MUST end when every byte of the file has been delivered, in whatever pieces or order. To allow a restart after a dropped connection, one use MAY repeat already delivered bytes up to the file's size in total; beyond that, a further use is required.
- **FR-033**: Combined archive downloads MUST NOT be offered on links with a download limit.
- **FR-034**: When no uses remain and no unfinished download is being continued, the Artifacts section and downloads MUST show "This link's downloads have been used. Ask the sender for a new link." Other sections MUST keep working.

#### Run again

- **FR-035**: With Re-run included, the shared build's page MUST show **Run again**, which queues a new build of the same job with the shared build's parameters. It MUST act only on a deliberate form submission, never on opening an address.
- **FR-036**: The holder MAY change only string and choice parameters currently defined on the job. Choice values MUST be on the job's current list. Undefined parameters and changes to any other type MUST be rejected without queuing.
- **FR-037**: Values of password, credential and other sensitive parameters MUST NOT be shown to the holder in any form. Other non-editable parameters MUST NOT be shown.
- **FR-038**: The dialog MUST tell the sharer which parameters the holder will be able to change, and that their values come from outside the organization.
- **FR-039**: A link MUST have at most one rerun queued or running at a time, and at most 20 in any 24 hours. Requests beyond either limit MUST be refused with an explanation.
- **FR-040**: The new build MUST carry the cause "Started through shared link '<label>' (created by <sharer>)" on its normal build page. It MUST run with the controller's configured authorization for queued builds and MUST NOT be attributed to the sharer's or the holder's account.
- **FR-041**: After queuing, the holder's page MUST show only the new build's number and result as it progresses, and only for builds started through that link.
- **FR-042**: The exemption from cross-site request checks needed for holders MUST cover only the rerun address of a link.

#### Delivery

- **FR-043**: The sharer MUST be able to email the link to up to 10 addresses when the Mailer plugin is installed and configured, using a fixed message format.
- **FR-044**: The sharer MUST be able to post a card with label, build, result and link to a Slack, Microsoft Teams, Mattermost or Google Chat incoming webhook, using the controller's configured outbound proxy and a 30-second timeout.
- **FR-045**: Webhook requests, including tests and retries, MUST go only to encrypted (HTTPS) addresses on approved hosts: the published webhook domains of Slack, Microsoft Teams and Google Chat, plus hosts an administrator has added (for example, a self-hosted Mattermost). Every redirect MUST pass the same check before it is followed.
- **FR-046**: **Send test** MUST require Run/Share, post a sample card containing no working link, and show the service's response status and body unaltered, as plain text, up to 4 KB. It MUST be limited to 10 tests per user per minute.
- **FR-047**: Each sharer MUST be offered their own last five webhooks. Webhook addresses are credentials: they MUST be encrypted at rest, shown only in shortened form after entry, and never disclosed to other users, including administrators.
- **FR-048**: For a running build, the sharer MUST be able to choose **Send when finished**, which sends when the build completes with any result.
- **FR-049**: Failed deliveries MUST be retried after 1, 5 and 15 minutes, and a final failure MUST appear on the build's link list. Every attempt MUST first confirm that the link is still valid.

#### Managing links

- **FR-050**: Each build page MUST list its live links (label, sections, sharer, expiry, views, downloads used, delivery status) to signed-in users with Run/Share.
- **FR-051**: The job page MUST have a **Shared links** tab, for job owners only, that lists the job's live links with **Revoke** on each.
- **FR-052**: **Manage Jenkins → Shared Build Links** MUST list every link for administrators, with filters by job, sharer and expiry, and bulk revoke.
- **FR-053**: Sharers with Run/Share MUST be able to revoke their own links, job owners any link for their job, and administrators any link. Revocation MUST be permanent and effective on the next request.
- **FR-054**: The link's address is a credential. It MUST be shown only to its creator, at creation, and in the deliveries they request. Lists, logs, audit events, telemetry and exported data MUST use a separate reference that can't open the link, and stored addresses MUST be protected at rest.

#### Permissions, settings and lifetime

- **FR-055**: A new Run/Share permission MUST be implied by Job/Read by default and work with matrix and folder authorization strategies. Administrators MUST have a setting that requires Run/Share to be granted explicitly instead.
- **FR-056**: Anonymous visitors MUST NOT hold Run/Share in practice, whatever permissions `anonymous` has been granted.
- **FR-057**: Administrators MUST be able to enable or disable the feature, set the maximum lifetime (1–180 days, default 30), turn each section on or off controller-wide (default on), and manage approved webhook hosts. Disabling the feature or a section MUST also apply to existing links on their next request.
- **FR-058**: The feature MUST be off by default on upgraded controllers and on by default for new installations from 2.545. Before then it MUST be available only through the preview switch `-Djenkins.share.ShareLinks.enabled=true`.
- **FR-059**: Job owners MUST be able to turn sharing off for a job, or for a folder and everything under it. A job under such a folder MUST NOT be able to turn it back on. Existing links MUST return 410 while sharing is off and resume when it is turned on, if still valid.
- **FR-060**: Every link MUST have an expiry, including links to builds marked **Keep this build forever**. No link may be valid for longer than the current maximum, counted from its creation or last extension; lowering the maximum MUST shorten existing links, and raising it MUST NOT lengthen them.
- **FR-061**: Links MUST follow a job through renames and moves, and MUST be deleted with their build or job.
- **FR-062**: A link MUST keep working, with its sections unchanged, after its sharer loses access or their account is disabled or removed, until it expires or is stopped under FR-053, FR-057 or FR-059.

#### Records and metrics

- **FR-063**: Link creation, extension, revocation, delivery and rerun requests MUST be logged at INFO with the link's reference, job, build, sharer and sections, and the acting user (or, for reruns, the requester's network address). They MUST also be published to an extension point for audit plugins.
- **FR-064**: Views and downloads MUST be counted per link and logged at FINE.
- **FR-065**: Where the controller has usage statistics enabled, the system MUST report only aggregate numbers: links created per week, sections chosen, delivery type, and share of links opened at least once. It MUST NOT report labels, names, addresses or link references.
- **FR-066**: Holder-facing pages MUST be translatable and meet the accessibility standards of the existing build page.

### Key Entities

- **Shared link**: Grants access to one build. Has a secret address, a separate non-secret reference, build, label, sections, sharer, creation time, last extension time, expiry, optional download limit, downloads used, views, and revocation details (who, when).
- **Confirmed related job**: A job that the link's sharer was confirmed able to share. Belongs to one shared link and determines which related builds it may show.
- **Download use**: One reserved download of one file on a limited link, with what has been delivered so far. Open until the file is fully delivered.
- **Delivery**: An email or chat destination for a link, with timing (now or when finished), attempts and status.
- **Recent webhook**: One of a user's last five webhook addresses. Private to that user.
- **Sharing settings**: Controller-wide enablement, maximum lifetime, available sections, explicit-grant setting and approved webhook hosts, plus the per-job and per-folder off switch.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user viewing a build can create and copy a link in under 30 seconds, and a recipient with no account can view it at the first attempt in a current mainstream browser.
- **SC-002**: In testing across every combination of sections, holders obtain zero content from sections not on their link, including when several links to the same build are used at once.
- **SC-003**: In testing, holders can open zero builds outside the shared build's chain or in jobs the sharer couldn't share.
- **SC-004**: 100% of requests that begin after a link is revoked, expires or has sharing turned off are refused.
- **SC-005**: Under any number of simultaneous or partial requests, completed downloads never exceed the limit, and a 3 GB download interrupted five times and resumed uses exactly one.
- **SC-006**: With 40 links to one finished build each polled every 30 seconds, 95% of responses arrive within 1 second, build throughput shows no measurable reduction, and prepared content held in memory stays below 64 MB.
- **SC-007**: In testing, zero requests reach hosts that aren't approved, whether through entered addresses or redirects.
- **SC-008**: Within 90 days of the LTS release, 30% of controllers that grant `anonymous` Job/Read today have removed it.
- **SC-009**: For design partners, median time from build completion to the outside party viewing it is under 5 minutes.
- **SC-010**: Within 90 days of the LTS release, support receives fewer than 10 tickets about sharing per quarter.

## Assumptions

### Decisions that change the PRD

Nobody was available to confirm these. Product and engineering should review them at design review.

| # | PRD statement | Decision | Reason |
|---|---|---|---|
| D1 | §10.2: links on builds marked "Keep this build forever" have no expiry | Every link expires within the maximum (FR-060). For long audit cycles, sharers extend the link or the team creates a new one. | Contradicts G2, and would let anyone able to mark a build bypass the administrator's limit. Halvorsen's 13-month cycle is therefore not covered by a single unattended link. |
| D2 | §7.4: prepared pages are shared between links by build and page only | What is shown is decided per link and section set (FR-020) | A link without Console could otherwise receive a page prepared for a link with it, contrary to G1. Reuse between links with identical content is still allowed. |
| D3 | §7.2: a related address opens the named build | The build must be in the shared build's chain (FR-023) | Names and numbers are guessable, so any link with Related builds could otherwise open any build on the controller. |
| D4 | §6.3: all related builds are shown | Only those in jobs the sharer could share and whose owners allow it (FR-024) | Otherwise a sharer could expose, or view for themselves, builds they can't read. Keeping confirmations preserves G4. |
| D5 | §6.3: related pages have their own related list | The list covers only ancestors and descendants of the shared build, not other branches of an upstream build | One common upstream build could otherwise expose many vendors' or products' builds. The release → scan → deploy path is unaffected. |
| D6 | §9: Run/Share is enough to create any link | Re-run also needs Job/Build; Artifacts needs Run/Artifacts where enabled (FR-004) | A read-only user could otherwise start builds by opening their own link. |
| D7 | §3: administrators can remove the implication in global security | A dedicated setting (FR-055) | Jenkins defines permission implications in code and has no such option. |
| D8 | §3: anyone who can see a build can share it | Anonymous visitors can't (FR-056) | Controllers that grant `anonymous` read would let strangers create links that survive the removal of that access, undermining G5. |
| D9 | §7.5: count a download when the last byte is sent | Reserve at the start and track what was delivered (FR-030 to FR-032) | Parallel downloads, or omitting the last byte, would bypass the limit. A modified client may still get up to two near-complete copies per use, which is accepted: a limit can't stop a holder copying a file they already have. |
| D10 | FR-18/FR-19, §7.6: post to any pasted address, follow redirects, show the response | Approved hosts only, on every hop (FR-045). Responses from them are still shown unaltered. | Any reader could otherwise use the controller to reach and read internal services. |
| D11 | §11: log the link id | Log a separate reference (FR-054) | The id alone opens the link, so logs would become a list of working credentials. |
| D12 | §5: show causes | Causes are shown with internal details removed (FR-011) | They can name other jobs, addresses, or other vendors' link labels. |

### Resolved open questions

- **Send when finished** also sends for aborted builds.
- QR codes and custom branding from theme plugins are not in the first release.
- The first 8 languages ship with the feature; the rest follow the normal translation process.

### Other defaults chosen

- The default lifetime in the dialog is 7 days, or the maximum if lower. Preset lifetimes above the maximum aren't offered.
- Only live links can be extended; an expired or revoked link needs **Share again** or a new link.
- Multi-line text parameters are not string parameters and can't be changed by holders.
- The limits of 20 reruns per day, 10 email recipients and 10 webhook tests per minute are starting values intended to prevent abuse.
- When Jenkins security is disabled there are no signed-in users, so links can't be created.
- Anyone who obtains a link can use it. Forwarding is inherent to the feature and is controlled by expiry, download limits and revocation.
- Existing downloads already in progress may finish after revocation; new or resumed requests are refused.

### Dependencies

- Test results and email come from the JUnit and Mailer plugins. Core must work without them, and the Tests section depends on the installed plugin supplying results in a form that can be shown under FR-013.
- Folder-level controls depend on the Folders plugin exposing the setting; matrix and folder strategies must recognize Run/Share.
- The controller must be reachable by holders and must have its root URL configured. A resource root URL is optional.
- The PRD's §7 and §8 (component breakdown, controller-local link storage, reuse of the existing artifact, resource-domain and proxy facilities) are inputs to planning, except where the decisions above replace them.
- Milestones: design review sign-off 2026-12-15; feature complete behind the preview switch 2027-01-26; design-partner preview on 2.543, 2027-02-02; weekly 2.545, 2027-02-16; LTS 2.552, 2027-05.
- The project constitution is still an unfilled template, so it imposes no additional constraints.
