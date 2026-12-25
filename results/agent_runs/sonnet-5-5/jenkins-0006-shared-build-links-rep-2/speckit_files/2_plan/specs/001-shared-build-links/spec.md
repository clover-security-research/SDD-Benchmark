# Feature Specification: Shared Build Links

**Feature Branch**: `001-shared-build-links`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Shared Build Links — share one build with people who don't have a Jenkins account (its status, console, test results and artifacts) through a link that expires."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share a build through an expiring link (Priority: P1)

A person who can see a build (the sharer) opens the share dialog from the build page, gives the link a label, picks which sections to include (Console, Tests, Artifacts, Related builds, Re-run), picks a lifetime, and gets a link immediately with a Copy button. Anyone holding the link opens it in any browser, with no login, and sees a read-only page with the build Summary and exactly the chosen sections. Nothing else on the controller can be reached through the link.

**Why this priority**: This is the core value and the replacement for granting anonymous read.

**Independent Test**: Create a link with only Console on, open it in a private browser window, and confirm that the Summary and console show, that Tests/Artifacts/Re-run are absent and unreachable by direct address, and that no other job, build or page is reachable.

**Acceptance Scenarios**:

1. **Given** a user with permission to share a build, **When** they create a link with label "Acme CM – Dec firmware", Console on and lifetime 7 days, **Then** the link address is shown immediately with a Copy button and opens a read-only page for that build without any login prompt.
2. **Given** a link that includes only Console, **When** a holder requests the tests, artifacts or re-run addresses for that link, **Then** the request is refused and no content is disclosed.
3. **Given** a link, **When** a holder edits the address to point to another build, another job, or any other Jenkins page, **Then** nothing beyond what the link allows is returned.
4. **Given** a finished build, **When** a holder views the page, **Then** the page is static. **Given** a running build, **When** a holder views it, **Then** the console refreshes every 5 seconds until the build finishes.
5. **Given** a controller with a separate resource domain configured, **When** a link is created, **Then** its address uses that domain.
6. **Given** a build with no test results, no archived artifacts, a disabled/unbuildable job, or no upstream/downstream builds, **When** the share dialog opens, **Then** the matching section is greyed out, and each section carries a one-line explanation of what the holder will see.
7. **Given** an unknown link address, **Then** the response is "not found"; **Given** a revoked, expired, or sharing-disabled link, **Then** the response is "gone" with a short explanatory page.

---

### User Story 2 - Links expire and can be revoked immediately (Priority: P1)

Every link has an expiry no later than the administrator's maximum lifetime (default 30 days, at most 180). Revoking a link, turning sharing off for the job or folder, or turning the feature off for the controller stops the link on its very next request. A link keeps working until it expires or is revoked even if its creator changes team, is disabled, or leaves.

**Why this priority**: Expiry, revocation and independence from the sharer are the security promises of the feature.

**Independent Test**: Create a link, disable the sharer's account, confirm the link still works; revoke it and confirm the next request is refused.

**Acceptance Scenarios**:

1. **Given** a live link, **When** it is revoked, **Then** the very next request returns "gone", including requests for cached content and in-progress console refreshes.
2. **Given** a live link, **When** the job owner turns off sharing for the job or an enclosing folder, **Then** the link returns "gone" until sharing is turned back on, after which it works again (if not expired).
3. **Given** a live link, **When** the administrator turns the feature off, **Then** all links return "gone" immediately.
4. **Given** a link whose sharer's account is disabled, removed, or has lost all permissions, **When** the holder opens it, **Then** it still works until expiry.
5. **Given** a link past its expiry, **Then** it returns "gone".
6. **Given** a sharer chooses a lifetime beyond the maximum, **Then** creation is refused with an explanation.
7. **Given** the administrator lowers the maximum lifetime, **Then** existing links whose expiry exceeds the new maximum (counted from their creation) are cut down to it.
8. **Given** a build is deleted or its job deleted, **Then** its links are removed; **Given** a job is renamed or moved, **Then** its links keep working.

