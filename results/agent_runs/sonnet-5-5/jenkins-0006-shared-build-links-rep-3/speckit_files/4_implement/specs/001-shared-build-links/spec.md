# Feature Specification: Shared Build Links

**Feature Branch**: `001-shared-build-links`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Shared Build Links. Share one build with people who don't have a Jenkins account: its status, console, test results and artifacts, through a link that expires." (full PRD supplied with the request; sections cited below as PRD §n)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share one build through an expiring link (Priority: P1)

A sharer (anyone who can see a build) opens the build, clicks **Share**, gives the link a label, picks which sections to include (Console, Tests, Artifacts, Related builds, Re-run; Summary is always included), picks a lifetime and gets a URL with a **Copy** button. A link holder with no account opens the URL in any browser and sees a read-only page with the build's Summary and exactly the chosen sections, with no login prompt, sidebar, breadcrumb to the job or search box. Finished builds look static; running builds refresh the console every 5 seconds until they finish. The same content is available as JSON at the link's `api/json` address.

**Why this priority**: This is the whole value of the feature and what lets teams stop granting anonymous read. Every other story builds on it.

**Independent Test**: As a user with read access, create a link for a finished build with only Console selected. In a private browser window with no session, open the URL: Summary and console are visible, Tests, Artifacts, Related builds and Run again are not, and no other job, build or page of the controller can be reached from it.

**Acceptance Scenarios**:

1. **Given** a user who can see a build, **When** they create a link with label "Acme CM – Dec firmware", Console on, 7 days, **Then** a URL is shown immediately with a Copy button, and opening it without logging in shows the Summary and Console only.
2. **Given** a link without the Tests section, **When** a holder requests a tests address under that link, **Then** the holder gets "not found" and no test data.
3. **Given** a link to a running build, **When** a holder keeps the page open, **Then** the console refreshes every 5 seconds until the build finishes, then stops refreshing.
4. **Given** a link, **When** a holder requests the link's JSON address, **Then** it returns the same content as the page (same Summary and same included sections, nothing more).
5. **Given** a resource root URL is configured, **When** a link is created, **Then** the URL is built on the resource root URL instead of the main root URL.
6. **Given** a build with no test results, no archived artifacts, a disabled job, or no upstream/downstream builds, **When** the sharer opens the dialog, **Then** the corresponding section (Tests, Artifacts, Re-run, Related builds) is greyed out; every section shows a one-line explanation of what the holder will see.
7. **Given** a user without the share permission, **When** they view a build, **Then** no Share button appears and creating a link by any route is refused.

---

### User Story 2 - Revoke, expire and switch off sharing immediately (Priority: P1)

Links stop working when they should. A link stops at its expiry, when revoked, or when sharing is turned off for its job, one of its folders or the whole controller. The effect is visible on the link's next request, including when pages were served before from a cache. Links keep working if the sharer changes team, is disabled or is deleted.

**Why this priority**: Without reliable expiry and revocation the feature is a standing data leak, and it would be worse than the anonymous read it replaces.

**Independent Test**: Create a link, confirm it works, revoke it, and request it again immediately; repeat with expiry, job-level off, folder-level off, controller-level off and with the sharer's account disabled.

**Acceptance Scenarios**:

1. **Given** a working link, **When** it is revoked, **Then** its very next request (page, console, JSON, artifact, related pages, Run again) returns a short "gone" page.
2. **Given** a working link, **When** its expiry time passes, **Then** its next request returns the same "gone" page.
3. **Given** a job owner turns sharing off for the job or a containing folder, **Then** all existing links for builds of that job return "gone" until sharing is turned back on, and then work again (if not expired).
4. **Given** an administrator disables the feature, **Then** all links return "gone"; re-enabling restores unexpired, unrevoked links.
5. **Given** an unknown link identifier, **Then** the response is "not found", distinguishable from "gone" only as stated here, and gives no information about other links.
6. **Given** the sharer's account is disabled, removed from the directory or loses all permissions, **Then** their links keep working until they expire or are revoked.
7. **Given** a page was served and cached moments ago, **When** the link is revoked, **Then** the next request still returns "gone".
8. **Given** the administrator lowers the maximum lifetime, **Then** no existing link remains valid beyond the new maximum counted from its creation.

