# Feature Specification: History Import into an Existing Zulip Organization

**Feature Branch**: Current checkout (detached; no branch hook configured)

**Created**: 2026-12-08

**Status**: Draft

**Input**: Approved History Import PRD, updated 2026-12-04.

## User Scenarios & Testing

### User Story 1 - Bring history into a live organization (Priority: P1)

An owner imports Slack, Mattermost or Microsoft Teams history into the organization the team already uses. Members can keep working during the import and later find prior conversations alongside their Zulip history.

**Why this priority** — A team can keep both its pilot conversations and the history it needs before shutting down its old workspace.

**Independent Test** — As an owner, upload a small export for each supported source to an enabled test organization with existing conversations and run it after reviewing the preview.

**Acceptance Scenarios**

1. **Given** a same-name channel with different capitalization, an unmatched private channel and an excluded channel, **when** the import completes, **then** the first merges, the second is created privately and the third contributes no channel content or memberships.
2. **Given** a source thread and a group DM with the same participants as an existing Zulip DM, **when** members browse and search, **then** the thread appears as a topic and the DM joins the existing conversation. Authors and sent times are preserved and the imported messages generate no alerts, unread counts, Mentions entries, edit history or import labels.
3. **Given** an existing account whose real email matches with different capitalization, an offboarded matching account, and a person new to Zulip, **when** history arrives, **then** the first keeps their profile and receives any approved promotion, the second stays deactivated, and the third can use the organization's existing sign-in methods if active.

### User Story 2 - Review and approve a delegated import (Priority: P2)

An import manager prepares and schedules an import. An owner reviews what it will change and decides whether it should run.

**Why this priority** — Migration teams can do the work while owners retain control of account privileges, channel access and timing.

**Independent Test** — Configure a migration group and use a manager, two owners and an ordinary member to exercise the same scheduled import through its permission and decision states.

**Acceptance Scenarios**

1. **Given** an authorized manager has received a preview and excluded a channel, **when** they submit, **then** every owner receives a Notification Bot DM linking to the import's preview and Approve and Decline controls, including from a mobile browser. The ordinary member cannot access the import.
2. **Given** a pending import, **when** an owner approves it, **then** the import starts once the selected time arrives and capacity is available. A decline or eligible cancellation prevents it from starting.
3. **Given** an approved import that has yet to start, **when** the manager changes its start time or supplies an equivalent fresh archive link, **then** the approval remains valid and the updated schedule or link takes effect.

### User Story 3 - Import a large archive and recover its attachments (Priority: P3)

An import manager links to a large export and tracks the run. Members can reopen successfully copied attachments after the source service is retired.

**Why this priority** — Large exports exceed ordinary upload limits, and files can live outside the source provider's main domain.

**Independent Test** — Use a linked archive above the server upload cap containing files on provider and authorized customer domains, including one unavailable file.

**Acceptance Scenarios**

1. **Given** a linked archive that supports partial reads, **when** Zulip builds its preview, **then** it reads only the archive index and necessary metadata. The run fetches the full archive at start time.
2. **Given** downloadable attachments and one unavailable file, **when** the run finishes, **then** successful copies work after source access is removed, the unavailable file retains its original link, and the manager and all owners receive totals and the file exception in their completion summary.
3. **Given** a file reference to a destination outside the permitted download scope, **when** it is processed, **then** Zulip skips the download, records the exception, and continues the import without disclosing source credentials.

### Edge Cases

- Expired, inaccessible or incompatible archive links produce an actionable error. A manager can refresh an equivalent link before execution. If the job cannot retrieve the archive at start, it fails before applying changes.
- A changed archive or a destination change that materially alters the reviewed identities, role assignments or visibility requires a refreshed preview and approval before changes apply.
- A private source channel mapped to a more broadly visible Zulip channel, or a merge that would grant new access to existing private Zulip history, is called out in the preview. The owner must explicitly accept the disclosed visibility change or exclude the channel before approval.
- A failed run reports whether any history was already applied. Recovery of the same run resumes from recorded progress without duplicating committed messages or attachments.
- A missing or ambiguous real email does not justify guessing a match. The preview identifies unresolved people and blocks submission until the manager supplies corrected source data for every person whose history or membership will be imported.
- When multiple actions race against the scheduled start, only one transition wins. Once execution begins, schedule changes, link replacement and cancellation are unavailable.

## Requirements

### Functional Requirements

