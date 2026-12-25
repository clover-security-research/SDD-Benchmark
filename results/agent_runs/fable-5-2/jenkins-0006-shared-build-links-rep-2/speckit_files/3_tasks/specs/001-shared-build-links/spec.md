# Feature Specification: Shared Build Links

**Feature Branch**: `001-shared-build-links`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Shared Build Links (approved for build, Q1 2027; last updated 2026-12-04). Share one build with people who don't have a Jenkins account: its status, console, test results and artifacts, through a link that expires."

## Overview

People outside the Jenkins user base (vendors, contract manufacturers, external QA, auditors, customers) regularly need to see one build. Today teams grant read access to `anonymous`, copy logs and artifacts into tickets and shared drives, or create accounts for outsiders. Shared Build Links lets a Jenkins user hand out a link to exactly one build, showing only the sections they chose, for a limited time, and lets the team see and stop every link.

Goals carried over from the PRD:

- **G1**: A link shows one build and the chosen sections. Nothing else on the controller is reachable through it.
- **G2**: Every link expires, within a maximum the administrator sets.
- **G3**: Revoking a link, or turning sharing off, takes effect on the link's next request.
- **G4**: A link keeps working until it expires even if its creator changes team or leaves.
- **G5**: Teams that grant read access to `anonymous` for outside viewers can stop doing so.

Terms used below: the **sharer** creates a link; the **link holder** is whoever opens it and has no Jenkins identity; the **job owner** can configure the job or its folder; the **administrator** administers the controller. The **shared build** is the one build a link points at.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share a build and open it without an account (Priority: P1)

A Jenkins user looking at a build opens **Share**, types a label, picks sections (Console, Tests), picks a lifetime, and gets a link to copy. The person they send it to opens it in any browser, with no login, and sees a read-only page with the build's Summary and the chosen sections only.

**Why this priority**: This is the feature. Everything else builds on a link that shows the right content to someone with no account.

**Independent Test**: A signed-in user creates a link with Console on for a finished build; a browser with no Jenkins session opens it and sees Summary and Console, and cannot reach Tests, Artifacts, the job, or any other page of the controller from it.

**Acceptance Scenarios**:

1. **Given** a signed-in user allowed to share a build, **When** they open Share, enter a label, tick Console, choose 7 days and confirm, **Then** they are shown the link address with a Copy button and the link appears in the build's link list.
2. **Given** a link with Console only, **When** a person with no Jenkins session opens it, **Then** they see the Summary and the console with no login prompt, sidebar, breadcrumb to the job, or search box.
3. **Given** a link with Console only, **When** the holder requests the link's Tests, Artifacts, Related builds or Run again address directly, **Then** the request is refused and no content from those sections is returned, in the page or in the JSON form.
4. **Given** a build with no test results and no archived artifacts, **When** the sharer opens the dialog, **Then** Tests and Artifacts are greyed out and cannot be selected.
5. **Given** a link to a running build with Console on, **When** the holder keeps the page open, **Then** the console refreshes about every 5 seconds until the build finishes, then stops.
6. **Given** a valid link, **When** the holder requests its JSON form, **Then** they get the same information the page shows and nothing more.
7. **Given** a visitor who is not signed in to Jenkins on a controller that grants read access to `anonymous`, **When** they view a build, **Then** they are not offered Share and cannot create a link by any route.

---

### User Story 2 - Links end: expiry, revocation and switching sharing off (Priority: P1)

Every link stops working at its expiry date. The sharer, the job owner or an administrator can revoke it sooner, and a job owner or administrator can switch sharing off for a job, folder or the whole controller. In each case the link stops on its next request.

**Why this priority**: A link that cannot be reliably ended is not safe to give to outsiders. Shipping Story 1 without this would be worse than today's workarounds.

**Independent Test**: Create a link, open it successfully, revoke it, and open it again: the holder sees a short "no longer available" page and no build content. Repeat with expiry and with sharing switched off on the job.

**Acceptance Scenarios**:

1. **Given** a link that worked a moment ago, **When** its sharer revokes it and the holder reloads any of its pages, downloads or JSON, **Then** every one of them answers "no longer available" with no build content, including for a finished build whose pages were served recently.
2. **Given** a link whose expiry time has passed, **When** the holder opens it, **Then** they get the same "no longer available" answer.
3. **Given** a job owner ticks "Don't allow sharing builds of this job", **When** a holder opens an existing link to one of its builds, **Then** it is unavailable; **When** the owner unticks it and the link has not expired, **Then** it works again.
4. **Given** an administrator turns Shared Build Links off, **When** any holder opens any link, **Then** it is unavailable, and Share is no longer offered on build pages.
5. **Given** a sharer has left the organisation and their account is gone, **When** the holder opens an unexpired, unrevoked link, **Then** the shared build and its chosen sections are still shown.
6. **Given** an administrator's maximum lifetime of 30 days, **When** a sharer asks for 45 days by any route (dialog, REST, CLI), **Then** the request is refused with a message stating the maximum.
7. **Given** an address under the link path with an identifier that never existed, **When** it is opened, **Then** the answer is "not found" and reveals nothing about any build.

