# Feature Specification: Shared Build Links

**Feature Branch**: `001-shared-build-links`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document 'PRD: Shared Build Links' (approved for build Q1 2027, target weekly 2.545 / LTS 2.552, last updated 2026-12-04): share one build with people who don't have a Jenkins account (its status, console, test results and artifacts) through a link that expires. Includes sections (Console, Tests, Artifacts, Related builds, Re-run), download limits, Run again, delivery by email and chat webhooks, link management for sharers, job owners and administrators, a new Run/Share permission, administrator settings, and audit logging."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share a build and let an outsider view it (Priority: P1)

A Jenkins user looking at a build (for example a QA lead looking at a failed test run) clicks **Share**, gives the link a label, picks which sections to include (Console, Tests), picks a lifetime, and gets a URL with a **Copy** button. They send the URL to someone with no Jenkins account. That person opens it in any browser, without logging in, and sees a read-only page with the build's Summary (job name, build name and number, result, start time, duration, description, causes) and only the sections the sharer picked. Nothing else on the controller is reachable from that page.

**Why this priority**: This is the core value of the feature and what lets teams stop granting anonymous read. Every other story builds on a link existing and being viewable.

**Independent Test**: With the feature enabled, create a link with Console and Tests on a finished build that has test results, open the URL in a browser with no session, and check that the Summary, console and test results are shown, while artifacts, other builds, other jobs, the sidebar, breadcrumbs and search are not available.

**Acceptance Scenarios**:

1. **Given** a user with Run/Share on a finished build, **When** they open the share dialog, enter label "Acme CM – Dec firmware", turn on Console, choose 7 days and confirm, **Then** a link URL of the form `<root URL>/share/<id>/` is shown immediately with a **Copy** button, and the link expires 7 days from creation.
2. **Given** a resource root URL is configured, **When** a link is created, **Then** the link URL uses the resource root URL instead of the main root URL.
3. **Given** a link with only Console included, **When** an anonymous person opens it, **Then** they see the Summary and the full console output (with the same annotations and masking as the build page) and can download the plain-text console, and they see no Tests, Artifacts, Related builds or Run again content.
4. **Given** a link with no sections other than the Summary, **When** the holder requests the console, test, artifact, related or rerun address under the link directly, **Then** the request is refused as not found and no build content is returned.
5. **Given** a link to a build that is still running, **When** the holder views it with Console included, **Then** the console refreshes about every 5 seconds until the build finishes; once finished, the page no longer refreshes.
6. **Given** a build without test results, archived artifacts, upstream/downstream builds, or a buildable job, **When** the sharer opens the share dialog, **Then** Tests, Artifacts, Related builds and Re-run respectively are greyed out with a one-line explanation, and every section shows a one-line plain-language description of what the holder will see.
7. **Given** a holder with the link, **When** they request the link's machine-readable (JSON) form, **Then** they get the same content as the page (Summary plus included sections only) and nothing beyond it.
8. **Given** a request for an id that does not exist, **When** it is opened, **Then** the response is "not found" with no information about other links or builds.

---

### User Story 2 - Links stop working when they should (Priority: P1)

Every link has an expiry, and a sharer, job owner or administrator can revoke it. Turning sharing off for a job, a folder or the whole controller stops the affected links on their next request. A sharer leaving the company does not stop their links.

**Why this priority**: Without guaranteed expiry and immediate revocation, links are a permanent public hole; administrators will not turn the feature on without this.

**Independent Test**: Create links; let one expire, revoke one, disable sharing on the job of a third, and disable the sharer account of a fourth; check that the first three return the "link no longer available" page on the very next request and the fourth keeps working.

**Acceptance Scenarios**:

1. **Given** a link whose expiry has passed, **When** anyone opens any address under it, **Then** they get a short "This link has expired or been revoked" page with a "gone" status and no build content.
2. **Given** a live link, **When** its sharer, a user with Job/Configure on its job, or an administrator revokes it, **Then** the next request to the link (page, console, JSON, artifact download, rerun) is refused as gone, including requests whose content was previously served from a cache.
3. **Given** a job owner turns on **Don't allow sharing builds of this job** (or of a folder containing it), **When** a holder opens an existing link for a build of that job, **Then** it is refused as gone; **When** the owner turns sharing back on, **Then** unexpired, unrevoked links work again.
4. **Given** an administrator turns off **Enable Shared Build Links**, **When** any link is opened, **Then** it is refused as gone and no Share button is shown anywhere.
5. **Given** the sharer's account is disabled or removed from the directory, **When** the holder opens a live link, **Then** the Summary, Console, Tests and Artifacts sections keep working until expiry.
6. **Given** a sharer with Run/Share who created a link, **When** they choose **Extend**, **Then** they can set a new expiry no later than the administrator's maximum lifetime counted from today.
7. **Given** a sharer, **When** they choose **Share again** on a link, **Then** a new, independent link to the same build is created with a new label and id, fresh download count and its own expiry; the original link is unchanged.
8. **Given** a build is deleted, or its job is deleted, **When** a holder opens one of its links, **Then** it is not found, and the links no longer appear in any list.
9. **Given** a job is renamed or moved, **When** a holder opens an existing link to one of its builds, **Then** the link keeps working.

