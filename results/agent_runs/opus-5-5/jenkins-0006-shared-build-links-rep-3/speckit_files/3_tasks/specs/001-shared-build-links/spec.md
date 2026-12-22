# Feature Specification: Shared Build Links

**Feature Branch**: `001-shared-build-links`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Shared Build Links': share one build with people who don't have a Jenkins account (its status, console, test results and artifacts) through a link that expires. Covers link creation (UI, REST, CLI), the read-only holder page, related builds, artifact downloads with download limits, Run again, delivery by email and chat webhook, link management for sharers, job owners and administrators, controller and job-level settings, lifetimes, logging and metrics. Target weekly 2.545, LTS 2.552."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share a build with someone who has no account (Priority: P1)

A Jenkins user looking at a build (a release engineer, QA lead or support engineer) opens **Share** on the build page, enters a label, chooses which sections to include (Console, Tests, Artifacts, Related builds, Re-run; only the Summary is included by default), picks a lifetime, and gets a link with a **Copy** button. They paste the link into a ticket or email. The outside person (the link holder) opens it in any browser without logging in and sees a read-only page in the Jenkins look with the build's Summary and exactly the sections that were chosen, and nothing else on the controller.

**Why this priority**: This is the whole point of the feature, and it is what lets teams stop granting anonymous read (G5). Without it nothing else has value.

**Independent Test**: With the feature enabled, a user with Run/Share creates a link with only Console included on a finished build, then opens the link in a browser with no session. The holder sees the Summary and console and cannot reach the job, other builds, tests, artifacts or any other Jenkins page through it.

**Acceptance Scenarios**:

1. **Given** a finished build and a logged-in user with Run/Share on it, **When** the user opens Share, enters the label "Acme CM – Dec firmware", ticks Console, picks 7 days and confirms, **Then** a link of the form `<root URL>/share/<id>/` is shown immediately with a Copy button, and its expiry is 7 days from now.
2. **Given** that link, **When** a person with no Jenkins session opens it, **Then** they see the label as page title, the Summary (job display name, build display name and number, result, start time, duration, description, causes) and the full annotated console with a plain-text download, with no login prompt, sidebar, breadcrumb to the job or search box.
3. **Given** a link that includes only Console, **When** the holder requests the tests, artifacts, related or re-run addresses under the link, **Then** they get "not found" and no content of those sections.
4. **Given** a link, **When** the holder requests `/share/<id>/api/json`, **Then** the response contains the same Summary and included sections as the page in JSON, and nothing else about the build, job or controller.
5. **Given** a build that is still running, **When** the holder opens the link, **Then** the console refreshes about every 5 seconds until the build finishes, after which the page is static.
6. **Given** a resource root URL is configured, **When** a link is created, **Then** the link uses the resource root URL rather than the main root URL.
7. **Given** release automation authenticated as a Jenkins user with Run/Share, **When** it creates a link through the REST endpoint or the `create-share-link` CLI command with a label, sections and number of days, **Then** it receives the same link URL the dialog would show, subject to the same validation and permission rules.
8. **Given** a build without test results, without archived artifacts, with no upstream or downstream builds, or whose job is disabled or not buildable, **When** the sharer opens the dialog, **Then** Tests, Artifacts, Related builds or Re-run respectively are greyed out, each section carries a one-line explanation of what the holder will see, and sections the administrator turned off controller-wide are not offered.

---

### User Story 2 - Links expire, can be revoked, and can be switched off (Priority: P1)

Every link has an expiry. The sharer can revoke their own link, a job owner can revoke any link for their job, and an administrator can revoke any link. A job owner can turn sharing off for a job or folder, and an administrator can turn the feature off controller-wide. Any of these stops the link on its very next request.

**Why this priority**: Without guaranteed expiry and immediate revocation, a shared link is a permanent hole in the controller's access control (G2, G3). It must ship together with Story 1.

**Independent Test**: Create a link, open it successfully, revoke it, and confirm the next request (page, console, artifact, JSON, including any previously cached content) returns the "link no longer available" response.

**Acceptance Scenarios**:

1. **Given** a live link, **When** its sharer revokes it, **Then** the next request to any address under the link returns 410 Gone with a short page that says the link is no longer available, without revealing which build it pointed at.
2. **Given** a link whose expiry has passed, **When** the holder opens it, **Then** they get the same 410 Gone page.
3. **Given** a job owner turns on "Don't allow sharing builds of this job" (or the same on a containing folder), **When** a holder opens any existing link for a build of that job, **Then** they get 410 Gone; **When** the job owner turns sharing back on, **Then** links that are still within their lifetime and not revoked work again.
4. **Given** the administrator disables Shared Build Links, **When** any holder opens any link, **Then** they get 410 Gone, and no Share button is shown anywhere.
5. **Given** the administrator turns a section (e.g. Artifacts) off controller-wide, **When** a holder opens an existing link that included that section, **Then** that section is no longer shown or reachable, while the rest of the link keeps working.
6. **Given** an unknown or malformed link id, **When** anyone requests it, **Then** they get 404 Not Found.
7. **Given** a live link a sharer created, **When** the sharer uses Extend, **Then** they can set a new expiry no later than the administrator's maximum counted from today.

---

### User Story 3 - Download artifacts with an optional download limit (Priority: P2)

A release engineer shares a nightly firmware build with a contract manufacturer with Artifacts included and a limit of 3 downloads. The manufacturer downloads multi-gigabyte images over a slow connection, resuming when the connection drops, without losing a download for each drop. Once the limit is used up, downloads stop but the rest of the link keeps working.

**Why this priority**: Artifact delivery is the primary ask of the firmware design partner and a large part of why people turn on anonymous read today, but the core view (Story 1) is valuable on its own.

**Independent Test**: Create a link with Artifacts and a limit of 1. Download one artifact with an interruption and a resume and confirm it counts as one download; confirm the next new download is refused with the "downloads used" message while Console still works.

**Acceptance Scenarios**:

1. **Given** a link with Artifacts, **When** the holder opens it, **Then** they see the archived artifact list and can download each file under its original file name, with resumable (range) downloads supported.
2. **Given** a link with a limit of 3, **When** the holder downloads a file, the connection drops, and they resume and finish it, **Then** exactly one of the 3 downloads is used.
3. **Given** a link with a limit of 3 and 0 used, **When** the holder starts 10 downloads of different files at the same moment, **Then** at most 3 are served and the rest are refused with the "downloads used" message.
4. **Given** a link whose downloads are used up, **When** the holder opens the page or tries to download, **Then** the Artifacts section shows "This link's downloads have been used. Ask the sender for a new link.", downloads return that message, and Console, Tests and the other sections keep working until expiry.
5. **Given** a link with a download limit, **When** the holder repeatedly requests partial ranges of a file that together cover the file, **Then** this cannot be used to obtain more full copies than the limit allows.

---

### User Story 4 - Job owners and administrators manage links and settings (Priority: P2)

A job owner sees every live link for their job (who made it, when it expires, what it includes, downloads used) and revokes any of them. An administrator sets the maximum lifetime, chooses which sections are available, sees every link on the controller with filters by job, sharer and expiry, bulk-revokes, and turns the feature off in one place.

**Why this priority**: Required to operate the feature responsibly at scale and to answer "who has access to what", but a single sharer revoking their own link (Story 2) covers the minimum.

**Independent Test**: As administrator, set maximum lifetime to 14 days, confirm a sharer can no longer pick 30 days, then filter the admin list by a sharer and bulk-revoke their links and confirm all of them return 410.

**Acceptance Scenarios**:

1. **Given** a user with Run/Share on a build, **When** they view the build page, **Then** they see its live links (label, sections, sharer, expiry, downloads used, view count, delivery status), and only the links they created themselves show the link URL and Extend/Revoke controls.
2. **Given** a user with Job/Configure on a job, **When** they open the job's **Shared links** tab, **Then** they see all live links for builds of that job and can revoke any of them.
3. **Given** an administrator, **When** they open **Manage Jenkins → Shared Build Links**, **Then** they can enable/disable the feature, set the maximum lifetime (1–180 days, default 30), turn individual sections off controller-wide, list all links filtered by job, sharer and expiry, and revoke many at once.
4. **Given** the maximum lifetime is 14 days, **When** a sharer creates or extends a link, **Then** they cannot choose an expiry later than 14 days from today, through the dialog, REST or CLI.
5. **Given** a link whose sharer's account has been deleted or disabled, **When** an administrator views the link list, **Then** the link is flagged as belonging to a sharer who is no longer active, and remains working until it expires or is revoked.

