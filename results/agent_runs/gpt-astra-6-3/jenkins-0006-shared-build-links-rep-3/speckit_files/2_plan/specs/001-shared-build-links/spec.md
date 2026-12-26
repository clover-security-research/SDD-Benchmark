# Feature Specification: Shared Build Links

**Feature Branch**: Detached checkout, no branch created  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Shared Build Links PRD, updated 2026-12-04

Teams need to show outsiders evidence from one build without granting anonymous job access, creating accounts or circulating stale copies. Anyone who receives a forwarded link has the same access as the original recipient. Sharing excludes whole jobs, folders, views, configuration, comments, approvals and sign-off.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share build evidence (Priority: P1)

A support engineer shares a hotfix result with a customer whose team has no Jenkins accounts.

**Why this priority**: This lets teams remove anonymous read access.

**Independent Test**: Disable anonymous read and open two differently scoped links to a running build in a signed-out browser.

**Acceptance Scenarios**:

1. **Given** a reader with sharing permission, **when** they enter a label and accept defaults, **then** they can copy a link showing only Summary.
2. **Given** another link including Console and Tests, **when** the customer follows progress and opens a case, **then** masked output and case details appear only through that link, including in machine-readable results.
3. **Given** release automation with equivalent permissions, **when** it submits the same choices, **then** it receives a working URL with the same restrictions.

### User Story 2 - Control access over time (Priority: P1)

A job owner reviews external access and an administrator limits sharing across the controller.

**Why this priority**: Teams need to withdraw access immediately even after an employee leaves.

**Independent Test**: Create links for two jobs in different folders, remove the creator and exercise owner and administrator controls.

**Acceptance Scenarios**:

1. **Given** a departed creator, **when** a holder opens a live link, **then** it works until an independent access restriction applies.
2. **Given** a disabled folder, **when** holders refresh, **then** only affected links stop working. Re-enabling restores only otherwise valid links.
3. **Given** two selected links, **when** an administrator bulk revokes them, **then** neither serves further requests and unselected links remain unchanged.

### User Story 3 - Download firmware (Priority: P2)

A manufacturer needs three copies of a signed image over an unreliable connection.

**Why this priority**: Large transfers must resume without wasting the allowance.

**Independent Test**: Share two files with a combined limit of three and interrupt a transfer.

**Acceptance Scenarios**:

1. **Given** an interrupted download, **when** it resumes and completes, **then** the original filename is preserved and one download is counted.
2. **Given** three completed downloads across both files, **when** another is attempted, **then** the holder sees the exhaustion message and can still read Summary.

### User Story 4 - Trace release evidence (Priority: P2)

An auditor follows causes from a release to a scan and a later deployment.

**Why this priority**: Auditors need attributable evidence across stages without job browsing.

**Independent Test**: Share a release with Related builds and Console, then complete a connected deployment.

**Acceptance Scenarios**:

1. **Given** a new downstream build, **when** the auditor reloads and follows its entry, **then** the address identifies the job and number and the page offers Console and further connections.
2. **Given** an unrelated build, **when** its address is requested through the link, **then** no build information is returned.

### User Story 5 - Retry a device test (Priority: P2)

A vendor retries a failed test on a different supported device.

**Why this priority**: External QA can continue across time zones.

**Independent Test**: Share a parameterized build with Re-run and inspect the queued build and holder page.

**Acceptance Scenarios**:

1. **Given** a valid device choice, **when** the vendor selects Run again, **then** one run queues with that choice, preserved remaining values and visible attribution.
2. **Given** a job disabled after sharing, **when** a retry is requested, **then** nothing queues and the holder sees why.

### User Story 6 - Deliver a result (Priority: P3)

Support sends a hotfix link directly to a customer channel or mailing list.

**Why this priority**: Delivery saves manual coordination once copying works.

**Independent Test**: Test a channel, then schedule delivery for a running build.

**Acceptance Scenarios**:

1. **Given** a rejected test card, **when** the service responds, **then** the sharer sees its exact status and body in the dialog.
2. **Given** deferred delivery, **when** the build is aborted, **then** recipients receive the final outcome and link, or the sharer sees delivery failure after retries.

### Edge Cases

