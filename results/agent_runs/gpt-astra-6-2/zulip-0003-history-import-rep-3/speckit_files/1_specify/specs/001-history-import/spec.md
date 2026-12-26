# Feature Specification: History Import into an existing organization

**Feature Branch**: Detached checkout (no branch hook configured)

**Created**: 2026-12-26

**Status**: Draft for planning

**Input**: Approved History Import PRD dated 2026-12-04. A team that has piloted Zulip can bring its legacy workspace into the organization where people already work, without downtime or support intervention.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Review and authorize a migration (Priority: P1)

An IT lead prepares a weekend migration. The owner can see which existing conversations and accounts it affects before committing the organization.

**Why this priority**: A merge changes access to live conversations and cannot be rolled back as a single operation.

**Independent Test**: Prepare a linked archive with known people and channel overlaps, exclude a channel, submit as a migration-team member, then follow the owner's notification in a mobile browser.

**Acceptance Scenarios**:

1. **Given** an enabled organization, **when** a manager supplies a supported export, **then** they can leave the page, receive a ready notification, and review the estimated volume and named merge destinations.
2. **Given** an excluded channel, **when** the manager submits, **then** every owner receives the revised summary, and the run waits for an owner's decision even if the scheduled time passes.
3. **Given** an approved future run, **when** the creator renews the link to the same archive and reschedules, **then** the preview and approval persist and the run starts at the revised time. An owner cancelling first prevents it from starting.
4. **Given** an owner starting their own import, **when** they submit for immediate execution, **then** the run can start without a second approver.

### User Story 2 - Find both histories in one conversation (Priority: P1)

A member searches for a decision made before migration and follows the discussion through the team's switch to Zulip.

**Why this priority**: Keeping both halves of a conversation is the reason to merge into a live organization.

**Independent Test**: Import a known thread, an overlapping channel and a group DM into an organization with newer messages and one offboarded participant. Compare results from participant and nonparticipant accounts.

**Acceptance Scenarios**:

1. **Given** channels named Design and design, **when** history arrives, **then** members find one channel with its existing settings, source members subscribed and both histories ordered by sent time.
2. **Given** an existing DM with exactly the source participants, **when** an older message arrives, **then** participants can search it in that conversation under its original author and date. Other members cannot read it.
3. **Given** a deactivated Zulip user whose source account is active, **when** their history arrives, **then** their posts retain authorship and their sign-in remains disabled.
4. **Given** a historical mention, **when** the member opens Zulip after completion, **then** the message looks ordinary and does not produce a mention entry, unread badge or notification.

### User Story 3 - Retire the source workspace (Priority: P2)

A manager tracks the run and uses its file report to resolve missing attachments before retiring the old workspace.

**Why this priority**: The migration remains useful when some files are unavailable, provided the manager knows which links still depend on the source.

**Independent Test**: Run an approved export with one accessible attachment and one missing file. Disable access to the source after completion and open the imported messages.

**Acceptance Scenarios**:

1. **Given** a running import, **when** the manager views its page, **then** phase and counts show how far it has progressed.
2. **Given** one file remains unavailable after retries, **when** the run completes, **then** the accessible copy opens in Zulip, the other message retains its source link, and the manager and owners receive a report identifying the failure.

### Edge Cases

