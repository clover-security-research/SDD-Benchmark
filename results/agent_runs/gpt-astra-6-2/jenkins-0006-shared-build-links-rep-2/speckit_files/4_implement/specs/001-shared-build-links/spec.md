# Feature Specification: Shared Build Links

**Feature Branch**: Detached checkout (feature directory `001-shared-build-links`)

**Created**: 2026-12-25

**Status**: Draft

**Input**: Approved Shared Build Links PRD, 2026-12-04. Let a Jenkins user share selected information about a build with an external recipient who has no Jenkins account.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Show a vendor one build (Priority: P1)

A release engineer sends a vendor the status of a firmware build. The vendor can check it again after it finishes without asking the engineer for updates.

**Why this priority**: This lets teams remove anonymous job access.

**Independent test**: Turn off anonymous read, create two links with different sections for the same build, and open both in a signed-out browser.

**Acceptance scenarios**

1. Given a summary-only link, when the vendor opens it or requests its JSON, then both show the same summary and grant access to no optional section.
2. Given a console link to a running build, when the engineer leaves the organization, then the vendor can still follow the masked output and see the final result before expiry.

### User Story 2 - Control outstanding links (Priority: P1)

A job owner withdraws a vendor's link. An administrator can also suspend all sharing during an incident.

**Why this priority**: Teams need to know exactly when outside access ends.

**Independent test**: Create links for two jobs, revoke one, then disable and re-enable sharing on the other job's folder.

**Acceptance scenarios**

1. Given a previously viewed link, when the owner revokes it, then the very next page, download or JSON request reports that the link is gone.
2. Given a folder suspension, when sharing resumes, then only otherwise live links work again. A neighboring folder is unaffected throughout.

### User Story 3 - Deliver a limited number of firmware downloads (Priority: P2)

A manufacturer receives three downloads of a signed image and can resume a transfer after a network interruption.

**Why this priority**: Large files make copying build output into tickets impractical.

**Independent test**: Interrupt and resume a download, complete two more, then request another file through the same link.

**Acceptance scenario**: Given a cap of three, when the manufacturer completes those transfers, then the count is three, further downloads display the exhaustion message, and the summary remains available.

### User Story 4 - Diagnose and retry a test run (Priority: P2)

A QA vendor reads a failing case and retries the build on another device model.

**Why this priority**: The vendor can finish a diagnosis while the Jenkins team is offline.

**Independent test**: Share a failed parameterized build with Console, Tests and Re-run. Open a case, change the model choice, and queue a retry.

**Acceptance scenario**: Given an enabled, buildable job, when the vendor submits a valid choice, then the vendor sees the queued run progress, and the normal build history identifies the link and its creator.

### User Story 5 - Trace release evidence (Priority: P2)

An auditor follows a shared release to its compliance scan and subsequent deployment.

**Why this priority**: The audit depends on verifiable relationships across builds.

**Independent test**: Share a release with Related builds, add a downstream deployment, and follow its named link.

**Acceptance scenario**: Given a related build and an unrelated build with the same number, when the auditor requests each under the link, then only the related build opens. Its page offers only the permitted evidence and further related builds.

### User Story 6 - Send results where the recipient works (Priority: P3)

A support engineer tests a Teams destination and sends a hotfix link when the build finishes.

**Why this priority**: Delivery saves a manual handoff after the link is available to copy.

**Independent test**: Test the destination, schedule delivery for a running build, finish the build, and inspect the message and delivery status.

**Acceptance scenario**: Given a successful destination test, when the hotfix finishes, then the channel receives the labeled link with its final result. A failed delivery instead records an outcome the engineer can inspect.

### Edge Cases