- Alternating broad and narrow links to the same finished build must never mix content, labels, actions or counters. Expiry also applies during polling and transfer resumption.
- Concurrent requests for the final download allow at most one completion. A disconnected transfer releases its unused allowance.
- Repeated causes and cycles produce no duplicate entries or endless lists. Removed or excluded builds disclose no metadata.
- Moving a job preserves links. Deleting and recreating a job or build at the same address never restores old access.

## Requirements *(mandatory)*

### Functional Requirements

#### Creation and viewing

- **FR-001** A signed-in user who can read the build and has Run/Share can use Share from the build sidebar and overflow menu. Job/Read implies Run/Share by default, including matrix and folder permissions. Administrators can remove that implication in Configure Global Security and require explicit grants.
- **FR-002** Require a nonblank label. Always include Summary. Offer Console, Tests, Artifacts, Related builds and Re-run unchecked, each with a one-line explanation. Grey out Tests without results, Artifacts without archives, Related builds without eligible connections and Re-run for disabled or unbuildable jobs. Reject unavailable selections across all creation methods.
- **FR-003** Offer 1, 7, 14 or 30 days and a future custom date within policy, optional artifact allowance and optional delivery. Show the effective expiry or retention exception before confirmation. Immediately return a Copy button and an unguessable unique URL at `/share/<id>/` on the configured resource root, otherwise the main Jenkins root.
- **FR-004** Support equivalent creation through REST, command line and release Pipeline automation with the same validation, permissions and returned URL. Invalid submissions create nothing and identify the invalid choice.
- **FR-005** Creators retaining Run/Share may Extend a live dated link up to the current maximum from today. Share again requires Run/Share and creates an independently revocable copy with a new label, current policy checks, fresh lifetime and zero usage.
- **FR-006** Possession alone grants the link's scope without login, session or other credentials. Use the label as title and Jenkins styling without sidebar, job breadcrumbs or search. Summary contains job and build display names, build number, result, start time, duration, description and causes. Render links and annotations without granting further navigation into Jenkins.
- **FR-007** Show full selected console output with normal annotations and masking plus a masked plain-text download. Refresh running output every five seconds until completion. Finished pages do not refresh automatically. Selected Tests provides summary and individual case pages where available.
- **FR-008** Offer holders a JSON representation at `/share/<id>/api/json` with the same permitted information. Enforce current scope and validity on every request including direct files, related pages and actions, independent of viewer sign-in, prior views and creator account or permission changes. All access is read-only except explicit Run again.

#### Connected builds, files and retries

- **FR-009** With Related builds selected, list recursive upstream causes and direct downstream builds naming the current build as an upstream cause. Recalculate connections on each page load, including later builds. Show job name, number and result. Each eligible entry opens under `/share/<id>/related/<job full name>/<number>/`, including nested jobs.
- **FR-010** Every related page allows further traversal under the same rules and shows Summary plus only the original Console and Tests selections where available. Never include artifacts, allowances or retries there. Only builds reachable through eligible connections from the original may be opened.
- **FR-011** List archived files only for selected Artifacts. Preserve filenames and support resumable byte ranges for 1–3 GB transfers. Allow unlimited downloads by default or 1, 3, 5 or 10 shared across files and holders per link. Count each completed file once, including resumed transfers. Partial transfers, interruptions and retries of incomplete portions cost nothing extra.
- **FR-012** At exhaustion show “This link's downloads have been used. Ask the sender for a new link.” in Artifacts and on download requests. Other sections remain available.
- **FR-013** Only explicit Run again on an eligible original build with Re-run enabled may queue the same job under normal queue authorization. Start from original parameters. Allow edits only to existing string and choice fields, validate allowed choices and preserve other values without exposing protected values. Reject invalid edits or unavailable jobs without scheduling.
- **FR-014** Show “Started through shared link '<label>' (created by <sharer>)” in the new build's normal causes. Show queue progress, then the new number and evolving result under the link until navigation away. This grants no additional build access.

#### Delivery

- **FR-015** Offer email to one or more recipients when Mailer is installed and configured. Accept incoming webhooks for Slack, Microsoft Teams, Mattermost and Google Chat. Send cards containing label, build, result and link. Respect controller proxy settings, supported regional redirects and a 30-second timeout. Restrict destinations and redirects to the supported services.
- **FR-016** Send test immediately posts a sample card and displays the exact response status and body as inert text, or reports a timeout or connection failure. Offer each sharer only their own five most recent distinct webhook URLs.
- **FR-017** Send immediately unless Send when finished is selected for a running build. Deliver on any terminal result. Retry failed deliveries per destination three times after successive waits of 1, 5 and 15 minutes. Show failures on the build list. Suppress pending sends for invalid links.

