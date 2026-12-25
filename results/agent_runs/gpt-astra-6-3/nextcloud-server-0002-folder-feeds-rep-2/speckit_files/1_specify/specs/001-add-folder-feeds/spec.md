<!--
SPDX-FileCopyrightText: 2026 Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Feature Specification: Add from Link and Folder Feeds

**Feature Branch**: Detached checkout, feature `001-add-folder-feeds`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Files PRD v0.7, 7 December 2026, targeting Nextcloud 36

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Import a file directly (Priority: P1)

Jakob wants to save a subcontractor's drawing in the current project folder without downloading it to his laptop.

**Why this priority** — A single import removes the manual round trip and works without a schedule.

**Independent Test** — Import a known drawing twice into a shared folder, leave Files during the second transfer and compare both files with the original.

**Acceptance Scenarios**

1. **Given** Jakob has Upload permission, **when** he selects New → Add from link and pastes an allowed address, **then** he sees a suggested name, can change it and can supply sign-in details.
2. **Given** the name already exists, **when** he chooses Add, **then** a progress placeholder appears, the original survives and a completion notification identifies the numbered copy.
3. **Given** the source refuses sign-in, **when** the transfer fails, **then** Jakob receives the reason and no partial file remains.

### User Story 2 - Keep a shared report current (Priority: P1)

A council analyst wants one bookmarked report to follow a daily export while retaining earlier editions.

**Why this priority** — Stable references and recoverable versions make recurring imports useful to the entire team.

**Independent Test** — Create a daily feed, share its first result and supply identical then changed content on successive runs.

**Acceptance Scenarios**

1. **Given** an eligible folder, **when** the analyst selects Keep this up to date, chooses a time and creates the feed, **then** the first run starts immediately and the Feeds tab shows the next scheduled time.
2. **Given** identical content, **when** the feed runs, **then** its history shows unchanged and the file timestamp and version count stay fixed.
3. **Given** changed content, **when** the update succeeds, **then** the existing share opens the new report and the previous edition is recoverable.

### User Story 3 - Maintain a colleague's feed (Priority: P1)

Priya needs to correct an instrument's export path while the creator is away and take responsibility if the creator leaves.

**Why this priority** — Shared maintenance keeps work moving while each transfer has an accountable person.

**Independent Test** — Use two members and a read-only recipient to test editing, manual runs, revoked access and takeover.

**Acceptance Scenarios**

1. **Given** a saved login, **when** Priya edits the path on the same site, leaves sign-in blank and selects Run now, **then** the run uses the saved login without revealing it and charges the creator.
2. **Given** a read-only recipient or public upload visitor, **when** they open the folder or request feed management directly, **then** they cannot inspect feeds, manage them or import links.
3. **Given** the creator loses Upload access, **when** a run is due, **then** it cannot publish, members receive a pause notice and Priya can resume as the new creator.
4. **Given** four consecutive failures, **when** a fifth occurs, **then** the creator and folder owner receive pause notices and further runs wait for resumption.

### User Story 4 - Publish on build completion (Priority: P2)

A release engineer wants a build system without a Nextcloud account to refresh the nightly report on demand.

**Why this priority** — Build completion times vary and scheduled polling can miss a release.

**Independent Test** — Call a copied trigger with and without overrides, then enable signing and repeat with valid and invalid signatures.

**Acceptance Scenarios**

1. **Given** an active When triggered feed without signing, **when** the build calls its trigger with an empty body, **then** the saved source and name are queued immediately.
2. **Given** a valid signed request with an alternate source and name, **when** it completes, **then** only that run uses the overrides and the next ordinary run uses the saved settings.
3. **Given** signing is enabled, **when** the signature is absent or invalid, **then** the caller receives an authentication failure and no run starts.

### User Story 5 - Control access and costs (Priority: P1)

An administrator needs to permit selected site servers, limit transfers and explain who caused each update.

**Why this priority** — Both features are enabled by default and consume shared resources.

**Independent Test** — Approve one internal domain, import from approved and unapproved sites, exhaust a small budget and review Activity and audit records.

**Acceptance Scenarios**

1. **Given** a permitted site and an unrelated private site, **when** a member tries both, **then** only the permitted site can supply a file.
2. **Given** a scheduled download exceeds the creator's remaining allowance, **when** it becomes due, **then** it is skipped, the creator is notified and the current file survives.
3. **Given** the administrator disables both features, **when** queued and new requests arrive, **then** neither imports nor feeds transfer files and the setting change appears in the audit log.

