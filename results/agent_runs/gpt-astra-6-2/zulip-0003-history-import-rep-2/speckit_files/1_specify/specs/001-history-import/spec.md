# Feature Specification: History Import into an existing organization

**Feature Branch**: Detached checkout, feature directory `001-history-import`

**Created**: 2026-12-25

**Status**: Draft specification for an approved feature

**Input**: History Import PRD, updated 2026-12-04. A team that piloted Zulip can retire Slack, Mattermost or Microsoft Teams while keeping both histories in the organization it already uses.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Bring two histories together (Priority: P1)

An owner imports a workspace into a live pilot. Members can continue talking during the migration, then search and read older messages alongside conversations that started in Zulip.

**Why this priority**: Preserving both histories is the reason a team can retire its old workspace.

**Independent Test**: For each supported source, import an archive into a pilot with overlapping people, channels and DMs. Compare the resulting conversations as a participant and as a nonparticipant.

**Acceptance Scenarios**:

1. **Given** a pilot with an existing design channel and an export containing Design, **when** the owner includes it, **then** existing and imported messages appear in one channel, with the original authors and sent times, and the pilot retains its channel settings.
2. **Given** an existing group DM and an export with the same participants, **when** the history arrives, **then** participants find the earlier conversation by searching Zulip, other members cannot read it, and participants receive no new unread badges or mention alerts.
3. **Given** a deactivated pilot member who is active in the export, **when** the import matches their email, **then** their history is attributed to their existing account and they remain unable to sign in.

### User Story 2 - Review and authorize a migration (Priority: P1)

A migration manager previews a large export, excludes channels and schedules a weekend run. An owner can review that exact scope from a phone before authorizing it.

**Why this priority**: Owners need control over changes to accounts, conversations and access while staff handle migration logistics.

**Independent Test**: Use a linked archive and three accounts (manager, owner, ordinary member). Compare their available actions before submission, after approval and at the scheduled time.

**Acceptance Scenarios**:

1. **Given** a linked archive larger than the upload limit, **when** the manager starts setup, **then** they can leave the page and receive a preview without waiting for the entire archive to transfer.
2. **Given** a reviewed preview with one channel excluded, **when** a non-owner submits it, **then** every owner receives the revised summary and a decision link. The manager and ordinary member cannot approve it.
3. **Given** an approved weekend run, **when** the manager renews the link for the same archive and changes the start time, **then** the run starts at the revised time without another approval. If an owner cancels first, it never starts.

### User Story 3 - Retire the source file store (Priority: P2)

Members need attachments after access to the former workspace ends. The manager needs to know which files still depend on it.

**Why this priority**: A searchable message may be of little value if the document it discusses has disappeared.

**Independent Test**: Include one accessible customer-hosted attachment and one unavailable attachment. After completion, disconnect the source and open both messages.

**Acceptance Scenarios**:

1. **Given** a retrievable file, **when** the run finishes, **then** the message opens its Zulip copy under its sender's ownership even after the source disconnects.
2. **Given** a file still unavailable after retries, **when** the run finishes, **then** its message retains the original link and the manager and owners can identify the missing file from the summary.

### Edge Cases

- A channel exclusion removes its messages, membership changes and attachments from scope. A file also attached to an included message can still be imported there.
- An expired or unreadable link gives the manager an actionable error. A link that cannot support selective preview reads must be replaced or the archive uploaded within the limit.
- A replacement link to a different archive cannot inherit the original preview or approval. If the archive at an approved link changes, the run must stop before applying those changes.
- Approval after the scheduled time makes the run immediately eligible. A declined or cancelled import cannot start. Conflicting decisions produce one outcome visible to all reviewers.
- If a run stops after partial progress, resuming it must preserve existing conversations and avoid duplicating completed work. Separate source workspaces may be imported into one organization.
- A private source channel can match a public destination. The preview must identify the destination visibility and resulting audience before the owner authorizes the merge.

## Requirements *(mandatory)*

### Functional Requirements

The following requirements apply to the existing organization on Cloud and enabled self-hosted servers.