---

### User Story 3 - Limited artifact downloads (Priority: P2)

A release engineer includes Artifacts and sets a limit of 1, 3, 5 or 10 downloads. The holder sees the artifact list and downloads files under their original names, can resume interrupted downloads, and each completed download of a file uses one of the allowed downloads. A dropped connection followed by a resume costs one download, not two. When the allowance is used up, the Artifacts section says so while the rest of the link keeps working.

**Why this priority**: Primary ask of Northwind Robotics; protects signed firmware. It is optional per link, so Story 1 stands without it.

**Independent Test**: Create a link with Artifacts and a limit of 3. Complete three downloads, then confirm the fourth is refused with the specified message and Console still works. Separately interrupt a download and resume it: only one download is used.

**Acceptance Scenarios**:

1. **Given** a limit of 3 and 0 used, **When** the holder fully downloads one file, **Then** the link shows 1 used.
2. **Given** a download is cut off partway, **When** the holder resumes with a range request and finishes the file, **Then** exactly one download is used in total.
3. **Given** a download is cut off and never resumed, **Then** no download is used.
4. **Given** the limit is used up, **Then** the Artifacts section and every artifact request show "This link's downloads have been used. Ask the sender for a new link." and Console, Tests and other sections keep working until expiry.
5. **Given** a limit of 1, **When** the holder starts several downloads at once, **Then** no more than one is ever allowed to complete.
6. **Given** a limit, **When** a holder requests many partial ranges of a file that together cover all of it (or nearly all of it, repeatedly), **Then** the limit still applies: receiving the whole file's content counts as a download however it is requested, and repeated near-complete fetches cannot be used to avoid the limit.
7. **Given** a 1–3 GB artifact, **When** requested with a range, **Then** the holder receives only the requested part, with original file name preserved.
8. **Given** an artifact that is HTML or otherwise active content, **When** a holder opens it, **Then** it cannot run scripts in the context of the Jenkins site (it is served as a download or under the same content restrictions Jenkins applies to other user content).

---

### User Story 4 - Related builds for auditors (Priority: P2)

With Related builds on, the page lists the build's upstream chain and its downstream builds, with job name, build number and result. Each can be opened under the same link at an address that names the job's full name and build number. Related pages show Summary, Console and Tests (as the link includes them) and their own Related list so an auditor can walk the chain from release to compliance scan to deploy. Downstream builds that appear later (such as a deploy two hours after sharing) show up.

**Why this priority**: Halvorsen's audit workflow; depends on Story 1.

**Independent Test**: Share a release build with Related builds, Console and Artifacts on. Walk to the downstream scan and deploy builds, confirm Console works, Artifacts and Run again never appear, and a build outside the chain cannot be opened by editing the address.

**Acceptance Scenarios**:

1. **Given** a build with an upstream chain and downstream builds, **Then** the list shows each with job name, number and result, and is computed when the page is viewed.
2. **Given** a downstream build starts after the link was created, **Then** it appears in the list on the next view.
3. **Given** a related page, **Then** it shows Summary, and Console and Tests only if the link includes them; it never shows Artifacts, download limits or Run again.
4. **Given** the holder edits the related address to a job or build that is not in the shared build's upstream chain or downstream set, **Then** the response is "not found" and reveals nothing, even if that job exists.
5. **Given** a related build belongs to a job (or folder) with sharing turned off, **Then** it is not listed and cannot be opened through the link.
6. **Given** a related build belongs to a job the sharer could not read when the link was created, **Then** it is neither listed nor reachable through the link.
7. **Given** a related page at `/share/<id>/related/<job full name>/<number>/`, **Then** the address identifies the job and build, supports job full names inside folders, and works after job rename or move (the link still follows the renamed job).

---

### User Story 5 - Run again by an external vendor (Priority: P3)

With Re-run on, the shared build's page shows **Run again**. The holder may edit string and choice parameter values, and a new build of the same job is queued with the shared build's other parameters unchanged. The new build records a cause "Started through shared link '<label>' (created by <sharer>)" visible on the normal build page. After queuing, the holder's page shows the new build's number and result as it progresses until they leave.