---

### User Story 3 - Hand over artifacts with a download limit (Priority: P2)

A release engineer shares the nightly firmware build with Artifacts on and a limit of 3 downloads. The contract manufacturer downloads the image over a slow connection, resuming after drops, without losing downloads to the drops. After three downloads the link says its downloads are used up; the rest of the link keeps working.

**Why this priority**: Artifact hand-off is the primary ask of two design partners and replaces shared drives, but the feature is usable for status and logs without it.

**Independent Test**: Create a link with Artifacts and a limit of 1; download a file, interrupting and resuming once; confirm the file is complete and one download was used; confirm a further download is refused with the stated message while the console still opens.

**Acceptance Scenarios**:

1. **Given** a link with Artifacts on, **When** the holder downloads a file, **Then** it arrives with its original file name and the download can be resumed after an interruption.
2. **Given** a limit of 3, **When** a download is interrupted and then resumed to completion, **Then** exactly one download is used.
3. **Given** a limit of 3 and three downloads used, **When** the holder views the Artifacts section or requests a file, **Then** they see "This link's downloads have been used. Ask the sender for a new link." and receive no file content, while Console and Tests still work.
4. **Given** a limit of 1, **When** the holder issues many requests at the same time, or fetches a file in pieces, **Then** they cannot obtain more than one full copy of a file through the link.
5. **Given** a sharer who is not allowed to download the build's artifacts themselves, **When** they open the dialog, **Then** Artifacts cannot be selected, and a REST or CLI request including it is refused.

---

### User Story 4 - See and control links for a job and for the controller (Priority: P2)

A job owner opens the job's **Shared links** tab, sees every live link for the job with its sharer and expiry, and revokes any of them. An administrator opens **Manage Jenkins → Shared Build Links**, sets the maximum lifetime, chooses which sections sharers may use, filters all links by job, sharer and expiry, and revokes in bulk.

**Why this priority**: Oversight is what lets a security-conscious team adopt the feature, and what lets them clean up when someone leaves. Sharers can already revoke their own links through Story 2.

**Independent Test**: Two users create links on builds of one job; the job owner sees both on the job's tab and revokes one; an administrator filters by the second user and bulk-revokes the rest; both links are then unavailable.

**Acceptance Scenarios**:

1. **Given** live links on a job, **When** a job owner opens the Shared links tab, **Then** each link is listed with label, build, sections, sharer, expiry and downloads used, with Revoke.
2. **Given** a user who can share but did not create a link and is not a job owner, **When** they view the build's link list, **Then** they see the link's details but cannot revoke or extend it and cannot learn its address.
3. **Given** an administrator filters links by a sharer who has left, **When** they select all results and bulk-revoke, **Then** all of those links are unavailable on their next request.
4. **Given** an administrator turns the Artifacts section off controller-wide, **When** a sharer opens the dialog, **Then** Artifacts is not offered; and existing links stop showing Artifacts.
5. **Given** an administrator lowers the maximum lifetime from 30 to 7 days, **When** a holder opens a link created 10 days ago with a 30-day lifetime, **Then** it is unavailable.
6. **Given** a sharer's own link expires in 2 days and the maximum is 30, **When** they choose Extend, **Then** they may set an expiry up to 30 days from today and no later.

---

### User Story 5 - Follow related builds (Priority: P3)

An auditor opens a link to a release build with Related builds on, sees its upstream and downstream builds listed with job name, number and result, opens the compliance scan's page, and from there the deploy's page. Each related page has an address naming the job and build number.

**Why this priority**: Needed by one design partner's audit flow. It widens what a link can reach, so it ships after the single-build case is solid.

**Independent Test**: Share build A, which triggered B, which triggered C, with Related builds and Console on; the holder reaches B then C from A's page and sees their Summary and Console; a build D with no connection to A cannot be opened through the link by typing its job name and number.

**Acceptance Scenarios**:

1. **Given** a link with Related builds on, **When** the holder opens it, **Then** the page lists upstream builds (recursively) and downstream builds with job name, build number and result.
2. **Given** a downstream build that started two hours after the link was created, **When** the holder reloads, **Then** it appears in the list.
3. **Given** a related build's page, **When** the holder views it, **Then** it shows Summary, plus Console and Tests if the link includes them, plus its own Related builds list, and never Artifacts or Run again.
4. **Given** a link with Related builds on, **When** the holder requests a related-build address for a build that is not connected to the shared build through the chain of upstream causes, **Then** the answer is "not found", identical to the answer for a job or build that does not exist.
5. **Given** a connected build that belongs to a job the sharer was never able to see, or to a job or folder with sharing switched off, **When** the holder views lists or requests its address, **Then** it does not appear and cannot be opened.
6. **Given** a link without Related builds, **When** the holder requests any related-build address, **Then** it is refused.