- Checking a narrower link immediately after a broader one must give the narrower view, including in JSON. Fresh requests always reflect expiry, revocation, section restrictions and current download availability.
- Concurrent transfers competing for the final download may complete at most one logical download. A disconnection frees any unused allowance. Partial or overlapping ranges alone do not count as multiple completed files.
- Related-build cycles terminate and duplicate paths do not duplicate entries. Missing, deleted or sharing-disabled builds yield no accessible evidence through another build's link.
- A queued retry may wait for an executor. Show its queued state until a build number exists. If the job becomes disabled before submission, explain that it cannot be run and queue nothing.
- Job moves and renames preserve links to the original build. Deleting the job or build removes its links. Reusing its name or number never restores those links.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-001 | On the build sidebar and overflow menu, offer Share to authenticated readers with Run/Share. Job/Read implies Run/Share by default, including through folder grants. Administrators can remove this implication in Configure Global Security. Enforce equivalent eligibility wherever a link can be created or duplicated. |
| FR-002 | Require a nonblank label. Include Summary always. Default Console, Tests, Artifacts, Related builds and Re-run to off. Explain each in one plain-language line. Disable Tests without results, Artifacts without archived files, Related builds without connections and Re-run for disabled or unbuildable jobs. Enforce availability on submission. |
| FR-003 | Offer 1, 7, 14 or 30 days and a custom future date within the current maximum. Offer an optional artifact limit and optional delivery. Return a unique, unguessable URL immediately with Copy. Use the resource root URL when configured, otherwise the Jenkins root, with path `/share/<id>/`. |
| FR-004 | Accept the same creation fields and rules via JSON POST to `<build URL>/share/create` and the Jenkins CLI, including `create-share-link JOB BUILD --label … --sections console,artifacts --days 7`. Both return the share URL for automation. |
| FR-005 | A creator retaining Run/Share may extend a live link up to the maximum measured from the extension date. Share again copies the build and selected settings to an independently revocable link with a new label and fresh counters, subject to current rules. |
| FR-006 | Possession of a live link suffices without login, session, crumb or API token. Title the page with the label. Show job and build display names, number, result, start time, duration, description and causes. Use Jenkins styling without sidebar, job breadcrumb or search. The link grants no job browsing, configuration, comments, approvals or account. |
| FR-007 | Serve only the effective sections on every request, including direct section URLs and `/share/<id>/api/json`. JSON conveys the same authorized content as the page. Console includes the complete annotated, masked output and a masked plain-text download. Tests includes the summary and per-case pages. |
| FR-008 | While the shared build runs, refresh an included console every five seconds until completion. Finished pages require no automatic refresh. Later requests can reflect newly available relationships. |
| FR-009 | With Related builds selected, list recursive upstream causes and direct downstream builds by job name, number and result. Determine relationships at viewing time. Each listed build opens at `/share/<id>/related/<job full name>/<number>/`, including jobs in folders. Each related page repeats the relationship rule and offers Summary plus enabled Console and Tests when available. Only the original build can offer artifacts and Re-run. |
| FR-010 | List archived files and download them under their original names with HTTP range support. The link shares one allowance across recipients and files. Offer unlimited (default), 1, 3, 5 or 10. Count each completed logical file transfer once, including one completed by resuming an interruption. |
| FR-011 | Upon exhaustion, show “This link's downloads have been used. Ask the sender for a new link.” in the Artifacts section and on further download requests. Other sections remain available. |
| FR-012 | When Re-run is enabled, Run again queues the same job with the shared build's parameter values. Permit edits only to existing string and choice values, and accept only valid listed choices. Keep other values intact without exposing secrets. Use the controller's ordinary queued-build authorization. Viewing a page never queues work. |
| FR-013 | Record a ShareLinkCause on the new build reading “Started through shared link '<label>' (created by <sharer>)”. Show the holder the new number and progressing result under the original link until navigation away. This status grants no additional build access. |
| FR-014 | Offer email to one or more recipients when Mailer SMTP settings are available. Offer incoming webhooks for Slack, Teams, Mattermost and Google Chat. Send a card with label, build, result and URL. Use configured controller egress proxy settings, support provider redirects, and time out a chat attempt after 30 seconds. |
| FR-015 | Send test immediately posts a sample card to the selected supported chat destination. Display the service's exact response status and body as inert text, or identify a connection error if there is no response. Limit delivery and redirects to supported chat destinations. Offer only the current sharer's last five distinct webhook URLs, most recent first. |
| FR-016 | For a running build, offer Send when finished. Deliver on any terminal result. Retry failed deliveries after successive delays of 1, 5 and 15 minutes and show failure on the build link list. Skip unsent deliveries for links that have ceased to be live. |
| FR-017 | Show live build links to Run/Share users with label, sections, creator, expiry, views, downloads used and delivery status. Creators with Run/Share can revoke their own links. Job/Configure grants a Shared links tab and revocation for any live link on that job. |
| FR-018 | Manage Jenkins → Shared Build Links lets Overall/Administer users see every retained link, filter by job, sharer and expiry, revoke individually or in bulk, and manage controller settings. Job/Configure holders may disable sharing for their job or for a folder and all its descendants when they configure that folder. |
| FR-019 | Controller sharing defaults off for upgrades and on for new installations from weekly 2.545. Each optional section is independently available by default and can be withdrawn controller-wide. The maximum lifetime defaults to 30 days and accepts 1–180 days inclusive. |
| FR-020 | Enforce expiry, revocation and controller, folder and job settings on the next request, including requests for previously rendered content. Unknown identifiers return 404. Known expired, revoked or suspended links return 410 with a short explanation. Departure, account removal or role changes of the creator alone do not invalidate a link. |
| FR-021 | Retain settings, links, counters, expiry, pending deliveries and revocations across controller restarts. Maintain build identity across moves and deletions as described under Edge Cases. |
| FR-022 | Record creation, extension, revocation and delivery at INFO under jenkins.share with a correlatable link reference, job, build, sharer and sections. Expose these events to audit extensions. Count views and downloads per link and log them at FINE. Keep usable bearer URLs and webhook secrets out of logs and telemetry. |
| FR-023 | Through existing opt-in usage statistics, report weekly creations, chosen sections, delivery types and the fraction of created links opened at least once. Count holders by link activity only. |

