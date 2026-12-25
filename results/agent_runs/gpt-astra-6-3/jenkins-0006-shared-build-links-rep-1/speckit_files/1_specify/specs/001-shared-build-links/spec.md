# Feature Specification: Shared Build Links

**Feature Branch**: Detached checkout, feature directory `001-shared-build-links`  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Shared Build Links PRD dated 2026-12-04, targeting Jenkins weekly 2.545 and LTS 2.552.

Teams can withdraw anonymous read access while giving outside partners a link to selected evidence from one build. Anyone holding the link can exercise its selected capabilities until access ends.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share a build with a vendor (Priority: P1)

A release engineer shares a firmware build and allows three image downloads.

**Why this priority**: Vendors need release files without access to the rest of Jenkins.

**Independent Test**: With anonymous read disabled, open two differently scoped links to the same build in a signed-out browser.

**Acceptance Scenarios**:

1. **Given** a readable build, **When** the engineer supplies a label and confirms the defaults, **Then** the copied link shows only Summary and no job navigation.
2. **Given** a second link with Artifacts, **When** a vendor resumes an interrupted transfer and completes two more downloads, **Then** the next download is denied, Summary remains available and the first link still exposes no files.
3. **Given** identical release inputs, **When** automation and a human create separate links, **Then** each grants equivalent access with independent usage and expiry.

### User Story 2 - Control access throughout a link's lifetime (Priority: P1)

Sharers manage their own links, owners manage their jobs and administrators control sharing across Jenkins.

**Why this priority**: Teams need immediate withdrawal and predictable expiry before distributing links.

**Independent Test**: Use two creators and two jobs in different folders to verify each management role.

**Acceptance Scenarios**:

1. **Given** an active link, **When** its creator leaves, **Then** it still works until expiry or withdrawal.
2. **Given** two live links, **When** an owner disables one folder, **Then** the next request there returns 410 and the other folder remains accessible.
3. **Given** an administrator revokes filtered links in bulk, **When** sharing is re-enabled, **Then** revoked links remain unavailable and eligible unrevoked links work again.
4. **Given** a creator with sharing rights, **When** they extend one link and duplicate it for another recipient, **Then** only the original expiry changes and the copy starts with zero usage.

### User Story 3 - Diagnose and retry a failed test (Priority: P2)

An external QA team reads masked output, examines a failure and retries on a different device.

**Why this priority**: QA can resume work outside the internal team's working hours.

**Independent Test**: Share a parameterized test run with Console, Tests and Re-run enabled.

**Acceptance Scenarios**:

1. **Given** a running build, **When** output changes, **Then** the holder sees five-second updates until completion and can download masked text.
2. **Given** a failed case, **When** the holder reads its report and selects another allowed device, **Then** Run again queues the job, preserves other values and shows progress. The normal build page identifies the link and creator.

### User Story 4 - Trace release evidence (Priority: P2)

An auditor follows the release to its compliance scan and later deployment.

**Why this priority**: Connected evidence lets auditors verify stages independently.

**Independent Test**: Share a release with Related builds and add a downstream deployment after sharing.

**Acceptance Scenarios**:

1. **Given** a new deployment, **When** the auditor reloads and follows the chain, **Then** each connected page identifies the build and offers only permitted evidence.
2. **Given** a related page, **When** the holder requests files, a retry or an unrelated build, **Then** none is available through that page.

### User Story 5 - Deliver a hotfix update (Priority: P3)

Support sends a build directly to customer email or chat destinations.

**Why this priority**: Direct delivery saves manual steps once copying works.

**Independent Test**: Test a Teams destination and schedule a running build for delivery.

**Acceptance Scenarios**:

1. **Given** a rejected test card, **When** support reviews the response, **Then** they see the service's status and exact response text and can correct the destination.
2. **Given** deferred delivery, **When** a build finishes or is aborted, **Then** recipients receive the final result or support sees the delivery failure after retries.

### Edge Cases