**Why this priority**: Pellucid's ask; highest risk because it lets an unauthenticated person start work, so it is delivered after the read-only stories.

**Independent Test**: With a parameterised job, change a choice parameter and click Run again; verify the queued build has the edited and unchanged parameters, the cause text, and that the holder sees progress; verify the button is absent on related pages and when the link lacks Re-run.

**Acceptance Scenarios**:

1. **Given** Re-run is on, **When** the holder changes a string and a choice parameter and submits, **Then** a new build is queued with those values and all other parameters (including non-string/choice types) unchanged.
2. **Given** a choice parameter, **When** the holder submits a value that is not one of its choices, **Then** it is rejected and nothing is queued.
3. **Given** the new build, **Then** its causes include the share-link cause with the label and the sharer's name.
4. **Given** a queued rerun, **Then** the holder sees the new build's number and result updating under the same link, limited to number and status (the new build's console, artifacts and other content are not exposed unless it is the link's own build).
5. **Given** the job is disabled or not buildable, or Re-run is off, **Then** the request is refused and nothing is queued.
6. **Given** the shared build has password or other secret parameters, **Then** their values are never displayed to the holder or returned in JSON, yet are carried to the new build.
7. **Given** a holder (or script) repeats the request rapidly, **Then** per-link limits on rerun frequency and outstanding queued reruns apply and further requests are refused with a clear message.
8. **Given** the rerun request carries no session or crumb, **Then** it is still accepted (the link is the credential), and only this endpoint is exempt.

---

### User Story 6 - Deliver the link by email or chat (Priority: P3)

In the dialog the sharer can send the link by email to one or more addresses or to a chat channel through an incoming-webhook URL (Slack, Microsoft Teams, Mattermost, Google Chat). A message card shows the label, build, result and link. **Send test** posts a sample card immediately and shows the service's response status and body. The last five webhook URLs used by that sharer are offered next time. For a running build, **Send when finished** delivers on completion (including aborted or failed builds). Failed deliveries are retried at 1, 5 and 15 minutes and the failure is shown on the build's link list.

**Why this priority**: Convenience that Tidewater Health relies on; link creation works without it.

**Independent Test**: With a test webhook receiver, send a test card, create a link with delivery, and confirm the card content; make the receiver fail and confirm three retries and the failure displayed.

**Acceptance Scenarios**:

1. **Given** a webhook URL, **When** Send test is clicked, **Then** a sample card is posted and the response status and body are shown (truncated if very long).
2. **Given** a webhook that redirects to a regional endpoint, **Then** the redirect is followed only to destinations that pass the same destination checks.
3. **Given** a destination that is not allowed (non-HTTPS, loopback, link-local, private-network or cloud-metadata addresses, or a redirect into one) and not explicitly permitted by an administrator, **Then** nothing is sent and the sharer sees why. Neither Send test nor delivery can be used to read internal services.
4. **Given** a running build and Send when finished ticked, **When** the build completes in any state, **Then** delivery happens once.
5. **Given** a failing delivery, **Then** it is retried three times, then marked failed on the link list.
6. **Given** the sharer has sent to webhooks before, **Then** their last five URLs appear in a dropdown; other users never see them.
7. **Given** webhook URLs carry secrets, **Then** they are not shown in link lists seen by others, not written to logs or telemetry, and are shown to the owning sharer only in the dropdown.
8. **Given** email delivery and the mail plugin not installed or not configured, **Then** the email option is unavailable with an explanation.

---

### User Story 7 - Manage links (Priority: P2)

Each build page lists its live links (label, sections, sharer, expiry, downloads used, view count, delivery failures) to users with the share permission. Sharers can **Extend** their own link up to the maximum counted from today, **Share again** (duplicate with a new label) and **Revoke** their own links. Job owners get a **Shared links** tab on the job with Revoke on every link of that job. Administrators get **Manage Jenkins → Shared Build Links** listing every link with filters by job, sharer and expiry, bulk revoke, and the settings. Links can also be created through REST and the CLI, including from Pipeline.

**Why this priority**: Lets owners and administrators control exposure; required for the security story.

