# Feature Specification: Shared Build Links

**Feature Branch**: Detached checkout  
**Created**: 2026-12-09  
**Status**: Draft  
**Input**: Shared Build Links product requirements document

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share a build with an external recipient (Priority: P1)

A release engineer gives a vendor access to a build without granting anonymous job access. This is the primary sharing flow.

**Independent Test** — Create a Summary and Console link and open it in a signed-out browser.

**Acceptance Scenarios**

1. **Given** anonymous Job/Read is disabled, **When** the vendor opens the link, **Then** the vendor sees Summary and Console without signing in.
2. **Given** two links for the same build with different sections, **When** the vendor opens either link or requests its data directly, **Then** each response honors that link's selections, including after the other link was viewed.

### User Story 2 - Govern access to shared builds (Priority: P1)

Job owners and administrators can review and stop sharing. This lets teams withdraw access when circumstances change.

**Independent Test** — Revoke a link from the job list and request it again.

**Acceptance Scenarios**

1. **Given** a live link, **When** its creator leaves the organization, **Then** the link keeps working through its scheduled expiry unless access is withdrawn.
2. **Given** a live link, **When** an authorized job owner revokes it or an administrator disables sharing, **Then** the next holder request is denied.

### User Story 3 - Download a firmware image (Priority: P2)

A vendor can resume a large transfer and a release engineer can enforce a download cap. This supports recipients on slow connections.

**Independent Test** — Interrupt and resume an artifact download using a one-download link.

**Acceptance Scenarios**

1. **Given** one remaining download, **When** the recipient resumes the interrupted transfer and completes it, **Then** the complete transfer consumes one download and subsequent transfers are denied while Summary and any other selected sections remain accessible.

### User Story 4 - Follow pipeline evidence (Priority: P2)

An auditor can follow upstream and downstream builds from a release. This lets them confirm related stages completed.

**Independent Test** — Open a Related builds link and follow a build added to the chain after link creation.

**Acceptance Scenarios**

1. **Given** an eligible downstream deploy build finishes after the release was shared, **When** the auditor reloads Related builds, **Then** the deploy appears and its page exposes Summary and any selected Console and Tests.

### User Story 5 - Retry a test build (Priority: P2)

External QA can retry an eligible build with a different device choice. This avoids waiting for the Jenkins team to initiate a routine retry.

**Independent Test** — Retry an eligible job through a Re-run link with one allowed choice changed.

**Acceptance Scenarios**

1. **Given** a link with Re-run enabled, **When** QA submits an allowed parameter change, **Then** Jenkins queues the job, attributes the new run to the share, and shows its number and progress to that holder.

### User Story 6 - Deliver a link from Jenkins (Priority: P3)

Support engineers can deliver a link to a customer's email or chat channel. This reduces manual copying.

**Independent Test** — Send a test card and schedule a link for delivery when a running build completes.

**Acceptance Scenarios**

1. **Given** an approved Teams destination, **When** a deferred build finishes, **Then** the channel receives its label, build, final result and link.
2. **Given** a failed test delivery, **When** the sharer checks the dialog, **Then** it shows the status and safe diagnostic details.

### Edge Cases

