# Feature Specification: History Import

**Feature Branch** — No feature branch assigned

**Created** — 2026-12-08

**Status** — Draft

**Input** — History Import PRD, updated 2026-12-04

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Bring history into an existing organization (Priority: P1)

As an organization owner, I can import Slack, Mattermost, or Teams history into the Zulip organization my team already uses.

**Why this priority** — Teams can finish a migration while keeping their pilot conversations and working normally.

**Independent Test** — Run an owner-started import from each supported source into a populated organization.

**Acceptance Scenarios**

1. **Given** an eligible owner and a valid export, **when** the owner supplies it, **then** a background preview reports channel matches, expected new channels, account matches and creations, estimated messages, file count, and date range.
2. **Given** a preview with matched and unmatched channels, **when** the owner excludes a channel and submits for immediate start, **then** no second approval is required, the excluded channel contributes no channel data, and the other channels are created or merged as previewed.
3. **Given** a linked archive larger than the upload limit, **when** preview completes and the owner updates the link to the same archive before the run, **then** the preview and approved schedule persist and the run uses the refreshed link.

### User Story 2 - Delegate migration with owner approval (Priority: P1)

As an import manager, I can prepare a migration and schedule it. As an owner, I can review its effects before it changes the organization.

**Why this priority** — Migration teams can do the preparation while owners authorize changes to roles, memberships, and history.

**Independent Test** — Use a non-owner manager, two owners, and an ordinary member to exercise approval, scheduling, and cancellation.

**Acceptance Scenarios**

1. **Given** a manager submits a preview, **when** owners receive the Notification Bot message, **then** each can review the import in a browser and approve or decline it, including on mobile. Ordinary members cannot access the import.
2. **Given** an approved future run, **when** its manager reschedules it, **then** it starts at the revised time without further action. If an owner cancels first, no import writes occur.
3. **Given** a declined import, **when** its requested time arrives, **then** no import starts and the decision is visible in the import record.
4. **Given** the previewed role grants or channel access effects change before execution, **when** the run is due, **then** changes wait for a revised preview and owner authorization.

### User Story 3 - Find imported conversations and files (Priority: P1)

As a member, I can search and read old conversations alongside existing Zulip messages and open imported attachments after the source shuts down.

**Why this priority** — Historical context must remain attributable and usable after migration.

**Independent Test** — Import a fixture with channel threads, existing and new DM conversations, offboarded users, supported message metadata, and both reachable and unavailable attachments.

**Acceptance Scenarios**

1. **Given** a channel name differs only in case and a DM has the same participants, **when** a safe merge completes, **then** history appears in the existing destinations with original authors and sent times. Existing channel settings and matched profile preferences are preserved.
2. **Given** a previously deactivated Zulip account appears as active in the source, **when** matching completes, **then** the matched account remains deactivated and messages retain its attribution.
3. **Given** imported messages include mentions and attachments, **when** members view them, **then** no import-generated message alerts, unread badges, Mentions entries, edit history, or imported-message badges appear. Successful attachment copies open under Zulip access rules. Missing files retain their original links and appear in the completion summary.
4. **Given** a proposed merge would expose private history to unauthorized participants, **when** the owner reviews the preview, **then** the conflict is identified and the affected channel must be excluded to proceed.

### Edge Cases