- An expired or unreadable archive produces an actionable status. A link lacking selective reads cannot silently trigger a full download during preview.
- A replacement link that cannot be verified as the reviewed archive cannot inherit approval. Changed contents at the original link likewise cannot run under that approval.
- If approval arrives after the requested start, the run becomes eligible immediately. Repeated decisions, concurrent starts and retries must never apply the same run twice.
- Current Zulip subscribers retain access, including those absent from the source membership. Former source members gain no subscription from their past membership.
- If target changes invalidate a reviewed merge destination or expand the approved access changes, pause for a refreshed preview and authorization before applying them.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-001 | Organization settings → Import history lists past and active runs in the Export organization layout with status, starter, approver and scheduled time. Owners and members of **Who can import history** can view the list and start an import. Others cannot access these controls or records. Only owners can change the group in Organization permissions. It defaults to Administrators. |
| FR-002 | Accept Slack exports with a Slack bot token, Mattermost bulk exports without credentials, and Microsoft Teams exports with Microsoft Graph credentials. Accept exactly one archive per run, either an upload within the configured web import size limit or an HTTPS direct-download link without that size cap. Support customer storage including pre-signed links and direct-download links from Drive, Dropbox and Box. |
| FR-003 | Prepare previews in the background and notify the creator when ready. For linked archives read only the contents listing and necessary metadata, without staging a full copy. At execution, stream the reviewed archive again. Use the Slack workspace user list for Slack identity metadata. |
| FR-004 | Show the count of new channels, each source-to-existing channel name mapping, created and matched people counts, estimated messages based on message-file sizes, number of files and date range. Before submission the creator or an owner can exclude individual source channels. Reflect exclusions in the preview and skip their channels, subscriptions, messages and files unique to them. |
| FR-005 | On submission by a non-owner, Notification Bot must DM every owner the preview summary and a link to approve or decline. The link opens the preview and decision controls in desktop or mobile browsers. Use the existing banner conventions for preview, approval and completion. Owner-created imports are authorized on owner submission. A decline ends the request. |
| FR-006 | Offer immediate execution once authorized or a scheduled start. Before running, owners and the creator with import permission can reschedule or renew a link for the same archive while retaining prior approval. An owner can cancel until execution begins. A non-owner creator can cancel only before approval. Other managers have read access only to that request. Apply these rules to the web app and programmatic actions within the destination organization. |
| FR-007 | Match every source person by case-insensitive real email within the destination organization. Matched accounts retain Zulip names, avatars, time zones and preferences. Create unmatched people with source names, avatars and time zones where available, without passwords or invitation emails. Active users can use the organization's existing sign-in methods or password recovery where enabled. |
| FR-008 | Deactivated or deleted source people map to deactivated accounts. Active source people map to active accounts except that an existing deactivated Zulip account stays deactivated. Map roles using the table below for new and matched accounts. Keep the higher existing or mapped role for a match. |
| FR-009 | Match included channels by case-insensitive name. Preserve a matched channel's privacy, history visibility, permissions, folder and description. Create unmatched channels with source name, privacy and description. Subscribe current source members to the destination and preserve existing Zulip subscriptions. |
| FR-010 | Convert Slack threads and Mattermost reply chains to topics using their established import conventions. Place unthreaded channel messages in `imported from <source>`. Join direct and group messages to the conversation with exactly the same mapped participants. |
| FR-011 | Preserve mapped authors and original sent times. In channel, topic, DM, recent-conversation and search views, historical messages follow the same time ordering and display conventions as native messages, including when old and new dates interleave. Importing creates no message badges identifying origin, unread badges, mention entries, delivery notifications or edit-history entries. Carry over supported reactions, custom emoji and pinned/starred state. |
| FR-012 | Store retrievable attachments in Zulip under the mapped sender's ownership, with access appropriate to the message. Rewrite message links to the durable copies. Support provider and customer-managed file stores, including authorized private stores reachable by the deployment. Use Slack or Graph credentials only at destinations authorized to receive them. Retry failed downloads three times with backoff and a 120-second per-file request timeout. After retries retain the original link, list the failed file and continue. |
| FR-013 | Report counts during archive download, conversion, file download and writing. Support eight parallel file downloads per import and at most two concurrent runs per server. Resume interrupted writes from completed batches without duplicating accounts, subscriptions, messages or attachments. Keep the organization usable throughout. |
| FR-014 | On completion, Notification Bot must DM the creator and all owners counts of created/merged channels, created/matched accounts, imported messages and files, plus the list of unsuccessful downloads. The manager can subsequently send a welcome announcement. |
| FR-015 | Record creation, submission, approval or decline, start, completion, failure and cancellation in the organization audit history, including import identity, available summary counts and decision maker. Operators can inspect phase timings, conversion warnings, failed file locations and response statuses without exposing credentials or signed-link secrets. Report weekly starts and completions, duration, message volume and failure reasons. Protect stored source credentials and delete them when the run ends. |
| FR-016 | Enable per-organization Cloud partner access from 2027-02-01 and default Cloud availability at GA on 2027-03-16. Server 13.0 supports administrator opt-in via HISTORY_IMPORT_ENABLED, default off until 13.1. Document the existing-organization workflow and link it from all four source import guides, identifying supported destinations for each source. |

**Source role mapping** (highest Zulip role first)

| Zulip role | Slack | Mattermost | Teams |
| --- | --- | --- | --- |
| Organization owner | Primary Owner, Workspace Owner, Grid Org Owner | — | — |
| Administrator | Workspace Admin, Grid Org Admin | system_admin | Owner |
| Moderator | — | team_admin | — |
| Member | Member | system_user | Member |
| Guest | Single-channel and multi-channel guest | system_guest | Guest |

### Key Entities *(include if feature involves data)*

- **Import request** belongs to one destination organization and records its creator, source, archive, exclusions, preview, approval identity and time, schedule, completion time and summary. Its lifecycle distinguishes setup, previewing, awaiting approval, approved, running, completed, failed, cancelled and declined.
- **Preview** describes the selected archive and included scope. **Completion summary** records actual outcomes and file exceptions for the same request.
- **Person and channel matches** connect source identities and memberships to destination accounts and channels. **Imported history** consists of ordinary messages, DM conversations, reactions and uploads with the same access and presentation rules as their Zulip counterparts.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Within 60 days of launch, deflect at least 70% of support tickets for existing-organization imports relative to the prelaunch rate.
- **SC-002** Median start-to-completion time for a one-million-message workspace is under four hours of run time. A representative preview is typically ready within two minutes (measure the median).
- **SC-003** At least 20 distinct Cloud organizations complete an import in the first 30 days after GA.
- **SC-004** Fewer than 5% of approved runs that start end in failure.
- **SC-005** In acceptance trials for each source, participants can find both legacy and pilot messages in their expected conversation and open successfully imported files after source shutdown. Every offboarded test account remains unable to sign in.
- **SC-006** A 118 GB linked workspace with 2,300 people, 3.1 million messages and 410,000 files can be previewed without a full setup copy and imported while the destination remains available.

## Assumptions

- Offboarding takes precedence over active source status. Owners review changes to privileged roles, subscriptions and channel visibility implications as part of the preview. Authority to administer a source workspace and the authenticity of its export must be established before relying on source claims to grant access or attribute history.
- Customer-managed private storage requires deployment-authorized connectivity. An archive entry alone cannot authorize a network destination or release provider credentials. If storage cannot be reached, the file exception rule applies.
- A renewed link represents the same immutable export. A different archive requires a new preview and submission. Managers supply readable exports and credentials valid through execution. Historical content is limited to what the export and its supported conversion provide.
- Keep existing Zulip emoji on a name collision. Use existing Teams conversion conventions for threaded material. An excluded channel does not remove a person also present in the workspace identity list.
- The welcome announcement is opt-in. Full conversion dry runs, completed-import rollback, ongoing synchronization, Rocket.Chat merges, Slack apps/workflows/Huddles recordings and Mattermost plugin data are outside v1. Existing new-organization import workflows retain their behavior.
- For support deflection, compare equal-length prelaunch and postlaunch windows. Exclude deliberate scheduling and approval waits from run duration. The large-partner estimate of about eleven hours is a capacity planning example, separate from the one-million-message target.