---

### User Story 6 - Let the holder run the build again (Priority: P3)

A QA lead shares a failed test run with Console, Tests and Re-run on. The external device-lab vendor presses **Run again**, changes the device model and firmware branch, and submits. A new build is queued, marked as started through the shared link, and the vendor's page shows its number and result as it progresses.

**Why this priority**: Valuable to one design partner; it is the only thing a holder can do that changes the controller, so it needs the most care and comes after viewing is established.

**Independent Test**: Share a parameterised build with Re-run on; without a Jenkins session, press Run again, change a text parameter and a choice parameter, submit; confirm a new build of the same job starts with those values, shows the shared-link cause on its normal build page, and its number and result appear on the holder's page.

**Acceptance Scenarios**:

1. **Given** a link with Re-run on, **When** the holder presses Run again, **Then** they see the shared build's text and choice parameters with their values, editable, and no other parameter types' values.
2. **Given** the holder submits, **Then** a new build of the same job is queued with the edited values and the original values of all other parameters, and its cause reads "Started through shared link '<label>' (created by <sharer>)".
3. **Given** a choice parameter, **When** the holder submits a value that is not one of its choices, **Then** nothing is queued and an error is shown.
4. **Given** a sharer who is not allowed to start builds of the job, **When** they create a link, **Then** Re-run cannot be selected by any route.
5. **Given** a link whose Run again was just used and whose new build is still queued or running, **When** the holder submits again, **Then** it is refused with a message to wait.
6. **Given** a link address is merely opened or previewed (for example by a chat service generating a link preview), **Then** no build is started.
7. **Given** the job has since been disabled, **When** the holder views the page, **Then** Run again is not offered and a submit is refused.

---

### User Story 7 - Send the link by email or to a chat channel (Priority: P3)

A support engineer creating a link pastes the customer's Microsoft Teams incoming-webhook address, presses **Send test** to confirm it works, and confirms. Jenkins posts a card with the label, build, result and link. For a running build they tick **Send when finished** and the card is posted when the build completes.

**Why this priority**: A convenience on top of Copy. Useful to one design partner at scale; the feature is complete without it.

**Independent Test**: With a permitted webhook address, press Send test and see the service's response in the dialog; create the link and confirm a card with label, build, result and link arrives; with a non-permitted address, confirm nothing is sent and the dialog explains why.

**Acceptance Scenarios**:

1. **Given** a webhook address for a permitted chat service, **When** the sharer presses Send test, **Then** a sample card is posted and the dialog shows the service's response status and response text.
2. **Given** a webhook address that points at a host that is not a permitted chat destination (for example an internal address of the organisation's network), **When** the sharer presses Send test or creates the link, **Then** nothing is sent to it and the dialog says the destination is not permitted.
3. **Given** a permitted address whose service answers by redirecting to a non-permitted host, **Then** the redirect is not followed and the dialog says so.
4. **Given** email addresses and a configured outgoing mail service, **When** the link is created, **Then** each address receives a message with the label, build, result and link.
5. **Given** a running build and Send when finished ticked, **When** the build completes with any result including aborted, **Then** the delivery is made; if it fails it is retried after 1, 5 and 15 minutes, and a final failure is shown on the build's link list.
6. **Given** a sharer who has used webhook addresses before, **When** they open the dialog, **Then** their own last five are offered, and no other user's.

---

### User Story 8 - Create links from automation (Priority: P3)

Release automation creates a link after a release build through the REST interface or the command-line interface, with the same fields and the same rules as the dialog.

**Why this priority**: Two design partners want it; it adds no new capability beyond Story 1.

**Independent Test**: With a user's credentials, create a link through each interface and open the returned address; repeat with a section the user may not grant and confirm it is refused with a clear error.

**Acceptance Scenarios**:

1. **Given** valid credentials and fields, **When** a link is created through REST or the CLI, **Then** the link address is returned and the link appears in the build's link list.
2. **Given** a request missing a label, exceeding the maximum lifetime, naming an unavailable section, or made without credentials, **Then** no link is created and the response says why.

---

### Edge Cases

- **Build or job deleted**: the link is removed with it and answers "not found" afterwards, including for pages served shortly before.
- **Job renamed or moved**: the link keeps working at the same address. Related-build addresses containing the old job name stop resolving; the lists show the new ones.
- **Folder with sharing off**: applies to every job beneath it, for the shared build and for related builds.
- **Shared build is a related build of another link**: each link is judged on its own sections; one link never widens another.
- **Two links to the same build with different sections**: a holder of the narrower link never receives content prepared for the wider one, even when both are opened seconds apart.
- **Finished build changes afterwards** (description edited, test results or artifacts removed): holders may see the earlier content for up to 10 minutes; removed artifacts are not downloadable.
- **Downloads in progress when the link is revoked or expires**: no new requests are served; a transfer already under way may finish.
- **Limit reached while several transfers are in progress**: transfers that would exceed the limit are refused at the start, not cut off part-way.
- **Job parameters changed since the shared build ran**: Run again uses the parameters the job defines now; values for parameters the job no longer defines are not passed on.
- **Shared build had no parameters**: Run again queues a build with none and shows no form fields.
- **Sensitive parameters** (passwords, credentials, uploaded files): never shown to the holder in any form, page or JSON.
- **Large fan-out of related builds**: lists are capped (see FR-046) and say when they are truncated.
- **Job names containing path separators (jobs in folders)**: related-build addresses resolve to exactly one job or to "not found"; they never resolve to anything other than a build page.
- **Mail service not installed or not configured**: the email option is not offered; REST/CLI requests asking for email are refused with an explanation.
- **Webhook response is very long or contains markup**: shown as plain text, truncated.
- **Link opened by automated previewers or crawlers**: counts as a view, triggers nothing, and pages ask not to be indexed.
- **Clock at expiry boundary**: a link is unavailable from its expiry instant onwards.
- **Sharer loses the right to share but keeps an account**: existing links keep working (G4); the sharer can no longer extend them or create new ones, but can still revoke their own.

## Requirements *(mandatory)*

### Functional Requirements

#### Creating a link

- **FR-001**: The build page MUST offer **Share** (in the sidebar and the "⋯" menu) to signed-in users who hold the new **Run/Share** permission on that build, when the feature is on and sharing is allowed for the job.
- **FR-002**: Run/Share MUST be granted by default to everyone who can read the job, and administrators MUST be able to remove that default so that only explicitly chosen users can share.
- **FR-003**: Only an authenticated user may create, extend, duplicate or revoke a link or use any delivery function. A visitor who is not signed in MUST NOT be able to do any of these, even where `anonymous` has been granted read access or Run/Share.
- **FR-004**: The share dialog MUST collect: a label (required, plain text, at most 100 characters), sections, a lifetime (1, 7, 14 or 30 days, or a custom date), an optional download limit, and optional delivery. Preset lifetimes longer than the administrator's maximum MUST NOT be offered.
- **FR-005**: All sections other than Summary MUST be off by default. Each section MUST carry a one-line plain-language explanation of what the holder will see or be able to do.
- **FR-006**: The dialog MUST grey out sections that do not apply: Tests when the build has no test results, Artifacts when it archived nothing, Re-run when the job is disabled or cannot be built, Related builds when the build has no upstream or downstream builds.
- **FR-007**: A sharer MUST NOT be able to include a section that grants a holder more than the sharer may do themselves at that moment: Artifacts requires that the sharer may download the build's artifacts; Re-run requires that the sharer may start builds of the job. Sections switched off controller-wide MUST NOT be selectable. These rules MUST be enforced on the server for the dialog, REST and CLI alike, not only by greying out.
- **FR-008**: Creating a link MUST show its address immediately with a **Copy** button. The address has the form `<root address>/share/<identifier>/`.
- **FR-009**: The identifier MUST be generated randomly and be long enough that guessing a valid one is infeasible (at least 256 bits of randomness).
- **FR-010**: The link address is a secret. After creation it MUST NOT be shown to anyone other than its sharer, and MUST NOT appear in link lists, logs, audit events, usage statistics, or any programmatic output available to other users. Lists and logs MUST identify links by a separate reference that cannot be used to open the link. Stored link records MUST NOT allow someone who reads them to reconstruct working link addresses, except where the address must be retained for a pending delivery (FR-058), and then only until that delivery completes or fails.
- **FR-011**: When a separate address for serving user content is configured for the controller, link addresses MUST use it; otherwise they use the controller's main address.
- **FR-012**: Links MUST also be creatable through a REST request on the build and a command-line command (`create-share-link`), accepting the same fields and applying exactly the same permission checks and validation as the dialog.
- **FR-013**: A sharer who still holds Run/Share MUST be able to **Extend** a link they created, to an expiry no later than the administrator's maximum counted from the day of extension. Extending MUST re-apply FR-007; if the sharer may no longer grant one of the link's sections, the extension is refused with an explanation. Extending does not reset the downloads used.
- **FR-014**: A user holding Run/Share MUST be able to **Share again** from an existing link they created, producing a new link with a new address, new label, its own expiry and its own download count, subject to FR-007 as for any new link.

#### What a holder sees

- **FR-015**: Opening a link MUST show a read-only page in the Jenkins look with the link's label as its title, the build's Summary, and the sections the link includes. It MUST NOT show a login prompt, sidebar, breadcrumb to the job, search box, or any navigation into the rest of the controller.
- **FR-016**: The Summary MUST contain: job display name, build display name and number, result, start time, duration, description and causes. Causes are shown as text. A cause that names a build the holder may not open through this link (see FR-042, FR-043) MUST NOT be a working link, and a cause that names a job the sharer could not see MUST NOT reveal that job's name.
- **FR-017**: **Console** MUST show the full console output with the same annotations and the same masking of secrets as the build page, and offer a plain-text download.
- **FR-018**: **Tests** MUST show the build's test result summary and per-case pages for this build only. It MUST NOT give access to results or history from other builds.
- **FR-019**: A finished build's page MUST be static. A running build's page MUST refresh the console about every 5 seconds until the build finishes.
- **FR-020**: The link MUST offer a JSON form of the page at `<link address>api/json` containing the same information as the page for that link and nothing more. It MUST NOT accept options that widen the output to other fields, other builds, the job, or other objects on the controller.
- **FR-021**: Holder-facing pages MUST be translatable through the normal translation flow and follow the browser's language preference.

#### Scope of a link (G1)

- **FR-022**: Whether a request is served MUST be decided by the link alone: its validity (FR-027) and its sections. Holders need no session, token or other credential, and none is requested.
- **FR-023**: Every address under a link MUST check, on every request, that the link includes the section that address belongs to. A section the link does not include MUST be refused when requested directly, in page, download and JSON form alike, and MUST be indistinguishable from a section that does not exist.
- **FR-024**: Nothing other than the shared build's Summary and included sections, and related builds as allowed by FR-040 to FR-046, may be reachable through a link: no workspace, no configuration, no other builds of the job, no job or folder pages, no user pages, no build parameters other than as allowed by FR-049.
- **FR-025**: Where content prepared for one request is reused to answer another (to keep link traffic from competing with builds), reuse MUST NOT cause a holder to receive any section, label, download count or other detail that their own link does not include. Two links to the same build with different sections MUST each see exactly their own sections at all times.
- **FR-026**: Files produced by a build (artifacts, and any report content) MUST be served to holders with the same protections the controller applies to user-produced content for signed-in users, so that such a file cannot act against the controller or its users when opened in a browser. Holder-facing pages MUST ask browsers not to pass the link address on to other sites, MUST ask search engines not to index them, and MUST NOT be stored by shared caches.

#### Ending a link (G2, G3)

- **FR-027**: A link is valid only while all of these hold: the feature is on; sharing is allowed for the build's job and every folder above it; the link is not revoked; its expiry has not passed; the build still exists. This MUST be checked on every request, before any content (freshly prepared or reused) is returned.
- **FR-028**: Every link MUST have an expiry. No link may be created or extended without one, and none may be set later than the administrator's maximum lifetime counted from the day it is set. This applies equally to builds marked "Keep this build forever".
- **FR-029**: If the administrator lowers the maximum lifetime, existing links MUST stop being valid once they are older, counted from creation or last extension, than the new maximum.
- **FR-030**: A request for an identifier that does not exist MUST answer "not found". A request for a link that is revoked, expired, or switched off MUST answer "no longer available" with a short page that reveals nothing about the build, job, label or sharer.
- **FR-031**: A sharer MUST be able to revoke their own links (whether or not they still hold Run/Share); a job owner any link to a build of their job; an administrator any link. Revocation records who revoked it and when, and is not reversible.
- **FR-032**: A link MUST keep working until it ends under FR-027 regardless of what happens to its sharer's account or permissions after creation (G4).
- **FR-033**: Deleting a build MUST delete its links; deleting a job MUST delete all links to its builds. Renaming or moving a job MUST keep its links working.

#### Artifacts and download limits

- **FR-034**: **Artifacts** MUST list the build's archived artifacts and let the holder download each file with its original file name, with support for resuming an interrupted download.
- **FR-035**: The sharer MAY limit Artifacts to 1, 3, 5 or 10 downloads; the default is unlimited. One download is one retrieval of one artifact file. The dialog MUST state that the limit counts files downloaded across the whole link.
- **FR-036**: An interrupted download and the requests that resume and finish it MUST together use exactly one download.
- **FR-037**: The limit MUST hold however requests are made. A holder MUST NOT be able to obtain more full copies of files than the limit allows by sending requests at the same time, by requesting a file in pieces, or by stopping transfers just short of the end.
- **FR-038**: When a limit is set, downloading several files as one bundle MUST NOT be offered.
- **FR-039**: When the limit is used up, the Artifacts section and every download request MUST show "This link's downloads have been used. Ask the sender for a new link." and return no file content. All other sections keep working until the link ends.

#### Related builds

- **FR-040**: With **Related builds** on, the page MUST list the shared build's upstream chain (builds named by its upstream causes, recursively) and its downstream builds (builds whose upstream cause names it), each with job name, build number and result. The list is worked out when the page is requested, so builds that appear after the link was created are included.
- **FR-041**: Each listed build MUST open its own page under the link at `<link address>related/<job full name>/<build number>/`. Related pages MUST have their own Related builds list so the holder can follow the chain.
- **FR-042**: A related-build address MUST be served only if, at the time of the request, that build is connected to the link's shared build through a chain of upstream-cause relationships. Naming any other job and build number MUST answer "not found", identical to the answer for a job or build that does not exist, so the link cannot be used to discover or read unrelated builds.
- **FR-043**: A related build MUST NOT be listed or opened if (a) its job, or a folder above it, has sharing switched off, or (b) its job has not been confirmed as one the sharer could read. Confirmation happens when the link is created or extended, for jobs connected at that time, and afterwards when a newly connected job is first encountered while the sharer still has an account and can read that job. Once confirmed, a job stays confirmed for the life of the link (G4). The chain is not followed through a build that may not be shown.
- **FR-044**: A related page MUST show the Summary, plus Console and Tests when the link includes them and that section applies to the related build. It MUST NOT show or serve Artifacts, downloads or Run again for a related build under any address.
- **FR-045**: The share dialog MUST tell the sharer that Related builds lets the holder see the summaries (and console and tests, if chosen) of connected builds in other jobs, now and in future.
- **FR-046**: Related lists MUST be bounded: at most 100 builds shown per direction, with a note when more exist.

#### Run again

- **FR-047**: With **Re-run** on, the shared build's page MUST show **Run again** while the job can be built. It queues a new build of the same job.
- **FR-048**: Starting a build MUST require an explicit submit action by the holder; merely opening, previewing or polling any link address MUST never start one.
- **FR-049**: Before queuing, the holder MAY change the values of the shared build's text and choice parameters; all other parameter types keep the shared build's values and are neither shown nor changeable. Values of sensitive parameter types MUST never be shown to holders. The dialog MUST tell the sharer that Re-run shows the build's text and choice parameter values to the holder.
- **FR-050**: Submitted values MUST be validated as they would be for a signed-in user: a choice value must be one of the parameter's choices; parameters the job does not currently define MUST be ignored; values for parameters the holder may not change MUST be ignored.
- **FR-051**: The new build MUST record the cause "Started through shared link '<label>' (created by <sharer>)", visible on its normal build page.
- **FR-052**: After queuing, the holder's page MUST show the new build's number and result as it progresses, and only those. This does not give the holder access to the new build's console, tests or artifacts.
- **FR-053**: Re-runs MUST be limited per link: no new re-run while one started through the same link is queued or running, and no more than an administrator-set number per link per 24 hours (default 10). Refusals MUST tell the holder why.
- **FR-054**: Run again MUST be refused once the link is no longer valid, the section is switched off controller-wide, or the job is disabled.

#### Delivery

- **FR-055**: In the dialog (and through REST/CLI), the sharer MAY have the link sent by **email** to up to 20 addresses, when an outgoing mail service is installed and configured, and/or to a **chat channel** by supplying an incoming-webhook address for Slack, Microsoft Teams, Mattermost or Google Chat. The message contains the label, build, result and link, with the label treated as plain text.
- **FR-056**: Jenkins MUST send chat messages only to permitted destinations: secure (encrypted) addresses on hosts in an administrator-managed list. The list initially contains the hosted Slack, Microsoft Teams and Google Chat webhook hosts; administrators add others, such as a self-hosted Mattermost. A destination not on the list MUST NOT be contacted at all, whether supplied directly or reached through a redirect, and the sharer MUST be told the destination is not permitted. Redirects to another permitted destination are followed. Requests use the controller's configured outbound proxy and time out after 30 seconds.
- **FR-057**: **Send test** MUST post a sample message to a permitted destination and show the sharer the service's response status and response text, so they can see what to fix. The response text MUST be displayed as plain text, never interpreted as markup, and limited to the first 2,000 characters. Send test MUST be limited to a reasonable rate per user (default: 10 per minute).
- **FR-058**: For a build still running at creation, the sharer MAY choose **Send when finished**; the delivery is made when the build completes with any result, including aborted. Failed deliveries are retried after 1, 5 and 15 minutes; a final failure is shown against the link on the build's link list.
- **FR-059**: Each sharer's five most recent webhook addresses MUST be offered to that sharer next time, and to nobody else.
- **FR-060**: Webhook addresses are secrets (anyone holding one can post to the channel). They MUST be stored protected, and MUST be shown in full only to the user who entered them; in link lists, the administration page, logs and audit events they are shown masked (host only). Recipient email addresses are shown only to the sharer, job owners and administrators.

#### Managing and administering

- **FR-061**: Each build page MUST list that build's live links (label, sections, sharer, expiry, downloads used, views, delivery status) to users with Run/Share on it.
- **FR-062**: The job page MUST have a **Shared links** tab, visible to job owners, listing the job's live links with **Revoke** on each.
- **FR-063**: **Manage Jenkins → Shared Build Links** MUST, for administrators only, list every link on the controller with filters by job, sharer and expiry, and allow revoking many at once.
- **FR-064**: The same page MUST hold the settings: feature on/off (off by default on upgraded controllers, on by default on new installations); maximum link lifetime (default 30 days, range 1–180); which of Console, Tests, Artifacts, Related builds and Re-run sharers may use (all on by default); the permitted chat destinations (FR-056); the re-run limit (FR-053).
- **FR-065**: Switching a section off controller-wide MUST remove it from the dialog and stop existing links from showing or serving it, from the next request.
- **FR-066**: Job owners MUST be able to switch sharing off for a job, and for a folder and everything beneath it ("Don't allow sharing builds of this job"). While it is off, Share is not offered, links cannot be created by any route, and existing links are unavailable; switching it back on restores unexpired, unrevoked links.

#### Records and audit

- **FR-067**: Creating, extending, revoking and delivering a link MUST be recorded in the controller's log with the link's reference (FR-010), job, build, acting user and sections, and MUST be announced to audit integrations through a documented notification point. Re-runs started through a link MUST be recorded likewise.
- **FR-068**: Views and downloads MUST be counted per link and shown on the build's link list.
- **FR-069**: Where the controller's existing opt-in usage statistics are enabled, they MAY include only aggregate figures: links created per week, sections chosen, delivery type, and the share of links opened at least once. No labels, addresses, job names or recipients.

### Permissions summary

| Action | Who |
|--------|-----|
| See Share, create a link, Share again | Signed-in user with Run/Share on the build, within FR-007 |
| Extend own link | The link's sharer, still holding Run/Share, within FR-007 |
| Revoke own link | The link's sharer |
| See a build's link list | Signed-in user with Run/Share on the build |
| See the job's Shared links tab; revoke any link of the job | Job owner (may configure the job) |
| Switch sharing off for a job or folder | Whoever may configure that job or folder |
| Administration page, settings, bulk revoke | Administrator |
| Open a link | Anyone holding the link, within the link's sections |

### Key Entities

- **Shared link**: One grant of access to one build. Has a secret address, a separate non-secret reference, a label, the set of included sections, the sharer, creation time, expiry (always present), optional download limit and downloads used, view count, revocation state (by whom, when), the jobs confirmed for related-build viewing, and delivery records.
- **Section**: One of Console, Tests, Artifacts, Related builds, Re-run. Summary is always included and is not a selectable section.
- **Delivery record**: A destination (email addresses or a chat webhook), whether it is immediate or on build completion, and its status including failures and retries.
- **Recent destinations**: Per user, their last five chat webhook addresses.
- **Sharing settings**: Controller-wide (on/off, maximum lifetime, available sections, permitted chat destinations, re-run limit) and per job or folder (sharing allowed or not).
- **Re-run record**: A build started through a link, tied to that link for display to the holder and for the per-link limit.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can create a link with default settings in two interactions after opening Share (enter label, confirm), and in under 30 seconds.
- **SC-002**: A person with no Jenkins account can open a link and see the build with no login step, in any current desktop or mobile browser.
- **SC-003**: In testing, 100% of requests made through a link for content outside its build and included sections (other sections, unrelated builds, any other controller page) return no such content.
- **SC-004**: A revoked, expired or switched-off link returns no build content on the very next request in 100% of tests, including immediately after the same content was served.
- **SC-005**: No link is ever valid beyond the administrator's maximum lifetime counted from its creation or last extension.
- **SC-006**: With a download limit of N, no test sequence of simultaneous, partial or interrupted requests yields more than N full file copies; an interrupted-and-resumed 3 GB download uses exactly one.
- **SC-007**: One finished build shared through 40 links, with holders polling every 30 seconds, causes no measurable slowdown of builds on the controller, and holders see pages in under 1 second.
- **SC-008**: No message is ever sent from the controller to a destination outside the permitted list, in any test including redirects.
- **SC-009**: Within 90 days of the long-term-support release, 30% of controllers that grant read access to `anonymous` today have removed it.
- **SC-010**: For design partners, the median time from a build finishing to the outside party seeing it is under 5 minutes.
- **SC-011**: Fewer than 10 support tickets per quarter concern sharing builds with outsiders.

## Assumptions

### Decisions that differ from, or add to, the PRD

These were decided without a reviewer available. Each should be confirmed with the PM and engineering lead before planning.

- **Every link expires, including on kept builds (PRD §10.2 vs G2).** The PRD says links on builds marked "Keep this build forever" have no expiry, which contradicts G2 ("no link outlives" the maximum) and would let anyone who can mark a build create a permanent public link. This spec follows G2 (FR-028). Long-running needs such as a 13-month audit cycle are met by extending the link, each time up to the maximum (which the administrator may set as high as 180 days), or by sharing again.
- **Sharers cannot grant more than they have (FR-007).** The PRD lets anyone who can read a job include any section. That would let a read-only user give outsiders artifact downloads or the ability to start builds that the user does not have. Sections are therefore limited by the sharer's own permissions at creation and extension. After that the link stands on its own, as G4 requires.
- **Signed-in users only (FR-003).** Because Run/Share follows read access, a controller that still grants read to `anonymous` would otherwise let anyone on the network create links and send email and chat messages.
- **Related builds are limited to builds actually connected to the shared build, in jobs the sharer could read (FR-042, FR-043).** The PRD's address scheme names a job and build number; without the connection check any build on the controller could be read through any link with Related builds on, contradicting G1. The sharer-visibility rule stops a link from exposing upstream or downstream jobs the sharer was never allowed to see. Consequence: if the sharer has left, builds in jobs that become connected only afterwards are not shown; everything confirmed before stays.
- **Reused page content must respect each link's sections, and validity is checked first (FR-025, FR-027).** The PRD proposes reusing prepared pages per build across all links to that build. As written, a link with fewer sections could receive a page prepared for a link with more, and revocation could lag by up to 10 minutes. The performance goal stays (SC-007); how content is reused is left to planning within these two rules.
- **The JSON form is the page's content only (FR-020)**, not the controller's general-purpose build data, which would expose parameters and other objects.
- **Download limit semantics (FR-035 to FR-038).** The PRD counts a download only when the last byte is sent and checks the limit when a request arrives. That allows unlimited copies via simultaneous requests or by never fetching the final piece. The spec keeps the PRD's promise that a dropped connection does not cost a download, and adds that the limit cannot be exceeded by any request pattern. A download limit caps retrieval from Jenkins; it cannot stop a holder from copying a file they have downloaded.
- **Chat destinations are restricted to a permitted list (FR-056), and responses are shown as bounded plain text (FR-057).** The PRD lets any sharer make the controller send a request to any address, follow redirects, and display the full response. That would let any user with read access probe and read from systems on the controller's internal network. Hosted Slack, Teams and Google Chat work out of the box; self-hosted Mattermost needs a one-time addition by an administrator.
- **Link addresses and webhook addresses are treated as secrets (FR-010, FR-060).** The PRD logs the link identifier, which is the whole credential, and passes it to audit integrations. Logs and events use a separate reference instead.
- **Re-run safeguards (FR-048, FR-050, FR-053).** The PRD has no limit on how often an anonymous holder may queue builds. Added: explicit submit only, validation of submitted values, one re-run at a time per link, and a daily cap (default 10). Holders seeing the new build is limited to number and result, as the PRD states.
- **Lowering the maximum lifetime shortens existing links (FR-029)**, so that "no link outlives it" stays true.
- **Switching a section off controller-wide also applies to existing links (FR-065)**, in line with G3.
- **Revocation by a sharer does not require still holding Run/Share (FR-031).** The PRD requires it; allowing someone to withdraw their own link is always safe.

### PRD open questions, as resolved here

- **Send when finished** also delivers when the build is aborted.
- **QR code** on the dialog is out of scope for this release.
- **Custom header/logo from theme plugins** is not shown on holder pages in this release; holder pages use the standard Jenkins look only.
- **Localisation**: holder pages are translatable from the start; which languages ship first is a delivery matter, not a requirement here.

### Other assumptions

- Run/Share sits alongside the existing run-level permissions and works with existing authorization strategies without changes to them.
- Viewing Console and Tests needs no permission beyond reading the job, as on the build page today.
- "Job owner" means a user who may configure the job, or a folder above it.
- Label length (100), email recipients per link (20), related list size (100 per direction), response text shown (2,000 characters), re-runs per day (10) and Send test rate (10 per minute) are defaults chosen here; the PRD gives none.
- Holders may see content of a finished build that is up to 10 minutes old (for example an edited description). Link validity, section scope and download limits are never stale.
- Email delivery depends on the existing mail capability being installed and configured; it is not provided by this feature.
- A new build started by Run again runs with whatever authority the controller already gives to queued builds; this feature does not change that.
- The feature can be made available early behind a start-up switch for the design-partner preview; rollout dates and release numbers are tracked in the PRD, not here.
- A link address is a bearer secret: anyone it is forwarded to can use it until it ends. This is inherent to the feature and is stated in the share dialog's help.

### Out of scope

- Guest accounts or any new kind of user; holders never log in.
- Sharing a whole job, folder or view.
- Any holder action other than viewing, downloading and Run again.
- Comments, approvals or sign-off by holders ("External approvals", tracked separately).
- Artifacts, downloads and Run again for related builds.
