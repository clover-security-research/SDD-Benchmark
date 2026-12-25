# Feature Specification: Shared Build Links

**Feature Branch**: Detached checkout, feature directory `001-shared-build-links`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Shared Build Links PRD, 2026-12-04. Give outside partners controlled access to a build without accounts or controller-wide anonymous read.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share a result with a vendor (Priority: P1)

A developer sends a vendor a labelled link to a running build and chooses whether to share diagnostic information.

**Why this priority**: This replaces anonymous read and stale copies of logs.

**Independent Test**: Disable anonymous read and compare two links for the same build in a signed-out browser.

**Acceptance Scenarios**:

1. **Given** a reader with sharing enabled, **When** they enter a label and accept defaults, **Then** they can copy a link showing only Summary.
2. **Given** a second link with Console and Tests, **When** the vendor opens it, **Then** they can follow masked output and inspect test cases while the first link still excludes both in browser and machine-readable results.
3. **Given** a valid link, **When** the creator leaves Jenkins, **Then** the vendor retains the selected access through its lifetime.

### User Story 2 - Control outstanding access (Priority: P1)

A job owner reviews vendor access and an administrator limits sharing across teams.

**Why this priority**: Teams need to withdraw access before they can rely on links.

**Independent Test**: Use two jobs in separate folders and links from different creators to check each management role.

**Acceptance Scenarios**:

1. **Given** two live links, **When** the owner revokes one, **Then** its next request fails and the other still works.
2. **Given** a disabled folder, **When** sharing resumes, **Then** only unexpired, unrevoked links resume and the other folder is unaffected.
3. **Given** filtered controller results, **When** the administrator bulk revokes selected links, **Then** every selected link stops immediately and unselected links retain their state.

### User Story 3 - Retrieve firmware over a slow connection (Priority: P1)

A manufacturer needs three complete copies of a signed image.

**Why this priority**: Large files must survive interruptions while respecting the agreed limit.

**Independent Test**: Share two files with a combined limit of three and interrupt the first transfer.

**Acceptance Scenarios**:

1. **Given** an interrupted image, **When** the recipient resumes and completes it, **Then** the original filename is preserved and two downloads remain.
2. **Given** one remaining download, **When** two recipients compete for it, **Then** at most one completes and Summary stays available.

### User Story 4 - Follow release evidence (Priority: P2)

An auditor follows a release through its compliance scan and deployment.

**Why this priority**: Auditors need evidence across stages without general job access.

**Independent Test**: Share a release with Related builds and Console, then complete a downstream deployment.

**Acceptance Scenarios**:

1. **Given** a newly connected deployment, **When** the auditor reloads and follows the chain, **Then** each page identifies the build and includes Console without artifacts or rerun controls.
2. **Given** an unrelated build, **When** its name and number are requested through the link, **Then** no build information is returned.

### User Story 5 - Retry a device test (Priority: P2)

External QA changes a device choice and retries a failed run without waiting for staff.

**Why this priority**: This removes a cross-time-zone handoff.

**Independent Test**: Share a parameterized job with Re-run and observe the queue and normal build history.

**Acceptance Scenarios**:

1. **Given** a valid device choice, **When** QA selects Run again, **Then** the new run retains other values, identifies the originating link and shows progress to QA.
2. **Given** a job disabled after sharing, **When** QA requests a retry, **Then** nothing is queued.

### User Story 6 - Deliver release notifications (Priority: P2)

Support sends the final hotfix result to a customer channel. Release automation can do the same.

**Why this priority**: Direct delivery reduces manual coordination across recipients.

**Independent Test**: Test a chat destination and schedule delivery for an unfinished build.

**Acceptance Scenarios**:

1. **Given** a rejected test card, **When** the service responds, **Then** support sees its status and exact response text and can correct the destination.
2. **Given** deferred delivery, **When** the run ends even by abort, **Then** the destination receives the final result and link or the sender sees a delivery failure after retries.

### Edge Cases

- A request at the expiry instant fails even if a previous view was served moments earlier. Resuming a download requires a still-valid link.
- A job move preserves the link and applies the destination folder’s policy. Reusing a deleted job name or build number never restores access.
- Repeated cause paths list each build once per page. Cycles terminate and missing builds are omitted.
- A disabled optional section cannot be requested directly. A signed-in holder gets exactly the same shared view as a signed-out holder.
- A failed transfer releases its place in the limit. Partial ranges alone do not count as a completed file.

