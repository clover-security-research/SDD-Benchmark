# Feature Specification: Shared Build Links

**Feature Branch**: `001-shared-build-links`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: PRD "Shared Build Links" (last updated 2026-12-04): "Share one build with people who don't have a Jenkins account: its status, console, test results and artifacts, through a link that expires."

## Overview

People outside a Jenkins installation (vendors, contract manufacturers, external QA, auditors, customers) often need to see one build. Today teams grant read access to everyone, paste copies into tickets, or create accounts for outsiders. This feature lets a Jenkins user share exactly one build, with chosen sections, through a link that expires and can be revoked.

**Roles**

| Role | Who | Needs |
|------|-----|-------|
| **Sharer** | A signed-in user who may share the build | Create a link quickly, choose its contents, send it |
| **Link holder** | Anyone who has the link; has no Jenkins identity | View the build, download what was sent, sometimes start a re-run |
| **Job owner** | Holds Job/Configure on the job or folder | See and revoke the job's links, turn sharing off |
| **Administrator** | Holds Overall/Administer | Turn the feature on or off, set limits, see all links |

**Goals**: a link shows only what the sharer chose; every link expires; revocation applies on the next request; links survive the sharer's departure; teams no longer need anonymous read for outside viewers.

**Out of scope**: guest accounts; sharing a job, folder or view; changing job configuration through a link; comments, approvals or sign-off by holders; QR codes; carrying a theme's custom header or logo onto holder pages.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share a build and view it without an account (Priority: P1)

A sharer opens a build, chooses **Share**, enters a label, picks sections and a lifetime, and copies the resulting link. The recipient opens it in any browser and sees the build's Summary and the chosen Console and Tests sections, without logging in.

**Why this priority**: This is the core value; every other story builds on it.

**Independent Test**: Create links with different sections for one build, open them in a browser with no session, and compare what is shown with what was chosen.

**Acceptance Scenarios**:

1. **Given** a signed-in user with Run/Share on a finished build, **When** they create a link with a label and Console selected, **Then** its URL is returned immediately with a **Copy** button.
2. **Given** that link and no Jenkins session, **When** it is opened, **Then** the Summary and Console appear with no login prompt, sidebar, job breadcrumb or search box, and Tests, Artifacts, Related builds and Run again are neither shown nor reachable by editing the URL.
3. **Given** two links to one finished build, one with Console and one without, **When** both are opened repeatedly in either order, **Then** the second never receives console content, on the page or in JSON.
4. **Given** a running build, **When** a holder has its Console open, **Then** it refreshes every 5 seconds until the build finishes.
5. **Given** a build with test results shared with Tests on, **When** the holder opens a test case, **Then** its details appear under the same link.
6. **Given** a link past its expiry, **When** it is opened, **Then** a short "no longer available" page is returned (410) with no build details.
7. **Given** a user who can read a build but lacks the permission a section requires, **When** they request that section in the dialog, REST or CLI, **Then** the section is unavailable or the request is refused.
8. **Given** an anonymous visitor on a controller that grants anonymous read, **When** they try to create a link, **Then** they are refused.

---

### User Story 2 - Control and revoke links (Priority: P1)

Sharers, job owners and administrators see live links within their remit and revoke them. Job owners turn sharing off for a job or folder; administrators set limits and turn the feature off.

**Why this priority**: Access without an account cannot ship safely without expiry, visibility and revocation.

**Independent Test**: Create links as several users, revoke them or change settings in each role, and confirm the next request to each link is refused.

**Acceptance Scenarios**:

1. **Given** a live link that was just viewed, **When** its sharer, the job owner or an administrator revokes it, **Then** the next request to any address under it returns 410.
2. **Given** a user who is neither the sharer, a job owner nor an administrator, **When** they try to revoke or extend the link, **Then** they are refused.
3. **Given** a job or parent folder with live links, **When** sharing is turned off there, **Then** the links return 410 until it is turned on again; links that expired or were revoked meanwhile stay unavailable.
4. **Given** links on several jobs, **When** an administrator filters by job, sharer or expiry and bulk-revokes, **Then** exactly the selected links stop working.
5. **Given** a 30-day link, **When** the administrator lowers the maximum lifetime to 7 days, **Then** the link stops working 7 days after it was created or last extended.
6. **Given** a link whose sharer's account has been disabled or removed, **When** a holder opens it before expiry, **Then** it still works.
7. **Given** a user viewing links created by someone else, **When** the list is shown, **Then** it does not reveal a usable link URL.

