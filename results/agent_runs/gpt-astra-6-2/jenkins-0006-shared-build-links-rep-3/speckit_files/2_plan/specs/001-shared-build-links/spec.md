# Feature Specification: Shared Build Links

**Feature Branch**: Existing detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Shared Build Links PRD, approved for Q1 2027, dated 2026-12-04.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Show a vendor one build (Priority: P1)

A release engineer can answer “did the hotfix ship?” without creating an account for the customer or opening the job to anonymous readers. This is the minimum useful sharing experience.

**Independent test and acceptance scenarios**

1. Given a private job, when an engineer creates a Summary-only link and a customer opens it signed out, then the customer sees the identified build and its status. The job page still requires its usual permissions.
2. Given two links to the same finished build, when holders alternate between them in a browser and through JSON, then each receives exactly the sections selected for their link, even after repeated reads.

### User Story 2 - Control who can continue viewing (Priority: P1)

A job owner can withdraw vendor access immediately. An administrator can apply the same decision to a folder or the whole controller. These controls make it possible to replace anonymous read.

**Independent test and acceptance scenarios**

1. Given a live link whose creator leaves, when the holder opens it, then it still works. When the owner revokes it, the next request for any part of the link reports it is gone.
2. Given live links in two folders, when the administrator disables sharing in one folder, then only that subtree's links stop working. Re-enabling it restores otherwise valid links.

### User Story 3 - Retrieve a signed image (Priority: P2)

A manufacturer needs to finish a large firmware transfer over an unreliable connection within the release engineer's download allowance.

**Independent test and acceptance scenario**

1. Given a three-download link, when the manufacturer interrupts and resumes the first transfer and completes two more, then it receives three complete files with their original names. A fourth download shows the exhaustion message and the Summary still opens.

### User Story 4 - Diagnose and retry a test run (Priority: P2)

An external lab can inspect a failed case and try a different device model while the internal QA team is offline.

**Independent test and acceptance scenario**

1. Given a build shared with Console, Tests and Re-run, when the vendor opens the failed case, chooses another permitted device and selects **Run again**, then Jenkins queues the job, attributes it to the link and displays the new run's progress to the vendor.

### User Story 5 - Trace release evidence (Priority: P2)

An auditor needs to identify the scan and deployment associated with a particular release, including work completed after the evidence link was issued.

**Independent test and acceptance scenario**

1. Given a linked scan and a later downstream deployment, when the auditor follows related builds, then each permitted build has a named evidence URL, result and selected supporting output. A build outside the permitted chain cannot be opened with this link.

### User Story 6 - Deliver the result where customers work (Priority: P3)

A support engineer can deliver a hotfix result directly to a customer's channel. Copying a link already supports the core handoff.

**Independent test and acceptance scenarios**

1. Given a Teams destination, when the engineer sends a test, then the dialog displays the service response. When a deferred delivery's build finishes, the customer receives the final result and link.
2. Given a configured mail service, when the engineer selects two addresses for immediate delivery, then both receive the same link.

### Edge Cases