- Invalid archives, missing source metadata, and expired links produce a visible failure reason. Before execution, an expired link can be refreshed for the same export. A different export requires a fresh preview and owner authorization.
- Source identity or channel-name collisions that make the destination ambiguous block the affected import until resolved through a corrected export or channel exclusion where applicable.
- Existing channel privacy, history visibility, and membership can change after preview. Affected mappings and access effects must be checked again before writes.
- Interrupted runs can resume without duplicating prior committed history or attachments. A run that cannot resume reports any partial results. Re-importing the same export as a separate run is outside this guarantee.
- An unavailable attachment does not prevent the rest of the import from completing. Archive access failure prevents the import from proceeding.
- If an approved start time has passed, the import becomes eligible to run immediately. It waits if the server is already running two imports.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Enabled Cloud and self-hosted organizations MUST support a one-time import of Slack, Mattermost, or Microsoft Teams history into the current organization without interrupting normal use. Existing new-organization import flows remain available.
- **FR-002** — Owners and members of **Who can import history** MUST be able to start imports and view import status, preview, and results within their organization. Only owners can change the permission group, which defaults to Administrators. Non-owner managers can edit, submit, and reschedule their own imports and cancel their own imports before approval. Owners can edit and cancel any pending import before execution, subject to preview and approval rules.
- **FR-003** — Setup MUST accept an upload within the configured web import limit or an HTTPS archive link outside that upload limit. Setup MUST collect the Slack bot token or Teams Graph credentials as applicable. Mattermost bulk exports require no source credentials.
- **FR-004** — Linked archives MUST support preview from the archive index and required metadata without storing a complete archive copy during setup. The run MUST read the archive afresh. Managers MUST be able to replace a link for the same archive before execution without losing preview, approval, or schedule.
- **FR-005** — The background preview MUST notify the creator when ready and show the proposed channel merges by name, number of channels to create, matched and new account counts, estimated message count, file count, and date range. It MUST identify proposed role grants, account deactivations, membership changes, and access conflicts so owners can review them.
- **FR-006** — Managers MUST be able to exclude individual source channels before submitting. An excluded channel contributes no channel, membership, message, or attachment data. Person matching and direct messages remain in scope.
- **FR-007** — Submission by a non-owner MUST send all owners a Notification Bot DM with a preview summary and link to approve or decline. Owner-started submissions are authorized when submitted by an owner. The approved scope MUST cover the source archive, channel exclusions, and previewed access and role effects. Changes to that scope require renewed authorization before writing.
- **FR-008** — Imports MUST support immediate execution after approval or automatic execution at a scheduled time. Authorized changes to time and same-archive links are allowed until execution starts. Approval, decline, cancellation, and start MUST produce a single consistent outcome when actions race. At most two imports may run concurrently per server.
- **FR-009** — All source people MUST be matched by case-insensitive real email within the destination organization. Unmatched people MUST receive passwordless accounts with source profile details where available and no invitation mail. Active new accounts use the organization's existing sign-in methods, including password reset where available. Matched accounts retain Zulip name, avatar, time zone, and settings.
- **FR-010** — Imported accounts MUST reflect source deactivation or deletion. Existing Zulip deactivation takes precedence over source activation. If applying the import would leave the organization without an active owner, execution MUST pause for owner resolution.
- **FR-011** — Roles MUST follow the table below for new and matched accounts. A match retains the higher role in this order from highest to lowest — owner, administrator, moderator, member, guest. The approved preview MUST identify each role increase and its affected account.
- **FR-012** — Included source channels MUST match existing Zulip channels by case-insensitive name. Matched channels keep privacy, history visibility, permissions, folder, and description. New channels use the source name, description, and privacy.
- **FR-013** — Current source channel members MUST be subscribed to the destination, subject to preserving access boundaries. Former source members gain no subscriptions from import. If destination settings or membership changes would expose private source or private Zulip history to unauthorized people, the preview MUST require exclusion of the conflicting channel before submission. Existing subscriptions are preserved.
- **FR-014** — Slack threads and Mattermost reply chains MUST follow existing topic conversion rules. Unthreaded channel messages go to `imported from <source>`. Teams conversations follow existing Teams conversion rules, with unthreaded channel messages using the same fallback. One-to-one and group DMs join the destination conversation for the exact mapped participants.
- **FR-015** — Imported messages MUST retain mapped authors and original sent times. They MUST appear as ordinary messages in chronological order within conversations and work with search, topics, and recent conversations. They generate no message emails, push alerts, unread badges, Mentions entries, or edit-history entries.
- **FR-016** — Reactions, custom emoji used in messages, and pinned or starred state MUST carry over where supported by the corresponding source converter. Existing Zulip emoji win name conflicts.
- **FR-017** — The run MUST copy supported attachment files from source storage, including eligible customer-managed domains, into Zulip as uploads owned by the mapped sender. Imported messages MUST link to those copies. Slack and Teams credentials MUST be used only with authorized source-service destinations. Failed downloads after retries MUST retain the original link and appear in the summary.
- **FR-018** — Archive and attachment retrieval MUST respect deployment-authorized storage destinations and prevent access to unrelated internal services. Customer-managed private file stores are eligible only through approved deployment access. Credentials and private archive links MUST be protected from unauthorized disclosure, including in import records, notifications, and logs. Source credentials MUST be removed when the import reaches a terminal state.
- **FR-019** — **Organization settings → Import history** MUST follow the Export organization table pattern and show past and current imports with status, creator, approver, and scheduled time. Running jobs MUST show the current phase and counts for archive download, conversion, file download, and writing. The browser review page MUST provide preview and decision controls, and relevant states MUST use existing banner conventions.
- **FR-020** — On completion, Notification Bot MUST DM the creator and every owner with counts of channels created and merged, accounts created and matched, messages and files imported, and a list of unavailable files. The manager can send a welcome announcement after completion.
- **FR-021** — The organization audit record MUST capture the import ID and actor or system transition for creation, submission, decision, start, completion, failure, and cancellation, including counts when available. Operators MUST be able to review phase timings, conversion warnings, and file failures with redacted destination and response status where available. Reporting MUST track weekly starts and completions, run durations, message volumes, and failure reasons.
- **FR-022** — Rollout MUST support per-organization Cloud access for design partners on 2027-02-01 and general Cloud availability on 2027-03-16. Server 13.0 supports deployment opt-in, with default enablement deferred to 13.1. Help Center documentation MUST describe existing-organization import and link to it from the four source import articles, while explaining Rocket.Chat's new-organization-only support.

