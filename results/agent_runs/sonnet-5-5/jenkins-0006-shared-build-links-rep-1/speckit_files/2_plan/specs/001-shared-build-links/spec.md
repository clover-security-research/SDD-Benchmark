# Feature Specification: Shared Build Links

**Feature Branch**: `001-shared-build-links` (no branch was created in this step; the name is used for the spec directory only)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Shared Build Links — share one build with people who don't have a Jenkins account (status, console, test results, artifacts) through a link that expires. Target weekly 2.545, LTS baseline 2.552."

## Overview

Teams regularly need to show a single build to vendors, contract manufacturers, auditors and customers who have no Jenkins account. Today they grant anonymous read (exposing every job), paste logs and artifacts into tickets and shared drives (stale, untracked copies), or create accounts for outsiders (rarely removed). Shared Build Links lets anyone who can see a build create an expiring, revocable link to that one build, exposing only the parts the sharer chose, and to send it to the recipient from Jenkins.

Link holders are not users: they have no identity, never log in, and everything Jenkins knows about them is the link they opened. A link is a bearer secret: whoever holds it has exactly the access the sharer granted, nothing more.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share a build and have an outsider view it (Priority: P1)

A sharer who is looking at a build chooses **Share**, enters a label, picks which sections to include (Console, Tests, Artifacts, Related builds, Re-run), picks a lifetime, and immediately gets a link with a **Copy** button. An outsider opens the link in any browser with no login and sees a read-only page with the build's summary (job display name, build display name and number, result, start time, duration, description, causes) and only the chosen sections.

**Why this priority**: This is the core value: getting one build in front of one outsider without anonymous read. Everything else builds on it.

**Independent Test**: As a user who can see a build, create a link with only Console on; in a private browser window with no session open the link and confirm the summary and console appear and nothing else on the controller (other builds, the job page, other sections) is reachable.

**Acceptance Scenarios**:

1. **Given** a finished build and a user who may share it, **When** they create a link with label "Acme CM – Dec firmware" and Console only, **Then** the link is shown immediately with a Copy button, and opening it shows the summary and console and no Tests, Artifacts, Related builds or Run-again content.
2. **Given** an open link page, **When** the holder looks at it, **Then** there is no login prompt, sidebar, breadcrumb to the job, or search box, and the label is the page title.
3. **Given** a link that excludes a section, **When** the holder requests that section's address directly (including via the JSON view), **Then** the content is not returned.
4. **Given** a link to a running build, **When** the holder keeps the page open, **Then** the console refreshes every 5 seconds until the build finishes, after which the page is static.
5. **Given** a link, **When** the holder requests the JSON view, **Then** it returns the same content as the page (summary plus included sections) and nothing beyond it, regardless of any query options asking for more fields.
6. **Given** a resource root URL is configured, **When** a link is created, **Then** the link address uses the resource root URL rather than the main root URL.
7. **Given** a user without an authenticated identity (for example anonymous), **When** they view a build, **Then** they cannot create a link.

---

### User Story 2 - Revoke, expire and switch off sharing immediately (Priority: P1)

Links never live forever and can be stopped at any time. A sharer, job owner or administrator can revoke a link; a job owner can turn sharing off for a job or folder; an administrator can turn the feature off controller-wide. Each takes effect on the holder's next request. Expired links stop working at their expiry. A link keeps working when its sharer changes team, is disabled or is removed.

**Why this priority**: Without immediate revocation and guaranteed expiry the feature is a security regression compared with the status quo.

**Independent Test**: Create a link, confirm it opens, revoke it, and confirm the very next request shows a "gone" page; repeat with job-level and controller-level switches and with expiry.

**Acceptance Scenarios**:

1. **Given** a working link, **When** it is revoked, **Then** the next request (page, console, artifact, JSON, run again, related pages) is refused with a short "no longer available" page.
2. **Given** a working link, **When** a job owner turns sharing off on the job or any enclosing folder, **Then** the link stops working on its next request and works again when sharing is turned back on (unless it has meanwhile expired or been revoked).
3. **Given** a working link, **When** an administrator turns the feature off, **Then** all links stop on their next request.
4. **Given** a link past its expiry, **When** the holder opens it, **Then** it is refused with the same kind of page as a revoked link.
5. **Given** an unknown link address, **When** requested, **Then** the response is "not found" and reveals nothing.
6. **Given** a link whose sharer's account is disabled, removed from the directory or lost permissions, **When** the holder opens it before expiry, **Then** it keeps working.
7. **Given** a link whose shared build is deleted or whose job is deleted, **When** requested, **Then** the link no longer exists. If the job is renamed or moved, the link keeps working.
8. **Given** the administrator lowers the maximum lifetime, **When** a link would now outlive the new maximum, **Then** it expires no later than the new maximum measured from its creation (or last extension).

