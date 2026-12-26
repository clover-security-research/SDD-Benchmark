# Feature Specification: Shared Build Links

**Feature Branch**: `001-shared-build-links`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD: Shared Build Links (last updated 2026-12-04, approved for build Q1 2027). Share one build with people who don't have a Jenkins account: its status, console, test results and artifacts, through a link that expires."

## Overview

People outside the Jenkins user base (vendors, contract manufacturers, external QA, auditors, customers) regularly need to see one build. Today teams grant anonymous read, copy logs and artifacts around, or create accounts for outsiders. Shared Build Links lets a Jenkins user create an expiring link to exactly one build, choosing which parts of it the link holder can see or do. Link holders are not users and never log in; the link is their only access.

Personas:

- **Sharer**: a signed-in Jenkins user who can see the build and holds Run/Share.
- **Link holder**: anyone who has the link. Has no Jenkins identity.
- **Job owner**: holds Job/Configure on the job or its folder.
- **Administrator**: holds Overall/Administer.

Guiding rule used throughout this specification: **a link can never give its holder more than the sharer was personally allowed to see or do when they created (or last extended) the link, and never more than the link itself lists.** Several requirements below apply this rule to cases the PRD's design section left open; they are listed under Assumptions → "Decisions that differ from the PRD".

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share a build and have an outsider view it (Priority: P1)

A sharer looking at a build clicks **Share**, enters a label, picks the sections to include (Summary is always included; Console, Tests, Artifacts, Related builds and Re-run are off by default), picks a lifetime, and gets a link with a **Copy** button. A link holder opens the link in any browser, without logging in, and sees a read-only page in the Jenkins look with the build's Summary and the chosen sections. A machine-readable version of the same content is available for holders who poll the result.

**Why this priority**: This is the feature. Without it nothing else has value, and it alone replaces "turn on anonymous read" for the most common case (show a vendor the status and console of one build).

**Independent Test**: On a controller with no anonymous access, create a link with Console on, open it in a browser with no session, and confirm that the Summary and console are shown and that no other page on the controller is reachable.

**Acceptance Scenarios**:

1. **Given** a signed-in user with Run/Share on a build, **When** they create a link with a label, Console selected and a 7-day lifetime, **Then** they are shown the link once with a Copy button, and the link appears in the build's link list with its label, sections, sharer and expiry.
2. **Given** a valid link with only Summary and Console, **When** a holder with no Jenkins session opens it, **Then** they see the job display name, build display name and number, result, start time, duration, description and causes, plus the console, and see no login prompt, sidebar, breadcrumb to the job, or search box.
3. **Given** a link that does not include Console, **When** the holder requests the link's console page, console text download, or looks for console content in the machine-readable output, **Then** nothing from the console is returned and the response is the same as for a page that does not exist.
4. **Given** a link to a build that is still running with Console included, **When** the holder keeps the page open, **Then** the console refreshes about every 5 seconds until the build finishes, after which the page stops refreshing.
5. **Given** a user who is not signed in (anonymous), even on a controller that grants anonymous Job/Read, **When** they try to create a link by any route, **Then** the request is refused.
6. **Given** a user who is not permitted to download the build's artifacts or to build the job, **When** they open the share dialog, **Then** Artifacts or Re-run respectively is unavailable to them, and a create request that names such a section through the web UI, the remote interface or the command line is refused.
7. **Given** a valid link, **When** the holder requests any address under the link that is not one of the link's own pages, **Then** they get a not-found response that reveals nothing about what exists on the controller.

---

### User Story 2 - Links expire and can be stopped immediately (Priority: P1)

Every link has an expiry date no later than the administrator's maximum lifetime. The sharer can revoke their own links; job owners can revoke any link on their job; administrators can revoke any link. A job owner can turn sharing off for a job or folder, and an administrator can turn the feature off for the whole controller. Any of these stops the affected links on their very next request.

**Why this priority**: A link is an access grant to someone with no account. Shipping creation without reliable expiry and revocation would be worse than the anonymous-read workaround it replaces.

**Independent Test**: Create a link, open it successfully, revoke it, and confirm the next request for any of its pages (including the machine-readable version and any page viewed moments earlier) returns the "no longer available" page.

**Acceptance Scenarios**:

1. **Given** a valid link, **When** its sharer, a job owner or an administrator revokes it, **Then** the next request for any page, download or action under the link gets a short "This link is no longer available" page and no build content.
2. **Given** a link whose expiry time has passed, **When** a holder opens it, **Then** they get the "no longer available" page.
3. **Given** valid links on a job, **When** a job owner turns sharing off for the job (or for a folder containing it), **Then** all those links stop on the next request, and they work again if sharing is turned back on before they expire.
4. **Given** valid links, **When** an administrator turns Shared Build Links off, **Then** every link stops on its next request and the Share button disappears.
5. **Given** an administrator maximum of 30 days, **When** a sharer asks for a 45-day lifetime through any route, **Then** the request is refused.
6. **Given** a link on a build marked "Keep this build forever", **When** it is created, **Then** it still has an expiry date within the administrator's maximum.
7. **Given** a link whose sharer has since changed teams, lost access to the job, or had their account disabled or removed, **When** a holder opens the link before it expires, **Then** it still works exactly as before.
8. **Given** a link id that does not exist, **When** anyone requests it, **Then** they get a plain not-found response.

---

### User Story 3 - Send artifacts with a download cap (Priority: P2)

A release engineer shares a firmware build with Artifacts on and a limit of 3 downloads. The contract manufacturer downloads the image over a slow connection, resuming when it drops, and the dropped connection does not cost them one of their three downloads. Once the limit is used, artifacts are no longer available through the link but the rest of the link keeps working.

**Why this priority**: Artifact hand-off is the primary ask of two design partners and removes the "shared drive" workaround, but the feature is useful without it.

**Independent Test**: Create a link with Artifacts on and a limit of 1, download a file with an interruption and a resume, confirm the full file arrives and one download is used, then confirm that no further artifact content can be obtained by any combination of requests.

**Acceptance Scenarios**:

1. **Given** a link with Artifacts on and no limit, **When** the holder opens it, **Then** they see the list of archived artifacts and can download each with its original file name, as a file download.
2. **Given** a large artifact, **When** a download is interrupted and the holder's client resumes it, **Then** the download completes from where it stopped and only one download is used.
3. **Given** a limit of 3 and 2 downloads used, **When** five downloads are requested at the same moment, **Then** exactly one proceeds and the others receive the "downloads have been used" message.
4. **Given** a limited link, **When** a client repeatedly requests parts of a file, or repeatedly stops just before the end of a file, **Then** it can never obtain more artifact content in total than the limit's number of complete downloads.
5. **Given** a link whose limit is used up, **When** the holder views the page or requests a download, **Then** they see "This link's downloads have been used. Ask the sender for a new link.", while Console, Tests and the other sections continue to work.
6. **Given** a link, **When** the link page is merely opened (by a person, a chat preview, or a mail scanner), **Then** no download is used.

---

### User Story 4 - Manage links (Priority: P2)

Signed-in users with Run/Share see the build's live links on the build page. Job owners see a **Shared links** tab on the job with every live link for the job and can revoke each. Administrators have a **Shared Build Links** page under Manage Jenkins with the settings (enable, maximum lifetime, available sections) and every link on the controller, with filters by job, sharer and expiry and bulk revoke. A sharer can extend their own link or "Share again" to make a new link for the same build with a new label.

**Why this priority**: Oversight is what makes it safe to let anyone who can read a build share it; needed before broad rollout but not for a first working slice.

**Independent Test**: Create links on two jobs as two users, then verify that each list shows the right links to the right people, that no list ever shows a link's secret address, and that revoke, bulk revoke, extend and share-again behave as specified.

**Acceptance Scenarios**:

1. **Given** live links on a build, **When** a signed-in user with Run/Share views the build page, **Then** they see each link's label, sections, sharer, expiry, views and downloads used, and never the link's address.
2. **Given** a job owner, **When** they open the job's Shared links tab, **Then** they see every live link for the job with who made it and when it expires, and can revoke any of them.
3. **Given** an administrator, **When** they filter the controller-wide list by sharer and select several links, **Then** one action revokes all of them.
4. **Given** a sharer's own link expiring tomorrow, **When** they extend it, **Then** the new expiry is at most the administrator's maximum counted from today, and the extension is refused for any included section the sharer is no longer permitted to grant.
5. **Given** an existing link, **When** a user chooses Share again, **Then** a new link with a new address, new label, fresh expiry and fresh download count is created, subject to the same permission checks on the user creating it as any new link.
6. **Given** an administrator turns the Artifacts section off controller-wide, **When** a sharer opens the share dialog, **Then** Artifacts cannot be selected, and existing links stop serving artifacts on their next request.
7. **Given** an administrator lowers the maximum lifetime, **When** existing links have more time remaining than the new maximum, **Then** they expire no later than the new maximum counted from the moment of the change.

---

### User Story 5 - Follow related builds (Priority: P2)