---

### User Story 3 - Send artifacts with a download limit (Priority: P2)

A release engineer shares a firmware build with Artifacts on and a limit of 3 downloads. The manufacturer downloads a large image over a slow connection, resuming when it drops.

**Why this priority**: The primary need of the firmware design partner, and a common reason for sharing.

**Independent Test**: Share a multi-gigabyte artifact with a limit, interrupt and resume downloads, run parallel downloads, and check the count and refusal message.

**Acceptance Scenarios**:

1. **Given** a limit of 3 and an interrupted download, **When** the holder resumes and completes it, **Then** exactly one download is used.
2. **Given** a limit of 1, **When** several full downloads start at the same time, **Then** only one is served.
3. **Given** a limit of 1, **When** a client repeatedly fetches a file but omits its last byte, **Then** it cannot obtain more than the allowance in FR-030.
4. **Given** the limit is used up, **When** the holder opens Artifacts or requests a file, **Then** they see "This link's downloads have been used. Ask the sender for a new link." and other sections still work.

---

### User Story 4 - Follow related builds (Priority: P2)

An auditor opens a link to a release build and follows it to its compliance scan and deployment, with addresses that name each build.

**Why this priority**: Audit evidence needs the chain of stages, not just one build.

**Independent Test**: Share the middle build of a chain, follow related builds both ways, and try unrelated builds and jobs the sharer cannot read.

**Acceptance Scenarios**:

1. **Given** a release build that triggered a scan that triggered a deploy, **When** the holder follows Related builds, **Then** both pages open under the same link showing Summary and the link's Console and Tests choices, never Artifacts or Run again.
2. **Given** a link with Related builds, **When** the holder edits the URL to name an unrelated build, **Then** they get the same 404 as for a build that does not exist.
3. **Given** a downstream build in a job the sharer cannot read or share, or where sharing is off, **When** the holder views the link, **Then** neither its name nor its existence is revealed and its address returns 404.
4. **Given** a deployment that starts two hours after sharing, in a job the sharer may share, **When** the holder reopens the link, **Then** it is listed.

---

### User Story 5 - Run a build again (Priority: P2)

A device-lab vendor fixes a device and uses **Run again**, choosing another device model, then watches the new build's result.

**Why this priority**: Removes a timezone-long wait for external QA, but is the only action that changes something in Jenkins.

**Independent Test**: Share a parameterized build with Re-run on, run it with allowed and disallowed values, and inspect the new build's parameters and cause.

**Acceptance Scenarios**:

1. **Given** a sharer with Job/Build and a link with Re-run on, **When** the holder changes a choice value and runs again, **Then** a new build is queued with that value, all other values are kept, and its number, progress and result appear under the link.
2. **Given** a user with Job/Read but not Job/Build, **When** they try to create a link with Re-run, **Then** they are refused.
3. **Given** a submission with a choice outside the list, an unknown parameter, or a changed value for another parameter type, **When** it is submitted, **Then** it is rejected and nothing is queued.
4. **Given** a link's re-run is still queued or running, **When** another is requested, **Then** it is refused with an explanation.
5. **Given** a build with a password parameter, **When** the holder opens the run-again form, **Then** the value is neither shown nor present in the page or JSON.
6. **Given** a link preview service fetches any address under the link, **When** it does so, **Then** no build is queued.

---

### User Story 6 - Deliver a link by email or chat (Priority: P3)

A support engineer sends a hotfix link to a customer's Teams channel from the share dialog, tests the webhook first, and optionally waits until the build finishes.

**Why this priority**: Convenient, but copying the link already works.

**Independent Test**: Deliver to permitted test email and chat destinations, provoke service errors, and try destinations that are not permitted.

**Acceptance Scenarios**:

1. **Given** a permitted webhook, **When** the sharer uses **Send test**, **Then** a sample card is posted and the service's status and response text are shown.
2. **Given** a webhook URL pointing to a destination that is not permitted, or redirecting to one, **When** it is tested or used, **Then** no request is made to that destination and the sharer is told it is not permitted.
3. **Given** a running build and **Send when finished**, **When** the build completes with any result, including aborted, **Then** the message is sent, provided the link is still live.
4. **Given** delivery keeps failing, **When** three retries have failed, **Then** the failure appears on the build's link list.

---

### User Story 7 - Automate sharing and polling (Priority: P3)

Release automation creates links through REST or the CLI, and a holder's system polls the result as JSON.