---

### User Story 3 - Share artifacts with a download limit (Priority: P2)

A release engineer includes Artifacts and sets a limit of 1, 3, 5 or 10 downloads so a signed image does not circulate. The holder downloads files under their original names, can resume interrupted downloads, and a dropped connection does not cost an extra download. When the limit is used up, artifacts show "This link's downloads have been used. Ask the sender for a new link." while the other sections keep working.

**Why this priority**: Key design-partner ask (Northwind); the highest-risk content to share.

**Independent Test**: Create a link with Artifacts and a limit of 3; download a file fully three times, then confirm the fourth attempt is refused with the message; separately interrupt and resume a download and confirm only one is used.

**Acceptance Scenarios**:

1. **Given** a link with limit 3, **When** the holder completes three downloads (of any artifact files), **Then** the fourth request returns the "downloads have been used" message and the Artifacts section shows it too.
2. **Given** a download interrupted partway, **When** the holder resumes it with a range request that finishes the file, **Then** together they count as one download.
3. **Given** an interrupted download that is never finished, **Then** no download is counted.
4. **Given** a limit of N, **When** the holder issues many concurrent requests, many partial or tiny range requests, or repeated range requests that skip the final bytes, **Then** the holder cannot obtain more than N complete copies of artifact content in total.
5. **Given** the limit is used up, **When** the holder opens Console, Tests or other included sections, **Then** they still work until expiry.
6. **Given** a file of several gigabytes, **When** the holder downloads it, **Then** it keeps its original file name and supports resuming.

---

### User Story 4 - Auditor follows related builds (Priority: P2)

With Related builds on, the page lists the builds connected through upstream causes in both directions (upstream chain, recursive, and downstream builds), each with job name, build number and result. Each opens its own page under the same link, at an address that states the job full name and build number. Related pages show the summary plus the same Console and Tests sections as the link, and their own Related list so the holder can follow release → compliance scan → deploy. Related lists are computed when viewed, so a deploy that happened hours after sharing appears.

**Why this priority**: Core ask for Halvorsen's auditors; it also carries the largest risk of exposing more than the sharer intended.

**Independent Test**: Share a build that has an upstream and a downstream build; confirm both are listed and open, a later-created downstream build appears, and an arbitrary unrelated build cannot be opened by editing the address.

**Acceptance Scenarios**:

1. **Given** a link with Related builds on, **When** the page is viewed, **Then** the upstream chain and downstream builds are listed with job name, build number and result.
2. **Given** a related build in the list, **When** opened, **Then** its page shows the summary and the link's Console and Tests sections only. Artifacts, download limits and Run again never appear.
3. **Given** a related page, **When** viewed, **Then** it has its own Related list that lets the holder move along the chain.
4. **Given** a build that is not in the shared build's upstream/downstream chain, **When** the holder edits the related address to name it, **Then** it is refused exactly as an unknown build would be (G1: nothing else on the controller is reachable).
5. **Given** a related build in a job where sharing is turned off, or in a job the sharer could not see when creating the link, **When** the holder requests it, **Then** it is not listed and not served.
6. **Given** a link without Related builds, **When** the holder requests a related address, **Then** it is refused.
7. **Given** a chain that is very long or contains cycles, **When** the page is rendered, **Then** it terminates and shows a bounded list.

---

### User Story 5 - Holder reruns the build (Priority: P2)

With Re-run on, the shared build's page shows **Run again**. The holder may edit string and choice parameter values (choice values must be among the job's valid choices); other parameter types keep their values and sensitive values are never displayed to the holder. A new build is queued with the cause "Started through shared link '<label>' (created by <sharer>)", visible on the normal build page. Afterwards the holder's page shows the new build's number and result as it progresses.

**Why this priority**: Key ask for Pellucid; it is the only action holders can perform, so it needs care.