- Disabling a section takes effect on the next request, including direct downloads, plain text, nested pages and JSON. A previously rendered page cannot confer continued access.
- Concurrent and overlapping transfers count each completed logical download once. A request for the final bytes alone does not constitute a complete file.
- Missing or cyclic build relationships must allow traversal to terminate. A renamed, moved or deleted job must never cause an old link to resolve to a replacement build.
- If a job stops accepting builds after link creation, **Run again** cannot queue work. An unavailable delivery service leaves the created URL available to copy.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Show **Share** in the build sidebar and overflow menu to authenticated users with Run/Share on that build. Job/Read implies Run/Share by default, including with matrix and folder permissions. Administrators can remove that implication in Configure Global Security.
- **FR-002** — Require a label and offer Summary alone by default. Explain each optional section in one plain-language line. Disable Tests without results, Artifacts without files, Related builds without connections, and Re-run for disabled or unbuildable jobs. Enforce these choices on every creation channel.
- **FR-003** — Offer 1, 7, 14 and 30 days and a custom expiry within policy. Return a URL immediately with **Copy**, using the configured resource root when present and the main Jenkins root otherwise. The holder address is `/share/<id>/`, with an unpredictable, unique bearer identifier.
- **FR-004** — Support the same fields and permission checks for release automation through JSON submitted to `POST <build URL>/share/create` and the CLI, including `create-share-link JOB BUILD --label … --sections console,artifacts --days 7`.
- **FR-005** — A creator retaining Run/Share may extend a live link up to the current maximum counted from today. **Share again** lets a user with Run/Share duplicate the build and options under a new label, with an independent URL, counters and revocation.
- **FR-006** — Use the label as the holder page title. Show job display name, build display name and number, result, start time, duration, description and causes. Use the Jenkins look without login, sidebar, job breadcrumbs or search. Possession of a live link suffices for all holder functions without an account, session, crumb or separate token.
- **FR-007** — Console includes annotated and masked output as on the build page and a masked plain-text download. Refresh the selected console every five seconds while running and stop on completion. Finished pages require no automatic refresh. Tests includes summary and per-case results.
- **FR-008** — Expose the same permitted content in machine-readable form at `/share/<id>/api/json`. Enforce link validity, target and section on every request, independent of creator employment, prior visits and other links to the same build. Holder access grants no job configuration, general browsing, comments or approvals.
- **FR-009** — When Related builds is selected, show recursively named upstream causes and direct downstream builds naming the displayed build as upstream. List job name, build number and result. Resolve relationships on each visit so later deployments appear.
- **FR-010** — Open each eligible result at `/share/<id>/related/<job full name>/<number>/`. Each related page offers its own permitted relationships, Summary and the link's selected Console and Tests where available. Artifact access and re-run apply exclusively to the original build. Restrict every related URL to the eligible connected builds, including folder-qualified names.
- **FR-011** — Artifacts includes archived files with original download names and resumable byte-range transfers. Offer unlimited (default), 1, 3, 5 or 10 completed file downloads across the link. Interrupted and resumed portions of one file transfer together consume one on completion. Concurrent holders must respect the same cap.
- **FR-012** — Once exhausted, the artifact section and all download responses display “This link's downloads have been used. Ask the sender for a new link.” Other selected sections remain available.
- **FR-013** — When Re-run is enabled, **Run again** queues the same job with the original parameters. Accept edits only to string values and offered choice values. Preserve other values without disclosing confidential parameters. Use the controller's normal queued-build authorization. Opening or refreshing a page must never queue a build.
- **FR-014** — Attribute the new build on its normal build page to “Started through shared link '<label>' (created by <sharer>)”. Show the holder the queued run's number once assigned and result as it progresses under the same link until navigation away.
- **FR-015** — Offer email to one or more recipients using configured Mailer settings when installed. Offer incoming webhooks for Slack, Microsoft Teams, Mattermost and Google Chat. Cards include label, build, result and URL. Use controller proxy settings, allow redirects to valid provider destinations and time out after 30 seconds.
- **FR-016** — **Send test** posts a sample immediately. Show the provider's exact response status and body as inert text to the requesting sharer. Offer each sharer their own last five webhook URLs on subsequent visits.
- **FR-017** — For running builds, offer **Send when finished** and deliver upon any terminal result. Retry failed deliveries three times, with successive waits of 1, 5 and 15 minutes. Show failure on the build's link list. Suppress pending deliveries of invalid links.
- **FR-018** — Show live links to Run/Share users on the build, including label, sections, creator, expiry or retention status, views, downloads used and delivery status. Creators with Run/Share may revoke their own links. Job/Configure grants the job's **Shared links** tab and revocation of any link for that job.
- **FR-019** — Restrict **Manage Jenkins → Shared Build Links** to Overall/Administer. List every retained link with filters by job, sharer and expiry, individual and bulk revoke. Administrators control enablement, maximum lifetime (1–180 days, default 30) and each optional section (all available by default).
- **FR-020** — Job/Configure allows disabling sharing on that job or, for a folder owner, throughout that folder's subtree. Controller, folder or job disablement suspends existing links on the next request. Unknown IDs return 404. Known suspended, expired or revoked links return 410 with a short explanation. Re-enabling restores only otherwise live links.
- **FR-021** — Regular links expire at their chosen instant. Links on builds marked **Keep this build forever** follow build retention and show that condition in place of a date. Removing the mark starts the normal maximum lifetime from that day. Revocation and disablement still apply.
- **FR-022** — Preserve records across restarts and job moves or renames. Delete associated links on build or job deletion. Never reuse a deleted link for a new build.
- **FR-023** — Record creation, extension, revocation and delivery at INFO under `jenkins.share` for operators and expose these events to audit plugins. Identify link, job, build, sharer and sections without publishing a usable bearer URL in logs. Count views and downloads per link and log them at FINE. Existing opt-in usage statistics report weekly creations, sections, delivery type and proportion opened at least once.
- **FR-024** — Provide a switchable preview behind `-Djenkins.share.ShareLinks.enabled=true` for feature completion January 26, 2027 and partner preview on 2.543 February 2. Default sharing off for upgrades and on for new installs from weekly 2.545 (February 16), targeting LTS 2.552 in May.
- **FR-025** — Provide holder-facing messages in eight launch languages with the normal Jenkins translation path for subsequent languages.