| Source role | Zulip role |
| --- | --- |
| Slack Primary Owner, Workspace Owner, Grid Org Owner | Organization owner |
| Slack Workspace Admin, Grid Org Admin | Administrator |
| Slack Member | Member |
| Slack multi-channel or single-channel guest | Guest |
| Mattermost system admin | Administrator |
| Mattermost team admin | Moderator |
| Mattermost system user | Member |
| Mattermost system guest | Guest |
| Teams owner | Administrator |
| Teams member | Member |
| Teams guest | Guest |

### Key Entities *(include if feature involves data)*

- **History import** — Organization-scoped record of creator, source, archive, protected credentials, exclusions, preview, approval decision and actor, schedule, status, progress, and results.
- **Source archive** — A stored upload or linked export containing people, channels, conversations, and file references.
- **Preview** — Estimated volumes and proposed identity, channel, role, and membership effects reviewed before execution.
- **Imported history** — Zulip accounts, channels, subscriptions, messages, message metadata, and attachments created or updated by the run.
- **Completion summary** — Counts of applied changes and unavailable files, available to authorized reviewers.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Existing-organization import support tickets are at least 70% below the prelaunch rate over the first 60 days after general availability.
- **SC-002** — Median elapsed time from run start to completion for one-million-message workspaces is under four hours, excluding approval and scheduling wait.
- **SC-003** — At least 20 distinct Cloud organizations complete an import within 30 days of general availability.
- **SC-004** — Fewer than 5% of approved runs that start end in failure. Completed imports with listed file failures count as completed.
- **SC-005** — A majority of previews complete within two minutes for supported representative archives. A linked 118 GB Slack export and 64 GB Mattermost export can be submitted without waiting for a full archive download.
- **SC-006** — For each supported source, an end-to-end migration exercise confirms that members can find expected imported history with the original authors and times, and can open successfully copied files after the source is disconnected.

## Assumptions

- Initial scope covers one-time history merges. Ongoing sync, dry runs, completed-run rollback, Rocket.Chat merges, Slack apps, workflows and Huddles recordings, and Mattermost plugin data are outside this release.
- Completion announcements are manual. Existing Zulip emoji take precedence on name collisions.
- Draft readiness is represented as setup with a completed preview before submission. The lifecycle also exposes previewing, awaiting approval, approved, running, completed, failed, cancelled, and declined.
- Same-archive replacement requires evidence that the content matches what was previewed. An archive that cannot provide selective preview reads needs a compatible link or an upload within the limit.
- An existing Zulip deactivation always wins. Source deactivation applies to active matches, subject to the active-owner safeguard. Owner approval covers explicit account-level privilege and access changes.
- Same-name channel matches are conditional on preserving access to both source and existing history. Reviewers can exclude conflicts before submission.
- Private storage access depends on deployment-approved connectivity. Archive URLs and file references alone convey no authority to reach internal services or forward credentials.
- The current source exporters, available metadata, and existing conversion capabilities determine which source history and message metadata are available. Imports cannot recover conversations absent from the export.