**Independent Test**: Create a link with Re-run, press Run again after changing a choice parameter, and confirm a new build is queued with the edited value and the cause; confirm the holder sees only its number and result.

**Acceptance Scenarios**:

1. **Given** a parameterized build and a Re-run link, **When** the holder submits changed string/choice values, **Then** a new build of the same job is queued with the shared build's parameters and the edits.
2. **Given** a parameter of another type (including password/sensitive), **When** the holder submits the form, **Then** the original value is kept and never shown.
3. **Given** a choice parameter, **When** the holder submits a value not among the valid choices, **Then** the request is rejected.
4. **Given** the new build, **When** viewed on the normal build page, **Then** its causes show the shared-link cause with label and sharer.
5. **Given** a queued rerun, **When** the holder stays on the page, **Then** it shows only the new build's number and result as they progress, not its console or other content.
6. **Given** a link that is revoked, expired, switched off, or whose job is disabled/not buildable, **When** Run again is attempted, **Then** no build is queued.
7. **Given** a holder who repeatedly presses Run again, **When** reruns exceed the abuse limit (see FR-024), **Then** further reruns are refused with a clear message.
8. **Given** a related page, **Then** no Run again is offered, and direct attempts are refused.

---

### User Story 6 - Send the link from Jenkins (Priority: P3)

The sharer can deliver the link by email to one or more addresses, or by posting a message card to a Slack, Microsoft Teams, Mattermost or Google Chat incoming webhook. **Send test** posts a sample card at once and shows the service's response status and body so webhook problems can be fixed. The sharer's last five destinations are offered next time. For a running build, **Send when finished** delivers when the build completes (including when it fails or is aborted). Failed deliveries are retried three times (1, 5 and 15 minutes apart) and failures show on the build's link list.

**Why this priority**: Convenience that drives the "under 5 minutes" metric, but links can be copied by hand without it.

**Independent Test**: Create a link with a chat destination and a test chat endpoint; confirm Send test shows the response, the real card arrives with label, build, result and link, and a failing endpoint is retried and the failure displayed.

**Acceptance Scenarios**:

1. **Given** email addresses and a configured mail setup, **When** the link is created, **Then** an email with the label, build, result and link is sent to each address. If email is not available the option is not offered.
2. **Given** a supported chat webhook URL, **When** Send test is pressed, **Then** a sample card is posted and the response status and body are shown in the dialog as plain text (truncated if very long).
3. **Given** a webhook URL pointing at a loopback, private, link-local or cloud-metadata address, a non-HTTPS URL, or a host outside the permitted destinations, **When** Send test or delivery is attempted (including after redirects), **Then** nothing is sent and the dialog states the destination is not permitted.
4. **Given** a webhook that redirects to a regional endpoint of a permitted service, **When** posting, **Then** the redirect is followed and re-checked against the same rules.
5. **Given** the controller's configured outbound proxy, **When** posting, **Then** the proxy is used, with a 30-second timeout.
6. **Given** previously used destinations, **When** the dialog opens, **Then** the user's last five are offered, shown without exposing the secret part of the URL beyond what is needed to recognise them.
7. **Given** a running build and **Send when finished** ticked, **When** the build completes (any result including aborted), **Then** the delivery happens, unless the link has meanwhile been revoked, expired or switched off.
8. **Given** a failing delivery, **When** retries are exhausted, **Then** the failure is shown on the build's link list.

---

### User Story 7 - Manage links (Priority: P3)

Users with sharing permission see each build's live links (label, sections, sharer, expiry, downloads used, views, delivery status) and can Extend their own links up to the maximum counted from today, **Share again** (duplicate with a new label), and revoke their own. Job owners get a **Shared links** tab on the job listing its live links with Revoke on each. Administrators get **Manage Jenkins → Shared Build Links** listing every link, filters by job, sharer and expiry, bulk revoke, and settings.

**Why this priority**: Needed for accountability and for owners/admins to retain control, but builds on creation.

**Independent Test**: Create links as two users; confirm each lists correctly for the sharer, job owner and administrator and that revocation/extension permissions are enforced.

**Acceptance Scenarios**:

1. **Given** a build with links, **When** a user with sharing permission views it, **Then** live links appear with label, sections, sharer, expiry and downloads used, but the secret link address is not shown (it is shown only to the creator when the link is created).
2. **Given** a job owner (Configure permission on the job), **When** they open the Shared links tab, **Then** they see and can revoke every live link of the job.
3. **Given** an administrator, **When** they open the admin page, **Then** they see every link, can filter by job, sharer and expiry, and bulk revoke.
4. **Given** a user who is not the sharer, not a job owner and not an administrator, **When** they attempt to revoke or extend someone else's link, **Then** it is denied.
5. **Given** a link, **When** the sharer extends it, **Then** the new expiry is no later than the maximum lifetime counted from today.
6. **Given** a link, **When** Share again is used, **Then** a new link with a new label and a new address is created for the same build.

---

### User Story 8 - Administrator and job-owner controls (Priority: P3)

Administrators enable or disable the feature (off by default on upgraded installations, on by default for new installations from 2.545), set the maximum link lifetime (default 30 days, 1–180), turn individual sections off controller-wide, and may remove the default that lets anyone with read access share. Job owners can switch off sharing for a job or folder (applies to everything under the folder).

**Why this priority**: Required for safe rollout.

**Independent Test**: Change each setting and verify the dialog, the available options and existing links respond accordingly.

**Acceptance Scenarios**:

1. **Given** a section turned off controller-wide, **When** the dialog opens, **Then** it is not offered, and existing links stop serving it.
2. **Given** a maximum lifetime of 7 days, **When** the dialog opens, **Then** lifetime choices and custom dates beyond 7 days are not available.
3. **Given** the share permission is no longer implied by read access, **When** a user with only read access views a build, **Then** no Share option appears.
4. **Given** the feature disabled, **When** a build page is viewed, **Then** no Share option appears and creation by any route is refused.

---

### Edge Cases

- Sections that do not apply are greyed out in the dialog, each with a one-line explanation: Tests (no test results), Artifacts (nothing archived), Re-run (job disabled or not buildable), Related builds (no upstream or downstream builds). Creation through other routes with an inapplicable section is rejected or ignored with a clear message.
- A sharer lacking the underlying right for a section cannot include it: Artifacts requires the right to see artifacts; Re-run requires the right to build the job. Read access alone must never let someone grant outsiders the ability to start builds.
- A build marked **Keep this build forever** still gets an expiring link (see Assumptions for how the PRD conflict was resolved).
- Two links to the same build with different sections: a holder of one must never see content only included in the other.
- Page content for a finished build may be reused for up to 10 minutes, but access decisions (revoked, expired, switched off, limit used) are always made fresh on every request.
- A link's label is user-entered text: it must be shown safely (no markup injection) and may identify the page title for holders.
- Holder requests carrying "?tree", "depth" or similar expansion options on the JSON view must not expose extra data.
- Artifact addresses containing path tricks or symlinks pointing outside the build's artifacts must not serve anything outside the shared build's artifacts.
- The console must show the same masking of secrets as the build page.
- A build deleted while being viewed, or a related build deleted by retention, disappears from lists and returns "not found".
- Webhook URLs and link addresses are secrets: they must not appear in logs, audit events, listings seen by other users or the Referer header sent to third parties.
- Large consoles/test reports and many holders polling the same finished build (40 links, polled every 30 seconds) must not noticeably slow builds.
- The Mailer plugin is not installed: the email option is absent.
- Link views and downloads are counted per link and recorded for audit.

## Requirements *(mandatory)*

### Functional Requirements

**Creating links**