### Key Entities *(include if feature involves data)*

- **Shared link** — One original build, label, bearer identifier, creator and creation time, chosen sections, expiry or retention status, optional file allowance, usage counters, revocation actor/time and delivery records.
- **Build relationship** — A named upstream cause connecting two specific runs. It supplies the evidence for showing a related build and its direction.
- **Sharing policy** — Controller settings and inherited folder/job restrictions that determine whether a link and each section can be used.
- **Delivery** — A link's recipient or channel, immediate or completion-based timing, attempts and outcome. Recent webhook destinations belong to the individual sharer.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Within 90 days after LTS, at least 30% of measured controllers that initially granted anonymous Job/Read have removed it.
- **SC-002** — Across design partners, median time from the build to the vendor's first view is under five minutes during that period.
- **SC-003** — Fewer than ten sharing-related support tickets in the first quarter after LTS.
- **SC-004** — In acceptance trials a signed-out manufacturer completes a resumed firmware download, a lab retries a failed run and an auditor identifies a later deployment using only their assigned links. All three finish without assistance from a Jenkins account holder after delivery.
- **SC-005** — With 40 distinct links to one finished release polled every 30 seconds, every response respects its link's current scope and the 99th-percentile memory footprint for reused page content stays under 64 MB.

## Assumptions

- The explicit retained-release exception in PRD §10.2 governs the general expiry goal. Marking a live build for permanent retention moves its live links to retention-based expiry. Expired or revoked links stay invalid. Lowering the maximum caps remaining regular lifetimes from the policy change.
- Related builds are an explicit exception to the one-build Summary scope. A connected build must allow sharing under its own job and folder policy. At creation, only builds the sharer could read may be delegated; later relatives must satisfy the same visibility boundary without relying on the creator's ongoing account. Re-run delegation requires the creator to be allowed to build the job.
- Section switches apply to existing links as well as new links. Returning to a finished page may show updated relationships or policy despite its static presentation.
- An aborted build triggers deferred delivery. QR codes and custom theme headers are deferred. Launch languages are assumed to be English, French, German, Japanese, Korean, Brazilian Portuguese, Spanish and Simplified Chinese, with English fallback.
- A completed transfer means all bytes of one logical file download, including resumed ranges. Audit correlation uses a non-redeemable reference to the link. Webhook history and provider responses are private to the sharer.