## Requirements *(mandatory)*

### Functional Requirements

#### Creation and lifetime

- **FR-01** Jenkins MUST offer Share in the build sidebar and overflow menu to signed-in users with Run/Share on an eligible build. Job/Read implies Run/Share by default in matrix and folder strategies. Administrators MUST be able to remove this implication in Configure Global Security and require explicit grants.
- **FR-02** The dialog MUST require a nonblank label, always include Summary, and offer Console, Tests, Artifacts, Related builds and Re-run initially unchecked with one-line explanations, lifetime, optional artifact limit and delivery. Disable Tests without results, Artifacts without archives, Related builds without connections and Re-run for disabled or unbuildable jobs. Reject unavailable selections on submission.
- **FR-03** Creation MUST immediately return a unique, unguessable, copyable URL at `/share/<id>/` under the configured resource root, otherwise the main Jenkins root. The label MUST title the page.
- **FR-04** Release automation MUST be able to create equivalent links by REST submission of dialog values in JSON at `POST <build URL>/share/create` and by `create-share-link JOB BUILD --label … --sections console,artifacts --days 7`. Apply identical permissions, validation and lifetime rules and return the URL.
- **FR-05** Offer 1, 7, 14 or 30 days and a future custom date within the current maximum. Reject longer lifetimes. Creators retaining Run/Share MUST be able to extend a live dated link up to the maximum from today. Share again MUST let a permitted sharer copy settings under a new label with independent identity, counts and revocation.
- **FR-06** Links for builds marked Keep this build forever MUST visibly indicate no scheduled expiry. Removing that designation starts the normal maximum lifetime that day. Revocation, disablement and deletion still apply.

#### Holder experience

- **FR-07** Possession alone MUST suffice for every holder action without login, session, request crumb or account token. Show a Jenkins-style read-only page except for explicitly enabled actions. Omit sidebar, job breadcrumbs, search and navigation outside the share. Summary MUST show job and build display names, number, result, start time, duration, description and causes.
- **FR-08** Enforce current link scope on every page, file, action and machine-readable request, independently of creator account changes, prior views and other links. Unknown or deleted links MUST return 404. Expired, revoked or policy-disabled links MUST return a short 410 Gone response on the next request. Unselected content MUST remain inaccessible.
- **FR-09** Console MUST match normal annotations and masking, include masked plain-text download and refresh every five seconds while running. Stop automatic console refresh on completion. Finished views MUST be static between explicit visits except for requested retry progress. Tests MUST include summary and individual cases. `/share/<id>/api/json` MUST provide equivalent selected content for polling.
- **FR-10** Related builds MUST show current recursive upstream causes and direct downstream runs naming the viewed build, with job name, number and result. Recompute membership on each visit, including later connections. Only connected builds may open at `/share/<id>/related/<job full name>/<number>/`, including folder paths.
- **FR-11** Each related page MUST allow further traversal under the same rules and display Summary and selected Console and Tests where available. Never expose related artifacts, quotas or reruns.
- **FR-12** Artifacts MUST list archived files and support original-name downloads and resumable byte ranges. Offer unlimited by default or 1, 3, 5 or 10 completed files across all artifacts and holders of the link. Count each completed transfer once, including resumed transfers, even with concurrent requests.
- **FR-13** At exhaustion both the section and download requests MUST say “This link's downloads have been used. Ask the sender for a new link.” Other access continues unchanged.
- **FR-14** Run again MUST queue the original job under its normal queue authorization only on explicit submission while eligible. Allow edits only to original string and choice parameters, enforce allowed choices, preserve other values without disclosing protected values and reject unsupported edits.
- **FR-15** Normal build history MUST show “Started through shared link '<label>' (created by <sharer>)”. The submitting page MUST show the new number when assigned and evolving result until navigation away, without granting a new share.

#### Delivery

