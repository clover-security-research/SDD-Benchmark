# Feature Specification: Shared Build Links

**Feature Branch**: Checkout at detached HEAD

**Created**: 2026-12-09

**Status**: Draft

**Input**: Shared Build Links PRD, updated 2026-12-04.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share one build with an outside viewer (Priority: P1)

A release engineer gives a vendor access to the status and selected sections of a single build.

**Why this priority**: Teams can share release information without granting anonymous Job/Read.

**Independent Test**: Create a Summary and Console link and open it in a signed-out browser with anonymous read disabled.

**Acceptance Scenarios**:

1. Given an eligible sharer, when they create a link, then they can immediately copy its URL and the vendor sees only the Summary and selected sections, including through direct requests.
2. Given two links to one finished build with different selections, when recipients alternate requests for the page and JSON, then each receives exactly its own authorized content.
3. Given a running build shared with Console enabled, when a recipient keeps the page open, then the console updates every five seconds until completion. A finished page has no automatic console refresh.

### User Story 2 - Control and audit shared access (Priority: P1)

A job owner reviews the job's live links and an administrator governs sharing across the controller.

**Why this priority**: Owners need immediate control after a URL is distributed.

**Independent Test**: Create several links and verify inventory visibility, expiry, policy changes and bulk revocation with the corresponding roles.

**Acceptance Scenarios**:

1. Given a live link, when its creator leaves the organization, then it remains available until expiry, revocation or an applicable policy change.
2. Given an open page, when an authorized owner revokes the link or disables job or folder sharing, then the next request returns Gone. Revocation remains effective after sharing is re-enabled.
3. Given links from multiple jobs and sharers, when the administrator filters by job, sharer and expiry and bulk revokes the results, then every selected link becomes unavailable on the next request.

### User Story 3 - Resume a capped artifact download (Priority: P2)

A manufacturer resumes a large image download without spending an extra allowance.

**Why this priority**: A slow connection should preserve the agreed number of completed downloads.

**Independent Test**: Interrupt a transfer, resume it and exhaust a three-download link.

**Acceptance Scenarios**:

1. Given a three-download link, when a file transfer is interrupted and later completed by resuming, then the original filename is preserved and exactly one allowance is used.
2. Given one remaining allowance, when simultaneous downloads compete for it, then at most one additional download completes. At exhaustion, the artifact notice appears and the other shared sections keep working.

### User Story 4 - Follow authorized build relationships (Priority: P2)

An auditor follows release evidence through upstream and downstream builds.

**Why this priority**: The auditor needs to verify multiple stages of the release.

**Independent Test**: Share a release with Related builds and Tests enabled, then complete a downstream build and follow its relationship.

**Acceptance Scenarios**:

1. Given an authorized upstream chain and downstream build, when the holder follows a relationship, then the destination shows its Summary, enabled Console and Tests where available, and its own authorized relationships.
2. Given a build outside the link's authorized relationships, when a holder requests it directly, then the request reveals no build information.

### User Story 5 - Request a rerun (Priority: P2)

A device lab queues another build with an allowed device model and watches its result.

**Why this priority**: The lab can retry a test without waiting for the team.

**Independent Test**: Open a rerun-enabled link, edit an allowed choice, queue the run and observe progress.

**Acceptance Scenarios**:

1. Given an enabled and buildable job, when the holder changes accepted string or choice values and submits, then Jenkins queues the job with the resulting parameters, records the link label and creator as the cause, and shows the resulting build number and status.
2. Given an invalid choice, an edit to another parameter type, or a job that became unbuildable, when the holder submits, then no build is queued and the holder receives an actionable message.

### User Story 6 - Deliver a link from Jenkins (Priority: P3)

A support engineer sends a hotfix link to a customer channel after the build finishes.

**Why this priority**: Delivery from the share dialog avoids copying an incomplete result into a customer channel.

**Independent Test**: Test a permitted destination, schedule delivery for a running build and observe both successful delivery and the failure state.

**Acceptance Scenarios**:

1. Given a permitted chat destination, when the sharer sends a test, then Jenkins posts a sample card and shows the response status and safe diagnostic text.
2. Given deferred delivery, when the build reaches a terminal result including Aborted, then Jenkins sends the final result and link. An unsuccessful delivery is retried and its failure is visible in the build link list.

### Edge Cases