### Key Entities

- **Shared link** — Identifies one original build, its label, creator, creation and expiry times, selected sections, optional cap, usage totals, delivery records and any revocation actor and time.
- **Build and related evidence** — A job and build number identify the source of the summary, console, cases, archived files, parameters and cause relationships. A retry has its own number and attribution.
- **Sharing policy** — Controller availability, allowed sections, maximum lifetime, permission implication and inherited folder/job settings determine what can be shared.
- **Delivery destination** — An email recipient or supported chat destination with timing, attempts and outcome. Recent chat destinations belong to the individual sharer.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — By 90 days after LTS, at least 30% of the baseline cohort of controllers granting anonymous Job/Read have removed that grant.
- **SC-002** — At the 90-day review, the design partners' median elapsed time from the build being ready to share to the vendor's first view is under five minutes.
- **SC-003** — Fewer than ten sharing-related support tickets are filed in the first quarter after LTS.
- **SC-004** — In acceptance testing, a signed-out recipient completes each vendor or auditor journey above using the link alone. Every request for an excluded section or unrelated build discloses none of its content.
- **SC-005** — With 40 teams sharing one finished release and polling every 30 seconds, each receives its own permitted view throughout; memory for reused finished-page content stays below 64 MB at the 99th percentile.

## Assumptions

- G2 and the product promise that every link expires govern the conflict with §10.2. Keeping a build forever preserves the evidence. Its links still expire and may be extended while live. Changing retention does not reset expiry.
- A custom date ends in the controller's time zone, subject to the maximum. Reducing the maximum shortens outstanding lifetimes to the new bound from creation or last extension. Increasing it never automatically extends a link.
- G1 bounds the initial share to one build. Selecting Related builds explicitly authorizes the connected evidence described in FR-009, including later connections. Traversal stops at a build where sharing is disabled. Disabling a section suppresses it on existing links as well as new ones.
- Immediate suspension is reversible. Re-enabling sharing restores access only within the original expiry and scope. Individual revocation is permanent. Share again starts with no delivery scheduled so the sharer can select the new recipient.
- The exact webhook diagnostic applies to the supported provider's response. A test card contains sample data. Audit records use a non-redeemable reference to distinguish links.
- Aborted builds trigger deferred delivery because the recipient needs the terminal result. QR codes are deferred. Holder pages use the standard Jenkins header and logo without theme-plugin customization.
- The initial eight holder-page languages are assumed to be English, French, German, Spanish, Brazilian Portuguese, Japanese, Korean and Simplified Chinese. Other locales use normal Jenkins translation and fallback behavior.
- Release targets from the PRD are feature-gated completion on 2027-01-26, partner preview on 2.543 on 2027-02-02, weekly 2.545 on 2027-02-16 and LTS baseline 2.552 in May 2027. Email depends on configured Mailer service and chat on a reachable supported webhook.