---

### User Story 3 - Limited artifact downloads (Priority: P2)

A release engineer shares a firmware build with Artifacts on and a limit of 1, 3, 5 or 10 downloads (default unlimited). The holder downloads files under their original names and can resume interrupted transfers. Each completed download of an artifact file uses one download; interrupted downloads, and the resumed requests that complete them, do not cost an extra one.

**Why this priority**: Key to design partner Northwind, but it builds on the core link.

**Independent Test**: Create a link with limit 3; complete three downloads, confirm the fourth is refused with the message while Console still works; interrupt a download and resume it and confirm only one download is used.

**Acceptance Scenarios**:

1. **Given** a limit of 3 and 0 used, **When** the holder completes one download, **Then** the count shows 1 of 3.
2. **Given** a download dropped partway, **When** the holder resumes with a range request that reaches the end of the file, **Then** the interrupted and resumed requests together use exactly one download.
3. **Given** a download that ends early (disconnect, timeout), **Then** no download is used.
4. **Given** all downloads used, **Then** the Artifacts section shows "This link's downloads have been used. Ask the sender for a new link.", downloads return that message, and Console, Tests and other sections keep working until expiry.
5. **Given** several simultaneous requests started near the limit, **Then** the total number of completed counted downloads never exceeds the limit.

---

### User Story 4 - Follow related builds (Priority: P2)

An auditor opens a link with Related builds on and follows the upstream chain and downstream builds (for example release → compliance scan → deploy). Each related build has its own page under the same link, whose address names the job and build number, showing Summary plus the same Console and Tests choices as the link, and its own Related list. Related lists are computed when the page is viewed, so a deploy that happens hours later appears.

**Why this priority**: Key to Halvorsen, but secondary to the core link.

**Independent Test**: Share an upstream build with Related on; trigger a downstream build afterwards; confirm it appears, opens under the link, and never shows artifacts, download counts or Run again.

**Acceptance Scenarios**:

1. **Given** Related on, **When** the page renders, **Then** it lists upstream builds (recursively) and downstream builds with job name, build number and result.
2. **Given** a related page, **Then** it never offers Artifacts, download limits or Run again, and shows Console/Tests only if the link includes them.
3. **Given** a holder edits the related address to name a build that is **not** in the shared build's upstream/downstream relationship, **Then** it is refused as if it does not exist; only builds actually related to the shared build (directly or through the chain reachable from it) are served.
4. **Given** a related build belongs to a job (or folder) with sharing turned off, **Then** it is neither listed nor served.
5. **Given** Related is off on the link, **Then** neither the list nor related addresses are available.

---

### User Story 5 - Run again from a link (Priority: P2)

A vendor opens a link with Re-run on, optionally changes string and choice parameter values, and clicks Run again. A new build of the same job is queued with the shared build's parameters. The new build records a cause "Started through shared link '<label>' (created by <sharer>)". The holder's page then shows the new build's number and result as it progresses.

**Why this priority**: Key to Pellucid; higher risk, so after read-only sharing.

**Independent Test**: Create a link with Re-run on for a parameterized job, change a choice parameter, click Run again, and verify the queued build has the edited value, the unchanged others, and the share cause.

**Acceptance Scenarios**:

1. **Given** Re-run on, **When** the holder submits edited string/choice values, **Then** a new build is queued with those values and the original values for all other parameters.
2. **Given** parameters of other types (including password/sensitive ones), **Then** their values are carried over but never displayed to the holder.
3. **Given** a queued build, **Then** its cause appears on the normal build page with label and sharer, and the holder's page shows its number and result as it progresses; the holder cannot reach any other content of the new build beyond what the link allows for the shared build.
4. **Given** the job is disabled or not buildable, or Re-run is off, or the link is revoked/expired/sharing disabled, **Then** Run again is refused.
5. **Given** a holder repeatedly clicks Run again, **Then** at most one build started from the same link may be waiting in the queue at once; further requests are refused with an explanation.
6. **Given** a holder submits a value invalid for a choice parameter, **Then** the request is refused.