- **FR-001**: Users with the share permission on a build MUST see a **Share** entry on the build page (sidebar link and the "⋯" menu) opening a dialog with: label (required), sections, lifetime (1, 7, 14 or 30 days or a custom date, all within the administrator's maximum), optional download limit (1, 3, 5, 10; default unlimited), and optional delivery.
- **FR-002**: Creating a link MUST immediately show its address with a **Copy** button. The address is `<root URL>/share/<id>/`, or uses the resource root URL instead when one is configured. The id MUST be 43 characters of URL-safe text derived from 32 bytes of cryptographically secure randomness.
- **FR-003**: Links MUST also be creatable via a REST call (`POST <build URL>/share/create`, JSON body mirroring the dialog fields) and a CLI command (`create-share-link JOB BUILD --label … --sections console,artifacts --days 7`), including from Pipeline. These routes MUST enforce the same permissions, limits and validations as the dialog.
- **FR-004**: A sharer MUST be able to **Extend** their own link (new expiry up to the maximum counted from today) and **Share again** (duplicate with a new label and a new id).
- **FR-005**: Only authenticated users may create links; the creating user is recorded for accountability.
- **FR-006**: A user MUST NOT be able to include a section for which they lack the underlying right (Artifacts: seeing artifacts; Re-run: starting builds of the job). Sections turned off controller-wide, and sections that do not apply to the build, MUST be unavailable.
- **FR-007**: The share permission (**Run/Share**) MUST be implied by read access on the job by default, work with the standard matrix and folder authorization strategies, and be removable from that implication by an administrator.

**Viewing**

- **FR-008**: Opening a link MUST show a read-only page in the Jenkins look with the build's Summary (job display name, build display name and number, result, start time, duration, description, causes) plus only the link's included sections, with no login prompt, sidebar, breadcrumb to the job or search box. Causes MUST NOT link the holder to anything outside the link.
- **FR-009**: Access to a link's content MUST be decided solely by the link's own state (exists, not revoked, not expired, sharing allowed for the job and controller, section included). Holder requests MUST NOT depend on, or be evaluated as, the sharer's account, and MUST NOT require a session, crumb or API token.
- **FR-010**: A link MUST expose nothing but its shared build and the permitted related builds (FR-014). Any other address MUST be refused identically to an unknown address.
- **FR-011**: A finished build's page MUST be static; a running build's console MUST refresh every 5 seconds until the build finishes.
- **FR-012**: The JSON view of a link MUST return the same content as the page (and no more), not supporting field-selection options that could reveal additional data.
- **FR-013**: Console MUST include the same annotations and secret masking as the build page, plus a plain-text download. Tests MUST show the results summary and per-case pages when the build has test results.
- **FR-013a**: Holder-facing pages MUST NOT be indexed by search engines, MUST NOT be stored by shared caches, MUST NOT leak the link address via Referer, MUST be safe against script injection from build or label content, and MUST serve artifact/console content with the same browser protections as normal build artifacts. Holder-facing pages MUST be localized into the first 8 supported languages.

**Related builds**

- **FR-014**: With Related builds on, the page MUST list the upstream chain (recursively) and downstream builds (builds whose upstream cause names this build) with job name, build number and result. Only builds actually in that chain, whose job allows sharing, and whose job the sharer could see when the link was created, MAY be listed or served. The list is worked out each time it is viewed.
- **FR-015**: Each related build MUST open at `/share/<id>/related/<job full name>/<number>/`, showing Summary plus the link's Console and Tests sections and its own Related list. Artifacts, download limits and Run again MUST NEVER be available on related pages.
- **FR-016**: Related chains MUST be bounded in depth and size and tolerate cycles.

**Artifacts and download limits**

- **FR-017**: Artifacts MUST download under their original file names and support resuming (HTTP range requests); artifact paths MUST NOT resolve outside the shared build's archived artifacts.
- **FR-018**: With a download limit, each complete download of an artifact file uses one download. Interrupted downloads and the resumed requests that complete them MUST NOT use an extra download. The limit MUST NOT be circumventable through concurrent, partial or deliberately incomplete range requests.
- **FR-019**: When the limit is used up, the Artifacts section and artifact downloads MUST show "This link's downloads have been used. Ask the sender for a new link."; all other included sections keep working.
- **FR-020**: Downloads used MUST survive a controller restart and be shown on the build's link list.

**Run again**

- **FR-021**: With Re-run on, the shared build's page MUST show **Run again**, queuing a new build of the same job with the shared build's parameters. The holder may change string and choice parameters (choice values must be valid choices); all other types keep their original values, and sensitive values are never shown to the holder.
- **FR-022**: The new build MUST carry the cause "Started through shared link '<label>' (created by <sharer>)", visible among the causes on the normal build page. It runs with the authorization the controller uses for queued builds.
- **FR-023**: After queuing, the holder's page MUST show only the new build's number and result as it progresses, under the same link, until they navigate away.
- **FR-024**: Run again MUST be refused when the link is not valid, sharing is off, or the job is disabled or not buildable, and MUST be protected against abuse: no more than one rerun pending or running per link at a time and a bounded number of reruns per link per day (default 10; see Assumptions).
- **FR-025**: Run again MUST work without a session or crumb but MUST accept only intentional form submissions (not simple page loads).

**Delivery**

- **FR-026**: The sharer MAY deliver the link by email (to a bounded number of addresses, default 10; offered only when mail is configured) or to a Slack, Microsoft Teams, Mattermost or Google Chat webhook. The message contains the label, build, result and link.
- **FR-027**: **Send test** MUST post a sample card immediately and display the response status and body as plain text (truncated to a bounded size) so the sharer can fix the webhook.
- **FR-028**: Webhook destinations MUST be restricted: HTTPS only; hosts limited to the supported public chat services plus any hosts the administrator permits (needed for self-hosted Mattermost); loopback, private, link-local and cloud-metadata addresses refused unless the administrator has explicitly permitted the host; redirects followed but each hop re-validated. A refusal MUST NOT reveal anything about what is at that address. Sends and tests are rate-limited per user.
- **FR-029**: Chat posts MUST use the controller's configured outbound proxy and a 30-second timeout.
- **FR-030**: A user's last five webhook destinations MUST be offered next time, displayed so the secret token is not exposed.
- **FR-031**: For a running build, **Send when finished** MUST deliver when the build completes with any result (success, failure, unstable, aborted), skipping delivery if the link is no longer valid.
- **FR-032**: Failed deliveries MUST be retried three times, 1, 5 and 15 minutes apart, and the failure MUST show on the build's link list.

**Managing links**

- **FR-033**: Each build page MUST list its live links (label, sections, sharer, expiry, downloads used, views, delivery status) to users with the share permission, without revealing link addresses other than to the creator at creation time.
- **FR-034**: The job page MUST have a **Shared links** tab, visible to users with Configure permission on the job, listing live links with **Revoke**.
- **FR-035**: **Manage Jenkins → Shared Build Links** MUST list every link for administrators with filters by job, sharer and expiry, bulk revoke, and the settings in FR-039–FR-041.
- **FR-036**: A sharer may revoke or extend only their own links (while holding the share permission); job owners may revoke any link of their job; administrators may revoke any link. Others are denied.

**Lifetime, retention and lifecycle**

- **FR-037**: Every link MUST have an expiry no later than the administrator's maximum lifetime (default 30 days, range 1–180) from its creation or latest extension. If the maximum is later lowered, existing links MUST NOT outlive the new maximum.
- **FR-038**: Deleting a build MUST delete its links; deleting a job MUST delete its links; renaming or moving a job MUST keep its links working. Links MUST persist across controller restarts.

**Administration**

- **FR-039**: **Enable Shared Build Links** MUST be off by default on upgraded installations and on by default on new installations from 2.545. Before general availability the feature MUST be switchable on only through an explicit startup flag. Disabling it takes effect on the next holder request.
- **FR-040**: The administrator MUST be able to set the maximum lifetime and turn each of Console, Tests, Artifacts, Related builds and Re-run off controller-wide, and manage permitted webhook hosts.
- **FR-041**: Job owners MUST be able to turn sharing off for a job (Configure permission on the job) or a folder (Configure permission on the folder, applying to everything under it) via "Don't allow sharing builds of this job"; existing links then stop serving until it is turned back on.

**Performance**

- **FR-042**: Content of finished builds MAY be reused across links for up to 10 minutes; running builds MUST never be reused. Reuse MUST never serve a link anything beyond its own included sections or label, and MUST never bypass access decisions.

**Audit and metrics**

- **FR-043**: Link creation, extension, revocation and delivery MUST be logged at informational level with job, build, sharer, sections and a non-secret link reference, and MUST be exposed to audit extensions; link views and downloads MUST be counted per link and logged at a fine level. The link address itself MUST NOT appear in logs or audit events.
- **FR-044**: With usage statistics opt-in, the system MUST report links created per week, sections chosen, delivery type, and the share of links opened at least once.

### Key Entities

- **Shared link**: An expiring, revocable grant to view one build. Attributes: secret address, label, shared build, included sections, sharer, creation time, expiry, optional download limit, downloads used, views, revocation (who/when), delivery records, and the set of jobs the sharer could see when creating it.
- **Section**: One of Console, Tests, Artifacts, Related builds, Re-run. Summary is always included.
- **Link holder**: Anyone with the link; has no identity and never logs in.
- **Sharer**: The authenticated user who created the link.
- **Delivery record**: A destination (email addresses or chat webhook), its status, retry state and last failure.
- **Recent destinations**: Each user's last five chat webhook destinations.
- **Sharing settings**: Controller-wide enablement, maximum lifetime, sections available, permitted webhook hosts; per-job/folder "don't allow sharing".
- **Shared-link cause**: The record on a build started through a link, naming label and sharer.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A sharer can create a link and have it on their clipboard in under 30 seconds (two clicks plus a label) in usability testing with 90% of participants.
- **SC-002**: In security testing, no link ever returns content from another build, another job, a section it does not include, or the controller beyond its allowed related builds: zero leaks across the full test matrix of address tampering, section toggling and expansion options.
- **SC-003**: 100% of revocations, sharing switch-offs and expiries are effective on the holder's next request; no content is served after the event.
- **SC-004**: 100% of links expire within the administrator's maximum lifetime, including after the maximum is lowered.
- **SC-005**: A link continues to work, until expiry, after its sharer's account is disabled or deleted in 100% of tested cases.
- **SC-006**: Under a download limit of N, no holder can obtain more than N complete copies of artifact content by any combination of interrupted, resumed, partial or concurrent requests; an interrupted-and-resumed download counts as exactly one.
- **SC-007**: With one finished build shared via 40 links, several polled every 30 seconds, holder pages load within 1 second at the 95th percentile and concurrent builds' durations are not measurably affected (under 2%).
- **SC-008**: Memory held for reusable page content stays under 64 MB at the 99th percentile on design-partner controllers.
- **SC-009**: Median time from build completion to a vendor seeing it is under 5 minutes for design partners.
- **SC-010**: 90 days after LTS 2.552, 30% of controllers that grant anonymous read on jobs today have removed it, and there are fewer than 10 sharing-related support tickets per quarter.
- **SC-011**: Webhook testing reveals nothing about internal network addresses or services: 100% of attempts to target disallowed destinations are refused without contacting them.

## Assumptions

Decisions below were made without stakeholder input; the first group resolves conflicts or gaps in the PRD and should be reviewed.

**Conflicts in the PRD, and how they were resolved**

- **Keep-forever links vs "every link expires" (PRD §10.2 vs G2)**: The PRD asks both for links on kept builds with no expiry and for no link ever to outlive the administrator's maximum. Resolution: G2 wins. Every link expires, including links on kept builds; long-lived audit access is met by Extend and Share again. Whether a separate, higher administrator ceiling for kept builds (for 13-month audit cycles) is wanted is a product decision to revisit; it is not specified here.
- **Related-build URLs and "nothing else reachable" (PRD §6.3 vs G1)**: Addressing related builds by job name and number is kept, but only builds in the shared build's chain are served, so editing the address cannot reach other builds.
- **Shared reuse of rendered pages across links (PRD §7.4) vs showing only the chosen sections**: Page reuse is retained for performance but must never differ in what a link is shown (sections, label) nor bypass access decisions.
- **Read access implying sharing (PRD §3) vs privileges the sharer lacks**: Sharing is implied by read access, but Re-run and Artifacts additionally require the sharer to hold those rights, so sharing cannot escalate privileges.

**Other decisions**

- Open question "post when aborted": yes, **Send when finished** also delivers for aborted builds.
- Open questions "QR code" and "custom header/logo from theme plugins": out of scope for this release.
- Localization ships for the first 8 languages; the rest follow normal translation flow.
- Related builds visible through a link are limited to jobs the sharer could see when the link was created, evaluated once at creation so the link survives the sharer leaving; builds later created in those jobs appear automatically.
- Link addresses are bearer secrets: shown in full only to the creator at creation, never in lists or logs. Recipients who lose a link get a new one via Share again.
- Anonymous users cannot create links even if granted read access.
- Rerun abuse limits default to one pending/running rerun per link and 10 reruns per link per day; email recipients per link are limited to 10; these are tunable by an administrator.
- Webhook allowlist defaults to the public Slack, Microsoft Teams and Google Chat service hosts; self-hosted Mattermost hosts must be added by an administrator.
- Chat posts need a reachable network path from the controller; email needs the Mailer plugin configured.
- Release gating (feature complete behind a startup flag 2027-01-26, preview on 2.543, default-on for new installs in 2.545, LTS 2.552) follows PRD §10.3.
- Out of scope: guest accounts, sharing jobs/folders/views, comments or approvals by holders, any holder action beyond viewing, downloading and Run again.
