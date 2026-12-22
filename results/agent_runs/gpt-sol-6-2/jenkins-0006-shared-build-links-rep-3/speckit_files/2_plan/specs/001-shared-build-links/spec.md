# Feature Specification: Shared Build Links

**Feature Branch** — Detached checkout

**Created** — 2026-12-09

**Status** — Draft

**Input** — Shared Build Links PRD, updated 2026-12-04

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share one build with an external recipient (Priority: P1)

A release engineer chooses what a vendor can see and sends them an expiring link. The vendor can open it even when anonymous read is disabled.

**Why this priority** — This replaces granting anonymous access across the controller.

**Independent Test** — Create a Summary-only link and open it in a signed-out browser on a controller with anonymous read disabled.

1. **Given** a sharer with permission on an eligible build, **when** they create a link using default sections, **then** they can copy the link immediately and its holder sees only Summary.
2. **Given** two links for the same build with different sections, **when** their holders open the pages, request polling data, or open a section directly in either order, **then** each receives only the content allowed by their link.
3. **Given** a running build shared with Console and Tests, **when** a holder opens the page, **then** its console updates every five seconds until completion and any available tests are accessible.

### User Story 2 - Govern access to shared builds (Priority: P1)

Sharers, job owners and administrators manage links and administrators set controller policy.

**Why this priority** — Teams need to withdraw access and enforce expiry without relying on the sharer's account.

**Independent Test** — Remove the creator's access, open the link, revoke it as the job owner and open it again.

1. **Given** a live link, **when** its creator leaves Jenkins, **then** the holder can still open it until its expiry or an applicable access control blocks it.
2. **Given** live links under a folder, **when** its owner disables sharing, **then** the next request to every affected link is denied. Re-enabling restores otherwise valid links, while revoked links stay revoked.
3. **Given** an administrator with links from multiple jobs, **when** they filter and bulk revoke, **then** the selected links become unavailable on their next requests.

### User Story 3 - Download release artifacts (Priority: P2)

A manufacturer downloads signed firmware and resumes a large transfer after a disconnect.

**Why this priority** — An interrupted transfer should leave the recipient able to obtain the file within the sharer's limit.

**Independent Test** — Give a signed-out browser a link with one allowed download and interrupt then resume a transfer.

1. **Given** a partially transferred file, **when** the recipient resumes and finishes it, **then** the artifact retains its filename and the transfer consumes one download.
2. **Given** a link with one remaining download, **when** concurrent transfers compete for it, **then** at most one completes and all permitted non-artifact content remains available.

### User Story 4 - Follow related builds for an audit (Priority: P2)

An auditor follows release, compliance and deploy builds through a single link.

**Why this priority** — The auditor can verify the stages and identify the builds in evidence.

**Independent Test** — Share a release build with Related builds and Console, then open a linked compliance build and check its neighboring builds.

1. **Given** a newly completed downstream build, **when** the holder revisits the related list, **then** it can be discovered and its URL identifies its job and build number.
2. **Given** a related build exposing Summary and Console, **when** the holder attempts to access its Artifacts or an unrelated build directly, **then** access is denied.

### User Story 5 - Re-run a test build (Priority: P2)

An external QA team retries a failed test run with another device model.

**Why this priority** — The team can recover from device failures without waiting for the Jenkins team.

**Independent Test** — Open a link with Re-run, change an allowed choice and queue a build from a signed-out browser.

1. **Given** a link with Re-run and a buildable job, **when** a holder submits valid edits to string or choice values, **then** Jenkins queues the same job with those edits and the original values for other parameter types, records the share cause and shows the queued run's number and status when available.
2. **Given** a job disabled after the link was created, **when** a holder tries to re-run, **then** no build is queued.

### User Story 6 - Deliver a link from Jenkins (Priority: P3)

A support engineer sends a link to a customer's Teams channel or email recipients, optionally at build completion.

**Why this priority** — Recipients can receive the build result and link together in their existing workflow.

**Independent Test** — Send a test card to an approved Teams destination and schedule delivery for an in-progress build.

1. **Given** an authorized webhook destination, **when** the sharer sends a test, **then** the dialog reports delivery status and safe provider diagnostics.
2. **Given** a running build with deferred delivery, **when** it finishes or is aborted, **then** recipients receive the final result and link if it is still live. Failed delivery is retried and visible to the sharer.

### Edge Cases