---

### User Story 3 - See and manage live links (Priority: P2)

A user with Run/Share sees each build's live links (label, sections, sharer, expiry, downloads used, views). A job owner sees a **Shared links** tab on the job with every live link for the job and can revoke any of them. An administrator has **Manage Jenkins → Shared Build Links**, listing every link on the controller with filters by job, sharer and expiry, bulk revoke, and the feature settings.

**Why this priority**: Owners and administrators need visibility to trust the feature and to clean up after mistakes, but a first slice can ship with revocation by the sharer only.

**Independent Test**: As three users (sharer, job owner, administrator) create and list links on two jobs; check each user sees exactly the lists and revoke actions allowed by their permissions.

**Acceptance Scenarios**:

1. **Given** a build with links created by two users, **When** a third user with Run/Share opens the build page, **Then** they see both links' label, sections, sharer, expiry, downloads used and view count, but not the links' URLs; only the link's own sharer, users with Job/Configure on the job, and administrators can see or copy a link's URL.
2. **Given** a user with Job/Configure on a job, **When** they open the job's **Shared links** tab, **Then** they see every live link to any build of the job and can revoke each.
3. **Given** an administrator, **When** they filter the controller-wide list by job, sharer or expiry window and select several links, **Then** they can revoke them all in one action.
4. **Given** a user without Job/Configure who is not the sharer, **When** they try to revoke or extend someone else's link (through the UI, REST or CLI), **Then** the action is refused.
5. **Given** an administrator on the settings page, **When** they set the maximum lifetime (1–180 days, default 30) or turn off any section controller-wide, **Then** new links cannot exceed the lifetime or use the disabled section, and existing links stop showing a section that has been turned off controller-wide.

---

### User Story 4 - Share artifacts with a download limit (Priority: P2)

A release engineer shares a nightly firmware build with a contract manufacturer with Artifacts on and a limit of 3 downloads. The manufacturer downloads a 2 GB image over a slow link; the connection drops and their download manager resumes it; this still uses only one download.

**Why this priority**: Artifact download is the most requested capability after viewing, and the download limit is what makes it acceptable for signed images.

**Independent Test**: Create a link with Artifacts and a limit of 3 on a build with a large artifact; download it fully, interrupt and resume a second download, attempt more downloads including parallel ones, and check the count and refusal behaviour.

**Acceptance Scenarios**:

1. **Given** a link with Artifacts on, **When** the holder opens it, **Then** they see the archived artifact list and can download each file with its original file name.
2. **Given** a holder downloading a large artifact, **When** the connection drops and the client resumes the download with a byte-range request, **Then** the server returns the requested range and the resumed download does not use an extra download.
3. **Given** a link with a limit of 3, **When** 3 downloads have been used, **Then** the Artifacts section shows "This link's downloads have been used. Ask the sender for a new link.", further download requests return that message, and Summary, Console, Tests and the other sections keep working until expiry.
4. **Given** a link with a limit of 1, **When** the holder starts many downloads of the same or different files at the same time, **Then** at most one full copy of a file can be obtained; parallel requests cannot exceed the limit.
5. **Given** a link without a download limit, **When** the holder downloads any number of times, **Then** no download is refused and downloads used are still counted for display.

---

### User Story 5 - Follow related builds (Priority: P3)

An auditor opens a link to a quarterly release build with Related builds on, sees the upstream chain and downstream builds (compliance scan, deploy) with job name, build number and result, opens each one on its own page under the link whose address names the job and build number, and follows the chain further.

**Why this priority**: Important for the audit design partner, but only valuable after basic sharing works.

**Independent Test**: Build a chain of three jobs connected through upstream causes, share the middle build with Related builds and Console on, and check that the upstream and downstream builds are listed and reachable, a build added downstream after link creation appears, and any build not on the chain is refused even when its address is typed in by hand.

**Acceptance Scenarios**:

1. **Given** a link with Related builds on, **When** the holder opens it, **Then** they see the upstream chain (recursively) and the downstream builds of the shared build, each with job name, build number and result.
2. **Given** a related build listed on the page, **When** the holder opens it, **Then** its page is at `/share/<id>/related/<job full name>/<number>/` and shows its Summary, plus Console and Tests if the link includes them, and its own Related builds list; it never shows Artifacts, download limits or Run again.
3. **Given** a downstream build started after the link was created, **When** the holder reloads the page, **Then** the new build appears.
4. **Given** a holder edits the address to name a job and build number that is not connected to the shared build through the upstream/downstream chain, **When** they request it, **Then** the response is "not found" and nothing about that build or job (including whether it exists) is revealed.
5. **Given** a related build in a job, or under a folder, where sharing is turned off, **When** the page is rendered, **Then** that build is not listed and its address is refused as not found.
6. **Given** a related build in a job the sharer could not read, **When** the page is rendered, **Then** that build is not listed and its address is refused.

---

### User Story 6 - Run the build again from the link (Priority: P3)

An external device-lab vendor holding a link with Re-run on clicks **Run again**, changes the device model (a choice parameter) and firmware branch (a string parameter), and queues a new build. Their page then shows the new build's number and result as it progresses.

**Why this priority**: Valuable for one design partner, but it gives an anonymous person the ability to cause work on the controller, so it ships after the read-only capabilities.

**Independent Test**: As a user with Job/Build, share a parameterized build with Re-run on; from an anonymous browser click Run again with edited values; check the new build is queued with the right values and cause, and that the page shows its progress.

**Acceptance Scenarios**:

1. **Given** a link with Re-run on for a buildable job, **When** the holder clicks **Run again**, **Then** a new build of the same job is queued with the shared build's parameter values, and its causes on the normal build page show "Started through shared link '<label>' (created by <sharer>)".
2. **Given** string and choice parameters, **When** the holder edits them before queuing, **Then** string values are used as entered, choice values are accepted only if they are one of the parameter's defined choices, and all other parameter types keep the shared build's values without being shown or changeable.
3. **Given** a password or other secret parameter on the shared build, **When** the holder views the Run again form or JSON, **Then** the secret's value is never shown.
4. **Given** a queued build from the link, **When** the holder stays on the page, **Then** they see the new build's number and result as it progresses; they cannot use the link to view other builds of the job beyond the ones it started and what the link already allows.
5. **Given** a sharer without Job/Build on the job, **When** they open the share dialog, **Then** Re-run is not available to them.
6. **Given** a link's Run again has already queued a build that has not finished, or the per-link rerun limit has been reached, **When** the holder clicks Run again, **Then** the request is refused with a clear message.
7. **Given** the job has become disabled or unbuildable, **When** the holder clicks Run again, **Then** no build is queued and the holder sees a clear message.

---

### User Story 7 - Send the link by email or to a chat channel (Priority: P3)

A support engineer shares a hotfix build straight into a customer's Microsoft Teams channel by pasting an incoming-webhook URL, checks it with **Send test**, and, because the build is still running, ticks **Send when finished**.

**Why this priority**: Shortens time-to-vendor for one design partner, but copying the URL already covers the need.

**Independent Test**: Configure a test SMTP server and a test webhook receiver; create links with email and webhook delivery (immediate and Send when finished); check messages arrive with label, build, result and link, and that Send test reports success/failure.

**Acceptance Scenarios**:

1. **Given** the Mailer plugin is installed and configured, **When** the sharer enters one or more email addresses and creates the link, **Then** each address receives a message with the label, build, result and link.
2. **Given** a Slack, Microsoft Teams, Mattermost or Google Chat incoming-webhook URL, **When** the sharer creates the link with chat delivery, **Then** a message card with the label, build, result and link is posted to it.
3. **Given** a webhook URL, **When** the sharer clicks **Send test**, **Then** a sample card is posted right away and the dialog shows the response status and the chat service's error text (shown as plain text, size-limited), so they can tell what to fix.
4. **Given** a webhook URL that points to a non-HTTPS address, a loopback, private, link-local or otherwise internal network address, or that redirects to one, **When** the sharer sends or tests it, **Then** nothing is sent to that address and the dialog explains that the destination is not allowed.
5. **Given** a running build, **When** the sharer ticks **Send when finished**, **Then** delivery happens once when the build completes (including aborted builds), failed deliveries are retried three times at 1, 5 and 15 minutes, and a final failure is shown on the build's link list.
6. **Given** a sharer who has used webhook URLs before, **When** they open the share dialog, **Then** their last five webhook URLs are offered; no other user can see them.

---

### User Story 8 - Create and read links from automation (Priority: P3)