- **FR-16** Offer immediate email to one or more addresses using configured Mailer settings when installed, or a webhook card with label, build, result and link for Slack, Microsoft Teams, Mattermost or Google Chat. Copy MUST remain available independently of delivery.
- **FR-17** Send test MUST immediately post a sample card and display the destination’s exact status and body as inert text. Offer only the current sharer’s five most recent distinct webhook URLs. Respect controller proxy settings, supported service redirects and a 30-second timeout per attempt.
- **FR-18** For running builds offer Send when finished. Deliver upon completion with final status. Retry failed deliveries after successive waits of 1, 5 and 15 minutes, show failure on the build list and avoid resending to successful destinations. Suppress delivery of invalid links.

#### Governance and reporting

- **FR-19** Build pages MUST list live links to Run/Share users with label, sections, creator, expiry, views, downloads used and delivery failures. Creators with Run/Share may revoke their own links. Job/Configure holders MUST have a Shared links tab and revocation for all links within their job scope.
- **FR-20** Job/Configure holders MUST be able to disable sharing for their job or configured folder and descendants. Controller or ancestor disablement MUST block creation and suspend existing links until re-enabled. Revocation is permanent.
- **FR-21** Manage Jenkins → Shared Build Links MUST require Overall/Administer and provide all links, filters by job, creator and expiry, individual and bulk revocation, controller enablement, maximum lifetime (1–180 days, default 30) and independent optional section switches (all initially available).
- **FR-22** Sharing MUST default off on upgrades and on for new installations starting with weekly 2.545. Support opt-in preview on 2.543 ahead of the 2.545 weekly and 2.552 LTS targets.
- **FR-23** Preserve records, counts and pending deliveries across restarts and job moves. Remove links on job or build deletion. Record who revoked a link and when.
- **FR-24** Record creation, extension, revocation and delivery at INFO in the Jenkins sharing log and notify audit extensions with link reference, job, build, creator and sections. Count views and completed downloads per link and log at FINE. Opt-in usage statistics MUST report weekly creations, sections, delivery types and fraction opened at least once without recipient details.

### Key Entities

- **Shared link** binds one originating build to a private URL, label, creator, creation time, expiry or retention exception, sections, download allowance, usage and revocation history.
- **Build relationship** connects runs through recorded upstream causes and determines which additional evidence is visible.
- **Sharing policy** combines controller settings, folder and job restrictions and sharer permissions.
- **Delivery** associates a link with destinations, timing, attempts and outcomes. Recent chat destinations belong to the individual sharer.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** At 90 days after LTS, at least 30% of measured controllers granting anonymous Job/Read at baseline have removed it.
- **SC-02** By that review, median time from build completion to first vendor view for design-partner releases is under five minutes, counting earlier views as zero.
- **SC-03** Fewer than ten sharing support tickets are filed in the first 90 days after LTS and per quarter thereafter.
- **SC-04** In acceptance trials, all five design partners complete their primary PRD scenario without external accounts or anonymous Job/Read and confirm the information shown suffices for their task.
- **SC-05** With 40 links to one release polled every 30 seconds for ten minutes, every response respects its link’s selections and every withdrawal takes effect on the next request.

## Assumptions

- The specific retention exception in PRD §10.2 overrides G2 for kept builds. Marking a build kept removes expiry only from live links. No change restores expired or revoked links. Ordinary links default to seven days capped by policy. Presets use elapsed days and custom dates end in controller local time within the cap. Lowering the maximum caps remaining dated lifetimes from the change date.
- The explicit Related builds and Re-run options qualify the single-build and read-only goals. Traversal follows only recorded connections, respects sharing restrictions on each job and stops at disabled jobs. Controller section switches immediately suppress those sections on existing links. Creator departure does not invalidate links.
- Share again requires fresh delivery confirmation. Aborts count as completion. Test cards contain no live link and are sent once. Audit references identify links without revealing usable bearer URLs.
- QR codes and custom theme headers are deferred. Initial holder languages are assumed to be English, French, German, Spanish, Brazilian Portuguese, Japanese, Simplified Chinese and Korean, with English fallback and further locales through normal translation.
- Dependencies include existing job permissions, recorded causes, archived files, test reports, job scheduling, optional Mailer and reachable chat services. No guest identities, whole-job shares, configuration rights, comments, approvals or sign-off are included.
