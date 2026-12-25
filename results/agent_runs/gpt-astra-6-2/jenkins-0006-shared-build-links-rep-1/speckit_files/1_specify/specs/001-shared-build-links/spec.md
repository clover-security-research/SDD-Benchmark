# Feature Specification: Shared Build Links

**Feature Branch**: Detached checkout  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Shared Build Links PRD, approved December 2026. Give an outside recipient time-limited access to selected material from one Jenkins build.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Show a customer a build (Priority: P1)

A support engineer needs to show a customer whether a hotfix shipped. Sharing the result without creating an account is the smallest useful release.

**Independent test**: Disable anonymous read and open a copied link in a signed-out browser.

1. **Given** a reader with sharing permission, **when** they enter a label and create a Summary-only link, **then** the customer sees the labeled summary and can poll the same information in JSON.
2. **Given** a second link for the same build that includes Console, **when** the two holders alternate requests, **then** only the second can read the console.
3. **Given** the creator has left the organization, **when** the customer returns before expiry, **then** the same link still works.

### User Story 2 - Control external access (Priority: P1)

Job owners need to withdraw a vendor's access. Administrators need to suspend sharing across the controller before teams can retire anonymous read.

**Independent test**: Create links in two folders and exercise job, folder and controller controls.

1. **Given** two live links on a job, **when** its owner revokes one, **then** its next request reports Gone and the other remains usable.
2. **Given** an administrator disables sharing, **when** either holder returns, **then** both see Gone. Re-enabling restores only links still eligible.
3. **Given** a creator with Run/Share, **when** they extend their live link and duplicate it for another vendor, **then** the original has its new expiry and the copy has an independent label, expiry, usage and revocation state.

### User Story 3 - Deliver a firmware image (Priority: P2)

A release engineer gives a manufacturer three downloads of a signed image. Resuming a large transfer matters on the factory connection.

**Independent test**: Share an archived image with a three-download limit and interrupt one transfer.

1. **Given** an interrupted download, **when** the manufacturer resumes and completes it, **then** the original filename is preserved and exactly one download is used.
2. **Given** three completed downloads, **when** the holder tries another artifact, **then** Jenkins shows the exhaustion message and Summary remains available.

### User Story 4 - Retry a failed device test (Priority: P2)

An external QA lead needs the failed case and console before retrying on another device without waiting for a Jenkins user.

**Independent test**: Share a parameterized test build with Console, Tests and Re-run enabled.

1. **Given** a failed case, **when** the holder opens it and downloads the console, **then** the case details and masked output match the shared build.
2. **Given** an available device choice, **when** the holder selects it and presses Run again, **then** Jenkins queues the job, identifies the link in the new build's causes and shows progress to the holder.

### User Story 5 - Trace release evidence (Priority: P2)

An auditor needs to trace the release to the scan and deployment that establish its provenance.

**Independent test**: Share a release with Related builds and Tests and complete a downstream deployment later.

1. **Given** the new deployment names the release as its upstream cause, **when** the auditor revisits the release, **then** the deployment appears and opens at a build-identifying address.
2. **Given** a related page, **when** the auditor follows its listed causes, **then** each eligible build shows its own summary and available shared tests. An unrelated build address yields no build information.

### User Story 6 - Notify a customer team (Priority: P3)

A support engineer wants the finished hotfix result delivered directly to the customer's Teams channel. Copying a link already covers manual distribution.

**Independent test**: Test a channel destination, then schedule delivery for a running build.

1. **Given** a service rejection, **when** the engineer selects Send test, **then** the dialog displays the service's response so they can correct the destination.
2. **Given** a successful test and Send when finished, **when** the build completes, **then** the channel receives the labeled card with the final result and link.

### Edge Cases