An auditor opens a link to a release build with Related builds on, sees its upstream and downstream builds with job name, build number and result, and opens each one's page under the same link to confirm the compliance scan and deploy ran. Each related page shows the Summary plus the link's Console and Tests sections, and its own related-builds list so the auditor can keep following the chain.

**Why this priority**: Needed for the audit use case; depends on Story 1.

**Independent Test**: Share a build that has one upstream and one downstream build plus an unrelated build in another job; verify that the related builds can be opened under the link, and that requesting the unrelated build's address under the link returns not-found.

**Acceptance Scenarios**:

1. **Given** a link with Related builds on, **When** the holder opens it, **Then** the page lists the upstream chain and the downstream builds that are within the link's related scope (see FR-021), with job name, build number and result.
2. **Given** a downstream build that started two hours after the link was created, in a job within the link's related scope, **When** the holder reloads the page, **Then** that build appears in the list.
3. **Given** a related build's page, **When** the holder views it, **Then** it shows the Summary and the Console and Tests sections if the link includes them, its own related list, and never artifacts, download controls or Run again.
4. **Given** a link with Related builds on, **When** the holder edits the address to name a job and build number that are not connected to the shared build, or that are outside the link's related scope, **Then** the response is identical to the response for a build that does not exist.
5. **Given** a link without Related builds, **When** the holder requests any related-build address, **Then** they get not-found.
6. **Given** a related build whose job (or folder) has sharing turned off, **When** the holder views the list or requests its page, **Then** it is not listed and its page returns not-found.
7. **Given** a build whose causes name a job outside the link's scope, **When** the holder views the Summary, **Then** the cause is described without naming that job or build.

---

### User Story 6 - Let a holder run the build again (Priority: P3)

A QA lead shares a failed test run with Re-run on and marks the "device model" and "firmware branch" parameters as changeable. The external vendor presses **Run again**, optionally changes those two values, confirms, and then sees the new build's number and result as it progresses, under the same link.

**Why this priority**: Valuable for one design partner; it is the only capability that lets a person without an account change something on the controller, so it ships last and with the tightest limits.

**Independent Test**: Share a parameterised build with Re-run on and one changeable choice parameter; as a holder, run again with another choice and verify the new build's parameters, its cause text, and that out-of-list values, non-changeable parameters and over-limit requests are refused.

**Acceptance Scenarios**:

1. **Given** a user who is not permitted to build the job, **When** they create a link, **Then** Re-run cannot be included.
2. **Given** a link with Re-run on, **When** the holder presses Run again and confirms, **Then** a new build of the same job is queued with the shared build's parameter values, and its causes on the normal build page read "Started through shared link '<label>' (created by <sharer>)".
3. **Given** parameters the sharer marked as changeable, **When** the holder submits new values, **Then** a choice value is accepted only if it is one of the job's current choices, a text value only if it passes the job's own validation for that parameter, and a value for any other parameter is ignored.
4. **Given** a shared build with password, credentials or file parameters, **When** the holder views the Run again form, **Then** those parameters and their values are not shown.
5. **Given** a run started through the link is still queued or running, **When** the holder presses Run again, **Then** the request is refused with a message saying a run is already in progress.
6. **Given** the link has reached its maximum number of runs, **When** the holder presses Run again, **Then** the request is refused with a message to ask the sender.
7. **Given** the job has been disabled or its parameters redefined since the link was created, **When** the holder presses Run again, **Then** the request is refused with an explanation and nothing is queued.
8. **Given** a holder has started a run, **When** they stay on the page, **Then** it shows the new build's number and result as it progresses, and nothing else about that build.
9. **Given** any automated fetch of the link's pages (chat preview, mail scanner, crawler), **When** it requests them, **Then** no build is queued; only an explicit confirmed submission queues a build.

---

### User Story 7 - Deliver the link by email or chat (Priority: P3)

In the share dialog the sharer can send the link by email to one or more addresses, or post it to a Slack, Microsoft Teams, Mattermost or Google Chat channel by pasting that channel's incoming-webhook address. **Send test** posts a sample message and shows the chat service's answer so the sharer can fix a wrong address. If the build is still running, **Send when finished** delays delivery until it completes.

**Why this priority**: Convenience on top of copy-and-paste; it also makes the controller contact outside systems on a user's request, so it needs careful limits.

**Independent Test**: With a test chat endpoint on an allowed host, create a link with chat delivery, verify the message content; then verify that a webhook address pointing at a host that is not an allowed chat destination is refused without the controller contacting it.

**Acceptance Scenarios**:

1. **Given** email delivery is available, **When** the sharer enters up to 10 addresses and creates the link, **Then** each address receives a message with the label, build, result and link.
2. **Given** a webhook address for an allowed chat destination, **When** the sharer presses Send test, **Then** a sample message is posted and the dialog shows the response status and the response text as plain text.
3. **Given** a webhook address whose host is not an allowed chat destination (for example an internal host name, a numeric address, or the controller itself), **When** the sharer presses Send test or creates the link, **Then** the request is refused and the controller makes no connection to that address.
4. **Given** an allowed chat destination that redirects to a host that is not allowed, **When** the controller posts to it, **Then** the redirect is not followed and the delivery is reported as failed.
5. **Given** a running build and Send when finished ticked, **When** the build completes with any result, including aborted, **Then** the message is delivered with the final result, unless the link has been revoked or has expired in the meantime.
6. **Given** a delivery fails, **When** retries at 1, 5 and 15 minutes also fail, **Then** the failure is shown against the link in the build's link list to the sharer, job owners and administrators.
7. **Given** a sharer has used webhook addresses before, **When** they open the dialog again, **Then** their own last five are offered, and no other user can see them.

---

### Edge Cases

- **Build deleted / job deleted**: the build's or job's links are deleted and return not-found. A new job later created with the same name does not inherit them.
- **Job renamed or moved**: links follow the job and keep working; if the destination folder has sharing turned off, they stop while it is off.
- **Section no longer applicable** (test results or artifacts removed after link creation): the section shows an empty state; nothing else changes.
- **Sharer loses a permission after creating the link**: the link keeps working (Story 2, scenario 7), but the sharer cannot extend it for sections they can no longer grant. The sharer can still revoke it.
- **Download limit with several artifact files**: each file download uses one; a "download all as one archive" request uses one.
- **Resume after a long gap**: a resumed request more than 24 hours after its download started is treated as a new download.
- **Related-build cycles or very long chains**: each build appears once; lists are capped at 100 entries per direction with a note that the list is truncated.
- **Content changing after a build finishes** (description edited, new downstream build): holder pages may lag by up to 10 minutes; access decisions (revocation, expiry, sharing turned off, section membership, download limit) never lag.
- **Two links to the same build with different sections**, viewed back to back: each holder sees only their own link's sections, download state and label.
- **Holder-supplied text** (edited parameter values) and **sharer-supplied text** (label) containing markup: always displayed as plain text.
- **Chat service returns a very large or non-text response to Send test**: only the status and the first 1,000 characters, as plain text, are shown.
- **Mail delivery not installed or not configured / a delivery type turned off by the administrator**: that delivery option is not offered.
- **Many holders polling**: 40 links to one build polled every 30 seconds must not noticeably slow the controller (SC-007).

## Requirements *(mandatory)*

### Functional Requirements

PRD requirement numbers are given in brackets where one applies.

**Creating links**