- Empty test, artifact and relationship data and disabled or unbuildable jobs make the corresponding choices unavailable.
- Unknown links return Not Found. Known expired, revoked or policy-disabled links return Gone. Deletion removes links, while a build's job rename or move preserves their URLs subject to destination policy.
- Expiry, revocation and section restrictions apply to the next request, including refreshes, related pages, JSON, resumed downloads and rerun actions. An already authorized transfer may finish.
- Related graphs may contain cycles, missing builds and late arrivals. Lists deduplicate accessible builds, omit deleted entries and reflect new eligible relationships on a fresh request.
- A failed or abandoned transfer does not consume an allowance. An unfinished transfer's reservation eventually becomes available for another transfer.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Jenkins MUST expose Share in the build sidebar and overflow menu to authenticated users with Run/Share when sharing is enabled. Job/Read implies Run/Share by default. Administrators can remove that implication in global security settings.
- **FR-002** — Creation MUST require a label and offer Summary plus independently selectable Console, Tests, Artifacts, Related builds and Re-run, all optional sections initially off. The dialog MUST explain each section in one line, disable inapplicable and disallowed sections and offer an optional artifact cap and delivery.
- **FR-003** — Creators MUST be able to select 1, 7, 14 or 30 days where allowed, or a future custom date within the administrator's maximum. Jenkins MUST immediately return a copyable, unguessable URL in the form `<root URL>/share/<id>/`, using the configured resource root URL when available.
- **FR-004** — Authorized users MUST be able to create equivalent links from the dialog, authenticated REST creation at `POST <build URL>/share/create`, the `create-share-link` CLI command and Pipeline automation, with equivalent authorization, validation and resulting link fields.
- **FR-005** — Creators with Run/Share MUST be able to extend a live owned link within the current maximum measured from the extension time. Share again MUST create a separate link with a new label and independent expiry, counters and revocation, carrying over the permitted section selection and cap.
- **FR-006** — Holders MUST be able to open authorized content without a Jenkins account. The Jenkins-styled page MUST show the link label and Summary with job display name, build display name and number, result, start time, duration, description and causes. It MUST omit login prompts, sidebar, job breadcrumbs and search. Holder access is limited to the shared content and the explicitly enabled rerun action. Guest accounts, whole-job sharing, configuration edits, comments, approvals and sign-off are outside scope.
- **FR-007** — Console MUST offer full output with the build page's annotations and masking, plus masked plain-text download. Tests MUST provide the summary and individual case pages when available. Running builds MUST refresh shared console output every five seconds until finished. Finished build content MUST require no automatic refresh. The holder JSON at `/share/<id>/api/json` MUST expose the same authorized build information as the page.
- **FR-008** — Related builds MUST list eligible recursive upstream builds and direct downstream builds with job name, number and result, reflecting relationships added after sharing. A related page MUST identify the job full name and build number in its URL, show Summary and the authorized Console and Tests sections, and allow onward navigation through eligible relationships. Related pages MUST exclude artifacts and rerun actions.
- **FR-009** — Artifacts MUST list archived files and support downloads under their original names, including HTTP ranges. Limits MUST be unlimited by default or set to 1, 3, 5 or 10 completed file downloads per link. Requests that finish a resumed logical transfer MUST count once. Concurrent transfers MUST honor the cap. At exhaustion the section and new download requests MUST say “This link's downloads have been used. Ask the sender for a new link.”
- **FR-010** — Run again MUST require deliberate form submission on the main shared page and revalidate policy, job buildability and accepted inputs before queueing. It MUST run the same job with the original build parameters, allowing only authorized string and choice value changes. The normal build page MUST show the cause “Started through shared link '<label>' (created by <sharer>)”. The holder MUST see the queued run's number once assigned and its ongoing result while remaining on the page, with progress limited to runs initiated through that link.
- **FR-011** — Optional delivery MUST support one or more email addresses using the installed Mailer configuration, and permitted incoming webhooks for Slack, Microsoft Teams, Mattermost and Google Chat using controller egress policy. Chat cards MUST include label, build, result and link. The webhook test MUST show response status and diagnostics as inert text with sensitive details removed. The sharer MUST see up to five of their own recent destinations, with saved secrets masked.
- **FR-012** — For running builds, Send when finished MUST deliver after completion using the final result. Delivery MUST recheck link validity, use a 30-second timeout for chat requests and retry eligible failures after 1, 5 and 15 minutes. Delivery failures MUST be visible on the build link list.
- **FR-013** — Build pages MUST list live links for users with Run/Share, showing label, sections, sharer, expiry, views and downloads used. Job owners with Job/Configure MUST have a job-level live inventory and revocation controls. Creators with Run/Share can revoke their own links. Overall/Administer MUST provide a controller-wide inventory of all retained link records, job, sharer and expiry filters, and individual and bulk revocation.
- **FR-014** — Overall/Administer MUST control enablement, a maximum lifetime from 1 to 180 days (default 30), and controller-wide availability of each optional section (all available initially). Sharing MUST default off on upgrades and on for new installs beginning with the planned weekly rollout. Job/Configure MUST permit disabling sharing on the configured job or folder, with folder disablement applying to descendants.
- **FR-015** — Jenkins MUST check live link state, expiry, controller, folder and job policy, and section and target scope before every holder operation, including reused responses. Re-enabling controller, folder or job sharing MUST restore otherwise valid links. Links MUST survive restart and creator account removal. Jenkins MUST remove link records when the shared build or job is deleted and preserve them on rename or move.
- **FR-016** — Jenkins MUST record creation, extension, revocation and delivery at INFO and provide corresponding events for audit integrations. Records MUST correlate the link, job, build, sharer and sections without exposing the usable URL. Views and downloads MUST be counted per link and logged at FINE. Opt-in usage statistics MUST report weekly link creation, selected sections, delivery type and the fraction of links opened at least once.
- **FR-017** — Holder pages MUST ship with eight supported languages and a Jenkins default visual treatment. UI, automation, direct requests and reused responses MUST honor the same content and access boundaries.