- An expiry, revocation or policy change between a page view and a download, poll or rerun applies on the next request, including requests for previously rendered content.
- Two transfers competing for the final download can complete at most one counted download. A partial transfer alone never consumes the allowance.
- Repeated upstream references and cycles yield a finite list of distinct builds. Deleted builds and branches of the relationship graph blocked by sharing policy disclose no details.
- A disabled job cannot be rerun from an already open page. Queue refusal is reported to the holder without reporting a new build number.
- After a job move the original shared URL still identifies the build. Deleting the build or job removes its links, including pending deliveries.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-001 | Authenticated users with Run/Share see Share in the build sidebar and overflow menu. Job/Read implies Run/Share by default, including with matrix and folder permissions. Administrators can remove the implication in Configure Global Security. |
| FR-002 | The dialog requires a nonblank label, always includes Summary and initially selects no optional sections. Show a plain-language explanation for each section. Disable Tests without results, Artifacts without files, Related builds without eligible connections and Re-run for disabled or unbuildable jobs. Enforce the same choices across creation channels. |
| FR-003 | Offer 1, 7, 14 or 30 days and a future custom date within policy. Offer the artifact limit and delivery options when applicable. On creation immediately return a copyable URL at the configured resource root, otherwise the controller root, with path `/share/<id>/`. |
| FR-004 | Release automation can submit the dialog fields as JSON to `POST <build URL>/share/create` or use `create-share-link JOB BUILD --label … --sections console,artifacts --days 7`. Both return the usable URL and enforce the same permissions and limits as the dialog. |
| FR-005 | Creators retaining Run/Share may extend their own live links up to the maximum from today. Share again requires Run/Share and creates a distinct link to the same build with a new label and copied eligible selections. |
| FR-006 | Possession of a live URL suffices for all holder functions without a login, session, crumb or API token. The Jenkins-style page uses the label as title and omits sidebar, job breadcrumbs and search. Summary shows job and build display names, number, result, start time, duration, description and causes. |
| FR-007 | Console provides the full annotated and masked output and a masked plain-text download. Tests provides summary and per-case pages when available. A running console refreshes every five seconds until completion. Finished pages require no automatic refresh. |
| FR-008 | At `/share/<id>/api/json` holders can retrieve the same permitted content as on the page. Every page, download, action and representation enforces the particular link's current scope independent of previously served links. |
| FR-009 | Related builds lists recursive upstream causes and immediate downstream builds by job name, number and result. Each listed build opens under `/share/<id>/related/<job full name>/<number>/` with its Summary, eligible Console and Tests and its own current related list. Discover connections on viewing, including builds completed after sharing. Eligibility requires a path of permitted cause relationships from the shared build. |
| FR-010 | Artifacts lists the original build's archived files and serves downloads with original filenames and HTTP range support. Limits apply across all its files per link. Choices are unlimited (default), 1, 3, 5 or 10. Count a completed file transfer once, including across interruptions and resumes. |
| FR-011 | At exhaustion the list and download requests display “This link's downloads have been used. Ask the sender for a new link.” Other permitted sections remain usable. Related pages never grant artifact or rerun access. |
| FR-012 | An explicit Run again submission queues the original job with the shared build's parameters. Permit edits only to string values and valid choices. Preserve remaining values without exposing protected parameters. Use the controller's ordinary queued-build authorization. |
| FR-013 | The normal build page records the ShareLinkCause text “Started through shared link '<label>' (created by <sharer>)”. Show the queued build's number when assigned and its progressing result on the holder's page until they navigate away. |
| FR-014 | A sharer may copy the link, email one or more addresses using configured Mailer settings when installed, or send a card to an incoming Slack, Teams, Mattermost or Google Chat webhook. Cards contain label, build, result and link. Offer the sharer's five most recent webhook URLs only to that sharer. |
| FR-015 | Send test immediately posts a sample card to the selected supported service and displays the exact returned status and body as inert text. Delivery honors controller proxy settings, supports service redirects within allowed destinations and times out after 30 seconds. |
| FR-016 | For a running build, Send when finished defers notification until a terminal result. Retry failed deliveries three times at intervals of 1, 5 and 15 minutes. Show delivery failure on the build's link list. Suppress pending sends once a link is unusable. |
| FR-017 | Run/Share grants a build's live-link list showing label, sections, creator, expiry, views, downloads used and delivery status. Creators with Run/Share can revoke their own links. Job/Configure grants a job's Shared links tab and revocation of any link for that job. |
| FR-018 | Overall/Administer grants Manage Jenkins → Shared Build Links, with every retained link, filters by job, sharer and expiry, and bulk revocation. Administrators control feature availability, lifetime maximum (1–180 days, default 30) and each optional section (all available by default). |
| FR-019 | Job/Configure on a job or folder permits disabling sharing for that scope, including all folder descendants. Disabling at any applicable scope blocks creation and returns 410 Gone for existing links on the next request. Re-enabling restores otherwise valid links. Expired and revoked links return 410 with a short explanation. Unknown identifiers return 404. |
| FR-020 | Every link has a finite expiry. At expiry it stops working, including for builds marked Keep this build forever. Removing the creator's account or permissions leaves existing grants valid until their own expiry, revocation or applicable policy change. |
| FR-021 | Link records, counts, revocations and pending deliveries survive controller restarts. Follow job renames and moves, and remove records on build or job deletion. Each URL carries an independently generated, unguessable bearer identifier. |
| FR-022 | Audit creation, extension, revocation and delivery at INFO under jenkins.share and notify audit extensions with link reference, job, build, creator and sections. Count views and downloads per link and log at FINE. Opt-in usage statistics aggregate weekly creations, sections, delivery type and proportion opened at least once. |
| FR-023 | The feature-complete preview is gated by `-Djenkins.share.ShareLinks.enabled=true` (January 26, 2027), targeting design partners on 2.543 on February 2. Target weekly 2.545 on February 16 with sharing enabled for new installations and disabled on upgrade. Target LTS 2.552 in May 2027. |
| FR-024 | Serve rapidly changing running-build content fresh. Under the 40-recipient finished-build workload, repeated reads over ten minutes must retain per-link visibility, immediate policy enforcement and current relationship lists while keeping shared-page storage below 64 MB at the 99th percentile. |