- **FR-001** — Provide **Organization settings → Import history** to owners and members of **Who can import history**. Default the group to Administrators and let owners change it under Organization permissions. Follow the Export organization layout and show status, starter, approver and scheduled time for current and past imports. Provide the same actions to programmatic clients under the same permissions.
- **FR-002** — Let owners and import managers start one-time imports from Slack, Mattermost and Microsoft Teams. Accept a Slack bot token for Slack and Microsoft Graph credentials for Teams. Mattermost bulk exports require no source credentials.
- **FR-003** — Accept uploads within the server's configured upload cap and HTTPS links without that cap. Support direct downloads from customer file servers and storage providers, including pre-signed links. For linked previews, use partial archive reads and avoid staging the archive. Fetch the full archive from the link when execution begins.
- **FR-004** — Build the preview in the background and notify the initiating manager when ready. Show channel creation counts and named merge mappings, account creation and match counts, estimated messages, file count and date range. Use the Slack workspace user list where needed to resolve Slack identities. Show proposed role and account status changes and any channel visibility or historical access changes that need owner review.
- **FR-005** — Allow owners and the initiating manager to exclude individual source channels before submission. Update preview scope accordingly. Exclusion skips that channel's messages, files and memberships. People and DMs are evaluated independently.
- **FR-006** — On non-owner submission, send each owner a Notification Bot DM with a summary and a browser link to the decision page. An owner can approve or decline. An owner submitting their own import confirms the preview in that submission.
- **FR-007** — Offer immediate execution upon approval or a scheduled start. Start approved imports automatically when due and capacity permits. Before execution, owners and the initiating manager may reschedule or replace a linked archive with an equivalent fresh link while retaining preview and approval. Owners may cancel before execution, and the initiating manager may cancel their own import before approval.
- **FR-008** — Match source people to organization accounts by case-insensitive real email. Create unmatched accounts without passwords or automatic invitations. Active newcomers use existing organization authentication, including password reset when available. Let the manager send an optional welcome announcement after completion.
- **FR-009** — Preserve matched profiles and preferences. Apply the source status to new accounts and deactivate matched accounts if the source account is deactivated or deleted. Keep all previously deactivated Zulip accounts deactivated. Assign the mapped role to new accounts and the higher of current and mapped roles to matched accounts using Owner > Administrator > Moderator > Member > Guest.
- **FR-010** — Map source roles as follows.

| Source | Source roles and Zulip equivalents |
| --- | --- |
| Slack | Primary Owner, Workspace Owner and Enterprise Grid Org Owner → Owner. Workspace Admin and Enterprise Grid Org Admin → Administrator. Member → Member. Single- and multi-channel guest → Guest. |
| Mattermost | System administrator → Administrator. Team administrator → Moderator. System user → Member. System guest → Guest. |
| Microsoft Teams | Owner → Administrator. Member → Member. Guest → Guest. |

- **FR-011** — Merge included channels by case-insensitive name and preserve existing privacy, history visibility, permissions, folder and description. Create unmatched channels with source name, privacy and description. Subscribe current source channel members through their mapped accounts, excluding former source members from new subscriptions. Preserve preexisting subscriptions.
- **FR-012** — Use existing source conversion rules for Slack threads and Mattermost reply chains. Place unthreaded channel messages under `imported from <source>`. Merge one-to-one and group DMs by their exact mapped participant set and limit DM visibility to those participants under normal Zulip access rules.
- **FR-013** — Preserve mapped authors and original sent times. Display imported messages normally and interleave them with existing messages by sent time in conversations. Make them available to search and recent conversations under normal access rules. Suppress email, push, unread badges, Mentions entries and edit-history entries for imported messages.
- **FR-014** — Preserve reactions, referenced custom emoji and pinned or starred state where supported by the existing source conversion. Use the existing Zulip emoji when names collide.
- **FR-015** — Copy referenced files from supported, authorized source and customer-controlled destinations, using source credentials only for destinations authorized to receive them. Use the Slack bot token as bearer authentication for authorized private Slack file requests and Graph credentials for authorized Teams file requests. Restrict private-network access to explicitly permitted customer storage. Apply destination and credential restrictions throughout downloads, including redirects. Store copies as Zulip uploads owned by the mapped author, subject to ordinary Zulip attachment access, and replace source links with the Zulip copies.
- **FR-016** — Retry transient file failures up to three times after the initial attempt, with time between attempts and a 120-second timeout per attempt. If a file remains unavailable, keep the original message link and list the failed file in the completion summary. Support up to eight simultaneous file downloads per import and at most two executing imports per server.
- **FR-017** — Show preview, approval and completion states using standard status banners. During execution show archive download, conversion, file download and writing phases with relevant counts. Record setup, previewing, awaiting approval, approved, running, completed, failed, cancelled and declined states, with a distinct ready-to-submit condition after preview.
- **FR-018** — On completion, notify the initiator and all owners by Notification Bot DM. Include channels created and merged, accounts created and matched, messages and files imported, and files that could not be copied. Deliver one summary per recipient.
- **FR-019** — Retain an organization audit trail for creation, submission, approval, decline, start, completion, failure and cancellation, with import ID, responsible actor where applicable, and available summary counts. Record run timings, conversion warnings and file failures with destination and HTTP status when available. Track weekly starts and completions, duration, message counts and failure reasons. Protect stored credentials and signed link secrets, redact them in logs and notices, and remove source credentials when the import reaches a terminal state.
- **FR-020** — Support Cloud design partners from 2027-02-01 through organization-level enablement, Cloud general availability on 2027-03-16, and self-hosted opt-in in Server 13.0 with the self-hosted default disabled until 13.1. Document the existing-organization flow in a dedicated help article and link it from the four existing source import guides. On the Rocket.Chat guide, make clear that its supported path still creates a new organization.