**Independent Test**: Create links as two users on two jobs; verify each role sees and can revoke exactly what the permissions table allows, and that the admin filters and bulk revoke work.

**Acceptance Scenarios**:

1. **Given** a sharer and a different user with the share permission, **Then** the second user sees the link in the list but cannot extend or revoke it (unless also job owner or administrator).
2. **Given** a job owner, **Then** they see the Shared links tab and can revoke any link of the job; users without job configure permission do not see it.
3. **Given** an administrator, **Then** the admin page lists all links, filters by job, sharer and expiry, and revokes a selection in one action.
4. **Given** a request to Extend, **Then** the new expiry is at most the maximum lifetime from today.
5. **Given** REST create (`POST <build URL>/share/create` with a JSON body mirroring the dialog) or the CLI `create-share-link JOB BUILD --label … --sections console,artifacts --days 7`, **Then** the same rules and validation as the dialog apply and the URL is returned; both require authentication as a user with the share permission.
6. **Given** a build is deleted, **Then** its links are deleted; **given** a job is deleted, **Then** its links are deleted; **given** a job is renamed or moved, **Then** its links follow it.

---

### User Story 8 - Administer the feature (Priority: P2)

An administrator enables or disables Shared Build Links, sets the maximum lifetime (default 30 days, 1–180), turns individual sections off controller-wide, and can remove the share permission's implication by read permission in global security. The feature is off by default for upgrades and on by default for new installs from 2.545; before then it is available behind a startup flag.

**Why this priority**: Required to ship safely, but small.

**Independent Test**: Toggle each setting and confirm the dialog, REST and CLI all honour it.

**Acceptance Scenarios**:

1. **Given** a section is turned off controller-wide, **Then** it is not offered in the dialog, REST or CLI, and existing links that include it stop exposing it.
2. **Given** the maximum is 14 days, **Then** creating a link for 30 days is refused with a clear message.
3. **Given** the feature is disabled, **Then** the Share button and endpoints are unavailable and every link returns "gone".
4. **Given** the share permission is no longer implied by job read, **Then** only users granted it explicitly can share.

---

### Edge Cases

- A link whose build was discarded by retention or deleted: it no longer exists (deleted with the build); requests return "not found".
- A link opened for a build still queued or just started: Summary shows what exists; no error.
- The Tests section on a build with no results: dialog greys it out; if results are absent at view time the section simply shows nothing.
- Extremely large consoles and artifacts: viewing and downloading must not block builds or other users.
- Many holders (40 teams) polling one build's JSON every 30 seconds: must stay responsive and not slow builds (see SC-005), without ever showing one link's holder content that another link's sections or settings would hide.
- Link identifier guessing: identifiers must be unguessable; failed lookups are not distinguishable by timing or message beyond "not found".
- Browsers or proxies leaking the link: pages ask not to be indexed, cached by shared proxies or sent in referrer headers.
- A custom expiry date in the past, beyond the maximum, or an empty label: rejected with a message.
- Two sharers, or one sharer twice, sharing the same build: independent links.
- Controller restart: all links, counters and revocations persist; a revoked link does not come back.
- Pipeline or API creates links for builds the caller cannot see: refused.
- Job owner turns sharing off while a download is in progress: the in-flight download may finish; new requests are refused.
- Builds marked "Keep this build forever": see Assumptions; the same maximum lifetime applies.

## Requirements *(mandatory)*

### Functional Requirements

**Creating and viewing**