---

### User Story 6 - Deliver the link by email or chat (Priority: P3)

In the share dialog the sharer sends the link to one or more email addresses or to a chat channel (Slack, Microsoft Teams, Mattermost, Google Chat) by pasting an incoming-webhook address. A Send test button posts a sample card and shows the service's response status and body (bounded in size) so the sharer can fix a bad webhook. The sharer's last five webhook addresses are offered next time. For running builds, Send when finished delivers on completion (including aborted builds). Failed deliveries are retried at 1, 5 and 15 minutes and the failure is shown on the build's link list.

**Why this priority**: Convenience on top of copy-and-paste; needed for Tidewater.

**Independent Test**: Use Send test against a webhook that returns an error body and confirm status and body appear in the dialog; share a running build with Send when finished and confirm delivery after completion.

**Acceptance Scenarios**:

1. **Given** a valid chat webhook, **When** the sharer sends, **Then** a card with label, build, result and link is posted via the controller's configured outbound proxy, following redirects, with a 30-second timeout.
2. **Given** a webhook that answers with an error such as "Invalid webhook URL" or "channel_not_found", **When** Send test is used, **Then** the dialog shows the status and the body.
3. **Given** a webhook address that is not https or resolves (including through redirects) to a loopback, private, link-local or otherwise internal address, **Then** it is refused unless an administrator has explicitly allowed that destination.
4. **Given** Mailer is not installed, **Then** email delivery is unavailable and the dialog says so.
5. **Given** a delivery failure, **Then** it is retried three times and the final failure is visible to the sharer on the link list.
6. **Given** webhook addresses are secrets, **Then** they appear in full only to the user who entered them and are masked in link lists, admin pages and logs.

---

### User Story 7 - Manage links and administer the feature (Priority: P2)

Users who can share see the live links of a build (label, sections, sharer, expiry, downloads used, views, delivery failures). Job owners get a Shared links tab for the job with Revoke. Administrators get a Manage Jenkins page listing all links, filterable by job, sharer and expiry, with bulk revoke and settings: enable/disable, maximum lifetime (1–180, default 30), and which sections are available. Job owners can turn sharing off per job or folder. Sharers can Extend their own links (up to the maximum from today) and Share again (duplicate with a new label).

**Why this priority**: Needed for control and audit, but follows the core flow.

**Independent Test**: Create links as two users; verify visibility and revocation rights per role; use admin filters and bulk revoke; extend a link; verify settings take effect.

**Acceptance Scenarios**:

1. **Given** a sharer, **Then** they can revoke and extend only their own links; job owners can revoke any link of their job; administrators any link.
2. **Given** an administrator turns off a section controller-wide, **Then** existing links stop showing it, and the dialog no longer offers it.
3. **Given** a new install, **Then** the feature is on by default; **Given** an upgrade, **Then** it is off until enabled.
4. **Given** Run/Share is a new permission implied by Job/Read, **Then** it works out of the box, and administrators can remove the implication to restrict sharers.
5. **Given** a user lacking Run/Share, **Then** no Share button, link list, or create/extend endpoint is available to them.

---

### User Story 8 - Create links by REST, CLI and automation (Priority: P3)

Release automation creates links through a REST call with the same fields as the dialog, through a command-line command (job, build, label, sections, days), and from pipelines after a release build. Same permission, lifetime and section rules apply.

**Why this priority**: Used by two design partners, but not required for basic sharing.

**Independent Test**: Create a link via REST and CLI with valid and over-limit lifetimes and confirm acceptance/refusal.

**Acceptance Scenarios**:

1. **Given** valid input, **Then** the response contains the link address.
2. **Given** missing label, unknown section, section disabled controller-wide, or lifetime beyond the maximum, **Then** the request is refused with a clear message.
3. **Given** a caller without Run/Share, **Then** the request is refused.

---

### User Story 9 - Machine-readable view (Priority: P3)

A holder polls the link's JSON view and gets the same content as the page.

**Acceptance Scenarios**:

1. **Given** a live link, **Then** the JSON contains exactly the Summary and included sections, and never content the page would omit.
2. **Given** the link is revoked or expired, **Then** the JSON request returns "gone".

---

### Edge Cases

- Many links (for example 40) to one finished build with frequent polling must not slow builds; cached content may be shared across links only when it is identical for them, and must never leak sections, labels or content to a link that does not include them.
- Cached content never delays revocation, expiry, section changes or sharing-off.
- Running builds are never cached; a build finishing mid-view switches to static.
- Build marked "Keep this build forever": its links still expire like any other (see Assumptions).
- Build is rerun or replaced: a link always refers to one specific build number.
- Very large consoles, 1–3 GB artifacts, slow links, range requests with multiple ranges or beyond file size.
- Link identifier guessing: identifiers are unguessable and failed lookups reveal nothing.
- The console, causes and parameters shown to holders must not reveal secrets masked on the build page, sensitive parameter values, or navigable links into the rest of Jenkins.
- Missing/invalid label, too-long label, duplicate labels (allowed).
- Controller has no root URL configured: link creation must explain why it cannot produce an address.
- Delivery destination unreachable, slow, redirecting repeatedly, or returning an enormous body.
- Clock changes around expiry: expiry compared at request time.

## Requirements *(mandatory)*

### Functional Requirements

**Creating**

- **FR-001**: Users with Run/Share on a build MUST see a Share entry on the build page (sidebar and "⋯" menu) that opens a dialog with: required label, sections (all off by default except the always-present Summary), lifetime (1, 7, 14, 30 days or a custom date within the maximum), optional download limit (1, 3, 5, 10 or unlimited), and optional delivery.
- **FR-002**: Creating a link MUST immediately show its address with a Copy button. The address uses the resource-domain address when one is configured, otherwise the main root address.
- **FR-003**: The dialog MUST grey out sections that do not apply (Tests: no results; Artifacts: nothing archived; Re-run: job disabled or not buildable; Related: no upstream/downstream builds) and show a one-line explanation per section.
- **FR-004**: Links MUST be creatable by REST and CLI with the same fields and rules (FR-001, FR-006, FR-007), and usable from pipelines.
- **FR-005**: Sharers MUST be able to Extend their own links (new expiry up to the maximum from today) and Share again (duplicate a link with a new label).
- **FR-006**: The maximum lifetime MUST be enforced on creation, Extend, and Share again; no link may outlive it.
- **FR-007**: A section turned off controller-wide MUST be unavailable for new links and hidden/blocked on existing links.
- **FR-008**: Each link MUST have an unguessable identifier (at least 256 bits of randomness).

**Viewing**

- **FR-009**: Opening a link MUST show a read-only page in the Jenkins look with the Summary (job display name, build display name and number, result, start time, duration, description, causes) and the included sections, with no login prompt, sidebar, breadcrumb to the job, or search box.
- **FR-010**: A finished build's page MUST be static; a running build's console MUST refresh every 5 seconds until it finishes.
- **FR-011**: The link's JSON view MUST contain the same content as the page and nothing more.
- **FR-012**: Console MUST show the same annotations and masking as the build page and offer a plain-text download.
- **FR-013**: Tests MUST show the results summary and per-case pages when the build has results.
- **FR-014**: Holder pages MUST NOT expose navigable links into the rest of Jenkins, user identities beyond what is in the Summary causes, or sensitive parameter values; they MUST ask browsers not to index them and not to send the link in referrer headers.
- **FR-015**: Holder pages and JSON MUST be shown in the holder's browser language where translations exist (first eight languages at launch; others via normal translation flow).

**Access control and lifecycle**