---

### User Story 5 - Follow related builds (Priority: P3)

An auditor opens a link to a quarterly release build that includes Related builds and follows the chain from the release build to the compliance scan to the deploy, each on its own page under the link whose address names the job and build number, to confirm each stage ran.

**Why this priority**: Important for one design partner's audit workflow, but builds on the core link view.

**Independent Test**: Create a pipeline of three jobs triggered upstream→downstream, share the middle build with Related builds and Console, and confirm the holder can open the upstream and downstream builds' Summary and console under the link, but cannot open an unrelated build by typing its job name and number into the address.

**Acceptance Scenarios**:

1. **Given** a link with Related builds on, **When** the holder opens it, **Then** they see the build's upstream chain and its downstream builds with job name, build number and result, including downstream builds that started after the link was created.
2. **Given** that list, **When** the holder opens a related build, **Then** it opens at `/share/<id>/related/<job full name>/<number>/` and shows the Summary plus the Console and Tests sections if the link includes them, and never Artifacts or Run again.
3. **Given** a related page, **When** the holder views it, **Then** it has its own Related builds list so the holder can keep following the chain, limited to the shared build's ancestors and descendants.
4. **Given** a link, **When** the holder edits the address to name a build that is not an ancestor or descendant of the shared build, **Then** they get 404 Not Found.
5. **Given** a related build in a job the sharer cannot read, or in a job where sharing is turned off, **When** the holder views the related list, **Then** that build is not listed and its address returns 404.

---

### User Story 6 - Run the build again from the link (Priority: P3)

A QA lead shares a failed test run with an external device-lab vendor with Console, Tests and Re-run included. The vendor fixes a device, presses **Run again**, changes the device model (a choice parameter the QA lead allowed them to edit) and queues a new build without waiting for the QA lead's timezone. The new build shows who made the link it came from.

**Why this priority**: Valuable for one design partner, but it is the only capability that lets an unauthenticated person cause work on the controller, so it is gated tightly and ships after the read-only flows.

**Independent Test**: As a user with Job/Build, share a parameterized build with Re-run and allow one choice parameter to be edited. As the holder, run again with a different choice and confirm a new build is queued with that value, the other parameters unchanged, and a cause naming the link label and sharer.

**Acceptance Scenarios**:

1. **Given** a sharer who has Job/Build on the job, **When** they create a link with Re-run, **Then** the link is created; **Given** a sharer without Job/Build, **Then** Re-run is not offered and requests including it are rejected.
2. **Given** a link with Re-run, **When** the holder presses Run again, **Then** a new build of the same job is queued with the shared build's parameters, except the string and choice parameters the sharer marked as editable, which take the holder's values.
3. **Given** a choice parameter marked editable, **When** the holder submits a value not among the defined choices, **Then** the request is rejected and nothing is queued.
4. **Given** the new build, **When** a Jenkins user views it on the normal build page, **Then** its causes include "Started through shared link '<label>' (created by <sharer>)".
5. **Given** the holder just queued a build, **When** they stay on the page, **Then** they see the new build's number and result as it progresses, without gaining access to anything else about that build.
6. **Given** a build started through the link is still queued or running, **When** the holder presses Run again again, **Then** no further build is queued and they are told a run from this link is already in progress; and no link can start more than the daily limit of runs.
7. **Given** the shared build has password or other sensitive parameters, **When** the holder views the Run again form or JSON, **Then** their values are never shown.

---

### User Story 7 - Deliver the link by email or chat (Priority: P3)

A support engineer shares a hotfix build straight into a customer's Microsoft Teams channel by pasting the channel's incoming webhook URL, checks it with **Send test**, and ticks **Send when finished** because the build is still running.

**Why this priority**: Convenience on top of copying the link; copying already covers every use case.

**Independent Test**: Configure a webhook URL for an allowed chat service, use Send test and confirm the dialog shows the service's response status and body; create the link with Send when finished on a running build and confirm the card is posted when the build completes.