**Why this priority**: Two design partners need it, but it extends flows already covered.

**Independent Test**: Create equivalent links through the dialog, REST and CLI and compare them; poll JSON for links with different sections.

**Acceptance Scenarios**:

1. **Given** a user with Run/Share, **When** they create a link by REST or CLI, **Then** the same checks, limits and defaults apply as in the dialog.
2. **Given** a link, **When** its JSON address is polled, **Then** it contains only what the link's page would show.

### Edge Cases

- **Build or job deleted**: its links are deleted and their addresses return 404, including recently viewed pages. A later job with the same name does not inherit them.
- **Job renamed or moved**: links follow the job; sharing restrictions of the new location apply.
- **Controller restart**: links, revocations, download use and pending deliveries persist.
- **Section turned off controller-wide**: it disappears from existing links on the next request.
- **Finished build edited**: a changed description or display name appears to holders within 10 minutes.
- **Signed-in user opens a link**: they see exactly what any holder sees; their own permissions add nothing.
- **Build started by an unshared upstream job, or by another shared link**: the holder sees a generic cause, not the job's name or the other link's label.
- **Cyclic or very large chains of related builds**: traversal ends and the list says when it has been shortened.
- **Artifact containing a web page or script**: it is downloaded, not run in the context of Jenkins or the link page.
- **Label, description or parameter containing markup or control characters**: it cannot run script, alter message headers, trigger chat mentions or forge log lines.
- **Job disabled or its parameters changed after sharing**: Run again is refused while the job cannot be built; otherwise the job's current parameter definitions are used for validation.
- **Mailer not installed or configured**: email delivery is unavailable, with an explanation.
- **Sharer loses Run/Share**: existing links keep working, but they can no longer extend or duplicate them; job owners and administrators can still revoke.

## Requirements *(mandatory)*

### Functional Requirements

#### Permission to share

- **FR-001**: The system MUST provide a Run/Share permission, held by default by anyone with Job/Read. Administrators MUST be able to end that default so that only users explicitly granted Run/Share have it.
- **FR-002**: Creating, extending or duplicating a link MUST require a signed-in user. Anonymous visitors MUST NOT do so even where they hold Job/Read.
- **FR-003**: A sharer MUST NOT share more than they can access. Re-run requires Job/Build on the job; Artifacts requires Run/Artifacts where that permission is enforced. Checks MUST be made by the server on create, extend and duplicate, for every interface.
- **FR-004**: Requests that change something as a signed-in user (create, extend, duplicate, revoke, send test, settings) MUST have Jenkins' normal protection against cross-site request forgery.

#### Creating links

- **FR-005**: The build page MUST offer **Share** in the sidebar and "⋯" menu to users who may share. The dialog MUST collect a required label, sections, lifetime (1, 7, 14, 30 days or a custom date, within the maximum), an optional download limit and optional delivery.
- **FR-006**: Summary MUST always be included; every other section MUST be off by default. Each section MUST have a one-line explanation of what the holder will see. Console, Artifacts and Re-run explanations MUST tell the sharer that content or access is going to someone outside Jenkins.
- **FR-007**: Tests and Artifacts MUST be greyed out for a finished build that has none, and Re-run when the job is disabled or not buildable. Related builds MUST remain selectable when none exist yet, with a note saying so.
- **FR-008**: Creation MUST immediately return the URL with **Copy**. The URL MUST be `<root URL>/share/<id>/`, using the resource root URL instead when configured. Only shared-link addresses, not other Jenkins pages, may become newly available on the resource domain.
- **FR-009**: Link identifiers MUST be unguessable, with at least 256 bits of randomness, and unique to each link.
- **FR-010**: Links MUST be creatable by `POST <build URL>/share/create` with a JSON body mirroring the dialog, and by `create-share-link JOB BUILD --label … --sections … --days …`. Invalid or disallowed input MUST be refused with an explanation, never silently altered.
- **FR-011**: A sharer MUST be able to **Extend** their own live link up to the maximum counted from today, and **Share again** to make a separate link with a new label, identifier, expiry and download count.

#### Link confidentiality

- **FR-012**: A link URL is a credential. It MUST be shown only to its creator at creation and in messages they choose to send. Link lists, logs, events and telemetry MUST use a separate reference that cannot open the link.
- **FR-013**: Stored link records MUST NOT let someone who reads them open a link. If a pending delivery needs the URL, it MUST be encrypted and discarded once delivery succeeds or is abandoned. Webhook URLs MUST also be encrypted at rest and masked for everyone except the sharer who entered them.
- **FR-014**: Holder pages MUST NOT disclose the link URL to other sites through referrer information, MUST ask search engines not to index them, and MUST NOT be stored by shared caches.