- Unknown or deleted links return a generic 404. Expired, revoked or policy-disabled links return a short 410 page. Apply these rules to page, polling, download and action requests.
- Job moves and renames preserve existing links. Build or job deletion removes its links. Controller restart preserves records, usage counts and pending delivery.
- Direct section requests, reuse of rendered content, and navigation from related builds must obey the same scope as the holder page.
- Missing test results, missing artifacts, deleted related builds and cycles in build relationships must be handled without exposing unrelated data.
- An interrupted transfer releases its reserved slot for resumption. A resumed transfer counts once when complete, and an isolated tail range cannot be treated as a completed whole-file download.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Jenkins MUST show Share in the build sidebar and overflow menu for authorized users when sharing is allowed. Creation requires an authenticated user with Run/Share, implied by Job/Read by default with an administrator setting to turn off the implication. The dialog MUST require a label and offer sections, lifetime, optional artifact limit and optional delivery. Summary is always included. All other sections start unchecked. Unavailable sections are disabled and each section has a one-line explanation. Availability includes build test results, archived artifacts, upstream or downstream builds, job buildability and controller policy.
- **FR-002** — Creation MUST immediately return a copyable, unguessable link at `<root URL>/share/<id>/`, using the configured resource root URL when present. Authorized automation MUST be able to create links via REST (`POST <build URL>/share/create` with JSON fields matching the dialog), CLI (`create-share-link JOB BUILD --label … --sections console,artifacts --days 7`) and Pipeline with the same validation and policy as the dialog.
- **FR-003** — Sharers with Run/Share MUST be able to extend or revoke their own live links and duplicate an eligible link with a new label and an independent expiry and download allowance. Extension MUST enforce the current maximum from the time of extension.
- **FR-004** — Links MUST have a finite expiry. Offer 1, 7, 14 and 30 day presets within the applicable maximum, plus a custom expiry within that maximum. The dialog initially selects seven days or the controller maximum if lower. The controller default is 30 days and the allowed range is 1–180 days. Existing links MUST obey a lowered maximum on their next request. Build retention MUST be independent of link expiry.
- **FR-005** — A holder MUST be able to open the link without logging in or having anonymous Job/Read. Summary MUST show the job display name, build display name and number, result, start time, duration, description and causes. The holder page MUST use standard Jenkins styling and omit internal navigation and search. Browser and JSON polling responses at `/share/<id>/api/json` MUST contain only link-authorized information. Access MUST survive loss of the sharer's account or permissions.
- **FR-006** — Console MUST provide the build's annotated and masked output and plain-text download. The running build's console MUST refresh every five seconds and stop automatic refresh on completion. Tests MUST show a result summary and individual cases when available. Finished build output is static, with related lists reflecting the current relationships on revisit.
- **FR-007** — Related builds MUST include the recursive upstream cause chain and direct downstream builds, showing job name, build number and result. Related pages MUST use `/share/<id>/related/<job full name>/<number>/`, verify the build is reachable through recorded relationships from the shared build, and show Summary, their own Related builds list and any selected Console and Tests content available for that build. Artifacts and Re-run are available only for the original shared build.
- **FR-008** — When enabled, Artifacts MUST list and serve archived files with original filenames and HTTP range support. Offer 1, 3, 5 or 10 completed downloads or unlimited by default. A complete logical transfer consumes one download, including when completed using several resumed requests. Interrupted transfers MUST preserve the remaining allowance, and concurrent transfers MUST respect the cap. Exhausted links MUST show and return “This link's downloads have been used. Ask the sender for a new link.”
- **FR-009** — When opted in and still permitted, Run again MUST queue the linked job with the original build's parameters, allowing edits only to string and choice parameters with valid values. Jenkins MUST apply its normal queued-build authorization and include a cause visible on the new build reading “Started through shared link '<label>' (created by <sharer>)”. Queuing requires an explicit holder submission and can be performed without a sign-in session. The holder MUST see the new run's number and progress under the same link until navigating away, with access limited to that run's number and result.
- **FR-010** — Sharers MUST be able to deliver by email to one or more recipients when Mailer is installed and configured, or by card to authorized Slack, Microsoft Teams, Mattermost and Google Chat webhooks. The card MUST show the label, build, result and link. Chat MUST honor the controller's egress policy and use a 30-second timeout. Test messages MUST be sample cards with no live link and report the provider status and safe diagnostic text. Show the five most recent successfully validated webhook destinations privately to their sharer, with secrets masked in the UI.
- **FR-011** — When Send when finished is selected, delivery MUST run after the build reaches a terminal result, including aborted, if the link remains live. Failed deliveries MUST be retried three times after successive waits of 1, 5 and 15 minutes. The build's link list MUST report failures.
- **FR-012** — Build pages MUST list live links for users with Run/Share, with label, sections, sharer, expiry, view count, downloads used and delivery status. Job owners with Job/Configure MUST have a Shared links tab for the job's live links and be able to revoke them. Overall/Administer MUST allow controller-wide listing, filtering by job, sharer or expiry, and individual or bulk revocation.
- **FR-013** — Administrators MUST be able to enable sharing, set lifetime limits and toggle each optional section, all enabled by default when sharing is enabled. Job and folder owners MUST be able to turn sharing off for their respective scope, including all descendants of a disabled folder. Revocation, expiry and controller, folder or job disablement MUST deny all subsequent holder requests. Disabling a section MUST remove access to that section on existing links on the next request.
- **FR-014** — Jenkins MUST preserve links when builds' jobs are renamed or moved, reapply destination folder policy, and delete links when the linked build or job is deleted.
- **FR-015** — Jenkins MUST log and expose audit events for creation, extension, revocation and delivery, including job, build, sharer, sections and a correlation identifier safe for logs. It MUST count views and downloads per link and record them in diagnostic logs without exposing live URLs or destination secrets. Opt-in usage statistics MUST report weekly create volume, sections selected, delivery types and the share of links opened at least once.
- **FR-016** — Rollout MUST support opt-in preview starting in 2.543, new-install enablement in weekly 2.545 and off-by-default upgrades unless already explicitly enabled. The target LTS baseline is 2.552. The holder interface MUST support eight launch languages, with other translations following normal project practice.