- **FR-001** Owners and members of **Who can import history** can start an import using a Slack bot token, Microsoft Graph credentials for Teams, or a Mattermost bulk export requiring no source credentials.
- **FR-002** Accept one upload up to the configured web import limit or one HTTPS direct-download link, including signed storage links. The upload limit applies only to uploads.
- **FR-003** For linked archives, preview reads only the contents listing and needed metadata. Setup must not retain a full archive copy. At run time, stream the archive from its link.
- **FR-004** Until execution begins, the creator or an owner can renew a link to the same archive while retaining the preview, approval and schedule.
- **FR-005** Build the preview in the background and notify the creator when it is ready. Use the authorized source directory where required, including Slack's people directory.
- **FR-006** Show channels to create, each source-to-existing channel match by name, matched and new account counts, estimated messages, attachment count and earliest and latest message dates. Distinguish estimates from final counts.
- **FR-007** Before submission, the creator or an owner can exclude individual source channels. Recalculate the preview for the submitted scope and skip excluded channels entirely.
- **FR-008** On non-owner submission, Notification Bot must DM every owner the preview summary and a link to approve or decline in a browser, including on mobile. Only an owner can decide. An owner who starts an import authorizes it by submitting it.
- **FR-009** Offer the choice of starting as soon as approved or at a scheduled time. Submission alone cannot start a non-owner's import.
- **FR-010** An approved import starts automatically when due and capacity is available. The creator or an owner can reschedule until execution starts. Owners can cancel until then, and non-owner creators can cancel their own imports before approval.
- **FR-011** Match people within the destination organization using case-insensitive real email addresses. Apply the role and status rules to both matched and new people. A deleted or deactivated source person maps to a deactivated account. A deactivated destination account remains deactivated.
- **FR-012** Create unmatched people with their source name, avatar and time zone where available, without a password or invitation email. Active people can use the organization's enabled sign-in methods, including password recovery where enabled.
- **FR-013** Give new accounts the role below. For matched accounts, retain the higher of the existing and mapped role in the order owner, administrator, moderator, member, guest.

  | Source role | Destination role |
  | --- | --- |
  | Slack primary owner, workspace owner or Grid organization owner | Owner |
  | Slack workspace or Grid organization admin | Administrator |
  | Slack member | Member |
  | Slack single-channel or multi-channel guest | Guest |
  | Mattermost system_admin | Administrator |
  | Mattermost team_admin | Moderator |
  | Mattermost system_user | Member |
  | Mattermost system_guest | Guest |
  | Teams owner | Administrator |
  | Teams member | Member |
  | Teams guest | Guest |

- **FR-014** Matched people retain their Zulip name, avatar, time zone and personal settings.
- **FR-015** Import every included source channel into one destination channel.
- **FR-016** Match channel names case-insensitively. Preserve each matched channel's privacy, history visibility, permissions, folder and description. Create unmatched channels with their source name, description and privacy.
- **FR-017** Subscribe current source channel members to its destination. Former source members gain no subscription from the import. Preserve existing Zulip subscriptions.
- **FR-018** Use the established thread-to-topic naming rules for Slack threads and Mattermost reply chains. Put unthreaded channel messages in the topic `imported from <source>`.
- **FR-019** Merge one-to-one and group DMs by the exact set of mapped participants. Only those participants can access that conversation.
- **FR-020** Preserve original author and sent time. Order messages chronologically across imported and native history, including in topics, search and recent conversations. Display imported messages like ordinary messages without a per-message badge.
- **FR-021** Historical messages generate no email, push notification, unread badge, Mentions entry or edit-history entry.
- **FR-022** Preserve reactions, referenced custom emoji and pinned or starred state to the extent supported by the source importer. Preserve existing Zulip emoji on a name collision.
- **FR-023** Copy accessible attachments into Zulip during execution, assign ownership to the mapped sender and link the message to the copy. File access must respect the destination conversation.
- **FR-024** Use the source's required authorization for protected Slack and Teams files. Source credentials must remain confidential and may be presented only to their intended service.
- **FR-025** Support attachments on customer file domains, including approved, reachable private stores on self-hosted installations. Archive links and attachment references must respect the deployment's authorized network destinations.
- **FR-026** Retry transient attachment failures up to three times. After exhaustion, preserve the original link, identify the file in the completion summary and continue the run.
- **FR-027** Show past and current imports in **Organization settings → Import history**, following the Export organization layout. Include status, creator, approver, scheduled time and a Start import action. Show counts for archive download, conversion, file download and writing. Use the established settings banners for preview, decision and completion.
- **FR-028** On completion, Notification Bot must DM the creator and all owners counts of channels created/merged, accounts created/matched and messages/files imported, plus the list of failed files. The manager may then send a welcome announcement.
- **FR-029** Owners alone can change **Who can import history** under organization permissions. It defaults to Administrators and accepts a designated migration group. Owners retain access independently. Apply the same organization, ownership, state and action checks on the settings page and through the public programmatic interface. Other members have no import management access.
- **FR-030** Preserve an organization audit record for creation, submission, decision, start, completion, failure and cancellation with the import identifier, responsible person where applicable and available summary counts. Operators can inspect phase timings, conversion warnings, failed file locations and response status without exposing credentials or signed link secrets. Remove saved source credentials when the import reaches a terminal state.
- **FR-031** Report weekly starts and completions, elapsed run times, message totals and reasons for failure. Limit simultaneous runs to two per server and simultaneous file transfers to eight per import.
- **FR-032** Enable selected Cloud partner organizations on 2027-02-01 and default to enabled on Cloud at general availability on 2027-03-16. Ship in Server 13.0 with operator opt-in and default off until 13.1. Provide the help article **Import history into an existing organization** and link it from the four source import guides, identifying supported destinations for each source.