### Key Entities *(include if feature involves data)*

- **Shared build link** — Bearer URL scoped to one build, with label, selected sections, creator, creation and expiry times, revocation details, counters and delivery state.
- **Sharing policy** — Controller enablement, lifetime and optional-section settings plus inherited folder and job restrictions.
- **Related build** — A build connected by recorded upstream causes and within the link's authorized scope.
- **Artifact transfer** — A logical file download that may span requests and consumes an allowance on completion.
- **Rerun** — A queued execution of the shared job with parameter values, link attribution and holder-visible progress.
- **Delivery and recent destination** — A delivery attempt tracks destination, timing and outcome. A private destination history belongs to one sharer.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Within 90 days of the planned LTS release, 30% of measured controllers that previously granted anonymous Job/Read remove it.
- **SC-002** — Within 90 days of LTS, the median elapsed time from build completion to a vendor's first link view is under five minutes for design partners.
- **SC-003** — Within the first 90 days of LTS, fewer than 10 support tickets concern sharing.
- **SC-004** — In a representative exercise with 40 links to one release and holders polling every 30 seconds, every successful response respects its link's scope and the 99th-percentile additional memory for serving shared pages is under 64 MB.
- **SC-005** — In acceptance testing, all requests made after expiry, revocation or disablement are denied, and a three-download link permits exactly three completed downloads despite interruptions and retries.
- **SC-006** — At least 90% of representative sharers and signed-out recipients complete the create, copy and open workflow on their first attempt without assistance.

## Assumptions

- The explicit every-link-expires goal governs retained builds as well. Marking or unmarking Keep this build forever affects build retention only. A lowered maximum caps each existing link at the last creation or extension time plus the new maximum. An elapsed expiry stays final.
- The Related builds selection authorizes relationships only where the creator had sharing authority at creation. That authorization is bounded to eligible jobs at creation and still honors each target's current sharing policy. New builds within that scope can appear dynamically. Account changes do not expand or invalidate the recorded scope.
- Customer chat destinations, including any redirect destinations, must be permitted by controller egress policy. Test responses may retain service diagnostics after redaction. Saved destinations are private to their creator. This preserves delivery troubleshooting while protecting credentials and controller-only services.
- Holder reruns require explicit per-job authorization for external reruns and a job-approved set of editable parameters and accepted values. Jenkins validates them before scheduling and uses the controller's normal queued-build authorization. This preserves the requested device selection without treating every string parameter as safe for an outside recipient.
- Share again starts a fresh lifetime selected by the creator and requires a fresh delivery choice. Deferred deliveries include aborted builds and are canceled when the link is no longer valid.
- Initial holder languages are English, French, German, Spanish, Brazilian Portuguese, Japanese, Simplified Chinese and Russian. Additional languages follow the project's translation process. QR codes and controller theme-plugin branding are deferred.
- The PRD's rollout targets remain the design review on 2026-12-15, feature-gated completion on 2027-01-26, preview on 2.543 on 2027-02-02, weekly 2.545 on 2027-02-16 and LTS baseline 2.552 in May 2027. Email depends on Mailer and working SMTP. Tests depend on the build publishing test results.