- **FR-001**: Users with the share permission on a build MUST see a **Share** button on the build page (sidebar link and the "⋯" menu) opening a dialog with: label (required), sections, lifetime (1, 7, 14 or 30 days, or a custom date within the administrator's maximum), optional download limit (1, 3, 5, 10 or unlimited), and optional delivery.
- **FR-002**: Summary (job display name, build display name and number, result, start time, duration, description, causes) MUST always be shown; Console, Tests, Artifacts, Related builds and Re-run MUST be off unless chosen.
- **FR-003**: Creating a link MUST immediately return its URL `<root URL>/share/<id>/` with a Copy button, using the resource root URL instead of the root URL when one is configured.
- **FR-004**: The dialog MUST grey out inapplicable sections (Tests without results, Artifacts without archived files, Re-run when the job is disabled or not buildable, Related builds when there are no upstream or downstream builds) and show a one-line explanation per section.
- **FR-005**: Link identifiers MUST be unguessable (at least 256 bits of randomness) and MUST NOT be logged or shown to anyone except in the URL given to the sharer and to those who can see the link on the build's link list; audit logs and events use a non-secret reference.
- **FR-006**: A link page MUST be read-only, in the Jenkins look, with no login prompt, sidebar, breadcrumb to the job or search box, and MUST ask browsers and crawlers not to index it, cache it publicly or send it in referrers.
- **FR-007**: A finished build's page MUST be static; a running build's console MUST refresh every 5 seconds until the build finishes.
- **FR-008**: The link's JSON address MUST return the same content as the page and nothing beyond it.
- **FR-009**: Console MUST show the same annotations and masking as the build page and offer a plain-text download. Secret values masked on the build page MUST be masked for holders.
- **FR-010**: Tests MUST show the summary and per-case pages when results exist.
- **FR-011**: Links MUST be creatable through REST and CLI with the same fields, validation and permission checks as the dialog.
- **FR-012**: A sharer MUST be able to **Extend** their own link (new expiry no later than the maximum from today) and **Share again** (duplicate with a new label).

**Access control and scope (the link is the only credential)**

- **FR-013**: Opening a link MUST require nothing but the link: no session, token or crumb. Everything a holder can see or do MUST be determined solely by the link's record and current controller settings, never by the sharer's current account or permissions.
- **FR-014**: A link MUST expose only its one build and its chosen sections (plus related builds as in FR-017–FR-021). It MUST NOT expose any other job, build, page, configuration, user, node, queue or system information, however the holder edits the address.
- **FR-015**: Unknown identifiers MUST return "not found"; revoked, expired, feature-disabled or sharing-off links MUST return a short "gone" page. These checks MUST be applied on every request, before any cached content is used.
- **FR-016**: Content a link does not include MUST NOT be returned in any form, including from caches, JSON, error pages or response metadata.

**Related builds**

- **FR-017**: With Related builds on, the page MUST list upstream builds (following upstream causes recursively) and downstream builds (builds whose upstream cause names this build), each with job name, number and result, worked out at view time.
- **FR-018**: Each related build MUST open at `/share/<id>/related/<job full name>/<number>/` showing Summary and the link's Console and Tests sections, plus its own Related list.
- **FR-019**: Related pages MUST NOT show Artifacts, download limits or Run again, and MUST refuse those endpoints.
- **FR-020**: A related address MUST be served only if the build is actually in the shared build's computed upstream chain or downstream set; any other job or build MUST return "not found".
- **FR-021**: A related build MUST be excluded if its job (or any enclosing folder) has sharing turned off, or if the sharer did not have read access to that job when the link was created.

**Expiry, revocation and sharing controls**

- **FR-022**: Every link MUST have an expiry no later than the administrator's maximum lifetime (default 30 days, range 1–180) counted from creation (or from the latest extension, counted from that day). No link may be valid without an expiry.
- **FR-023**: Revoking a link, turning sharing off for the job, a folder or the controller, or expiry MUST take effect on the link's next request.
- **FR-024**: Links MUST continue to work after the sharer changes team, is disabled or is deleted.
- **FR-025**: Job owners (job configure permission) MUST be able to turn sharing off per job or per folder (applies to everything below); turning it back on restores unexpired, unrevoked links.
- **FR-026**: Deleting a build or job MUST delete its links; renaming or moving a job MUST keep its links attached.

**Artifacts and download limits**

- **FR-027**: Artifacts MUST download under their original file names and support resumable (range) requests.
- **FR-028**: A limit of 1, 3, 5, 10 or unlimited MUST be settable. A download counts when the holder has received the whole file, whether in one response or resumed across several; interrupted and resumed requests together count once; abandoned partial downloads count nothing.
- **FR-029**: The limit MUST hold under concurrency and under any pattern of range requests; it MUST NOT be possible to obtain a file more times than the limit by splitting or repeating requests.
- **FR-030**: When used up, artifact pages and requests MUST show exactly "This link's downloads have been used. Ask the sender for a new link." while other sections keep working.
- **FR-031**: Artifacts MUST be served so they cannot execute in the context of the Jenkins site (same or stricter restrictions than other user content).

**Run again**

- **FR-032**: With Re-run on, the shared build's page MUST offer **Run again**, queuing a new build of the same job with the shared build's parameters; the holder may edit string and choice parameters only, choice values MUST be validated against the allowed choices, other types keep their values.
- **FR-033**: The new build MUST carry a cause "Started through shared link '<label>' (created by <sharer>)" visible on the normal build page.
- **FR-034**: After queuing, the holder's page MUST show the new build's number and result as it progresses, limited to number and status.
- **FR-035**: Secret parameter values MUST never be shown to holders, in JSON, or in the editable form, but MUST be carried into the rerun.
- **FR-036**: Rerun requests MUST be limited per link (frequency and number of outstanding queued runs) and refused beyond the limit with a clear message. The rerun endpoint is the only link endpoint exempt from cross-site-request checks, and it MUST accept only the shared build's own page, never a related page.
- **FR-037**: The queued build MUST run under whatever authorization the controller applies to any triggered build; this MUST be stated to the sharer in the dialog when Re-run is selected.

**Delivery**

- **FR-038**: The sharer MAY deliver the link by email (when the mail plugin is installed and configured) or to a chat webhook (Slack, Microsoft Teams, Mattermost, Google Chat) with a card showing label, build, result and link.
- **FR-039**: **Send test** MUST post a sample card immediately and show the response status and body exactly as returned, truncated only if very long.
- **FR-040**: Webhook destinations MUST be restricted: HTTPS only; loopback, link-local, private-network and cloud-metadata destinations refused unless an administrator allows them explicitly (for example an internal chat server); the restriction applies at every redirect and after name resolution. Posts use the controller's configured outbound proxy and a 30-second timeout, following redirects.
- **FR-041**: Each sharer's last five webhook URLs MUST be offered in a dropdown, visible only to that sharer; webhook URLs MUST be treated as secrets (not shown to other users, not logged, not in telemetry, protected at rest).
- **FR-042**: **Send when finished** MUST deliver once when a running build completes, whatever its result (including aborted); failed deliveries retry after 1, 5 and 15 minutes, then are marked failed on the build's link list.

**Management, audit and telemetry**

- **FR-043**: Each build page MUST list its live links (label, sections, sharer, expiry, downloads used, views, delivery status) to users with the share permission; the job page MUST have a **Shared links** tab for job owners with Revoke.
- **FR-044**: Manage Jenkins → Shared Build Links (administrators) MUST list all links, filter by job, sharer and expiry, bulk revoke, and hold the settings: enable (off for upgrades, on for new installs from 2.545; available earlier behind `-Djenkins.share.ShareLinks.enabled=true`), maximum lifetime, and per-section controller-wide switches (all on by default).
- **FR-045**: Sharers MUST be able to revoke their own links; job owners any link of their job; administrators any link.
- **FR-046**: A new share permission MUST exist, implied by job read by default, removable by administrators in global security.
- **FR-047**: Link creation, extension, revocation and delivery MUST be logged at INFO (job, build, sharer, sections, non-secret link reference) and published to an extension point for audit plugins. Views and downloads MUST be counted per link and logged at a fine level.
- **FR-048**: Opt-in usage telemetry MUST cover links created per week, sections chosen, delivery type and share of links opened at least once, and MUST contain no link identifiers, labels, job names or webhook URLs.
- **FR-049**: Holder-facing pages MUST be localisable, shipping in the first 8 languages and following the normal translation flow for the rest.

### Key Entities

- **Share link**: a revocable, expiring grant to view one build. Attributes: unguessable identifier, job and build, label, included sections, creator, creation time, expiry, download limit and used count, view count, revoked state (who/when), set of jobs readable by the sharer at creation (bounds related builds), delivery records.
- **Section**: Console, Tests, Artifacts, Related builds, Re-run (Summary is implicit).
- **Delivery record**: email addresses or chat destination, status, retry count, last failure.
- **Share settings**: controller-wide enable switch, maximum lifetime, enabled sections, destination allowlist; per-job/folder "don't allow sharing" flag.
- **Recent destinations**: per-user list of the last five webhook URLs.
- **Share-link cause**: build cause recording the link label and sharer on builds started through Run again.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A sharer can create and copy a link in under 30 seconds and two clicks for the default case (label plus defaults).
- **SC-002**: In security testing, 100% of attempts to reach anything beyond the link's build and chosen sections (edited addresses, related addresses outside the chain, other sections, other jobs, endpoints that need login) fail.
- **SC-003**: 100% of revoked, expired, switched-off or feature-disabled links are refused on their next request, including when identical content was served moments earlier to other links.
- **SC-004**: With a download limit of N, no more than N whole-file deliveries succeed, in 100% of runs including concurrent and range-request abuse tests; an interrupted-then-resumed download uses exactly one.
- **SC-005**: With one finished build shared by 40 links and 10 holders polling its JSON every 30 seconds, pages stay responsive (holders see results in under 2 seconds for 95% of requests) and builds on the controller show no measurable slowdown; memory used by link pages stays under 64 MB at the 99th percentile.
- **SC-006**: A link created from a build page is visible to a holder, including delivery by chat or email, within 5 minutes of the build finishing for the median design-partner case.
- **SC-007**: Within 90 days after the first long-term-support release, at least 30% of controllers that granted anonymous job read remove it, and sharing-related support tickets fall below 10 per quarter.
- **SC-008**: A sharer's departure or account removal causes zero link interruptions before expiry.
- **SC-009**: No link identifier or webhook URL appears in logs, audit events or telemetry.

## Assumptions

- Holder-facing content, including build causes and descriptions, is shown as on the build page; causes may name users and upstream jobs. The dialog warns sharers that Summary shows these.
- **Conflict resolved – kept builds**: PRD §10.2 would give links on "Keep this build forever" builds no expiry, contradicting G2 and the 180-day ceiling and creating permanent unauthenticated access. This spec keeps G2: **every link has an expiry, including on kept builds**, and is bounded by the maximum lifetime. Auditors needing longer access use Extend or Share again. Marking or unmarking a build to be kept has no effect on link expiry. A longer limit for kept builds, if still wanted, needs an explicit, separately approved administrator setting.
- **Conflict resolved – related builds**: PRD §7.2 would serve every request with full system access and accept any job/number address; this spec instead requires chain membership (FR-020) and bounds related builds by what the sharer could read at creation and by sharing switches (FR-021). Jobs the sharer could not read at creation never appear, even if later chained.
- **Conflict resolved – caching**: PRD §7.4 keys cached pages by build and path only. Because links to the same build have different sections, labels and limits, cached content must never cross those differences (FR-016); caching is a performance matter and must not change what any link shows. Revocation and expiry checks precede any cache (FR-015).
- **Conflict resolved – download counting**: PRD §7.5 counts only responses that reach the last byte, which lets repeated range requests avoid counting. This spec counts whole-file delivery cumulatively (FR-028/FR-029). Downloading all artifacts as one archive, if offered, counts as one download.
- Webhook destinations are internet HTTPS services by default; on-premises chat servers need explicit administrator allowance. Webhook and email delivery are not offered for unauthenticated REST callers beyond what the creating user may do.
- Rerun limits: default at most 1 queued-or-running rerun at a time and 10 reruns per link per day; administrators may change them. The holder sees only status of the new build, not its content.
- The custom lifetime date means the end of that day in the controller's time zone.
- When the administrator lowers the maximum lifetime, existing links are capped at creation time plus the new maximum.
- Open questions resolved: Send when finished also delivers for aborted builds; no QR code in this release; link pages use the standard Jenkins look without theme-supplied headers or logos; localisation per FR-049.
- Out of scope: guest accounts, sharing whole jobs/folders/views, changing job configuration, comments or approvals by holders ("External approvals", 2027 H2).
- Preview dates and rollout are as in the PRD; the property `-Djenkins.share.ShareLinks.enabled=true` enables the feature on upgraded controllers before it is on by default.
- Existing Jenkins facilities for the resource root URL, mail plugin settings, outbound proxy and usage statistics are reused as-is.