- Simultaneous transfers competing for the final allowance must never complete more downloads than permitted. A partial transfer alone consumes none.
- A finished page previously viewed through a broader link must never reveal extra sections, another label or stale access on a narrower link, including machine-readable views.
- A cycle in build relationships must terminate without duplicate entries. Missing or disabled jobs expose no evidence or onward navigation.
- A deleted build's old link must never resolve to a replacement with the same name and number. Revocation during deferred delivery cancels outstanding sends.
- If the job becomes unbuildable or a parameter choice becomes invalid, explain the failure without queuing a build.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Jenkins MUST allow signed-in users who can see the build and hold Run/Share to create and duplicate links. Job/Read implies Run/Share by default across matrix and folder permissions. Administrators can remove that implication in Configure Global Security.
- **FR-002**: Show Share in the build sidebar and overflow menu only when authorized and sharing is enabled. Require a nonblank label and a lifetime for dated links. Include Summary always and leave all optional sections unchecked. Explain each in one plain-language line.
- **FR-003**: Disable Tests without reports, Artifacts without archives, Related builds without connections and Re-run for disabled or unbuildable jobs. Reject unavailable selections, invalid limits and out-of-policy dates across all creation channels.
- **FR-004**: Offer 1, 7, 14 and 30 days within policy or a custom future date within policy. Show expiry before confirmation and immediately return a unique unguessable URL with Copy. Use the configured resource root when present, otherwise the Jenkins root, followed by `/share/<id>/`.
- **FR-005**: Release automation MUST be able to create links through Jenkins REST and command-line interfaces with the same fields, authorization, validation and returned URL as the dialog.
- **FR-006**: A creator retaining Run/Share can extend a live dated link up to the maximum from today or revoke their link. Share again requires Run/Share and a new label, copies eligible settings and creates an independent link under the current user's name.
- **FR-007**: Possession alone grants the selected holder actions without account, login, session or additional credentials. Use the label as title and Jenkins styling without sidebar, job breadcrumbs or search. Summary shows job and build display names, number, result, start time, duration, description and causes.
- **FR-008**: Enforce current link, build and section eligibility on every request, including direct downloads, retries, nested pages and JSON polling at `/share/<id>/api/json`. JSON MUST match the visible evidence. Unknown identifiers return 404. Expired, revoked or sharing-disabled links return 410 with a short explanation. No general browsing, configuration, comments, approvals or other actions are granted.
- **FR-009**: Console provides full annotated output with normal masking and a masked plain-text download. Refresh enabled console output every five seconds while running. Finished pages stop automatic refresh. Tests provides summary and individual case pages.
- **FR-010**: Related builds MUST list recursive upstream causes and direct downstream builds naming the current build as upstream, showing job, number and result. Re-evaluate connections on each page load. Each eligible connected build opens under `/share/<id>/related/<job full name>/<number>/` with its own list, Summary and only the original Console and Tests selections where applicable. Never grant related artifacts or retries.
- **FR-011**: Artifacts lists archived files from the original build with original filenames and resumable range downloads. Allow unlimited downloads by default or 1, 3, 5 or 10 total across all files and holders per link. Count each completed file once, including resumed transfers.
- **FR-012**: At exhaustion both the list and download requests MUST display “This link's downloads have been used. Ask the sender for a new link.” Other sections remain available.
- **FR-013**: Only an explicit Run again submission on an eligible original build queues the same job under normal queue authorization. Allow edits only to existing string and choice parameters, enforce valid choices and retain all other original values without revealing protected values.
- **FR-014**: Record “Started through shared link '<label>' (created by <sharer>)” in normal build causes. Show the resulting number when assigned and evolving result on the holder page until navigation away, without automatically sharing the new build.
- **FR-015**: Offer immediate or, for running builds, Send when finished delivery. Support one or more email recipients through configured Mailer when available and incoming webhooks for Slack, Microsoft Teams, Mattermost and Google Chat. Chat cards include label, build, result and link.
- **FR-016**: Offer each sharer only their own five most recent webhook destinations. Send test immediately posts a sample and displays the exact service status and body as inert text. Respect controller proxy settings, supported service redirects and a 30-second timeout.
- **FR-017**: Retry failed deliveries three times at successive intervals of 1, 5 and 15 minutes. Show failure on the build link list. Check validity before every delivery and never resend to successful recipients.
- **FR-018**: Users with Run/Share see live build links with label, sections, creator, expiry or retention status, views, downloads used and delivery status. Job/Configure holders see and can revoke every live link in their job's Shared links tab within their authority.
- **FR-019**: Overall/Administer holders can list all controller links under Manage Jenkins → Shared Build Links, filter by job, sharer and expiry, revoke individually or in bulk and manage global settings.
- **FR-020**: Default sharing off for upgrades and on for new installations from 2.545, with opt-in preview on 2.543. Administrators can disable sharing globally or each optional section independently. All sections start available. Job/Configure holders can disable sharing on their job or folder and all descendants. A child cannot override a disabled ancestor.
- **FR-021**: Enforce a maximum of 1–180 days, default 30. Reject access at expiry. Builds marked Keep this build forever have no dated expiry while retained and must clearly display that exception. Removing the mark starts the then-current maximum lifetime.
- **FR-022**: Preserve links, usage and withdrawal across restarts, job moves and renames, creator permission changes and account removal. Delete associated links when their build or job is deleted.
- **FR-023**: Record creation, extension, revocation and delivery in informational logs and notify audit subscribers with link reference, job, build, creator and sections. Record actor and time for revocation. Count views and downloads per link and log them at fine detail.
- **FR-024**: Only with usage statistics enabled, report aggregate weekly creations, sections chosen, delivery types and proportion opened at least once. Exclude recipient details, build content and usable links.
- **FR-025**: Provide localized holder pages and messages in eight launch languages with English fallback and normal translation support thereafter.