Release automation creates a link from a Pipeline after a release build through REST or CLI, and a vendor's system polls the link's JSON form for the result.

**Why this priority**: Two design partners need it; it reuses the same rules as the dialog.

**Independent Test**: Create a link with the REST endpoint and with the `create-share-link` CLI command using an authenticated user with Run/Share; poll the JSON form anonymously.

**Acceptance Scenarios**:

1. **Given** an authenticated user with Run/Share, **When** they send a create request to the build's share endpoint with label, sections, lifetime, download limit and delivery, **Then** a link is created under the same rules as the dialog and its URL is returned.
2. **Given** `create-share-link JOB BUILD --label … --sections console,artifacts --days 7`, **When** run by a user with Run/Share, **Then** the link URL is printed.
3. **Given** a create request asking for a lifetime above the maximum, a section that is disabled, not applicable or not permitted for the requester, or no label, **When** it is submitted, **Then** it is rejected with a message naming the problem and no link is created.
4. **Given** a create request without valid authentication and CSRF protection (crumb or API token), **When** it is submitted, **Then** it is rejected.

---

### Edge Cases

- A link is opened at the exact moment of expiry or revocation: requests from then on are refused; an artifact download already in progress may finish.
- A cached page exists for a build when one of its links is revoked or expires: the link's status is checked on every request before anything, cached or not, is served.
- Two links to the same build with different sections: each holder sees only their own link's sections, even when page content for that build is cached.
- The shared build is deleted while a holder is viewing it: subsequent requests are not found.
- The job is renamed or moved into another folder: links follow it; if the new folder has sharing turned off, links are refused as gone.
- A build is deleted and a new build later gets the same number (e.g. after reset of numbering): old links were deleted with the build and never point at the new build.
- The sharer loses Run/Share, Job/Read or their account: existing links keep working until expiry (G4), but the sharer can no longer extend them; job owners and administrators can still revoke them.
- The administrator lowers the maximum lifetime: existing links whose expiry is beyond the new maximum counted from today are shortened to it.
- The administrator turns off a section controller-wide: existing links stop showing it and its addresses are refused.
- A build marked **Keep this build forever** is shared: the link still has an expiry within the administrator's maximum (see Assumptions).
- A holder edits the related-build address to an arbitrary job or build, uses `..` or encoded path segments, or names a build of a job in a sharing-disabled folder: refused as not found.
- A holder requests artifact paths outside the archived artifacts (path traversal, symlinks pointing outside): refused.
- Range requests that skip the last bytes of a file, or parallel requests, to avoid counting downloads: the limit is still enforced (see FR-032).
- A Run again request is replayed or submitted repeatedly in a short time: refused while a build started from the same link is still queued or running, and limited per link.
- A webhook URL that redirects (Teams/Google Chat regional endpoints): redirects are followed only to destinations that pass the same destination rules.
- The chat service returns a very large or HTML error body: shown as plain text, truncated.
- The build has no test results or artifacts at view time (e.g. artifacts deleted by retention): the section shows an empty-state message.
- The feature flag/system setting is off on an upgraded controller: no Share UI is shown and `/share` returns gone for every link.
- Very large console output: the page shows it the same way the build page does (truncated with a link to the full log), without exhausting controller memory.
- Many holders poll a finished build's JSON every 30 seconds: served from the cache without re-rendering.
- Brute-force guessing of link ids: ids are unguessable, and repeated not-found requests do not reveal anything; they are logged at a fine level.

## Requirements *(mandatory)*

### Functional Requirements

**Creating links**