### Key Entities *(include if feature involves data)*

- **History import** belongs to one organization and records its creator, source, archive reference, temporary credentials, excluded channel identifiers, preview, decision maker and time, schedule, completion time and summary. Its visible states cover setup, previewing, awaiting approval, approved, running, completed, failed, cancelled and declined.
- **Preview and decision** bind the selected archive and included channels to the expected changes an owner reviews. The completion summary records what actually arrived.
- **Person and channel matches** associate source people and channels with destination accounts and channels. These matches determine authorship, membership, DM participants and attachment ownership.
- **Imported history** consists of ordinary channel and direct messages, attachments and supported message metadata in the destination organization.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Within 60 days of launch, self-service deflects at least 70% of existing-organization import support tickets, measured against the prelaunch ticket rate for the same request.
- **SC-002** For workspaces with one million messages, median elapsed time from starting the import to completion is under four hours, excluding time deliberately spent awaiting approval or a scheduled start.
- **SC-003** At least 20 distinct Cloud organizations complete an import within 30 days of general availability.
- **SC-004** Fewer than 5% of approved runs that start end in failure.
- **SC-005** Median preview time is under two minutes. A 118 GB linked Slack export with 2,300 people, 3.1 million messages and 410,000 files can be imported into an active pilot without downtime or a support ticket.
- **SC-006** In acceptance trials for all three sources, participants can find a known legacy message, read it alongside pilot history and open a successfully imported attachment after disconnecting the source. Every tested offboarded account remains deactivated.

## Assumptions

- Offboarding takes precedence over an active source status. Only accounts active on both sides remain active when matched. For a new account the source alone determines status.
- The reviewed scope includes role increases and added access to existing channels. Show those changes to the owner alongside the required preview counts. Approval applies only to that scope, including when archive links are renewed.
- Source exports, credentials and file-store access are supplied by an authorized manager. Import coverage depends on conversations and attachments available in that export. Source roles and identity matches used to grant access must be verifiable. Unresolved identity or permission conflicts must be surfaced before changes are authorized.
- Time targets measure processing separately from owner or scheduling delays. “Usually” under two minutes is interpreted as a median preview target.
- The first release provides a metadata preview. Full conversion dry runs, completed-import rollback, ongoing sync, Slack apps, workflows and Huddles recordings, Mattermost plugin data and Rocket.Chat merges are outside scope. Existing new-organization imports continue as before.
- On an emoji collision, use the existing destination emoji. Organization-wide announcements are opt-in and initiated by the manager. Only the creator and owners receive the automatic completion DM.