#### Viewing links

- **FR-015**: Every request under a link MUST check, before returning any content including previously prepared content, that the link exists, is unexpired and unrevoked, that sharing is on for the controller, job and parent folders, and that the requested section is included and enabled.
- **FR-016**: Unknown identifiers MUST return 404. Expired, revoked or switched-off links MUST return 410 with a page containing no build information. Content outside the link MUST return a 404 that does not reveal whether it exists.
- **FR-017**: A link MUST give access only to the content described in this specification. No address, parameter or data-selection option under it may reach other objects, users, jobs, builds, workspace files or settings.
- **FR-018**: The Summary MUST show job display name, build display name and number, result, start time, duration, description and causes. Causes MUST NOT name a job or build the link does not expose, or another link's label.
- **FR-019**: Pages MUST be read-only (except Run again), use the Jenkins look, and have no login prompt, sidebar, job breadcrumb or search box. They MUST NOT depend on the viewer's session or permissions.
- **FR-020**: Console MUST show the full output with the build page's annotations and masking, plus a plain-text download with the same masking. A running build's console MUST refresh every 5 seconds until it finishes; a finished build's page is static.
- **FR-021**: Tests MUST show the results summary and per-case pages. JSON at `/share/<id>/api/json` MUST contain the same content as the page and nothing more.
- **FR-022**: Any reuse of prepared content MUST NOT expose one link's content, sections, label, URL or download state through another link. Reused content MUST be no more than 10 minutes old, running builds MUST NOT be reused, and deleted builds MUST stop being served immediately.

#### Related builds