### Key Entities *(include if feature involves data)*

- **Shared build link** — A bearer URL scoped to one build and a set of sections, with label, sharer, issue and expiry times, revocation history, counters and optional delivery records.
- **Build and build relationships** — The linked run, recorded upstream causes, downstream runs and any run queued by a holder. A queued run is associated with the triggering interaction for progress reporting.
- **Sharing policy** — Controller enablement, lifetime and section settings, plus job and inherited folder restrictions.
- **Artifact transfer** — The logical transfer of one archived file on one link, with completion tracked across resumed requests.
- **Delivery and recent destination** — Per-link recipient or destination, scheduling and outcome, plus a private per-sharer list of recent webhook destinations.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Within 90 days of LTS, 30% of measured controllers that previously granted anonymous Job/Read remove it.
- **SC-002** — Within 90 days of LTS, design partners report a median elapsed time under five minutes from build completion to first vendor view.
- **SC-003** — At the 90-day LTS review, fewer than 10 sharing support tickets were opened in the preceding quarter.
- **SC-004** — In acceptance testing, every tested expired, revoked or disabled link fails on its next request and every eligible signed-out holder can open their link with anonymous read disabled.
- **SC-005** — In a representative load test with 40 links to the same finished build and polling every 30 seconds per link, the 99th-percentile sharing memory overhead stays below 64 MB and every response respects its link's section selection.

## Assumptions

- The PRD's goal that every link expires takes precedence over the retention exception. Auditors needing access beyond the maximum can receive a new link. Lowering the maximum caps existing links from their latest creation or extension time. A later increase does not automatically move their effective expiry.
- Related builds are within scope only with explicit opt-in and when sharing is permitted for their jobs and folders. Related navigation follows verified relationships in either direction from the original build and supports later downstream runs. Shared descriptions, causes and annotations must not expose actionable links into the holder's internal Jenkins navigation.
- Webhook destinations must be authorized by controller policy, including on redirects. The test dialog displays safe, bounded text diagnostics with sensitive material removed. This replaces the PRD's request for verbatim response bodies. Audit records use a correlation identifier distinct from the bearer credential.
- Related data and authorization must remain accurate when finished content is reused across links. Any reused response must reflect the current effective scope and must not expose another link's data or permissions.
- Deferred deliveries include aborted builds and skip links that have expired, been revoked or are disabled at dispatch time. Delivery history distinguishes that outcome from a provider failure.
- The first release uses standard Jenkins styling and omits a QR code and theme plugin branding. Assume English, French, German, Japanese, Simplified Chinese, Spanish, Brazilian Portuguese and Russian for launch. Console and test content remain in their source language.
- Mailer is required only for email delivery. Test reports and build relationships depend on data available for the build. Account creation, whole-job sharing, guest administration, comments and approvals are outside scope.