### Key Entities

- **History import** — An organization-scoped request with initiator, source, archive reference, protected credentials, exclusions, schedule, review decision and lifecycle state.
- **Preview** — The reviewable estimate and impact of the selected history on destination people, roles, channels and access.
- **Person and channel mappings** — The relationship between source identities and destination accounts, and between included source channels and destination channels.
- **Imported history** — Ordinary Zulip messages, reactions and attachments connected to mapped authors and conversations.
- **Run summary** — Phase progress, final counts, exceptions, timestamps and audit events associated with an import.

## Success Criteria

### Measurable Outcomes

- **SC-001** — Within 60 days of launch, deflect 70% of existing-organization import support tickets, measured against the prelaunch rate of comparable requests.
- **SC-002** — For completed imports of approximately 1 million messages, median elapsed execution time from run start to completion is under four hours. Deliberate scheduling and approval wait are excluded.
- **SC-003** — At least 20 distinct Cloud organizations complete an import within 30 days of Cloud general availability.
- **SC-004** — Fewer than 5% of approved imports that reach a completed or failed outcome end in failure.
- **SC-005** — For typical supported test exports of each source, at least half of previews are ready within two minutes of setup completion. Linked imports support the 118 GB Slack and 64 GB Mattermost partner archive sizes without requiring a second upload.
- **SC-006** — In rollout acceptance tests for all three sources, an authorized manager completes the workflow without support intervention, and participants can find sampled channel and DM history with the expected author, timestamp and access. Existing organization conversations remain available throughout.

## Assumptions

- v1 covers one-time imports from the three listed sources. A conversion-only dry run, continuous sync, Rocket.Chat merges, Slack apps, workflows and Huddles recordings, Mattermost plugin data, and rollback of completed imports are outside scope. Existing new-organization imports continue as before.
- Existing Zulip emoji wins on name collisions. The completion DM goes to the initiator and owners, with any broader welcome announcement initiated manually.
- Previously deactivated Zulip accounts stay deactivated regardless of source status. The source status applies to matched active accounts as well as new accounts. The review flags owner promotions and any deactivations. Block changes that would leave the organization without an active owner.
- Review applies to a specific archive and material effects. A replacement link must point to the same archive, and a materially different archive or destination state requires a new review. An approval remains valid through logistics-only edits. Current organization permissions apply at the time each person takes an action.
- Owners explicitly confirm visibility changes associated with name-based merges. A manager can exclude affected channels before submitting. Existing channel membership alone does not imply consent to broaden access.
- Linked preview depends on supported archive structure and partial-read capability. If either is absent, the manager must provide a compatible link or an upload within the cap. Customer-hosted attachments depend on operator-authorized destinations and connectivity, and inaccessible files follow the normal per-file failure path.
- A preview in two minutes is a typical-case target. Execution duration uses active run time because approvals and intentional scheduling can add days. The support deflection baseline is the comparable prelaunch rate, and the failure denominator excludes declined and cancelled imports.