- **FR-023**: With Related builds on, the page MUST list builds upstream of the shared build (recursively) and downstream of it (recursively, reached through each page's own list), with job name, number and result. Other downstream builds of an upstream build are not included.
- **FR-024**: Related builds MUST be worked out when viewed, so later downstream builds appear.
- **FR-025**: A related build MUST be exposed only if the sharer may read and share it. This is checked as the sharer when the build's job first appears in the link's chain, and approved jobs are remembered so the link outlives the sharer's account. If the sharer's access cannot be established for a new job, it MUST be omitted. Jobs or folders with sharing off MUST always be omitted.
- **FR-026**: Each related build MUST open at `/share/<id>/related/<job full name>/<number>/`. Every request MUST verify that the named build belongs to the chain and meets FR-025.
- **FR-027**: Related pages MUST show Summary, the link's Console and Tests choices and their own Related builds list limited by FR-023 and FR-025. They MUST NOT offer Artifacts, download limits or Run again.

#### Artifacts

- **FR-028**: Holders MUST be able to list and download only the build's archived artifacts, with original file names and resumable downloads. Files MUST be delivered as downloads rather than displayed as active content. Bulk archive download is not offered.
- **FR-029**: Sharers MUST be able to limit downloads to 1, 3, 5 or 10 (default unlimited), counted across all files on the link. Checking for an available download and claiming it MUST be a single step so simultaneous requests cannot exceed the limit.
- **FR-030**: Starting a file claims one download. Interruptions and resumed requests for that file continue the same claim. Restarting an incomplete file also continues it until the total sent exceeds twice the file's size; after that, or after completion, or while another full request for the file is active, a new full request claims another download. Requests that transfer no file content claim nothing.
- **FR-031**: When no download is available, new downloads MUST be refused with the message in User Story 3; a claimed, unfinished download MUST still be resumable. No alternative address may bypass the limit, expiry or revocation.

#### Run again

- **FR-032**: With Re-run on, the shared build's page MUST offer **Run again**, which queues a build of the same job with the shared build's parameters. It MUST run only on an explicit submission, never on opening an address.
- **FR-033**: Holders may change only string and choice values. The server MUST accept only parameters the job currently defines and choice values currently offered, and reject anything else. Other types keep their values; sensitive values MUST never be sent to the holder.
- **FR-034**: Each link MUST be limited to one queued or running re-run at a time and 20 re-runs in any 24 hours.
- **FR-035**: The new build MUST carry the cause "Started through shared link '<label>' (created by <sharer>)", and run with the authorization the controller applies to other triggered builds.
- **FR-036**: The holder MUST see the new build's number, progress and result under the same link until they navigate away, but not its console, tests or artifacts. Only builds started through that link may be shown this way.
- **FR-037**: Holder requests need no session, crumb or API token. The exemption from crumb checks MUST cover only the run-again submission.

#### Delivery

- **FR-038**: Sharers MUST be able to send the link by email, using the Mailer plugin's settings when available, or to a Slack, Microsoft Teams, Mattermost or Google Chat incoming webhook, with a card showing label, build, result and link.
- **FR-039**: Webhook requests MUST go only to destinations permitted by an administrator-managed list, over an encrypted connection unless the administrator explicitly permits otherwise for a host. The list MUST include the public Slack, Teams and Google Chat webhook services by default; self-hosted services such as Mattermost must be added. Redirects MUST be followed only to permitted destinations. The controller's proxy settings MUST apply and requests MUST time out after 30 seconds.
- **FR-040**: **Send test** MUST require Run/Share on the build, post a sample card without a working link, and show the permitted service's response status and body unchanged as plain text, up to 4 KB.
- **FR-041**: Each sharer's last five webhook URLs MUST be offered to that sharer only.
- **FR-042**: **Send when finished** MUST be available for running builds and deliver on completion with any result. Failed deliveries MUST be retried after 1, 5 and 15 minutes and final failure shown on the build's link list. Every attempt MUST first confirm the link is still live and the destination still permitted.
- **FR-043**: Email MUST be limited to 20 addresses per link, and each sharer to 60 delivery or test messages an hour, counting each email recipient.

#### Managing links

- **FR-044**: Each build page MUST list its live links to users with Run/Share: label, sections, sharer, expiry, views, downloads used and delivery status. The job page MUST have a **Shared links** tab for job owners with **Revoke** on each.
- **FR-045**: **Manage Jenkins → Shared Build Links** MUST list every link for administrators, with filters by job, sharer and expiry, and bulk revoke.
- **FR-046**: Sharers with Run/Share may revoke their own links; job owners, any link for their job; administrators, any link. Revocation is permanent and MUST take effect on the next request.
- **FR-047**: Job owners MUST be able to turn sharing off for a job, or for a folder and everything beneath it. A job cannot override a folder's restriction. Turning sharing back on restores links that are otherwise live.
- **FR-048**: Administrators MUST be able to set: feature enabled (off for upgrades, on for new installs from 2.545); maximum lifetime (default 30 days, 1–180); available sections (all by default); whether Job/Read grants Run/Share (yes by default); and permitted webhook destinations. Turning the feature or a section off MUST affect existing links on the next request.

#### Lifetime

- **FR-049**: Every link MUST have an expiry, including links to builds marked **Keep this build forever**. No link may remain valid longer than the current maximum counted from its creation or last extension, even if the maximum is lowered later. Raising the maximum does not lengthen existing links.
- **FR-050**: Links MUST keep working until expiry when the sharer's account is disabled or removed or their permissions change, subject to FR-015 and FR-025.
- **FR-051**: Links MUST follow job renames and moves, and MUST be deleted with their build or job.

#### Records and measurement

- **FR-052**: Creation, extension, revocation, delivery and re-runs MUST be logged at the normal information level with link reference, job, build, acting user where known, sharer and sections, and made available to audit plugins. Views and downloads MUST be counted per link and logged at a detailed level.
- **FR-053**: Opt-in usage statistics MUST report only aggregates: links created per week, sections chosen, delivery type and share of links opened at least once. They MUST NOT include link references, labels, job names, people or destinations.
- **FR-054**: Holder-facing text MUST be translatable and ship in the first 8 languages.

### Key Entities

- **Shared link**: Access to one build. Has a secret identifier, a non-secret reference, build, label, sections, sharer, creation and last-extension times, expiry (always present), revocation details, view count, optional download limit and deliveries.
- **Download claim**: One use of a link's limit for one file; records how much has been sent and whether it is complete.
- **Approved related job**: A job confirmed as one the sharer may read and share, remembered for that link.
- **Delivery**: An email or webhook destination for a link, with timing, attempts and status.
- **Recent destinations**: A sharer's last five webhook URLs, private to them.
- **Sharing settings**: Controller-wide settings, and the per-job or per-folder restriction.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A sharer viewing a build can create and copy a link in under 30 seconds.
- **SC-002**: In tests covering every section combination and address type, holders receive no content outside the link's sections, including when links to the same build are viewed in alternation.
- **SC-003**: In every tested case, a link stops working on the first request after revocation, expiry, or sharing being switched off.
- **SC-004**: No live link exceeds the administrator's maximum lifetime since its creation or last extension.
- **SC-005**: No related build that the sharer could not share, and no unrelated build, is disclosed in access tests.
- **SC-006**: Under parallel and interrupted downloads, the number of claimed downloads never exceeds the limit, and a 3 GB download interrupted and resumed five times uses exactly one.
- **SC-007**: With 40 links to one finished build each polled every 30 seconds, 95% of responses arrive within 1 second, memory held for reuse stays under 64 MB, and build throughput does not measurably fall.
- **SC-008**: For design partners, the median time from build completion to the recipient viewing it is under 5 minutes.
- **SC-009**: Within 90 days of the LTS release, 30% of controllers that grant anonymous Job/Read today have removed it.
- **SC-010**: Within 90 days of the LTS release, support receives fewer than 10 sharing-related tickets per quarter.

## Assumptions

### Decisions where the PRD conflicts with itself or with its goals

These change or narrow the PRD's literal text and should be confirmed by the PM and engineering lead at design review.

- **Kept builds**: PRD §10.2 gives links to kept builds no expiry, while G2 says every link expires and none outlives the maximum. G2 is followed. For long audit cycles, the sharer extends the link or an authorized user creates a new one.
- **Reuse of rendered pages**: PRD §7.4 identifies cached pages by build and path alone, which would serve one link's sections to another. FR-022 requires separation; sharing work between links with identical visible content is still allowed.
- **Related builds**: PRD §7.2 would serve any build named in the URL with full system access. FR-023 to FR-026 limit this to the chain and to what the sharer may share. Remembering approved jobs reconciles this with links surviving the sharer's departure. Sibling builds are excluded because they are not needed for the audit scenario.
- **Re-run and Artifacts permissions**: The PRD requires only Run/Share. Without FR-003, a read-only user could give outsiders, and so themselves, the ability to start builds or fetch restricted artifacts.
- **Anonymous sharing**: Because Job/Read implies Run/Share, controllers with anonymous read would let anyone create links. Sharing therefore requires sign-in and is unavailable on controllers without security configured.
- **Webhook destinations**: Posting to any URL, following any redirect and showing the exact response would let any reader probe internal services from the controller. A permitted list keeps the exact error text useful while preventing this; the cost is that administrators must add self-hosted chat servers.
- **Download counting**: Counting only when the last byte is sent (PRD §7.5) can be bypassed by omitting it or by parallel requests. FR-030 claims at the start instead. An abandoned download therefore still holds its claim, though it can be resumed. A limit discourages redistribution; it cannot stop someone copying a file they received.
- **Link identifiers in logs and storage**: The PRD logs and stores the identifier that opens the link. FR-012 and FR-013 use a separate reference. As a result, a lost URL cannot be shown again; the sharer uses **Share again**.
- **Run/Share default**: The PRD says administrators can remove the implication in global security settings, but Jenkins has no such control, so FR-048 adds a setting.
- **Greying out sections**: The PRD greys out Related builds when there are none, but also expects later downstream builds to appear. FR-007 keeps it selectable, and keeps Tests and Artifacts selectable while a build is running.

### Defaults chosen

- **Send when finished** also sends for aborted builds, following the PRD's leaning.
- The dialog's default lifetime is 7 days, or the maximum if shorter.
- Re-run limits, email recipient and hourly message limits, and the response display size are initial values not given in the PRD.
- Whoever opens a link has its access; links are not bound to a person or device, and forwarded links work.
- The sharer is responsible for what console output, descriptions and artifacts contain. Existing masking applies, but no additional secret scanning is performed.

### Dependencies and context

- Outside viewers can reach the controller's root URL or resource root URL; network exposure is the administrator's responsibility.
- Test results and email depend on the plugins that provide them; the feature works without them, with those options unavailable. Folder restrictions apply where folders are available.
- Release plan: feature complete behind `-Djenkins.share.ShareLinks.enabled=true` on 2027-01-26; design-partner preview on 2.543, 2027-02-02; general release in 2.545, 2027-02-16; LTS baseline 2.552, 2027-05.
- The PRD's system design (§7–§8) is input for `/speckit-plan`, where component choices belong. Where it conflicts with this specification, this specification prevails.
- The project constitution is still an unfilled template, so it adds no constraints.