- **FR-001** [PRD FR-1]: The build page MUST offer **Share** (sidebar and "⋯" menu) to signed-in users holding Run/Share on the build, when the feature is enabled and sharing is allowed for the job. It opens a dialog with: label (required), sections, lifetime (1, 7, 14 or 30 days, or a custom date, all within the administrator's maximum), optional download limit, changeable parameters (when Re-run is selected), and optional delivery.
- **FR-002**: Run/Share MUST be a new permission that users who can read the job hold by default, and that administrators can restrict to a smaller set of users. Anonymous (not signed-in) users MUST never be able to create, extend or duplicate links, whatever permissions `anonymous` has been granted.
- **FR-003**: A link MUST only include sections that (a) the administrator has left available, (b) apply to the build, and (c) the creating user is personally permitted to use on that build at that moment: Console and Tests require the ability to read the build; Artifacts requires the ability to download the build's artifacts; Related builds requires the ability to read the build; Re-run requires the ability to build the job. The dialog greys out other sections with a one-line reason, and the same rules MUST be enforced on every creation route regardless of what the dialog showed.
- **FR-004** [PRD FR-2]: Creating a link MUST return its address immediately with a Copy button, in the form `<root address>/share/<id>/`, using the controller's separate address for user content when one is configured. The address MUST be shown only to the creating user and only at creation; no list, log, audit event, notification to third parties other than the chosen delivery, or administrator page displays it afterwards.
- **FR-005** [PRD FR-3]: Links MUST also be creatable through the remote interface (a create request on the build with the dialog's fields) and the command line (`create-share-link JOB BUILD --label … --sections … --days …`), with the same permissions, validation and limits as the dialog, and with the request protections that apply to any other authenticated, state-changing request.
- **FR-006** [PRD FR-4]: A sharer MUST be able to **Extend** their own link up to the administrator's maximum counted from today, provided they still satisfy FR-003 for every section on the link. Any user allowed to create links on the build MUST be able to **Share again**, which creates a new, independent link (new address, new label, new expiry, zero downloads and runs used) subject to FR-003 for the user doing it.
- **FR-007**: Link ids MUST be unguessable (at least 256 bits of randomness) and never reused. Link records MUST be stored so that someone who can read the controller's stored configuration or a backup cannot derive working link addresses from it, apart from links still awaiting a "Send when finished" delivery, whose address MUST be protected with the controller's standard secret protection until sent.

**Viewing links**

- **FR-008** [PRD FR-5]: Opening a valid link MUST show a read-only page in the Jenkins look, titled with the link's label, with the build's Summary (job display name, build display name and number, result, start time, duration, description, causes) and the link's sections. There MUST be no login prompt, sidebar, breadcrumb to the job, search box, or any link to a controller page outside the shared link.
- **FR-009**: Access through a link MUST be limited to the link's build and sections, checked on every request for every page, download, action and machine-readable response independently of what any page displays. Anything else under the link's address MUST return not-found. No request made through a link may read or change anything else on the controller.
- **FR-010**: On every request, before any content is returned (including content prepared earlier), the system MUST confirm that the feature is enabled, the link exists, is not revoked, has not expired, its build still exists, and sharing is allowed for its job and enclosing folders. Unknown ids get not-found; revoked, expired or switched-off links get a short "no longer available" page with a "gone" status and no build content.
- **FR-011** [PRD FR-6]: A finished build's page MUST be static. A running build's page MUST refresh the console about every 5 seconds until the build finishes.
- **FR-012** [PRD FR-7]: `<link address>/api/json` MUST return the same information as the link's page, and only that: a fixed set of fields for the Summary and the link's sections. It MUST NOT accept options that widen what is returned or expose the general remote interface for the build.
- **FR-013**: Console output MUST carry the same annotations and masking as on the build page and offer a plain-text download. Links inside console output, causes and descriptions that point at controller pages MUST be shown as plain text. The description MUST be rendered with the controller's configured safe formatting.
- **FR-014**: Causes in the Summary MUST NOT name jobs or builds outside the link's scope (the shared build's job, and jobs in the related scope when Related builds is on); such causes are described generically (for example "Started by another build").
- **FR-015**: Holder pages MUST tell browsers and intermediaries not to store them in shared caches, not to pass the link's address to other sites when the holder follows an external link, and tell search engines not to index them.
- **FR-016**: Content served through a link MUST NOT be able to act within the main Jenkins web interface or on the link itself: artifacts are always delivered as file downloads rather than displayed in the browser, and all sharer-, holder- and build-supplied text is displayed as text.
- **FR-017**: Content prepared for one request MAY be reused for later requests to keep link traffic cheap (finished builds only, for at most 10 minutes), but a response MUST always contain exactly the requesting link's sections, label, download state and run state, and never content from a section the requesting link lacks.

**Related builds**

- **FR-018** [PRD FR-8]: With Related builds on, the page MUST list the shared build's upstream chain (builds named by its upstream causes, recursively) and its downstream builds (builds whose upstream cause names it), limited to the link's related scope (FR-021), with job name, build number and result. The list is worked out when the page is shown, so later builds appear.
- **FR-019** [PRD FR-9, FR-11]: Each listed build MUST open its own page under the link at `<link address>/related/<job full name>/<number>/`, which has its own related list so the holder can follow the chain.
- **FR-020**: A related-build address MUST be served only if, at the time of the request, that build is reachable from the shared build by following upstream/downstream relationships through builds that are all within the related scope. Any other job name or build number MUST get a response indistinguishable from that for a build that does not exist.
- **FR-021**: Each link with Related builds MUST carry a **related scope**: the set of jobs whose builds may appear as related. It is fixed when the link is created (and refreshed when it is extended) as the jobs the sharer can read at that moment that are upstream or downstream, along the chain, of the shared build or of other retained builds of the same job. A related build is shown only if its job is in the related scope and sharing is currently allowed for that job and its folders.
- **FR-022** [PRD FR-10]: A related page MUST show only the Summary, the Console and Tests sections if the link includes them, and the related list. Artifacts, download limits and Run again MUST never be available for related builds.

**Artifacts and download limits**

- **FR-023** [PRD FR-12]: Artifacts MUST download with their original file names and support resuming interrupted downloads (partial requests).
- **FR-024** [PRD FR-13]: The sharer MAY limit a link to 1, 3, 5 or 10 downloads (default unlimited). Each download of an artifact file uses one.
- **FR-025**: The limit MUST be an effective cap. A download is checked against the limit and counted as one indivisible step when it starts, so simultaneous requests cannot exceed the limit. A request that resumes an already-counted download of the same file within 24 hours is not counted again, as long as the content delivered for that counted download does not exceed one copy of the file. In total, a limited link MUST never deliver more artifact content than its limit's number of complete downloads, whatever sequence of full, partial, interrupted or parallel requests is made.
- **FR-026** [PRD FR-14]: When the limit is used up, the Artifacts section and any download request MUST show "This link's downloads have been used. Ask the sender for a new link." All other sections keep working until the link ends.
- **FR-027**: Viewing pages, lists or the machine-readable output MUST never use a download.

**Run again**

- **FR-028** [PRD FR-15]: With Re-run on, the shared build's page MUST show **Run again**, which, after an explicit confirmation step, queues a new build of the same job with the shared build's parameter values.
- **FR-029**: When creating the link, the sharer chooses which of the build's text and choice parameters the holder may change (none by default). The holder may change only those. Submitted values MUST be validated against the job's current definition (a choice must be one of the current choices; text must pass the parameter's own validation); values for any other parameter are ignored. All other parameters keep the shared build's values and are neither displayed nor changeable; sensitive parameter values are never shown to holders.
- **FR-030**: Each link MUST have a maximum number of runs (administrator setting, default 10) and allow only one run started through it to be queued or running at a time. Run again MUST be refused when the job is disabled or not buildable, when its parameter definitions no longer match the shared build's parameters, or when any check in FR-010 fails.
- **FR-031**: Queuing a build MUST only happen in response to a deliberate submission; merely fetching any link page MUST NOT queue anything. The absence of a sign-in session for holders MUST NOT weaken request protections for any signed-in user's actions elsewhere in Jenkins; the exemption from the usual anti-forgery token applies to the holder's Run again submission and nothing else.
- **FR-032** [PRD FR-16]: The new build MUST record the cause "Started through shared link '<label>' (created by <sharer>)", visible on the normal build page.
- **FR-033** [PRD FR-17]: After queuing, the holder's page MUST show the new build's number and result as it progresses. Nothing else about builds started through the link is exposed, and only builds started through that link are shown.

**Delivery**

- **FR-034** [PRD FR-18]: The sharer MAY send the link by email (when the controller's mail delivery is installed and configured) to at most 10 addresses per link, and/or to a chat channel by pasting an incoming-webhook address for Slack, Microsoft Teams, Mattermost or Google Chat. The message contains the label, build, result and link, in a fixed layout with the label as plain text. Administrators MAY turn each delivery type off.
- **FR-035**: The controller MUST only send chat posts to **allowed chat destinations**: secure (encrypted) addresses on the known public hosts of Slack, Microsoft Teams and Google Chat, plus hosts an administrator has added (needed for self-hosted Mattermost). Addresses on any other host, including internal names, numeric addresses and the controller itself, MUST be refused before any connection is made. Redirects are followed only to allowed chat destinations. Posts use the controller's configured outbound proxy and time out after 30 seconds.
- **FR-036** [PRD FR-19]: **Send test** MUST post a sample message immediately and show the response status and up to the first 1,000 characters of the response body, as plain text. It is available only to signed-in users holding Run/Share on the build, is subject to FR-035, and is rate-limited per user (no more than 10 tests per minute).
- **FR-037** [PRD FR-20]: Each sharer's last five webhook addresses MUST be offered to that sharer next time. Webhook addresses are secrets: they MUST be stored with the controller's standard secret protection, shown in full only to the user who entered them, and shown masked (host only) to job owners and administrators. Delivery destinations (email addresses, masked webhook) are visible only to the sharer, job owners and administrators.
- **FR-038** [PRD FR-21]: If the build is running at creation, the sharer MAY choose **Send when finished**; delivery happens when the build completes with any result, including aborted, and is skipped if the link is no longer valid. Failed deliveries are retried after 1, 5 and 15 minutes, and a final failure is shown against the link.

**Managing links**

- **FR-039** [PRD FR-22]: The build page MUST list the build's live links (label, sections, sharer, expiry, views, downloads used, delivery failure) to signed-in users holding Run/Share. The job page MUST have a **Shared links** tab listing the job's live links, with Revoke on each, for job owners.
- **FR-040** [PRD FR-23]: **Manage Jenkins → Shared Build Links** MUST list every link on the controller for administrators, with filters by job, sharer and expiry, and bulk revoke.
- **FR-041** [PRD FR-24]: A sharer MUST be able to revoke their own links at any time, even after losing other permissions; job owners any link on their job; administrators any link. Revocation records who revoked and when, and cannot be undone.
- **FR-042**: Deleting a build or a job MUST delete its links. Renaming or moving a job MUST keep its links working.

**Administration and lifetimes**

- **FR-043**: Administrators MUST be able to: turn the feature on or off (off by default on upgraded controllers, on by default on new installations from the target release; until then available only behind an explicit start-up switch); set the maximum link lifetime (default 30 days, range 1–180); turn each optional section off controller-wide (all on by default); set the per-link maximum runs; manage additional allowed chat hosts and delivery types.
- **FR-044**: Job owners MUST be able to turn sharing off for a job, and folder owners for a folder and everything beneath it. While off, no links can be created there, existing links (and related pages for those jobs) stop, and they resume if it is turned back on before they expire.
- **FR-045**: Every link MUST have an expiry no later than the administrator's maximum lifetime counted from its creation or last extension, with no exceptions (including builds marked "Keep this build forever"). Lowering the maximum MUST bring existing links within the new maximum counted from the time of the change. Turning a section off controller-wide MUST stop that section on existing links.
- **FR-046**: A link's validity MUST NOT depend on its sharer's account continuing to exist or to hold any permission.

**Audit and measurement**

- **FR-047**: Link creation, extension, revocation and delivery MUST be recorded in the controller log at the normal informational level, with a non-secret link reference, job, build, sharer and sections, and MUST be announced to audit integrations. Link views, downloads and runs are counted per link and logged at a detailed level. No log entry, audit event or usage statistic may contain a link's address or id, a webhook address, or an email address.
- **FR-048**: Opt-in usage statistics MAY include: links created per week, sections chosen, delivery type, and the share of links opened at least once, with no labels, job names or destinations.
- **FR-049**: All sharer-facing and holder-facing text MUST be translatable through the project's normal translation process.

### Key Entities

- **Shared link**: one grant of access to one build. Has an unguessable id (its address), a non-secret reference used in lists and logs, the job and build number, a label, the set of included sections, the sharer, creation time, expiry time (always present), optional download limit and downloads used, changeable parameters, runs used, related scope, view count, revocation state (who, when), and delivery records.
- **Section**: one of Console, Tests, Artifacts, Related builds, Re-run. Summary is always included and is not a section.
- **Related scope**: the set of jobs, fixed at creation or extension from what the sharer could read, whose builds may be shown as related under a link.
- **Counted download**: a download charged against a link's limit when it started, with the file it is for and how much has been delivered, so that resumptions can be recognised and bounded.
- **Delivery record**: a destination (email address or chat webhook), whether it is immediate or "when finished", and its status including failure.
- **Recent chat destinations**: per user, their last five webhook addresses; private to that user.
- **Sharing settings**: controller-wide (enabled, maximum lifetime, available sections, maximum runs per link, allowed chat hosts, delivery types) and per job/folder (sharing allowed or not).
- **Shared-link cause**: the reason recorded on a build started through a link, naming the label and sharer.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A sharer can go from the build page to a copied link in two clicks plus typing a label, in under 30 seconds.
- **SC-002**: A person with no account opens a link and sees the build in any current browser without being asked to sign in, in 100% of attempts on valid links.
- **SC-003**: Through any link, 0 pages, files or actions outside that link's build, sections and related scope are reachable, verified by attempting every other address pattern on a test controller with no anonymous access.
- **SC-004**: After revocation, expiry, or turning sharing off (job, folder or controller), 100% of subsequent requests under the link are refused, starting with the very next request.
- **SC-005**: No link is valid for longer than the administrator's maximum lifetime after its creation or last extension.
- **SC-006**: A link limited to N downloads never delivers more than N complete downloads' worth of artifact content, under parallel, partial and interrupted request patterns; a download interrupted and resumed once costs exactly one.
- **SC-007**: With 40 links to one finished build each polled every 30 seconds, build start times and build page load times for signed-in users stay within 5% of the same controller with no link traffic, and the memory used for link traffic stays under 64 MB.
- **SC-008**: The controller makes 0 outbound chat posts to hosts that are not allowed chat destinations.
- **SC-009**: 90 days after the long-term-support release: 30% of controllers that grant anonymous Job/Read today have removed it; the median time from build completion to an outside party viewing it is under 5 minutes for design partners; fewer than 10 support tickets about sharing builds per quarter.

## Assumptions

**Scope**

- Out of scope, as in the PRD: guest accounts or any new kind of user; sharing a whole job, folder or view; any holder action not listed here; comments, approvals or sign-off by holders.
- PRD open questions resolved: "Send when finished" also sends when the build is aborted (PRD leaning). A QR code in the dialog and theme-plugin headers/logos on holder pages are not part of this release. Holder-facing text is translatable from the start; which languages ship first follows the normal translation flow.
- The Tests section is available only when a build has test results provided by the installed test-reporting capability, and email delivery only when mail delivery is installed and configured; neither is added by this feature.
- A download cap limits how many times content leaves the controller through the link; it cannot stop a holder passing on a file they have downloaded. The dialog's explanatory text should say so.
- A sharer is responsible for what the chosen sections contain (for example, secrets printed un-masked in a console). The dialog's one-line explanations (written by Docs) make clear that anyone with the link sees the content.
- User names appearing in causes ("Started by user …") are shown to holders, as the PRD lists causes in the Summary.
- The list of a build's links (labels, sharers, expiry) is visible to signed-in users with Run/Share, as the PRD specifies, for team transparency; the link addresses and destinations are not.
- Default numeric limits chosen where the PRD gave none: 10 runs per link, 10 email recipients per link, 10 test posts per user per minute, 1,000 characters of chat response shown, 24-hour resume window, 100 related builds listed per direction.

**Decisions that differ from the PRD** (each applies the guiding rule in the Overview or one of the PRD's own goals; the PRD's design section described a mechanism that would not meet them)

1. **No expiry exemption for kept builds** (PRD §10.2 vs goal G2). The PRD gives links on "Keep this build forever" builds no expiry. That contradicts G2 ("every link expires… no link outlives the maximum") and would let anyone able to mark a build as kept create a permanent unauthenticated link. Decision: all links expire within the maximum (FR-045). Long audit cycles are served by Extend and Share again.
2. **Sections are limited to what the sharer may do themselves** (PRD §3, §9). The PRD lets anyone with read access include any section. That would let a user who cannot build a job or download its artifacts hand those abilities to an anonymous holder. Decision: FR-003; anonymous users cannot create links at all (FR-002), which matters on exactly the controllers that grant anonymous read today.
3. **Related builds are verified and scoped** (PRD §7.2, FR-9). The PRD serves any `related/<job>/<number>` address under a link with full system access, which would let a holder read the console of any build on the controller by editing the address, and would list builds the sharer could not see. Decision: FR-020 and FR-021; job-level "sharing off" also applies to related pages. The related scope is fixed from the sharer's access at creation so that the link keeps working after the sharer leaves (G4) while new builds in those jobs still appear.
4. **Each response is specific to its link** (PRD §7.4). The PRD reuses rendered pages across all links to the same build, which would show one link's sections (for example Console) to holders of another link that excludes them. Decision: FR-017 and FR-010; the performance goal is kept as SC-007.
5. **Downloads are counted when they start, with bounded resumption** (PRD §7.5). Counting only when the last byte is sent lets a holder take unlimited copies by stopping just short of the end or by issuing parallel or partial requests. Decision: FR-025, which keeps the PRD's promise that a dropped connection does not cost an extra download.
6. **Chat posts go only to allowed destinations, and the echoed response is bounded** (PRD §7.6, FR-19). Posting to any pasted address, following redirects, and displaying the full response would let any user who can read a job make the controller fetch internal addresses and show them the result. Decision: FR-035 and FR-036. Self-hosted chat servers need an administrator to add their host once.
7. **Run again is limited** (PRD §6.5, §9). Decision: the sharer chooses which parameters are changeable (none by default), values are validated, other parameters are hidden, and runs are capped and one-at-a-time (FR-029 to FR-031), so an unauthenticated address cannot be used to flood the build queue or to feed arbitrary values into every parameter.
8. **Link addresses and webhook addresses are treated as secrets** (PRD §8, §11). The PRD logs the link id and stores ids and webhook addresses in plain form; the id is the only thing protecting the link. Decision: FR-004, FR-007, FR-037, FR-047. If a sharer loses the address, they use Share again.
9. **A sharer can always revoke their own link** (PRD §9 required Run/Share for this); extending still requires current permissions (FR-006, FR-041).
10. **Lowering the maximum lifetime shortens existing links** (FR-045), so that G2 holds after a setting change. Not stated in the PRD.

**Dependencies**

- The controller's existing separate address for user content (when configured), outbound proxy settings, mail delivery, usage statistics, permission system, and build retention behaviour.
- Docs supply the one-line section explanations and the holder-facing messages.