#### Governance and reporting

- **FR-018** Overall/Administer controls Manage Jenkins → Shared Build Links. Sharing defaults off on upgrade and on for new installations from weekly 2.545. Allow a maximum of 1–180 days, default 30. All five optional sections are available by default and independently switchable. Disabled sections become unavailable immediately.
- **FR-019** Job/Configure permits disabling sharing on that job or an entire configured folder subtree. Controller, folder or job disablement prevents creation and suspends existing access on the next request. Return 410 Gone with a short notice for suspended, expired or revoked links and 404 for unknown links. Suspension never pauses expiry or reverses revocation.
- **FR-020** Ordinary links expire at their chosen deadline within the maximum. While Keep this build forever applies, live links have no expiry. Removing that designation starts the normal maximum from that day. Neither designation change revives expired or revoked links.
- **FR-021** Users with Run/Share see live build links with label, sections, creator, expiry, views, completed downloads, allowance and delivery status. They may revoke their own links. Job/Configure holders see all live links in the job's Shared links tab and may revoke any there. Administrators see all controller links, filter by job, creator and expiry and revoke individually or in bulk.
- **FR-022** Preserve link state, counts and pending deliveries across restarts and job moves or renames. Delete associated links on build or job deletion.
- **FR-023** Record creation, extension, revocation and delivery at informational level and notify audit extensions with link reference, job, build, creator, sections, actor, time and outcome. Count views and downloads per link and log them at fine detail. Keep usable access URLs and delivery secrets out of logs and statistics.
- **FR-024** Through existing opt-in usage reporting measure weekly creations, section choices, delivery types and proportion opened at least once. Exclude identifying build, user and recipient data.

### Key Entities

- **Shared link** binds one original build to a label, creator, creation time, selected sections, expiry or retention status, allowance, usage, deliveries and revocation actor and time.
- **Build connection** links two runs through an upstream cause. Its current eligibility determines which evidence a holder can follow.
- **Sharing policy** combines controller settings, inherited folder and job restrictions and the sharer's permissions.
- **Delivery** associates a link with a destination, timing, attempts and outcome. Recent channel destinations belong to the individual sharer.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At 90 days after LTS release, at least 30% of participating controllers granting anonymous Job/Read at baseline have removed it.
- **SC-002** During those 90 days, median time from build completion to first vendor view is under five minutes across design partners, counting pre-completion views as zero delay.
- **SC-003** Fewer than ten sharing support tickets are received in the first quarter after LTS release.
- **SC-004** In acceptance trials, all five design partners complete their primary task without assistance and confirm that recipients see only intended evidence.
- **SC-005** With 40 teams polling the same release every 30 seconds for ten minutes, every response respects its link's scope and the first request following withdrawal denies access in every trial.

## Assumptions

- The specific retention rule in PRD §10.2 overrides the universal expiry goal. The default ordinary lifetime is seven days or the lower configured maximum. Custom dates end in controller local time within the maximum. Lowering the maximum shortens outstanding ordinary deadlines to at most that many days from the change. Raising it never automatically extends links.
- Related builds are the explicit exception to single-build visibility. Require creator read and sharing rights for each connected build when first included. Preserve granted access after creator departure, omit new connections if rights cannot be established and always honor current target sharing restrictions.
- Share again copies sections and allowance subject to review. Recipients must be selected afresh. Aborted builds count as finished. A view means opening the main page or requesting its JSON result, excluding background console refreshes.
- Audit references identify links without conferring access. A completed download means one whole file transferred across one or more requests. The cap governs transfers, not subsequent copying by recipients.
- Defer QR codes and custom theme headers. Initial holder languages are assumed to be English, French, German, Spanish, Brazilian Portuguese, Japanese, Simplified Chinese and Italian, with English fallback and further translations through normal Jenkins localization.
- Rollout assumes partner preview on 2.543, weekly 2.545 on 2027-02-16 and LTS 2.552 in May 2027. Adoption and vendor timing use consenting partner observations because anonymous holders have no Jenkins identity.
