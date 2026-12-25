# Feature Specification: History Import into an Existing Organization

**Feature Branch**: `001-history-import` (feature directory name; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the History Import product requirements document (PRD): bring Slack, Mattermost and Microsoft Teams history into an existing Zulip organization without creating a new one."

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,
  you should still have a viable MVP (Minimum Viable Product) that delivers value.
-->

### User Story 1 - Start an import and review what it will do (Priority: P1)

An import manager (an organization administrator, or a member of the organization's "Who can import history" group) opens **Organization settings → Import history**, starts an import for Slack, Mattermost or Microsoft Teams, provides the source credentials and the archive (either an upload or an archive link), and waits for the preview. The preview tells them what will change in the organization before anything is written: channels that will be created, channels that will be merged into existing channels of the same name, how many people match existing accounts and how many accounts will be created, role changes, subscription changes, the estimated message count, the number of files, and the date range. The import manager can exclude individual channels before submitting.

**Why this priority**: Nothing else in the feature works without a started import and a trustworthy preview. The preview is also how owners decide whether to approve, so it is the core safety mechanism of the feature.

**Independent Test**: Start an import against a sample export with a known set of channels, people and roles, and check that the preview reports the expected counts, the expected channel merges and the expected role changes, without any message appearing in the organization.

**Acceptance Scenarios**:

1. **Given** an organization that already has channels and members, **When** an import manager starts a Slack import with a valid archive upload, **Then** the import appears in the Import history table with status "previewing" and, once the preview is ready, the import manager is notified.
2. **Given** a completed preview, **When** the import manager views it, **Then** each source channel is shown either as "to be created" or as "merged into existing channel" with the existing channel's name, and each person is counted as matched or new.
3. **Given** a completed preview, **When** the import manager excludes a channel and submits, **Then** that channel and its messages are not created, not merged and not subscribed to anything.
4. **Given** an archive link to a file on the customer's storage, **When** the import is set up, **Then** the archive is not copied into Zulip's own storage during setup and the preview completes within minutes.
5. **Given** a user without the "Who can import history" permission, **When** they open the Import history page, **Then** they cannot start, edit or cancel any import.

---

### User Story 2 - Owners approve or decline imports and choose when they run (Priority: P1)

When an import manager who is not an organization owner submits an import, every owner receives a notification with the preview summary and an Approve / Decline option. The import manager chooses to start as soon as the import is approved or at a scheduled time (for example, a weekend outside business hours). Once approved, the run happens at its scheduled time without anyone needing to be logged in. Until the run starts, the import manager can change the scheduled time or replace an expired archive link, and owners can cancel an approved import.

**Why this priority**: Owner control (G5) is a stated requirement and a precondition for letting non-owner administrators run imports at all.

**Independent Test**: Submit an import as a non-owner administrator and confirm that owners receive the approval request, that the import does not start before approval, and that an approved import starts at its scheduled time with no further action.

**Acceptance Scenarios**:

1. **Given** an import submitted by a non-owner import manager, **When** it is submitted, **Then** every owner receives a notification containing the preview summary and Approve / Decline options, and the import status becomes "awaiting approval".
2. **Given** an import awaiting approval, **When** an owner approves it, **Then** the approver and approval time are recorded and the import is queued for its scheduled start (or starts immediately if "Start as soon as approved" was chosen).
3. **Given** an import awaiting approval, **When** an owner declines it, **Then** nothing is written to the organization and the import status becomes "declined".
4. **Given** an import started by an owner, **When** the owner submits it, **Then** no separate approval is needed.
5. **Given** an approved import whose scheduled start is in the future, **When** the import manager changes the scheduled start, **Then** the new time replaces the old one and the approval remains in effect.
6. **Given** an import whose run has already started, **When** anyone tries to cancel it, **Then** cancellation is refused.

---

### User Story 3 - Imported history reads as if it had always been in Zulip (Priority: P1)

After the run, each imported message appears in the matching Zulip channel (or direct-message conversation), sent by the matching person, with its original sent time, in the right position relative to existing messages. Slack threads and Mattermost reply chains appear as topics. Messages outside a thread appear under the topic "imported from <source>". Imported messages look exactly like other messages: no "Imported" label, no notifications, no unread badges, no mentions, and no edit history entries. Reactions, custom emoji and pinned or starred state carry over where the source format supports them.

**Why this priority**: This is the reason the feature exists. Search, topics and recent conversations must work across old and new history.

**Independent Test**: Import a sample export into an organization that already has messages in the same channel and in a DM pair, then check that the imported messages are in the right place in time order, under the right topics, and that no notifications were generated.

**Acceptance Scenarios**:

1. **Given** a source channel that is merged into an existing Zulip channel, **When** the import runs, **Then** its messages appear in that channel, ordered by their original sent time relative to the channel's existing messages.
2. **Given** a Slack thread, **When** the import runs, **Then** the thread's messages appear under one topic in the channel.
3. **Given** a message that is not part of a thread, **When** the import runs, **Then** it appears under the topic "imported from <source>" in its channel.
4. **Given** a source direct message between two people who already have a Zulip direct-message conversation, **When** the import runs, **Then** the imported messages join that existing conversation rather than creating a second one.
5. **Given** a source group direct message, **When** the import runs, **Then** the messages appear in the Zulip group conversation with the same participants.
6. **Given** an imported run, **When** it completes, **Then** no email, push notification or unread badge was generated by any imported message, and no imported message appears in anyone's Mentions.
7. **Given** an imported message with reactions, pinned or starred state supported by the source format, **When** the run completes, **Then** those reactions and states appear on the imported message.

---

### User Story 4 - People keep their access, and offboarding is respected (Priority: P1)

Each person in the export is matched to an existing Zulip account by email address, ignoring case. People with no match get a new account without a password; they sign in with the organization's existing methods. Matched accounts keep their name, avatar, time zone and settings. Their role becomes the higher of their current Zulip role and the role the source gave them. Anyone deactivated in Zulip stays deactivated after the import, regardless of their status in the source. People who were members of a source channel are subscribed to the Zulip channel it is imported into; people who had left the source channel are not.

**Why this priority**: Incorrect access, roles or reactivated accounts are the most damaging failures an import can cause, and they are security-relevant.

**Independent Test**: Import an export containing a matched active person, a matched person deactivated in Zulip, an unmatched person, a source owner and a source guest, then confirm each outcome.

**Acceptance Scenarios**:

1. **Given** an export person whose email matches an active Zulip account, **When** the import runs, **Then** no new account is created and the existing account keeps its name, avatar, time zone and settings.
2. **Given** an export person whose email matches a Zulip account that is deactivated, **When** the import runs, **Then** the account remains deactivated.
3. **Given** an export person with no matching account, **When** the import runs, **Then** a new active account is created without a password, and no invitation email is sent to them.
4. **Given** an existing Zulip member who is a Member and whose source role is Administrator, **When** the import runs, **Then** their Zulip role becomes Administrator.
5. **Given** an existing Zulip administrator whose source role is Member, **When** the import runs, **Then** their Zulip role stays Administrator.
6. **Given** a source channel member who is not in the export's list of people for that channel's membership, **When** the import runs, **Then** they are not subscribed to the imported channel.
7. **Given** a person who appears in a preview as receiving a higher role, **When** the import is previewed, **Then** that role change is listed for owners to see before approval.

---

### User Story 5 - Source channels merge with matching Zulip channels (Priority: P2)

Source channels are matched to existing Zulip channels by name, ignoring case. A matched channel keeps its existing Zulip settings (privacy, history visibility, permissions, folder and description). A source channel with no match is created with the source channel's name, description and privacy. Members of a source channel are subscribed to the channel the messages go into.

**Why this priority**: Merging is what makes a pilot organization and its legacy history one place for the team, and it was the most requested behavior from design partners. It is still separable from the core message import.

**Independent Test**: Import an export with three source channels: one matching an existing channel by name with different letter case, one with no match, and one that is excluded. Confirm one merge, one creation and one skipped channel.

**Acceptance Scenarios**:

1. **Given** a source channel named "Design" and an existing Zulip channel named "design", **When** the import runs, **Then** the messages go into the existing "design" channel and no new channel is created.
2. **Given** a matched channel that is private, **When** the import runs, **Then** the channel stays private and its existing settings are unchanged.
3. **Given** a source channel with no matching Zulip channel, **When** the import runs, **Then** a new channel is created with the source channel's name, description and privacy.
4. **Given** a source channel the import manager excluded, **When** the import runs, **Then** nothing from that channel is created, merged or subscribed.

---

### User Story 6 - Files stay available after the source is shut down (Priority: P2)

Files attached to imported messages are copied into Zulip, owned by the message's original sender, and the imported message links to the Zulip copy. This includes files hosted on the customer's own domains or private networks, not only files on the source vendor's own domain. A file that cannot be downloaded after retries does not stop the import: its message keeps the original link, and the completion summary lists it.

**Why this priority**: Links that break once the legacy workspace is shut down defeat the purpose of preserving history. It can be delivered after the message import works.

**Independent Test**: Import an export whose messages reference files on the vendor's domain, on a customer domain, and on an unreachable host. Confirm that the first two are stored in Zulip and that the third stays a link and is listed in the summary.

**Acceptance Scenarios**:

1. **Given** a message with a file on the source vendor's file service, **When** the import runs, **Then** the file is stored in Zulip and the message links to the Zulip copy.
2. **Given** a message with a file hosted on a customer's internal file store, **When** the import runs, **Then** the file is stored in Zulip the same way.
3. **Given** a file that fails to download after retries, **When** the import runs, **Then** the run continues, the message keeps the original link, and the completion summary lists the file with the reason.

---

### User Story 7 - Track progress and learn the outcome (Priority: P2)

The Import history page shows each import's status, who started it, who approved it, its scheduled time, and while running, progress by phase (downloading the archive, converting, downloading files, writing) with counts. When the run finishes, the import manager and all owners receive a direct message with a summary: channels created and merged, accounts created and matched, messages and files imported, and files that could not be downloaded. If the run fails, the same people are told and can resume it.

**Why this priority**: Visibility is necessary for trust during multi-hour runs, but the import itself can be delivered before the dashboard is polished.

**Independent Test**: Run an import while watching the page, confirm the phases and counts advance, and confirm the summary matches the counts in the organization afterward.

**Acceptance Scenarios**:

1. **Given** a running import, **When** an import manager opens its page, **Then** the current phase and counts for each phase are shown and update without a manual reload.
2. **Given** a completed import, **When** it finishes, **Then** the import manager and every owner receive the summary, and the summary counts match what was written.
3. **Given** a failed run, **When** the failure happens, **Then** the import manager and owners are told the import failed, and the import can be resumed from its last committed batch.

---

### User Story 8 - Keep archive links working until the run starts (Priority: P3)

Pre-signed archive links often expire before a scheduled weekend run. Before the run starts, the import manager can paste a fresh link for the same archive; the import keeps its preview, approval and schedule.

**Why this priority**: It handles a known failure mode from pilot runs but applies only to a subset of imports.

**Independent Test**: Create an import with an archive link that is expired by its scheduled time, update the link before the scheduled start, and confirm the run uses the new link and keeps its approval.

**Acceptance Scenarios**:

1. **Given** an approved import that has not started, **When** the import manager updates the archive link, **Then** the new link is used at the scheduled start and the approval and preview are unchanged.
2. **Given** an import that has already started, **When** the import manager tries to update the link, **Then** the change is refused.

---

### Edge Cases

- What happens when a source channel has the same name as an existing Zulip channel only in letter case (for example, "Design" and "design")? They are the same channel and merge (see User Story 5).
- What happens when two source channels match the same existing Zulip channel by name? The import stops at preview with a clear message that the two source channels conflict, and the import manager must exclude one of them before submitting.
- What happens when a source person's email matches more than one Zulip account? Matching is ambiguous; the preview lists them and the import manager must resolve the conflict before submitting. No account is merged or re-roled silently.
- What happens when a source person has no email address in the export? Their messages cannot be matched or created as an account; the preview lists them, and their messages are attributed to a placeholder that shows the source name and is not able to sign in.
- What happens when an archive link expires during a run? The run stops at its current batch and is marked failed; the import manager can update the link and resume from the last committed batch.
- What happens when the same import is started twice for the same archive? Each import is independent; the preview reports messages that already exist in the organization from the same source, and the second run is refused if its messages were already imported.
- What happens when a run fails partway through a batch? Batches of 5,000 messages are committed as a unit, so a resumed run never writes the same message twice.
- What happens when an imported message's sender is deactivated in Zulip? The message keeps its original sender and timestamp; the sender's deactivated status does not change.
- What happens when the organization's Zulip channel is archived or deleted between preview and run? The run re-checks the match at run time and creates a new channel if no active match exists; the preview is updated in the summary.
- What happens when a scheduled start falls inside an active run of another import on the same server? Runs queue behind the server limit of two imports at once.
- What happens when the import manager's permission is removed after approval? The approved import still runs at its scheduled time, because it was approved by an owner; the import manager can no longer change it.

## Requirements *(mandatory)*

<!--
  Requirement IDs are new to this specification. The PRD requirement numbers are cited in parentheses after each requirement so reviewers can trace them.
-->

### Functional Requirements

**Starting an import**

- **FR-001**: The Import history page MUST be available under Organization settings and list all past and in-progress imports for the organization. (PRD §5.1)
- **FR-002**: Users in the organization's "Who can import history" group and all organization owners MUST be able to start an import; all other users MUST NOT see or change imports. (PRD §4, §10)
- **FR-003**: An import MUST accept one of three sources: Slack, Mattermost or Microsoft Teams, together with the source-specific credentials the existing importers already require. (PRD FR-1)
- **FR-004**: An import MUST accept its archive either as a file upload, limited to the server's maximum data import size, or as an archive link. (PRD FR-2)
- **FR-005**: An archive link MUST use the https scheme. Archive links MUST NOT be subject to the upload size limit. (PRD FR-2, §11; assumption)
- **FR-006**: For an archive link, the system MUST NOT store a copy of the archive during setup or while waiting for approval or a scheduled start. (PRD FR-3)
- **FR-007**: Before the run starts, the import manager MUST be able to replace an archive link with a new link to the same archive without losing the import's preview, approval or schedule. (PRD FR-4)

**Preview**

- **FR-008**: After setup, the system MUST produce a preview in the background and notify the import manager when it is ready. (PRD FR-5)
- **FR-009**: The preview MUST show, for channels, how many will be created and which source channels will be merged into an existing channel of the same name. (PRD FR-6)
- **FR-010**: The preview MUST show, for people, how many match an existing account, how many new accounts will be created, and which accounts would receive a higher role. (PRD FR-6, FR-13; extended by assumption)
- **FR-011**: The preview MUST show, for each existing channel receiving imported members, how many people would be newly subscribed to it. (extended by assumption; see Assumptions)
- **FR-012**: The preview MUST show estimated message count, number of files to download, and the date range covered. (PRD FR-6)
- **FR-013**: The import manager MUST be able to exclude individual source channels before submitting; excluded channels MUST be skipped entirely. (PRD FR-7)

**Approval and scheduling**

- **FR-014**: Submitting an import started by a non-owner MUST notify every organization owner with the preview summary and Approve / Decline options. (PRD FR-8)
- **FR-015**: Imports started by an organization owner MUST NOT require a separate approval. (PRD FR-8)
- **FR-016**: The import manager MUST be able to choose either "start as soon as approved" or a scheduled start time. (PRD FR-9)
- **FR-017**: An approved import MUST run at its scheduled start without further action by anyone. (PRD FR-10)
- **FR-018**: The import manager MUST be able to change the scheduled start of an import until the run starts. (PRD FR-10)
- **FR-019**: Owners MUST be able to cancel an approved import until the run starts; the import manager MUST be able to cancel their own import before it is approved. (PRD FR-10, §10)
- **FR-020**: Owners MUST be able to decline an import awaiting approval; a declined import MUST write nothing to the organization. (PRD FR-8)
- **FR-021**: Approval, decline and cancellation MUST record who acted and when. (PRD §12)

**People**

- **FR-022**: Each person in the export MUST be matched to an existing account by email address, compared case-insensitively. (PRD FR-11)
- **FR-023**: A person with no matching account MUST get a new active account without a password, and MUST NOT receive an invitation email during the run. (PRD FR-12)
- **FR-024**: Users who are deactivated in the organization MUST remain deactivated after any import, regardless of their status in the source. (PRD G4, §8.2)
- **FR-025**: For a matched account, the role after the import MUST be the higher of its current role and the role mapped from the source, using the role table in the PRD (§8.2). Roles MUST never be lowered by an import. (PRD FR-13)
- **FR-026**: Matched accounts MUST keep their existing name, avatar, time zone and settings. New accounts MUST take the source name, avatar and time zone. (PRD FR-14, §8.2)
- **FR-027**: A source account that is deactivated or deleted in the source MUST be created or kept as a deactivated account. (PRD §8.2)

**Channels and messages**

- **FR-028**: Every source channel that is not excluded MUST be imported into a Zulip channel. (PRD FR-15)
- **FR-029**: Source channels MUST be matched to existing Zulip channels by name, ignoring letter case. A matched channel MUST keep its existing settings. An unmatched channel MUST be created with the source channel's name, description and privacy. (PRD FR-16)
- **FR-030**: Members of a source channel MUST be subscribed to the Zulip channel their messages are imported into. People who had left the source channel MUST NOT be subscribed. (PRD FR-17)
- **FR-031**: Threaded messages in the source MUST appear as topics in the channel, following the existing converters' rules. Messages outside a thread MUST appear under the topic "imported from <source>" in their channel. (PRD FR-18)
- **FR-032**: Source direct messages and group direct messages MUST be imported into the Zulip direct-message conversation with the same participants, joining an existing conversation when one exists. (PRD FR-19)
- **FR-033**: Each imported message MUST be sent by the account matched to its source author and MUST keep its original sent time. Imported messages MUST be ordered by sent time relative to existing messages in the same channel and topic. (PRD FR-20)
- **FR-034**: Imported messages MUST NOT generate notifications of any kind, MUST NOT appear in Mentions, and MUST NOT create edit history entries. (PRD FR-21)
- **FR-035**: Imported messages MUST NOT carry an "Imported" label or any other visual marker distinguishing them from other messages. (PRD design note §5.5)
- **FR-036**: Reactions, custom emoji used in imported messages, and pinned or starred state MUST carry over wherever the existing importers support them. (PRD FR-22)
- **FR-037**: Where a custom emoji name in the source matches an existing organization emoji name, the organization's existing emoji MUST be kept. (PRD §13 Q2 decision; see Assumptions)

**Files**

- **FR-038**: Files attached to imported messages MUST be copied into Zulip, owned by the message's sender, and the imported message MUST link to the Zulip copy. (PRD FR-23)
- **FR-039**: File downloads MUST authenticate with the credentials the source requires (the Slack bot credential or the Teams credentials from FR-003). (PRD FR-24)
- **FR-040**: Files MUST be downloaded from any host the export references, including the customer's own domains and private networks, not only the source vendor's file service. (PRD FR-25, §7.3)
- **FR-041**: File downloads MUST use https only. A file URL that is not https MUST be left as a plain link and listed in the summary. (assumption; see Assumptions)
- **FR-042**: A file that fails to download after retries MUST NOT fail the run. Its message MUST keep the original link, and the completion summary MUST list it. (PRD FR-26)

**Progress, completion and failure**

- **FR-043**: The import page MUST show progress by phase (downloading the archive, converting, downloading files, writing) with counts, and MUST update while the run is in progress. (PRD FR-27)
- **FR-044**: On completion, the import manager and every owner MUST receive a direct message with the summary: channels created and merged, accounts created and matched, messages and files imported, and files that could not be downloaded. (PRD FR-28)
- **FR-045**: If a run fails, the import manager and every owner MUST be notified, and the import MUST be resumable from its last committed batch once any expired archive link is replaced. (PRD §7.2; assumption)
- **FR-046**: Imports MUST be written in committed batches of 5,000 messages so that a failure never leaves a message written twice on resume. (PRD §7.2)
- **FR-047**: Source credentials MUST be stored encrypted and deleted when the run completes or fails permanently. (PRD §8.1)
- **FR-048**: Every import MUST leave an entry in the organization's audit log for creation, submission, approval or decline, start, completion, failure and cancellation, including the import ID and summary counts. (PRD §12)

**Access, rollout and configuration**

- **FR-049**: The feature MUST be controlled by a server setting, `HISTORY_IMPORT_ENABLED`. It is enabled by default on Zulip Cloud and disabled by default on self-hosted servers until release 13.1, when self-hosted administrators can opt in. (PRD §11)
- **FR-050**: The "Who can import history" group setting MUST default to the Administrators group and MUST be changeable only by owners. (PRD §4, §10, §11)
- **FR-051**: Design partners MUST be able to use the feature on Zulip Cloud through a per-organization feature flag before general availability. (PRD §11)
- **FR-052**: The existing self-serve new-organization import flow MUST NOT change. (PRD Non-goals)
- **FR-053**: Only one import per server MAY be in its run phase at a time per server up to a limit of two concurrent imports; additional approved imports MUST wait their turn. (PRD §7.4)

### Key Entities

- **History Import**: One attempt to bring one source workspace into the organization. Has a source (Slack, Mattermost or Microsoft Teams), an archive (upload or link), a status, the import manager who created it, an approver and approval time, a scheduled start, the preview, the list of excluded channels and the completion summary.
- **Preview**: The description of what an import will do, computed before approval: channels to create and merge, people to match and create, role changes, subscription changes, message and file counts, and the date range.
- **Source Person**: A person in the export, identified by email address, with a source role and an account status. Matches zero or one existing organization account.
- **Source Channel**: A channel or group in the export. Either merged into one existing organization channel or created as a new one, and either included or excluded.
- **Imported Message**: An ordinary organization message keeps its original sent time, its matched sender, and its topic or direct-message conversation. It has no import-specific marker.
- **Imported File**: A file copied into the organization and owned by the message's sender, or a link kept as-is with its failure reason recorded in the summary.

## Success Criteria *(mandatory)*

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right success criteria.
-->

### Measurable Outcomes

- **SC-001**: For an archive of up to 118 GB, the preview is ready within 2 minutes of setup for at least 95% of imports, without copying the archive into Zulip storage.
- **SC-002**: The median time from "start import" to "import complete" is under 4 hours for a workspace of 1 million messages.
- **SC-003**: For every included source channel, the number of messages in the organization after the run equals the number of source messages in that channel, plus any messages that were skipped and reported in the summary. Zero messages are missing without being reported.
- **SC-004**: Zero people who were deactivated in the organization are active after any import.
- **SC-005**: Zero notifications, emails or push messages are sent because of imported messages during a run.
- **SC-006**: Fewer than 5% of approved runs fail.
- **SC-007**: Every file that is not stored in the organization is listed by name and reason in the completion summary.
- **SC-008**: At least 20 Zulip Cloud organizations complete a history import within 30 days of launch.
- **SC-009**: At least 70% of support requests to import into an existing organization are resolved without a support ticket within 60 days of launch.
- **SC-010**: An import manager can go from opening the Import history page to a submitted, previewed import without contacting support.

## Assumptions

The feature description and the PRD left the following open. Each decision below was made without further input and is recorded here so reviewers can challenge it.

- **Scope of this specification**: The PRD's system design (§7–§9: module names, endpoints, database fields, queues, HTTP sessions) is planning material and is intentionally not reproduced here. Requirements in this spec describe behavior only. The PRD's design constraints that affect behavior (batch commits, no per-message send path, direct file-host connections) are kept as requirements where they change what users see.
- **Requirement numbering**: Requirement IDs in this spec are new. PRD requirement numbers are cited in parentheses for traceability.
- **Open questions resolved from PRD §13**:
  - *Dry run (Q1)*: Out of scope for this version. A dry-run mode is deferred to a later version.
  - *Custom emoji name conflicts (Q2)*: The organization's existing emoji is kept (FR-037), as the PRD's current plan says.
  - *Completion announcement to the whole organization (Q3)*: Not sent automatically. Only the import manager and owners receive the completion summary (FR-044). The import manager may send a welcome announcement manually, as FR-012 of the PRD allows.
  - *Rocket.Chat merge support (Q4)*: Out of scope, as the PRD's non-goals state.
- **Role elevation and owner control (added by this spec)**: Because FR-025 can raise a matched account's role, including to organization owner, the preview lists every such change (FR-010) and the change takes effect only after the import is approved. An owner-started import is treated as approved by that owner. This keeps G5 meaningful for role changes that the import manager cannot make directly. Security review is recommended before launch.
- **Subscription changes (added by this spec)**: Adding source channel members to an existing private channel grants them access to that channel's history. The preview lists these additions per channel (FR-011) so the approver sees them.
- **Network access for files and archive links (security review needed)**: Downloads reach any host the export references, including private networks (FR-040), because customers' file stores commonly sit behind their own network and the PRD requires this. To limit the exposure this creates, archive links and file downloads are https only (FR-005, FR-041), requests carry only the credentials the source requires, and the specification does not allow an import to fetch anything other than the archive link and the files its export references. The planning step should confirm how these requests are restricted (for example, to exclude link-local and metadata addresses) and whether an owner should approve the set of hosts. This is a security-sensitive area and should be reviewed before implementation.
- **Expired archive links during a run**: The run stops at its current committed batch and is marked failed. The import manager replaces the link and resumes (FR-045). The PRD's "resume from last batch" requirement is treated as the intended behavior for runs that fail for any reason.
- **Matching edge cases**: A source email that matches more than one account blocks submission until the import manager resolves it (see Edge Cases). Two source channels that match one existing channel also block submission until one is excluded.
- **Re-importing the same archive**: The preview reports messages from the same source that already exist in the organization. A second run of the same export is refused for messages already imported, to prevent duplicates. This is an assumption; the PRD does not address it.
- **Time zones**: Scheduled start times are entered and displayed in the import manager's time zone.
- **Concurrency**: At most two imports run at once per server (FR-053). Additional approved imports wait; the PRD's figure of two concurrent runs per server is taken as the limit.
- **Self-hosted rollout**: "Server 13.0" in the PRD means the feature is released in 13.0 but off by default there until 13.1 (FR-049), and self-hosted administrators opt in through server settings.
- **Permission lifecycle**: Removing a user's import permission after approval does not stop an approved import; the approval stands.
- **Existing importers are reused**: The source-specific converters for Slack, Mattermost and Microsoft Teams already exist and define how threads, reactions and file references are read. This feature changes where their output goes, not how the sources are parsed, except for the file-host widening in FR-040.
- **Credentials**: The source credentials the existing importers use (Slack bot credential, Microsoft Graph credentials) are the only credentials required. No new source authentication method is introduced.
- **Existing features**: Message deletion tools are the way to undo an import until a rollback feature exists (PRD non-goal).
- **Source identity**: A person is identified by the email address in the export. Exports without email addresses are not matchable (see Edge Cases).
- **Help center**: Updating the help center articles and the new article is part of the rollout, not of this specification's functional requirements.
- **Out of scope** (PRD §2 non-goals): ongoing sync with the source tool; importing Slack apps, workflows, Huddles recordings or Mattermost plugin data; Rocket.Chat imports into existing organizations; rolling back a completed import; any change to the existing new-organization import flow.