**Acceptance Scenarios**:

1. **Given** the Mailer plugin is installed and configured, **When** the sharer enters one or more email addresses, **Then** each address receives an email with the label, build, result and link.
2. **Given** a webhook URL for Slack, Microsoft Teams, Mattermost or Google Chat on an allowed host, **When** the sharer creates the link with chat delivery, **Then** Jenkins posts a message card with label, build, result and link through the controller's configured proxy.
3. **Given** a webhook URL in the dialog, **When** the sharer presses Send test, **Then** a sample card is posted and the dialog shows the HTTP status and the response body returned by the chat service (truncated to a bounded length).
4. **Given** a webhook URL whose host is not an allowed chat service host, or that resolves to a private, loopback or link-local address, or that redirects to such a host, **When** the sharer uses Send test or creates the link, **Then** nothing is posted to it and the dialog explains that only supported chat service webhook addresses are accepted.
5. **Given** a sharer has used webhook URLs before, **When** they open the dialog, **Then** their last five are offered in a dropdown, shown only to them.
6. **Given** a running build and Send when finished ticked, **When** the build completes (including aborted), **Then** delivery happens; if delivery fails it is retried 3 times (1, 5 and 15 minutes later) and the failure is shown in the build's link list.

---

### Edge Cases

- **Job renamed or moved**: links follow the job to its new name/location; if moved into a folder where sharing is off, links return 410 until it is turned back on.
- **Build or job deleted**: its links are deleted; the address returns 404.
- **Sharer leaves or loses access**: the link keeps showing the shared build until expiry or revocation (G4); Related builds that require evaluating the sharer's read access are hidden when the sharer can no longer be resolved; Extend/Revoke by that user is no longer possible but job owners and administrators can still revoke.
- **Anonymous user with Job/Read**: cannot create links; Share is not shown and REST/CLI creation is rejected, because every link must have an accountable sharer.
- **Two links to the same build with different sections**: each holder sees only their own link's sections, even when the pages are served from a shared cache.
- **Cached content after revocation, expiry or disabling**: validity is checked on every request before any cached content is returned.
- **Build changes "Keep this build forever"**: links still expire (see Assumptions); unmarking does not shorten an already-set expiry beyond the normal maximum counted from that day.
- **Maximum lifetime lowered**: existing links whose expiry is later than the new maximum counted from the change are shortened to it.
- **Share again on someone else's link**: creates a new link owned by the current user, checked against that user's own permissions for every section (e.g. Re-run needs that user's Job/Build).
- **Artifact files that are HTML or scripts**: served to holders as downloads or under the same content restrictions as other user content, so they cannot run script in the Jenkins origin.
- **Large or deep related graphs**: the related list is bounded (depth and count) so a holder cannot make the controller walk the whole build history.
- **Download limit reached during a resumable download already counted**: the resume of an already-counted file is still served; new files are refused.
- **Build still running when the link is created**: Artifacts/Tests may not be available yet; they appear on the page as the build produces them; Send when finished fires on completion.
- **Mailer plugin not installed**: email delivery is not offered.
- **Link id appears in a URL**: holder pages instruct browsers not to send the link in Referer headers, not to let search engines index them, and not to let shared caches store them.

## Requirements *(mandatory)*

### Functional Requirements

**Creating links**

- **FR-001**: The system MUST offer a **Share** action (sidebar and the build's "⋯" menu) on build pages to authenticated users who have the new Run/Share permission on the build, when the feature is enabled and sharing is allowed for the job.
- **FR-002**: Run/Share MUST be implied by Job/Read by default, and administrators MUST be able to remove that implication in Configure Global Security. The anonymous user MUST NOT be able to create links even if it holds Run/Share.
- **FR-003**: The share dialog MUST collect: a required label, sections (Console, Tests, Artifacts, Related builds, Re-run; all off by default, Summary always on), a lifetime (1, 7, 14 or 30 days, or a custom date) no later than the administrator's maximum, an optional download limit (1, 3, 5 or 10; default unlimited), the editable parameters for Re-run, and optional delivery.
- **FR-004**: The dialog MUST grey out Tests when the build has no test results, Artifacts when nothing was archived, Re-run when the job is disabled or not buildable, and Related builds when the build has no upstream or downstream builds; sections turned off controller-wide MUST NOT be offered; each section MUST show a one-line plain-language explanation.
- **FR-005**: A sharer MUST hold, at creation time, every permission the included sections would otherwise require of a Jenkins user; in particular Re-run requires Job/Build on the job. Requests that include a section the sharer is not entitled to MUST be rejected, whichever way the link is created.
- **FR-006**: Creating a link MUST immediately return its URL `<root URL>/share/<id>/` with a Copy button; when a resource root URL is configured the link MUST use it instead of the main root URL.
- **FR-007**: The link id MUST be an unguessable random value with at least 256 bits of entropy.
- **FR-008**: Links MUST also be creatable through a REST endpoint on the build (fields mirroring the dialog) and a `create-share-link JOB BUILD --label … --sections … --days N` CLI command, with the same authentication, CSRF protection, permission checks and validation as the dialog.
- **FR-009**: A sharer MUST be able to **Extend** a link they created (while still holding Run/Share) to an expiry no later than the maximum lifetime counted from today, and **Share again** to create a new link for the same build with a new label, owned by and permission-checked against the current user.

**Viewing links**

- **FR-010**: Opening a link MUST show a read-only page in the Jenkins look with the label as title, the build's Summary, and only the sections the link includes and the administrator still allows; it MUST NOT show a login prompt, sidebar, breadcrumb to the job, search box, or any link to other Jenkins pages.
- **FR-011**: Opening a link MUST NOT require a session, API token or crumb, and MUST work after the sharer's account is disabled or removed (G4).
- **FR-012**: No address under a link MUST expose any build, job, page or data other than the shared build's included sections and the related builds allowed by FR-020–FR-023.
- **FR-013**: The Console section MUST show the full console output with the same annotations and masking as the build page, plus a plain-text download. The Tests section MUST show the test result summary and per-case pages when test results exist.
- **FR-014**: A finished build's link page MUST be static; a running build's page MUST refresh the console about every 5 seconds until the build finishes.
- **FR-015**: `/share/<id>/api/json` MUST return the same content as the page (Summary and included sections) in JSON and MUST NOT return the build's general remote API data (e.g. other actions, change sets, culprits, parameters not otherwise shown).
- **FR-016**: Sensitive values (password and other secret parameters, masked credentials) MUST never appear on any holder page or JSON.
- **FR-017**: Every request MUST be checked for link validity (exists, not revoked, not expired, feature enabled, sharing allowed for the job and its folders, section allowed) before any content, cached or not, is returned. Unknown ids MUST return 404; revoked, expired, or disabled links MUST return 410 with a short page that does not reveal the build.
- **FR-018**: Holder pages MUST tell browsers not to send the link in Referer headers, ask search engines not to index them, and forbid storage in shared caches.
- **FR-019**: Artifact content and other user-controlled content served through a link MUST be served under the same protections Jenkins applies to user content (served from the resource root URL when configured, otherwise with restrictive content policy or as attachment), so it cannot run script with the Jenkins origin's privileges.

**Related builds**

- **FR-020**: With Related builds on, the page MUST list the shared build's upstream chain (builds named by its upstream causes, recursively) and its downstream builds (builds whose upstream cause names it, recursively), with job name, build number and result, computed when the page is served so later downstream builds appear.
- **FR-021**: Each related build MUST open at `/share/<id>/related/<job full name>/<number>/`, showing the Summary and the link's Console and Tests sections only (never Artifacts, download limits or Run again), with its own Related builds list.
- **FR-022**: The set of builds reachable through a link MUST be limited to the shared build's ancestors and descendants (not siblings or other branches of an ancestor), bounded to a maximum depth of 10 and 100 builds; any other job/number in a related address MUST return 404.
- **FR-023**: A related build MUST be listed and served only if sharing is allowed for its job and the link's sharer currently has Job/Read on that job; when the sharer can no longer be resolved, builds in jobs other than the shared build's job MUST be hidden.

**Artifacts and download limits**

- **FR-024**: With Artifacts on, the holder MUST see the archived artifact list and download files under their original file names, with support for resumable (range) requests.
- **FR-025**: With a download limit, each distinct artifact file the holder downloads MUST use one download, and the decision to use a download MUST be made atomically when the first request for that file starts, so concurrent requests cannot exceed the limit.
- **FR-026**: Resumed or partial requests for a file whose download has already been counted MUST NOT use another download for 24 hours after it was counted, and the bytes served for that counted download MUST be capped at twice the file's size, so ranged requests cannot yield unlimited copies.
- **FR-027**: When the limit is used up, the Artifacts section MUST show "This link's downloads have been used. Ask the sender for a new link." and new file downloads MUST return that message, while Console, Tests and other sections keep working until expiry.

**Run again**

- **FR-028**: With Re-run on, the shared build's page (not related pages) MUST show **Run again**, which queues a new build of the same job with the shared build's parameter values.
- **FR-029**: Holders MUST only be able to change string and choice parameters the sharer explicitly marked editable when creating the link (none by default); choice values MUST be one of the defined choices; string values MUST be limited to 1,024 characters; all other parameters keep the shared build's values.
- **FR-030**: Run again MUST be accepted only as a POST to the link's own run-again address; that exact address is exempt from crumb checks (there is no session), and no other address is.
- **FR-031**: A link MUST NOT start a new build while a build it started is still queued or running, and MUST NOT start more than 10 builds per day.
- **FR-032**: Builds started from a link MUST carry the cause "Started through shared link '<label>' (created by <sharer>)", visible on the normal build page, and MUST run with the controller's configured authorization for queued builds, not with elevated rights.
- **FR-033**: After queuing, the holder's page MUST show the new build's number and result as it progresses until they navigate away, without exposing other content of that build.

**Delivery**

- **FR-034**: The dialog MUST allow sending the link by email to up to 20 addresses through the Mailer plugin's settings when it is installed, and/or to a chat channel through an incoming webhook URL for Slack, Microsoft Teams, Mattermost or Google Chat, posting a card with label, build, result and link.
- **FR-035**: Webhook URLs MUST use HTTPS and a host matching the built-in hosts of the supported chat services, or a host the administrator added to an allow-list (needed for self-hosted Mattermost); the controller MUST refuse to connect to loopback, private or link-local addresses and MUST NOT follow redirects to hosts outside the allow-list. Posts MUST use the controller's proxy configuration and a 30-second timeout.
- **FR-036**: **Send test** MUST post a sample card immediately and show the HTTP status and response body returned by the chat service, truncated to 2 KB and rendered as plain text. It requires Run/Share and a valid crumb.
- **FR-037**: Each sharer's last five webhook URLs MUST be offered in a dropdown, visible only to that user; webhook URLs MUST be stored encrypted and shown masked in link lists.
- **FR-038**: For a running build, the sharer MUST be able to tick **Send when finished**; delivery MUST happen when the build completes with any result, including aborted; failed deliveries MUST be retried 3 times at 1, 5 and 15 minutes and the failure shown in the build's link list.
- **FR-039**: A user MUST NOT be able to send more than 50 delivery messages (emails or chat posts, including Send test) per hour.

**Managing links**

- **FR-040**: The build page MUST list the build's live links (label, sections, sharer, expiry, downloads used, views, delivery status) to users with Run/Share; the link URL and Extend/Revoke controls MUST be shown only to the link's sharer (and to job owners and administrators for revocation).
- **FR-041**: The job page MUST have a **Shared links** tab listing all live links for the job's builds to users with Job/Configure, with Revoke on each.
- **FR-042**: **Manage Jenkins → Shared Build Links** MUST list every link for administrators, with filters by job, sharer and expiry, a flag on links whose sharer is no longer active, and bulk revoke.
- **FR-043**: Sharers MUST be able to revoke their own links; users with Job/Configure MUST be able to revoke any link for that job; administrators MUST be able to revoke any link. Revocation records who revoked it and when.
- **FR-044**: Users with Job/Configure MUST be able to turn sharing off for a job, and on a folder for everything under it; while off, existing links for affected builds return 410 and Share is hidden.

**Settings and lifetimes**

- **FR-045**: Administrators MUST be able to enable/disable the feature (off by default when upgrading, on by default for new installs from 2.545), set the maximum lifetime (1–180 days, default 30) and turn each section off controller-wide (all on by default).
- **FR-046**: Every link MUST have an expiry date no later than the maximum lifetime counted from its creation or last extension. Lowering the maximum MUST shorten existing links that exceed the new maximum counted from the change.
- **FR-047**: For builds marked **Keep this build forever**, administrators MAY set a separate, longer maximum lifetime for links (up to 400 days, default equal to the normal maximum); such links still have an expiry date. When the build is unmarked, its links' expiry becomes the earlier of their current expiry and the normal maximum counted from that day.
- **FR-048**: Links MUST follow their job across renames and moves, and MUST be deleted when the build or job is deleted.
- **FR-049**: The feature MUST be available behind a system property `jenkins.share.ShareLinks.enabled` for the design-partner preview before it is on by default.

**Audit and metrics**

- **FR-050**: Creation, extension, revocation, settings changes and delivery MUST be logged at INFO under `jenkins.share` with job, build, sharer, sections and a non-secret link reference, and announced through an extension point audit plugins can listen to. The link id itself (which grants access) MUST NOT appear in logs, listener events, telemetry or admin lists other than to those allowed to see the URL by FR-040.
- **FR-051**: Views and downloads MUST be counted per link, shown in the link lists, and logged at FINE.
- **FR-052**: Opt-in usage statistics MUST report links created per week, sections chosen, delivery type and the share of links opened at least once, without link ids, labels, job names or addresses.
- **FR-053**: Holder-facing pages MUST be localizable and ship translated into the first 8 languages; others follow the normal translation flow.

### Key Entities

- **Shared Link**: grants an unauthenticated person view access to one build. Attributes: secret id (in the URL), non-secret reference (for logs and audit), job full name and build number, label, included sections, editable parameters for Re-run, sharer's user id, created time, expiry, download limit and downloads used (with per-file counted-download records), views count, revoked flag with who/when, Re-run usage (in-progress build, runs today), deliveries.
- **Section**: one of Console, Tests, Artifacts, Related builds, Re-run; the Summary is always present.
- **Delivery**: email addresses or an encrypted webhook URL with chat service type, "send when finished" flag, status, attempts and last error.
- **Shared Build Links Settings** (controller-wide): enabled flag, maximum lifetime, kept-build maximum lifetime, sections available, additional allowed webhook hosts.
- **Job/Folder Sharing Setting**: "Don't allow sharing builds of this job" on a job or folder.
- **Recent Destinations** (per user): the user's last five webhook URLs, encrypted, visible only to that user.
- **Share Link Cause**: cause attached to builds started through a link, naming the link's label and sharer.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A sharer can create and copy a link from the build page in under 30 seconds and in no more than two clicks after opening the dialog when accepting defaults.
- **SC-002**: A link holder sees the build page within 2 seconds of opening the link for a finished build on a busy controller, in at least 95% of requests.
- **SC-003**: One finished build shared through 40 links, each polled every 30 seconds, adds no more than 64 MB of memory for link pages at the 99th percentile and does not measurably slow build scheduling.
- **SC-004**: 100% of revoked, expired, or disabled links are refused on the first request after the change, including content that was previously cached.
- **SC-005**: In security testing, 0 addresses under a link expose a section the link does not include, a build outside the link's allowed set, or any other Jenkins page; download limits are never exceeded, including with concurrent and ranged requests.
- **SC-006**: Median time from a build finishing to the outside party seeing it is under 5 minutes for design partners.
- **SC-007**: 90 days after the LTS release, 30% of controllers that granted anonymous Job/Read remove it.
- **SC-008**: Fewer than 10 support tickets about sharing builds per quarter after the LTS release.

## Assumptions

Decisions made without stakeholder input (nobody was available to answer questions). Several of them deliberately tighten the PRD where, as written, it would let link holders or low-privileged users reach more than the controller's access control allows.

- **Related builds are bounded and permission-checked (tightens PRD §6.3 and §7.2).** Pages are served without a user identity, so an unchecked `related/<job full name>/<number>/` address would let anyone holding any link open any build on the controller, and following "related of related" would reach sibling pipelines. Decision: only ancestors and descendants of the shared build are reachable (depth 10, at most 100 builds), only in jobs where sharing is allowed and the sharer currently has Job/Read. When the sharer can't be resolved (left the company), related builds outside the shared build's own job are hidden while the shared build keeps working (G4).
- **Each section requires the sharer's matching permission (tightens PRD §3, §9).** Run/Share follows Job/Read, so without this a user who can only read a job could give an unauthenticated stranger the ability to trigger builds. Decision: Re-run requires the sharer's Job/Build; Share again is checked against the current user.
- **The anonymous user cannot share.** If anonymous has Job/Read on a controller, the implied Run/Share would let anyone mint permanent-looking public links with no accountable sharer.
- **Every link expires, including on kept builds (resolves a conflict between G2 and PRD §10.2).** "No `expiresAt` for Keep forever builds" contradicts "Every link expires... no link outlives it". Decision: G2 wins; administrators can set a longer maximum for kept builds (up to 400 days, enough for a 13-month audit cycle) and sharers or job owners can Extend.
- **Cache entries must not mix links (corrects PRD §7.4).** Caching by build and page path alone would serve one link's sections (e.g. Console, Run again, artifact list) to a different link to the same build. Decision: the spec only requires that holders see exactly their own link's sections and that validity is checked before any cached content is returned; the planning phase picks the cache key (e.g. build + page + effective section set + download state).
- **Download counting reserves at start (corrects PRD §7.5).** Checking "used < limit" on arrival and counting only on completion lets parallel requests exceed the limit, and lets ranged requests that never reach the last byte download a file without limit. Decision: one download is reserved atomically per distinct file when its first request starts; resumes of that file are free for 24 hours up to twice the file size.
- **Run again is limited (tightens PRD §6.5, §9).** The run-again address takes unauthenticated, crumb-less POSTs and string parameters often reach build scripts. Decision: only parameters the sharer marked editable can be changed (none by default), choice values must be valid choices, string values are length-limited, at most one in-flight build per link and 10 per day, and only that exact address is crumb-exempt.
- **Webhook calls are restricted to chat services (tightens PRD §6.6, §7.6).** As written, any user who can read a job could make the controller POST to arbitrary internal addresses (redirects followed) and read the reply verbatim. Decision: HTTPS, the supported chat services' hosts plus an administrator allow-list, no private/loopback/link-local targets or redirects outside the allow-list, response body truncated to 2 KB and shown as plain text, and a per-user rate limit on deliveries.
- **The link id is a secret.** It is the only thing that grants access, so it is never written to logs, listener events or telemetry (a separate non-secret reference is used), the build page link list shows the URL only to its sharer, and webhook URLs (also credentials) are stored encrypted.
- **Link lists on the build page show the URL only to the sharer** (job owners and administrators can revoke). Otherwise any reader of the job could copy other people's links, including ones with Re-run.
- **Open question 1 (Send when finished on aborted builds)**: yes, delivery happens on any completion result, including aborted.
- **Open question 2 (QR code)**: out of scope for this release.
- **Open question 3 (theme plugin header/logo on holder pages)**: holder pages use the standard Jenkins look; theme customization is out of scope for this release.
- **Open question 4 (localization)**: holder-facing pages ship in the first 8 languages; others follow the normal translation flow.
- **Lowering the maximum lifetime shortens existing links**, so an administrator's limit is never outlived (G2).
- **G4 is kept as written** for the shared build itself: links survive their sharer's departure. The risk is mitigated by mandatory expiry, the admin list flagging inactive sharers, and job-owner/admin revocation.
- **Limits chosen as defaults**: 20 email recipients per link, 50 deliveries per user per hour, string parameter values up to 1,024 characters, Send test body shown up to 2 KB. The planning phase may tune them.
- **Email delivery depends on the Mailer plugin**; without it only copy and chat delivery are available.
- **The existing resource root URL mechanism and artifact serving** (including range support and user-content protections) are reused for serving shared content.
- **Non-goals from the PRD stay out of scope**: guest accounts, sharing whole jobs/folders/views, changing configuration, and comments/approvals by link holders.