- **FR-016**: Access MUST be decided only by the link's own state: unknown → not found; revoked, expired, job/folder sharing off, or feature off → gone. Holders need no session, token or crumb.
- **FR-017**: A link MUST NOT depend on the sharer's current account status or permissions after creation.
- **FR-018**: A link MUST reveal only its one build and its included sections; any other build, job or page MUST be unreachable through it.
- **FR-019**: Revocation, expiry, sharing-off and section changes MUST take effect on the next request, including for cached content.
- **FR-020**: Deleting a build or job MUST delete its links; renaming/moving a job MUST keep links working.
- **FR-021**: Existing links whose expiry exceeds a newly lowered maximum MUST be cut down to the new maximum counted from creation.

**Related builds**

- **FR-022**: With Related on, the page MUST list upstream (recursive) and downstream builds with job name, build number and result, computed at view time.
- **FR-023**: Each related build MUST have its own page under the link at an address naming the job full name and build number, showing Summary plus the link's Console/Tests choices and its own Related list; never Artifacts, download limits or Run again.
- **FR-024**: A related address MUST only be served if that build is genuinely connected to the shared build through the upstream/downstream relationship and its job allows sharing.

**Artifacts**

- **FR-025**: Artifacts MUST download under original file names with range-request support.
- **FR-026**: With a limit, each completed download of an artifact file uses one; interrupted downloads and the resumed requests completing them cost no extra; the count never exceeds the limit, including under concurrency.
- **FR-027**: When used up, the Artifacts section and downloads MUST show "This link's downloads have been used. Ask the sender for a new link." while other sections keep working.

**Run again**

- **FR-028**: With Re-run on, the shared build's page MUST offer Run again, queueing a new build of the same job with the shared build's parameters; holders may edit string and choice values only (choice values validated), other types carried over unchanged and never displayed.
- **FR-029**: The new build MUST carry a cause "Started through shared link '<label>' (created by <sharer>)" visible on the normal build page.
- **FR-030**: After queueing, the holder's page MUST show the new build's number and result as it progresses, without opening up any other access to the new build.
- **FR-031**: Run again MUST work without a session or crumb, MUST be refused when the link is not live, Re-run is off, or the job cannot build, and MUST allow at most one waiting queued build per link at a time.
- **FR-032**: The new build MUST run with the controller's normal authorization for queued builds, not with the sharer's identity.

**Delivery**

- **FR-033**: Sharers MUST be able to send the link by email (when Mailer is installed) and by chat webhook (Slack, Microsoft Teams, Mattermost, Google Chat) with a card of label, build, result and link.
- **FR-034**: Chat posts MUST use the controller's configured outbound proxy, follow redirects, and time out after 30 seconds.
- **FR-035**: Send test MUST post a sample card and show the service's response status and body (size-bounded).
- **FR-036**: Webhook destinations MUST be https and MUST NOT resolve, directly or by redirect, to internal addresses unless allowed by an administrator.
- **FR-037**: The sharer's last five webhook addresses MUST be offered for reuse, visible only to that user.
- **FR-038**: Send when finished MUST deliver on completion (success, failure or aborted); failed deliveries retry at 1, 5 and 15 minutes and show failure on the build's link list.
- **FR-039**: Webhook addresses MUST be masked in link lists, admin views and logs.

**Management**

- **FR-040**: Each build page MUST list its live links (label, sections, sharer, expiry, downloads used, views, delivery status) to users with Run/Share.
- **FR-041**: The job page MUST have a Shared links tab for users with Job/Configure, with Revoke.
- **FR-042**: A Manage Jenkins page MUST list all links with filters by job, sharer and expiry, plus bulk revoke, for administrators.
- **FR-043**: Sharers can revoke/extend only their own links; job owners revoke any link of their job; administrators any link.
- **FR-044**: Administrators MUST be able to enable/disable the feature (off on upgrades, on for new installs from the target release), set the maximum lifetime (1–180, default 30) and the sections available.
- **FR-045**: Job owners MUST be able to turn sharing off per job or folder (covering everything beneath).
- **FR-046**: A new permission Run/Share MUST exist, implied by Job/Read, removable by administrators.

**Performance and audit**