### Edge Cases

- A sixth redirect, a newly disallowed destination or an unreachable host ends the attempt with a reason. No partial replacement becomes visible.
- A missing or understated size cannot bypass either limit. Simultaneous transfers share the same person's remaining allowance.
- A locked file, exhausted owner quota or denied write leaves the previous file intact. A deleted target cannot be recreated by outstanding work.
- A folder rename or move preserves feeds and their history while access remains valid. Losing one of several shares only pauses feeds if effective Upload access ends.
- A trigger name that would leave the folder or overwrite another file fails without changing either file.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01** Files MUST offer New → Add from link to signed-in folder owners and recipients with effective Upload permission wherever ordinary uploads are allowed. Only these members may inspect or manage feeds. Enforce current permissions before every action across Files, embedded views and direct requests. Public share visitors are excluded even with Upload permission.
- **FR-02** Files MUST validate HTTP and HTTPS links immediately on entry or change. Suggest the response's attachment filename first, then the final URL path segment. Allow an explicit override. Require a valid single filename before saving and prompt if neither source supplies one.
- **FR-03** One-off imports MUST run in the background, show progress, allow navigation away, notify the requester of success or failure with a reason and remove temporary progress and one-off settings on completion. Resolve conflicts using the first free numbered name starting with `report (2).pdf`.
- **FR-04** Keep this up to date MUST be hidden and feed creation refused on Team folders and external mounts. Elsewhere offer hourly, daily at a time, weekly on a day and time, or When triggered. Start every new feed immediately. Check for due schedules every five minutes. Manual and trigger requests queue immediately. Independent feeds may run concurrently.
- **FR-05** Each folder's Feeds tab MUST list its feeds with display name, target name, source host, creator, schedule, pause state, last run time, result and size, next run when applicable and a copyable trigger URL for When triggered feeds.
- **FR-06** Every member MUST be able to create, edit, pause, resume, delete and run any feed in that folder. Paused feeds cannot run. Ordinary edits and manual runs preserve creator attribution. Deleting a feed stops future work and retains its file.
- **FR-07** A feed MUST keep one file with a name fixed at creation under FR-02 unless edited or overridden for a run. Compare downloaded content with the last successful download. Leave identical content untouched. Replace changed content in place, preserving shares, favourites and open document references and retaining the previous content as a version.
- **FR-08** Files MUST support no sign-in, username and password, or bearer token. Protect stored credentials and signing secrets with encryption. Never return saved values. Show the sign-in method, whether signing is configured and “Saved — leave empty to keep”. Preserve credentials on same-site edits unless replaced or explicitly cleared by selecting none.
- **FR-09** An outside tool MUST be able to send a request to an active When triggered feed's URL without a session. Accept an empty request or optional fields `url` and `name` independently for one run only. Reject malformed overrides. Never let callers change the target folder or saved configuration.
- **FR-10** Advanced → Signing secret MUST be optional. When configured, require a valid signature covering the exact request body, including an empty body. Confirm acceptance as queued, report authentication failure for missing or incorrect required signatures and report missing, paused or non-trigger feeds as unavailable. Limit calls across all clients to 30 per minute per feed. Rejected requests MUST queue nothing.
- **FR-11** Files MUST notify the creator of failed runs and pause after five consecutive failures, notifying both creator and folder owner. Successful runs including unchanged results reset the count. Budget skips do not count as failures.
- **FR-12** Files MUST pause feeds when the creator loses effective Upload permission or their account is disabled or deleted. Notify all remaining members with the feed name, former creator, reason and takeover instructions. Resuming such a feed makes the resuming member responsible for future runs and charges. Restored access alone does not resume it.
- **FR-13** Feeds MUST follow the folder across moves and renames and be deleted when their file is deleted. Check the responsible person's eligibility before fetching and before publishing, including queued, manual and triggered work. Apply ordinary file access, locking, version, trash and owner storage quota rules even when the creator is offline.
- **FR-14** Admin settings → Files → Add from link and feeds MUST default both switches on for new and upgraded instances. Allow add from link governs both features. Allow feeds independently governs recurring and triggered feeds. Disabled features block new and pending transfers while preserving saved configurations.
- **FR-15** Administrators MUST be able to set maximum file size (2 GB default, 1 MB–50 GB), daily transfer budget per person (10 GB default, zero unlimited) and minimum scheduled interval (one hour default, one hour–one week). Suppress schedules below the minimum and identify affected feeds to members.
- **FR-16** Public destinations MUST be permitted subject to ordinary instance outbound restrictions. Private destinations require an exact approved hostname or a matching subdomain under an approved wildcard such as `*.example.internal`, one entry per line, empty by default. Reject other destinations with “This address can't be reached from Nextcloud”. Feed exceptions MUST leave global outbound settings unchanged.
- **FR-17** Apply current destination rules to address checks, size checks, every fetch, trigger override and each of at most five redirects. Respect instance proxy settings and a 30-second connection limit without imposing an overall download deadline. Never forward saved sign-in details outside their approved origin.
- **FR-18** Refuse announced oversize files before downloading. Estimate transfer cost from the announced length, otherwise the previous size, otherwise zero. Skip transfers exceeding the remaining budget and notify the responsible person. Enforce both ceilings during transfer even with concurrent runs. Count actual downloaded bytes including unchanged and interrupted transfers against the requester for one-offs and creator for feeds. Remove daily usage records older than seven days each day.
- **FR-19** Folder Activity MUST show members who added a link or created, edited, paused, resumed or deleted a feed, plus run outcomes and updated filenames with feed and creator attribution.
- **FR-20** Administrative audit records MUST cover setting changes, feed lifecycle actions, actors, changed fields and each run's feed identifier where applicable, source URL, bytes, result and origin (schedule, initiating user or trigger client address). Record sign-in changes only as “sign-in changed”. Exclude secrets and sensitive URL values from logs, notifications and Activity.
- **FR-21** Opt-in reporting MUST measure links added, feeds by schedule, daily run count, median transfer size, unchanged share of runs and the large-file re-upload rate. Instances that decline telemetry MUST send none of these measurements.