### Key Entities

- **Shared link** — One original build, private URL, label, creator, creation time, selected sections, expiry or retention exception, revocation history, download allowance and usage totals.
- **Build relationship** — A directed upstream cause connecting two builds, used to determine currently reachable evidence.
- **Sharing policy** — Controller limits, permission defaults, section controls and inherited folder and job restrictions.
- **Delivery** — A link's recipient, channel, timing, attempts and outcome. Recent chat destinations belong to the individual sharer.
- **Retry** — A queued build associated with the originating link, creator and approved parameter values.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within 90 days of LTS release, at least 30% of participating controllers initially granting anonymous Job/Read have removed it.
- **SC-002**: At the 90-day review, median time from build availability to first vendor view is under five minutes across design partners.
- **SC-003**: Fewer than ten sharing-related support tickets are filed in the first quarter following LTS.
- **SC-004**: In acceptance trials, all 40 teams polling the same release every 30 seconds for ten minutes receive only their authorized evidence. Every withdrawal takes effect on the next request.
- **SC-005**: In vendor trials, interrupted and resumed 1–3 GB image transfers consume exactly one allowance per completed file, with zero completions above the cap.
- **SC-006**: Each of the five design partners completes its primary workflow without anonymous read or a guest account and confirms the evidence or action meets its stated need.

## Assumptions

- The explicit retention rule in PRD §10.2 overrides goal G2. Marking a build removes expiry only for still-live links. Neither retention nor re-enabling sharing revives expired or revoked links.
- Default to seven days or the maximum if shorter. Presets run from confirmation. Custom dates end at controller-local day end within the maximum. A lower maximum shortens outstanding dated lifetimes to at most that many days from the change. Raising it never extends links automatically.
- Related builds is the explicit exception to single-build evidence. Only actual cause connections qualify. Disabled sections disappear immediately from existing links and return only if originally selected and re-enabled. Current access and relationships take precedence over reuse of finished content.
- Share again resets delivery destinations. Management lists and audit references do not reveal usable bearer URLs or webhook secrets. A view counts a successful landing-page open, excluding automatic refreshes and polling.
- Aborted builds count as finished for delivery. Test cards contain sample data. QR codes and custom theme headers are deferred to keep the holder page free of controller navigation.
- Assume launch languages are English, French, German, Spanish, Brazilian Portuguese, Japanese, Simplified Chinese and Korean. Localization depends on translation availability.
- Adoption is measured with a consenting baseline cohort. Additional trial criteria SC-004 through SC-006 translate partner workflows into acceptance targets.