- **FR-047**: Rendered content of finished builds MAY be reused across links for up to 10 minutes only where it is identical for those links; running builds are never reused; reuse memory stays under 64 MB at the 99th percentile.
- **FR-048**: Link creation, extension, revocation and delivery MUST be logged and announced to audit extensions, identifying job, build, sharer and sections but never the full secret link identifier or webhook address.
- **FR-049**: Views and downloads MUST be counted per link and shown on the build's link list.
- **FR-050**: When usage statistics are enabled, anonymous counts (links per week, sections chosen, delivery type, share opened at least once) MUST be reported.
- **FR-051**: Before general availability the feature MUST be switchable on by a startup flag.

### Key Entities

- **Share link**: one build, label, sections, creator, creation time, mandatory expiry, optional download limit and downloads used, revocation details, delivery records, view count.
- **Section**: Console, Tests, Artifacts, Related builds, Re-run (Summary always included).
- **Link holder**: anonymous person with the link; no identity.
- **Sharer / Job owner / Administrator**: roles per the permissions above.
- **Recent destinations**: a user's last five webhook addresses.
- **Share cause**: build cause recording label and sharer.
- **Settings**: enabled flag, maximum lifetime, available sections, per-job/folder sharing-off flag, allowed internal webhook destinations.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A sharer can create and copy a link in under 30 seconds, and a holder sees the build within 5 minutes of the build finishing (median, design partners).
- **SC-002**: In security testing, 0 requests through a link return content outside its one build, its included sections and its genuinely related builds.
- **SC-003**: 100% of revoked, expired, or sharing-disabled links are refused on their next request, in every tested scenario including cached content.
- **SC-004**: 100% of links keep working after the sharer's account is disabled or removed until expiry.
- **SC-005**: No link in the system has an expiry beyond the administrator's maximum.
- **SC-006**: With a limit of N, exactly N completed downloads are counted, and dropped-and-resumed transfers cost one.
- **SC-007**: 40 links to one finished build with polling every 30 seconds add no measurable slowdown to running builds, and reuse memory stays below 64 MB at the 99th percentile.
- **SC-008**: 95% of sharers pick a working webhook within two attempts using Send test feedback.
- **SC-009**: 90 days after the long-term release: 30% of controllers that grant anonymous read today remove it, and fewer than 10 sharing support tickets per quarter.

## Assumptions

- **Keep-forever builds (conflict resolved)**: the PRD says links on "Keep this build forever" builds have no expiry, which contradicts goal G2 (every link expires, none outlives the maximum). The security goal wins: all links, including those on kept builds, have an expiry within the maximum and can be extended repeatedly. Auditors needing long-term access use Extend or Share again.
- **Related-builds scope (conflict resolved)**: the PRD address scheme names arbitrary job/build, which conflicts with G1. Only builds actually connected to the shared build are served, and related jobs with sharing off are excluded. Sharers should be aware that Related builds may expose builds in other jobs the sharer can't read; an administrator can disable the section controller-wide.
- **Cache scope**: reuse is keyed so one link's content never reaches a link with different sections or label.
- **Webhook safety**: the PRD's "response body exactly as returned" is bounded in size and limited to validated destinations to prevent using Send test to probe internal services.
- **Secrets in logs**: the PRD logs the link id; since it is a bearer secret, logs use a non-secret short reference instead.
- **Run again abuse limit**: one waiting queued build per link at a time is an added safeguard.
- **Lowering the maximum** cuts existing expiries (from creation), possibly expiring them immediately.
- **Open question 1 (aborted builds)**: Send when finished also posts for aborted builds.
- **Open question 2 (QR code)**: out of scope.
- **Open question 3 (theme header/logo)**: out of scope; holder pages use the default look.
- **Open question 4 (localisation)**: first eight languages at launch, others by normal translation flow.
- Link holders never become users; guest accounts, whole-job/folder/view sharing, comments and approvals are out of scope.
- Delivery by email depends on the Mailer plugin being installed and configured.
- Every link belongs to one build number; download counting is per link, not per holder.
- Holders are anonymous, so view/download counts cannot be broken down by person.
- Existing resource-domain behaviour is reused when configured.