### Key Entities

- **Folder and member** — The folder determines storage ownership and current membership. A member can manage all its feeds.
- **Import** — A single request associates a requester, source, destination, filename and completion outcome.
- **Feed** — A folder's persistent association between a source and one file, with a responsible creator, protected sign-in and trigger settings, schedule, pause reason, failure count and last successful content identity.
- **Run** — One attempt records initiation, effective source and name, time, bytes and outcome. Overrides expire with the attempt.
- **Daily allowance** — One person's transferred bytes across folders and both features for a calendar day, separate from storage quota.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** At least 9 of 10 usability participants start an import from a supplied link within one minute without saving a local copy.
- **SC-02** In a trial of 100 scheduled occurrences with available capacity, at least 95 start within five minutes of their due time. Every changed report remains accessible through its original share and every unchanged run creates zero versions.
- **SC-03** At least 9 of 10 member pairs can repair a changed export path and verify the result without contacting the creator or learning the password.
- **SC-04** In acceptance trials, zero disallowed destinations receive requests, zero revoked creators publish updates and zero transfers exceed configured limits. Administrators can attribute every completed or skipped run.
- **SC-05** In the first full quarter after release, fewer than 4% of uploads over 50 MB on opted-in instances repeat the same filename in the same folder within 48 hours, down from approximately 11%.

## Assumptions

- Goal G6 governs the conflicting account-deletion descriptions. Even in another person's folder, deletion requires a pause and explicit takeover. Ordinary manual or failure-related resumption retains the eligible creator and resets the failure count.
- Saved credentials belong to the original scheme, hostname and port. A different origin requires fresh credentials or anonymous access, including for redirects and overrides. A wildcard covers subdomains only. Trigger URLs are confidential, unguessable links because signing is optional.
- A first feed import uses keep-both naming. Later name overrides rename the same file for that run, with the saved name restored on the next ordinary run. Name-only changes preserve content and versions. Overlapping runs of one feed publish in request order.
- Schedules and daily resets use the instance time zone. The minimum interval applies to scheduled repeats only. The usability targets and first-quarter measurement window are proposed acceptance benchmarks.
- Delivery depends on Files sharing and storage permissions, version history, background processing, notifications, Activity and administrative auditing. The design-partner beta targets 14 January 2027 and general availability targets 36.0.0.
- Nextcloud 36 excludes two-way sync, other source protocols, directory or website mirroring, archive extraction, separate dated copies, file-list badges and parent-folder aggregation. The Feeds tab covers only the selected folder.