- **FR-001**: The system MUST show a **Share** action (sidebar and the build's "⋯" menu) on a build page to users with Run/Share on that build, when the feature is enabled and sharing is allowed for the job and all its parent folders.
- **FR-002**: The share dialog MUST collect a required label, the sections to include (Console, Tests, Artifacts, Related builds, Re-run; all off by default; Summary always included), a lifetime (1, 7, 14 or 30 days, or a custom date no later than the administrator's maximum), an optional download limit (1, 3, 5 or 10; default unlimited) when Artifacts is on, and optional delivery (email, chat webhook, Send when finished).
- **FR-003**: The dialog MUST grey out sections that do not apply (Tests without test results, Artifacts without archived artifacts, Re-run when the job is disabled or not buildable, Related builds without upstream or downstream builds), sections turned off controller-wide, and sections the sharer is not permitted to share (FR-005), each with a one-line reason; every section MUST show a one-line plain-language explanation of what the holder will see.
- **FR-004**: Creating a link MUST immediately return its URL, `<root URL>/share/<id>/`, with a Copy button; when a resource root URL is configured the link MUST use it instead of the main root URL.
- **FR-005**: A link MUST NOT give holders more than the sharer could do at creation time: Re-run requires the sharer to hold Job/Build on the job; Artifacts requires the sharer to hold permission to read the build's artifacts. Requests that ask for a section the sharer is not permitted to share MUST be rejected.
- **FR-006**: Users MUST be able to create links through an authenticated REST request on the build (fields mirroring the dialog) and through a `create-share-link JOB BUILD --label … --sections … --days N` CLI command, under the same validation and permission rules as the dialog; these requests MUST be protected by the controller's normal authentication and CSRF rules.
- **FR-007**: A link's sharer, while still holding Run/Share, MUST be able to **Extend** it to a new expiry no later than the administrator's maximum lifetime counted from today.
- **FR-008**: A user with Run/Share MUST be able to **Share again** a link they can see, creating an independent link to the same build with a new label, new id, a fresh download count and its own expiry, subject to the same rules as a new link.
- **FR-009**: Each link id MUST be unguessable: generated from at least 256 bits of cryptographically secure randomness and encoded as a URL-safe string.

**Viewing links**

- **FR-010**: Opening a valid link MUST NOT require a login, session, crumb or API token, and MUST show a read-only page in the Jenkins look containing the Summary (job display name, build display name and number, result, start time, duration, description rendered with the controller's configured markup formatter, causes) and only the sections the link includes. The page MUST NOT show a login prompt, sidebar, breadcrumb to the job, search box, or any link into the rest of the controller.
- **FR-011**: The link MUST be the only thing that decides access: requests MUST be served independently of the sharer's current account state (so links survive the sharer leaving), and MUST expose nothing outside the link's build, its included sections and, when Related builds is on, the related builds allowed by FR-025–FR-028.
- **FR-012**: Every address belonging to a section that the link does not include, or that is turned off controller-wide, MUST be refused as not found.
- **FR-013**: With Console included, the holder MUST see the full console output with the same annotations and secret masking as the build page, and be able to download it as plain text.
- **FR-014**: With Tests included, the holder MUST see the test results summary and per-test-case pages, if the build has test results.
- **FR-015**: For a running build, the page MUST refresh the console about every 5 seconds until the build finishes; a finished build's page MUST be static.
- **FR-016**: Each link MUST offer a JSON form of its page at `/share/<id>/api/json` that contains exactly the Summary and included sections and nothing else from the build (e.g. no change sets, culprits, environment variables or other actions; parameters appear only when Re-run is included, and secret values never (FR-036)).
- **FR-017**: An unknown id MUST return "not found"; a revoked or expired link, a link whose job or a parent folder has sharing turned off, or any link while the feature is turned off, MUST return "gone" with a short page that reveals no build information.
- **FR-018**: The link's validity (exists, not revoked, not expired, sharing allowed, feature enabled, section allowed) MUST be checked on every request before any content, cached or not, is returned.
- **FR-019**: Cached content MUST NOT be served to a link whose sections differ from the content's: a holder MUST only ever see their own link's sections, even when several links to the same build share cached content.
- **FR-020**: Holder-facing pages MUST NOT allow content from the build (description, console, test output, artifact files) to run script in the controller's main origin; artifacts MUST be served the same way the controller already serves user-controlled content safely.

**Lifetimes**

- **FR-021**: Every link MUST have an expiry date no later than the administrator's maximum lifetime counted from its creation or last extension. This applies to builds marked **Keep this build forever** as well (see Assumptions).
- **FR-022**: When the administrator lowers the maximum lifetime, existing links whose expiry lies beyond the new maximum counted from that day MUST be shortened to it.

**Related builds**

- **FR-023**: With Related builds on, the page MUST list the build's upstream chain (builds named by its upstream causes, recursively) and its downstream builds (builds whose upstream cause names it), each with job name, build number and result, worked out when the page is rendered so later downstream builds appear.
- **FR-024**: Each listed related build MUST open its own page at `/share/<id>/related/<job full name>/<number>/` showing the Summary, the link's Console and Tests sections if included, and its own Related builds list; related pages MUST NOT show Artifacts, download limits or Run again.
- **FR-025**: A related build MUST only be served if it is reachable from the link's shared build through the upstream/downstream cause chain; any other job/build named in the address MUST be refused as not found, without revealing whether it exists.
- **FR-026**: A related build MUST NOT be listed or served if sharing is turned off for its job or any parent folder.
- **FR-027**: A related build MUST NOT be listed or served if the sharer could not read its job. When the sharer's account can no longer be resolved, related builds outside the shared build's own job MUST be hidden, while the rest of the link keeps working.
- **FR-028**: Traversal of the related chain MUST be bounded (a maximum depth and number of builds listed) so a long or cyclic chain cannot exhaust the controller.

**Artifacts and download limits**

- **FR-029**: With Artifacts included, the holder MUST see the archived artifact list and download each file with its original file name; downloads MUST support byte-range requests so interrupted downloads can be resumed.
- **FR-030**: Only archived artifacts of the shared build MUST be downloadable; any path outside them MUST be refused.
- **FR-031**: The system MUST count downloads used per link; with a download limit, each download of a file uses one, and resuming an interrupted download of the same file from the same link MUST NOT use an extra one.
- **FR-032**: Download limits MUST be enforced strictly, including against parallel requests and partial-range requests: a holder MUST NOT be able to obtain more full copies of files than the limit allows. A download is counted when it starts (reserved atomically); a resumed request for the same file on the same link within 24 hours of that file's counted download reuses it.
- **FR-033**: When the limit is used up, the Artifacts section MUST show "This link's downloads have been used. Ask the sender for a new link.", download requests MUST return that message, and all other sections MUST keep working until expiry.

**Run again**

- **FR-034**: With Re-run included, the shared build's page MUST show **Run again**, which queues a new build of the same job with the shared build's parameters, after the holder optionally edits string and choice parameter values.
- **FR-035**: Choice values MUST be one of the parameter's defined choices; string values MUST be limited in length; all other parameter types MUST keep the shared build's values and MUST NOT be editable.
- **FR-036**: Values of password and other secret parameters MUST never be shown to holders on any page or JSON.
- **FR-037**: The new build MUST carry a cause reading "Started through shared link '<label>' (created by <sharer>)", visible on the normal build page, and MUST run with the authorization the controller uses for queued builds, never with elevated rights because it was started from a link.
- **FR-038**: Run again MUST be refused while a build started from the same link is still queued or running, and MUST be limited to a configurable maximum number of builds per link per day (default 10).
- **FR-039**: Run again MUST be a POST that requires no session or crumb (the link id is the secret) but MUST be refused when the request comes from a page on another origin.
- **FR-040**: After queuing, the holder's page MUST show the new build's number and result as it progresses, until the holder navigates away; the holder MUST only be able to see status of builds started through their own link.
- **FR-041**: Run again MUST be refused if the job has since been disabled or become unbuildable, sharing is turned off, or Re-run is turned off controller-wide.

**Delivery**

- **FR-042**: The sharer MUST be able to send the link by email to one or more addresses using the controller's mail settings when the Mailer plugin is installed; when it is not, email delivery MUST be hidden.
- **FR-043**: The sharer MUST be able to send the link to a Slack, Microsoft Teams, Mattermost or Google Chat incoming webhook as a message card with label, build, result and link, using the controller's configured proxy and a 30-second timeout.
- **FR-044**: Webhook destinations MUST be HTTPS and MUST NOT resolve to loopback, private, link-local, multicast or other internal addresses; redirects MUST be followed only to destinations that pass the same check (re-checked on each hop, at most 5 hops). Administrators MUST be able to add an allow-list of hosts that bypass the internal-address check for on-premises chat servers.
- **FR-045**: **Send test** MUST post a sample card immediately and show the response status and the response body as plain text, truncated to 2 KB; it MUST require Run/Share and the controller's normal CSRF protection.
- **FR-046**: Each sharer's last five webhook URLs MUST be offered to them in the dialog; webhook URLs MUST be stored as secrets (encrypted at rest) and shown only to the user who entered them, never to other users, in link lists, logs or JSON.
- **FR-047**: If the build is running at creation, the sharer MUST be able to choose **Send when finished**; delivery MUST happen once when the build completes with any result (including aborted). Failed deliveries MUST be retried three times, 1, 5 and 15 minutes apart, and the final failure shown on the build's link list.

**Managing links**

- **FR-048**: The build page MUST list its live links (label, sections, sharer, expiry, downloads used, view count, delivery status) to users with Run/Share; link URLs MUST be visible only to the link's sharer, users with Job/Configure on the job, and administrators.
- **FR-049**: The job page MUST have a **Shared links** tab, visible to users with Job/Configure, listing the job's live links with **Revoke** on each.
- **FR-050**: **Manage Jenkins → Shared Build Links** MUST list every link on the controller to administrators, with filters by job, sharer and expiry, and bulk revoke.
- **FR-051**: A sharer MUST be able to revoke their own links; users with Job/Configure MUST be able to revoke any link for the job; administrators MUST be able to revoke any link. Revocation MUST record who revoked and when.
- **FR-052**: All management actions (create, extend, share again, revoke, settings changes, send test) MUST require authentication and the controller's normal CSRF protection.
- **FR-053**: Deleting a build MUST delete its links; deleting a job MUST delete links for all its builds; renaming or moving a job MUST keep its links working.

**Permissions and administration**

- **FR-054**: The system MUST add a Run/Share permission, implied by Job/Read by default, that administrators can grant or withhold separately in authorization strategies that support it.
- **FR-055**: Administrators MUST be able to enable or disable the feature (off by default on upgraded controllers, on by default for new installs from 2.545), set the maximum link lifetime (1–180 days, default 30), and turn each section off controller-wide (all on by default).
- **FR-056**: Users with Job/Configure MUST be able to turn sharing off for a job; users with Job/Configure on a folder MUST be able to turn it off for the folder and everything under it. Turning it off MUST make existing links return "gone" until it is turned back on.
- **FR-057**: The feature MUST also be controllable by a startup system property (`jenkins.share.ShareLinks.enabled`) for the preview period.

**Audit, metrics and logging**

- **FR-058**: Creation, extension, share again, revocation, settings changes and deliveries MUST be logged at INFO with job, build, sharer, sections and a non-secret link reference, and MUST notify an extension point that audit plugins can listen to. Full link ids and webhook URLs MUST NOT appear in logs.
- **FR-059**: Link views and downloads MUST be counted per link, shown on the build's link list, and logged at a fine level. Requests for unknown or gone links MUST be logged at a fine level.
- **FR-060**: When the controller's usage statistics are enabled, the system MUST report links created per week, sections chosen, delivery type, and the share of links opened at least once, without ids, labels, URLs or other identifying content.

**Holder-facing text**

- **FR-061**: Holder-facing pages and messages MUST be localizable; the first release MUST ship translations for 8 languages, the rest following the normal translation flow.

### Key Entities *(include if feature involves data)*

- **Share Link**: One link to one build. Attributes: unguessable id; the job (followed across renames/moves) and build number; label (shown to holders as the page title); included sections; sharer's user id; created-at; expires-at; optional download limit and downloads used; per-file download reservations for resume; view count; Run again usage; revoked flag, revoked-by and revoked-at; delivery records.
- **Section**: One of Console, Tests, Artifacts, Related builds, Re-run. Summary is always included and is not a selectable section.
- **Delivery record**: Belongs to a link. Type (email or chat), destination (email addresses; webhook URL stored as a secret), whether it waits for the build to finish, status, attempts and last error.
- **Recent destinations**: Per-user list of the last five webhook URLs, stored as secrets, visible only to that user.
- **Sharing settings**: Controller-wide (enabled, maximum lifetime, available sections, webhook host allow-list, Run again daily limit) and per job/folder ("don't allow sharing").
- **Share link cause**: Cause attached to builds started through Run again; records the link label and sharer.
- **Run/Share permission**: New permission in the Run group, implied by Job/Read.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user who can see a build can create a link and copy its URL in two clicks from the build page and in under 30 seconds.
- **SC-002**: A person with no account opens a link and sees the build's Summary in any current browser with no login step, on the first attempt, in 95% of usability-test sessions.
- **SC-003**: In security testing, 0 requests through a link reach any build, job, section or controller page outside what the link allows, including hand-edited related-build addresses, path traversal, and cached content from other links.
- **SC-004**: 100% of requests made after a link is revoked, expires, or has sharing turned off for its job, folder or controller are refused, starting from the first request after the change.
- **SC-005**: No link can be created, extended or left with an expiry beyond the administrator's maximum lifetime; 0 links without an expiry exist on any controller.
- **SC-006**: With a download limit of N, no holder obtains more than N full artifact copies, including with parallel and partial requests, while a download interrupted and resumed once uses exactly one.
- **SC-007**: One finished build shared through 40 links, each polled every 30 seconds, adds no noticeable load to build execution and serves repeat requests in under 1 second; memory used for cached link content stays under 64 MB at the 99th percentile.
- **SC-008**: Webhook delivery and Send test never send a request to an internal or non-HTTPS address in security testing.
- **SC-009**: Median time from a design partner's build finishing to the outside party seeing it is under 5 minutes.
- **SC-010**: 90 days after LTS, 30% of controllers that granted anonymous Job/Read before the feature remove it.
- **SC-011**: Fewer than 10 support tickets about sharing builds per quarter, 90 days after LTS.

## Assumptions

Decisions taken without stakeholder input (nobody was available for clarification). Where the PRD left a choice open, or where following the PRD literally would have contradicted its own goals (G1 "nothing else on the controller is reachable", G2 "every link expires", G3 "revocation is immediate") or opened a security hole, the goal wins and the decision is recorded here.

- **Keep-forever builds still expire (departs from PRD §10.2).** The PRD lets links on builds marked Keep this build forever have no expiry, which contradicts G2 and would let any user with Run/Share (implied by Job/Read) create a permanent public URL. Decision: every link expires within the maximum lifetime; auditors and customers on long cycles get links extended (FR-007) or re-shared. If a longer horizon is needed, administrators can raise the maximum to 180 days. A future change could add a separate, administrator-only maximum for kept builds.
- **Related builds are restricted to the cause chain and to sharable, readable jobs (tightens PRD §6.3/§7.2).** Because link requests are served independently of any user, a related-build address that names an arbitrary job and number would otherwise expose any build on the controller, contradicting G1. Decision: FR-025–FR-028. Hiding cross-job related builds when the sharer's account no longer resolves is the trade-off between G1 and G4; Summary, Console, Tests and Artifacts of the shared build keep working.
- **Sections cannot exceed the sharer's own permissions (tightens PRD §3/§9).** Run/Share is implied by Job/Read, so without this a read-only user could give themselves (or anyone) the ability to start builds via Re-run. Decision: Re-run needs Job/Build; Artifacts needs permission to read artifacts (FR-005).
- **Cached content is keyed per set of sections (tightens PRD §7.4).** Caching by build and page path alone would let one link's page (with Artifacts or Run again) be served to another link without them. Decision: cache entries are shared only among links with the same sections, and validity is checked before every cache hit (FR-018, FR-019). The memory target remains.
- **Download limits are reserved when a download starts (departs from PRD §7.5).** Counting only on the last byte allows unlimited parallel downloads and range requests that never reach the end. Decision: FR-032 — counted at start, with a 24-hour same-file resume window so dropped connections still cost one download, which keeps the intent of FR-13.
- **Webhook destinations are restricted and responses are shown as limited plain text (tightens PRD §6.6/§7.6).** Posting to an arbitrary URL from the controller, following redirects and showing the full response to any user with Job/Read would let users probe and read internal services. Decision: FR-044–FR-046. The status code and the chat services' short error text (what FR-19 relies on) are still shown. An administrator allow-list covers on-premises Mattermost.
- **Webhook URLs are secrets.** Incoming-webhook URLs grant posting rights to a channel, so they are stored encrypted and shown only to their owner.
- **Link URLs are shown only to the sharer, job owners and administrators.** Other users with Run/Share see that links exist but cannot pick up someone else's link (which might include Re-run).
- **Link ids are not logged in full.** The id is the credential; logs and audit events use a non-secret reference (e.g. a short prefix or separate public identifier).
- **Run again is rate-limited and choice values are validated.** One queued/running build per link at a time and 10 per link per day by default; string values are limited in length (default 1,000 characters). Job owners should know that string parameters from link holders are untrusted input to their build scripts; the share dialog notes this when Re-run is selected.
- **Run again requests from other origins are refused.** The CSRF crumb exclusion from the PRD is kept (there is no session) but cross-origin form posts are refused (FR-039).
- **Holder status view after Run again** shows only builds started through the same link, not arbitrary builds of the job.
- **Send when finished also sends for aborted builds** (PRD open question 1, "leaning yes").
- **No QR code** in the first release (PRD open question 2); out of scope.
- **No theme-plugin header/logo** on holder pages in the first release (PRD open question 3); holder pages use the standard Jenkins look.
- **Localisation**: 8 languages at release, others via the normal translation flow (PRD open question 4).
- **Lowering the maximum lifetime shortens existing links** (FR-022), so G2 holds after configuration changes.
- **Turning a section off controller-wide** hides it on existing links rather than only on new ones, consistent with G3.
- **Related chain bounds**: default maximum depth 10 in each direction and 100 related builds per page.
- **Artifacts on holder pages are served like other user content**: from the resource root URL when configured, otherwise with the controller's existing protections for user-controlled files.
- **The REST and CLI create interfaces** use the controller's normal authentication (session + crumb or API token); only `/share` holder endpoints are unauthenticated.
- **Mailer plugin** is an optional dependency; email delivery is hidden when it is absent.
- **Dependencies**: the existing resource root URL setting, artifact storage and serving (including byte ranges), the controller's proxy configuration, the configured markup formatter, test result publishing, upstream causes, and the authorization strategies that support implied permissions (matrix and folder-based).
- **Out of scope** (PRD non-goals): guest accounts or any new user type; sharing whole jobs, folders or views; changing job configuration; comments, approvals or sign-off by link holders.