- Unknown links and links removed with deleted jobs or builds return 404. Expired, revoked and administratively suspended links return 410 while their records exist.
- Concurrent artifact transfers respect the cap. An incomplete transfer can resume without a second charge, and requesting only the final range does not count as a completed file.
- Job moves and renames preserve the shared build's identity. Deleted or newly ineligible related builds disappear, and cycles do not repeat entries indefinitely.
- If the job becomes disabled or unbuildable after sharing, a rerun attempt is rejected without queuing a build.
- Delivery failures leave the created link available to copy. Deferred delivery does not send a link that is invalid at dispatch time.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Jenkins MUST offer Share on the build sidebar and overflow menu to authenticated users with Run/Share on eligible builds they can read. Job/Read implies Run/Share by default, and administrators can remove the implication independently of granting Job/Read.
- **FR-002** — Creation MUST require a label and an expiry choice of 1, 7, 14 or 30 days, or a custom date within the current maximum. Summary is mandatory and all optional sections start unchecked. Disable unavailable or inapplicable choices and give each section a plain-language description.
- **FR-003** — Creation MUST immediately return a copyable URL under the configured resource root if present and the main root otherwise. Build REST, CLI and Pipeline creation MUST enforce the same authorization, validation and settings as the dialog and return the created URL.
- **FR-004** — The creator with Run/Share MUST be able to extend a live link within the current maximum measured from the time of extension. Share again MUST create an independent link with a new label, fresh expiry and zero download usage, subject to current creation rules.
- **FR-005** — A valid link MUST open without an account, session or anonymous job permissions. Show the label and Summary with job display name, build display name and number, result, start time, duration, description and causes. Omit normal Jenkins navigation, search and any route into unrelated resources. The link grants only the selected views and actions.
- **FR-006** — Console MUST include the build page's annotations and masking and offer a plain-text download with equivalent masking. Tests MUST include summary and individual cases when present. Console refreshes every five seconds while the build runs and stops polling on completion. A holder-facing JSON view MUST expose the same authorized content and current status as the page.
- **FR-007** — With Related builds selected, holders MUST see upstream ancestors and directly triggered downstream builds, with job name, build number and result. Related pages use job full name and build number in their share URL and offer Summary, the selected Console and Tests when present, and further eligible relationships. Each related build must be readable by the creator when first included and allowed by current job, folder and controller sharing policy whenever accessed. Direct navigation must enforce the same scope. Related pages exclude Artifacts and Run again.
- **FR-008** — Artifacts MUST preserve original filenames and support resumable range downloads. Limits are unlimited by default or 1, 3, 5 or 10 completed file transfers per link. Retries and resumes of the same incomplete transfer MUST consume at most one download when it completes. When exhausted, the list and download responses MUST say “This link's downloads have been used. Ask the sender for a new link.” Other selected sections remain usable.
- **FR-009** — With Re-run selected and permitted for the job, holders MUST be able to explicitly queue the same job with the source build's parameters, editing only string and choice parameters approved for external changes. Choice values must be valid and protected values remain hidden and unchanged. Jenkins MUST apply the controller's normal queued-build authorization and show “Started through shared link '<label>' (created by <sharer>)” on the new build. The initiating holder sees only the new build's number and result until leaving the page.
- **FR-010** — The dialog MUST support email to one or more recipients via configured Mailer settings and chat cards for Slack, Teams, Mattermost and Google Chat via approved service destinations and controller proxy settings. Test sends MUST report response status and sanitized diagnostic text. Delivery MUST use approved destinations throughout, including after any redirect, and use a 30-second timeout for chat.
- **FR-011** — Sharers MUST see their five most recent approved webhook destinations for reuse, with credentials hidden. They can defer sending until a running build completes. Failed deliveries are retried after 1, 5 and 15 minutes between attempts and the build's link list reports delivery failures.
- **FR-012** — Users with Run/Share MUST see the build's live links with label, sections, creator, expiry, views and downloads used. Creators with Run/Share can revoke their links. Job/Configure grants access to the job's live link list and revocation of any of its links. Overall/Administer grants a controller-wide list of all retained links, filters by job, sharer and expiry, and individual and bulk revocation.
- **FR-013** — Administrators MUST be able to enable sharing, set a maximum lifetime of 1–180 days (default 30), and toggle each optional section independently (all enabled by default). Upgrades default to sharing off and new installs from 2.545 default to on. Job/Configure permits disabling sharing for the job or folder, with folder restrictions inherited by descendants.
- **FR-014** — Every link MUST have a finite expiry. Revocation, expiry and controller, folder or job suspension MUST apply on the next request to every share surface, even for previously viewed content. Re-enabling sharing restores eligible unexpired, unrevoked links. Disabling a section hides it and blocks direct access on existing links. Creator departure alone leaves existing authorized shares valid.
- **FR-015** — Links and management history MUST survive restart. Links follow job rename and move, and deleting the source build or job removes their links. Sharing grants no guest account, job-wide access, job configuration, comments, approvals or sign-off.
- **FR-016** — Creation, extension, revocation and delivery MUST be logged at INFO and made available to audit plugins with a non-secret link reference, job, build, sharer and sections. Views and completed downloads MUST be counted per link and logged at FINE. Opt-in telemetry reports weekly creation count, section choices, delivery type and fraction opened at least once without exposing access credentials or destinations.
- **FR-017** — Holder pages MUST ship with eight launch languages and use Jenkins' normal translation process for additional languages.

### Key Entities

- **Shared build link** — Access credential for one build, with label, creator, timestamps, selected sections, expiry, revocation history, download cap, usage and delivery records.
- **Sharing policy** — Controller enablement, maximum lifetime, section availability, and inherited folder and job restrictions.
- **Related build** — A build connected by a recorded upstream cause and eligible to be shown through the link.
- **Artifact transfer** — A file transfer with completion state used to enforce a link's download allowance across resumed requests.
- **Delivery** — Channel, recipient or saved destination, send timing, attempts and outcome. Recent destinations belong to the user who used them.
- **Rerun** — The queued build associated with a holder's explicit request and attributed to the creating sharer and link label.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Within 90 days of LTS availability, 30% of controllers in the baseline cohort granting anonymous Job/Read remove it.
- **SC-002** — Within 90 days of LTS availability, design partners record a median of under five minutes from build availability to the vendor's first view. Fewer than 10 sharing-related support tickets are recorded in the first 90 days.
- **SC-003** — In acceptance testing, every combination of two differently scoped links for one build preserves its selected sections across browser, direct and machine-readable requests. Every request after revocation or suspension is denied.
- **SC-004** — With 40 shares of one finished build polling every 30 seconds on a busy test controller, 95% of holder page and status requests complete within one second.
- **SC-005** — In testing, interrupted and resumed downloads of 1–3 GB images preserve file contents and filenames and consume exactly one allowance per completed transfer.
- **SC-006** — At least 90% of design-partner sharers can create and copy a link without assistance on their first attempt.

## Assumptions

- The universal expiry goal takes precedence over the retention exception in PRD §10.2. Keeping a build forever does not extend a link. Lowering the maximum shortens existing links as needed, measured from issuance or the last extension. Raising it does not extend them automatically.
- Related builds can appear after creation when the creator's access can be verified. Previously approved related entries survive creator departure while current sharing policy still permits them. New entries are withheld when creator access cannot be verified.
- External rerun requires job-owner opt-in. The owner selects editable string and choice parameters, and a build is ineligible if its remaining parameter values cannot safely be replayed.
- Completed downloads are logical file transfers, including all resumed portions. Separate concurrent transfers cannot exceed the cap. Finished pages may reflect later changes to relationships, policy and usage.
- Chat delivery and test sends use administrator-approved provider destinations. Credentials and unrestricted upstream response bodies are excluded from diagnostics. The Mailer plugin is required for email only.
- Aborted builds count as finished for deferred delivery. QR codes and custom theme headers or logos are out of scope for launch.
- Launch languages are English, French, German, Japanese, Korean, Brazilian Portuguese, Simplified Chinese and Spanish.
- The PRD targets a gated design-partner preview on 2.543, new-install enablement on weekly 2.545 and LTS baseline 2.552. The one-second response target and first-attempt completion rate are acceptance assumptions for this specification.