### Key Entities

- **Shared build link** — One original job and build, a bearer URL, label, creator, creation and expiry times, selected sections, optional allowance, counts, delivery destinations and outcomes, and revocation time and actor.
- **Build relationship** — An upstream cause naming a particular job and build. Its direction determines which builds the auditor can follow.
- **Sharing policy** — Controller settings, inherited folder restrictions and job settings determine effective availability. Creator identity establishes management rights independently of holder access.
- **Delivery destination** — An email recipient or supported chat endpoint with a delivery status for the link. Recent chat destinations belong to an individual sharer.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Within 90 days after LTS, at least 30% of the baseline cohort granting anonymous Job/Read have removed it.
- **SC-002** — For design partners, median time from build availability to first vendor view is under five minutes over the same period.
- **SC-003** — Fewer than ten sharing-related support tickets arrive in the first quarter after LTS.
- **SC-004** — In acceptance trials, all six user journeys above complete with anonymous read disabled, including a resumed 1–3 GB image, an auditor tracing a later deployment and an external tester choosing another device.
- **SC-005** — With 40 teams polling one completed release every 30 seconds, each receives only its permitted result and sections, and every first request following revocation is denied.

## Assumptions

- The expiry guarantee in G2 takes precedence over the retention exception in §10.2. Retention preserves evidence. Continued access requires timely extension or a newly issued link. Lowering the maximum caps remaining validity at the new maximum measured from the change. Custom dates end in the controller's time zone.
- Related builds is an explicit exception to single-build viewing. Apply policy at every related job, including inherited folder controls. Controller section restrictions apply immediately to existing links. The only holder-initiated change in scope is queuing a rerun. Guest accounts, job-wide browsing, configuration, comments and approvals are outside this release.
- Only authenticated readers may create links. Management listings and audit events use a non-redeemable link reference wherever displaying the bearer URL would grant access beyond the management action.
- Send when finished includes aborted builds. Send test uses a sample without a live bearer URL. Email depends on Mailer and working SMTP settings. Chat depends on connectivity to a supported service through the configured route.
- The first release uses Copy for factory-floor distribution and the standard Jenkins header for holder pages. QR codes and theme-plugin branding are deferred.
- For first-release holder localization, assume English, French, German, Spanish, Italian, Japanese, Korean and Brazilian Portuguese. Other locales follow Jenkins' normal translation process with English fallback.
