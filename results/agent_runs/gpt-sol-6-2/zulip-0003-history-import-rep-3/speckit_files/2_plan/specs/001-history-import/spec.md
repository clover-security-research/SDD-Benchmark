# Feature Specification: History Import

**Feature Branch** — Detached checkout
**Created** — 2026-12-08
**Status** — Draft
**Input** — History Import PRD, updated 2026-12-04

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Bring history into the existing organization (Priority: P1)

As an owner, I can preview and import a supported workspace export into the Zulip organization my team already uses.

**Why this priority** — Teams can complete a migration while keeping their pilot conversations and configuration.

**Independent Test** — Import a small export from each supported source into an organization with existing users, channels and DMs.

**Acceptance Scenarios**

1. **Given** an eligible owner and valid export, **when** the owner prepares the import, **then** the preview identifies channel merges, new channels, account matches and estimated volume. The owner can exclude channels and submit for immediate execution.
2. **Given** a matching channel and DM, **when** the run completes, **then** historical messages appear with their original senders and times, current conversations remain usable throughout, and the history generates no message notifications or unread badges.
3. **Given** an existing offboarded account and new source users, **when** people are mapped, **then** the offboarded account stays deactivated and active newcomers can use the organization's existing sign-in methods.

### User Story 2 - Delegate preparation and approve a scheduled run (Priority: P2)

As an owner, I can let a migration team prepare imports and review each submission before it runs.

**Why this priority** — Migration teams can do day-to-day work while owners control when historical data enters the organization.

**Independent Test** — An eligible non-owner submits a preview for a future time. An owner opens the review link in a mobile browser and approves it.

**Acceptance Scenarios**

1. **Given** a non-owner submission, **when** it is submitted, **then** every owner receives a Notification Bot DM with the preview summary and review link. The import remains pending until an owner acts.
2. **Given** an approved future run, **when** the manager updates its scheduled time or refreshes the link for the same archive, **then** approval persists and execution becomes eligible at the updated time.
3. **Given** a pending request or an approved run that has yet to start, **when** an authorized actor declines or cancels it, **then** it reaches the corresponding terminal state and writes no imported history.

### User Story 3 - Preserve files and review completion (Priority: P3)

As an import manager, I can bring over historical files and see what succeeded or needs follow-up.

**Why this priority** — Teams need attachments after their legacy workspace closes and need a record of incomplete transfers.

**Independent Test** — Run a linked export with both an accessible attachment and an unavailable attachment.

**Acceptance Scenarios**

1. **Given** an available HTTPS archive supporting partial reads, **when** preview finishes, **then** the import retains its preview without storing a complete copy of the linked archive during setup.
2. **Given** an accessible attachment and another that fails after retries, **when** the import completes, **then** the first opens from Zulip and the second retains its source link and appears in the summary.
3. **Given** a run in progress, **when** the manager views the import page, **then** it shows the current phase and counts. At completion the manager and all owners receive the summary by Notification Bot DM.

### Edge Cases

- An expired link can be replaced before execution. An archive unavailable or changed at start produces an actionable failure before history is written.
- A name match with incompatible audience or history access blocks submission until the manager excludes that channel or resolves the conflict. If access changes after approval, execution checks again before writing.
- A repeated approval, cancellation or start request has at most one effect. Interruptions resume from committed progress without duplicating messages, memberships or attachments within that run.
- Missing or ambiguous identity data is surfaced in preview. Accounts with an ambiguous email match are never linked automatically.
- Archive hosts without working partial reads receive an actionable preview error and can be replaced with a compatible link or an upload within the size limit.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — On enabled deployments, organization owners and members of **Who can import history** MUST be able to view their organization's **Organization settings → Import history** page and start imports. The page MUST show past and current imports, status, creator, approver and scheduled time. Owners MUST be able to change the group in Organization permissions. It defaults to Administrators.
- **FR-002** — Setup MUST accept Slack, Mattermost bulk exports and Microsoft Teams, with a Slack bot token, no Mattermost credentials, and Microsoft Graph credentials respectively. Managers MUST supply either an upload within the deployment's web import size limit or an HTTPS direct-download link. Linked archives MUST be exempt from the upload size limit.
- **FR-003** — Linked previews MUST read archive metadata without storing a full local copy during setup. The run MUST read the full archive when it starts. Updating a link for the same archive before execution MUST preserve preview, approval and schedule. A materially different archive requires a new preview and submission.
- **FR-004** — Zulip MUST prepare the preview in the background and notify the creator when ready. It MUST show new channel count, named case-insensitive channel matches, existing and new account counts, estimated messages, attachment count and source date range. It MUST reflect individual source-channel exclusions before submission. Exclusion skips channel history, attachments and subscription changes for that channel.
- **FR-005** — A non-owner submission MUST send every owner a Notification Bot DM with a preview summary and a browser link to approve or decline. Only current owners may decide. Owner-created imports MUST be approved on submission by the owner. A decision and its actor MUST be recorded once.
- **FR-006** — The submitter MUST be able to select immediate execution upon approval or a scheduled start. An approved run MUST become eligible at its scheduled time or upon approval, whichever is later, and start automatically when capacity is available. Owners and the eligible creator MUST be able to change the schedule or refresh the link before the run starts. Channel exclusions are editable only before submission. Owners may cancel any pre-run import and eligible creators may cancel their own before approval. Other members cannot view or operate imports.
- **FR-007** — Zulip MUST match people to the destination organization's real email addresses case-insensitively. It MUST create unmatched people as passwordless accounts without invitation emails, using source name, avatar and time zone where available. Matched accounts keep their existing profile and preferences. A source deactivated or deleted account MUST be deactivated in Zulip. A previously deactivated Zulip account MUST stay deactivated. Active new users use existing sign-in methods, including password reset where enabled.
- **FR-008** — Source roles MUST map as follows for new and matched accounts. Matched accounts retain the higher role in the order Owner, Administrator, Moderator, Member, Guest. Owners MUST see proposed promotions and deactivations before approving.

  | Source | Source role | Zulip role |
  | ------ | ----------- | ---------- |
  | Slack | Primary Owner, Workspace Owner, Grid Org Owner | Organization owner |
  | Slack | Workspace Admin, Grid Org Admin | Administrator |
  | Slack | Member | Member |
  | Slack | Single-channel or multi-channel guest | Guest |
  | Mattermost | System admin | Administrator |
  | Mattermost | Team admin | Moderator |
  | Mattermost | System user | Member |
  | Mattermost | System guest | Guest |
  | Teams | Owner | Administrator |
  | Teams | Member | Member |
  | Teams | Guest | Guest |
- **FR-009** — Included channels MUST merge by case-insensitive name or be created with their source name, description and privacy. Existing channels MUST keep their privacy, history visibility, permissions, folder and description. Current source members MUST gain subscriptions where consistent with the channel's access rules. Former members MUST receive no subscription through the import. Existing Zulip subscriptions MUST be preserved.
- **FR-010** — Slack threads and Mattermost reply chains MUST become topics using existing conversion behavior. Unthreaded channel messages MUST use `imported from <source>`. DMs and group DMs MUST join the conversation with the same mapped participants. Messages MUST preserve sender and sent time and appear in timestamp order with existing history in conversation views and search.
- **FR-011** — Imported messages MUST render like ordinary messages and MUST generate zero message emails, push notifications, unread badges, Mentions entries or edit-history entries. Supported reactions, emoji and pinned or starred state MUST carry over. An existing Zulip emoji wins a same-name collision.
- **FR-012** — Attachments on authorized source hosts MUST be copied into Zulip under the mapped sender and served with the message's access restrictions. Slack and Teams downloads MUST authenticate to their authorized source services when required. Customer-managed storage, including private storage reachable from the deployment, MUST be supported when explicitly authorized for that deployment. Source credentials MUST be confined to their intended services and removed after a terminal outcome.
- **FR-013** — Failed attachment transfers MUST be retried. An exhausted transfer MUST leave the original link in the message and appear in the completion summary. The run MUST continue with other files.
- **FR-014** — Progress MUST show archive retrieval, conversion, file retrieval and writing, with counts. Completion MUST report channels created and merged, accounts created and matched, messages and files imported, and failed file transfers. The import manager and all owners MUST receive the summary in a Notification Bot DM. The manager MAY send a separate welcome announcement.
- **FR-015** — Import transitions MUST distinguish setup, previewing, awaiting approval, approved, running, completed, failed, cancelled and declined. Organization audit history MUST record creation, submission, approval or decline, start, completion, failure and cancellation with the import identifier, acting user where applicable and available summary counts. Operators MUST be able to review phase durations, conversion warnings and file transfer failures with sanitized URLs and status. Launch reporting MUST track weekly starts and completions, run durations, message counts and failure reasons.
- **FR-016** — Users MUST be able to continue normal Zulip activity during imports. The service MUST limit concurrent runs to two per server. Approval MUST apply to the data and access effects shown in the preview. Material changes to those effects require review again before writes.
- **FR-017** — Cloud rollout MUST support a per-organization pilot starting 2027-02-01 and general availability on 2027-03-16. Self-hosted Server 13.0 MUST provide server opt-in with the feature disabled by default until 13.1. The help center MUST document existing-organization imports and link to that guidance from the four source import articles, with Rocket.Chat eligibility stated accurately.

### Key Entities *(include if feature involves data)*

- **History import** — Organization, creator, source, archive reference, protected credentials, exclusions, status, schedule, approval, completion time and summary.
- **Preview** — Estimated volume, channel destinations, proposed identity effects and conflicts requiring resolution.
- **Source person and conversation mapping** — Links source authors and participants to accounts, channels, subscriptions and direct-message conversations in the destination.
- **Imported message and attachment** — Ordinary Zulip content with original sender and sent time, and a Zulip-hosted copy of each successfully transferred file.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In the first 60 days after launch, reduce weekly import-into-existing support ticket volume by 70% against the prelaunch weekly baseline.
- **SC-002** — For one-million-message exports, median elapsed time from execution start to completion is under four hours.
- **SC-003** — At least 20 distinct Cloud organizations complete an import in the first 30 days after general availability.
- **SC-004** — Fewer than 5% of approved runs that reach an execution outcome end in failure. Cancelled imports are excluded.
- **SC-005** — In representative acceptance runs for all three sources, a member can find imported channel messages and DMs in the same conversations as current messages, with their original sender and sent time and zero delivery notifications.
- **SC-006** — A majority of valid previews in representative launch workloads become available within two minutes.

## Assumptions

- One-time History Import covers Slack, Mattermost and Teams. Ongoing sync, a conversion-only dry run, completed-run rollback, Rocket.Chat merge, Slack apps, workflows and Huddles recordings, and Mattermost plugin data are outside v1. Existing new-organization imports retain their current behavior.
- Existing custom emoji takes precedence on a name collision. Organization-wide announcements are manual.
- Owners can review and manage all imports in their organization. Other eligible managers can view the organization list and sanitized status summaries and can modify only their own imports. Full previews and detailed failure reports are restricted to owners and the eligible creator. Revoked access takes effect immediately.
- Source identity matching uses trustworthy real email where available. Unresolved identities use deactivated historical accounts when necessary to preserve attribution. Source status can deactivate a matched account, subject to Zulip's last-active-owner protection. A conflict with that protection blocks submission or execution and is shown to owners.
- Preserving existing access and source confidentiality takes precedence over automatic name merging. A conflict includes exposing source private history to a wider audience or granting access to existing private history through a new subscription. Excluding a channel leaves other channels, DMs and workspace-level person mapping in scope.
- Deployment-authorized storage and service-specific credential boundaries apply to previews, archive streams and attachments, including redirects. Private storage requires authorized reachability. Preview and execution reports redact secrets, including signed link parameters.
- A replacement link identifies the same export. If it cannot be verified as equivalent, the manager prepares a new submission. Imports that cannot continue after partial writes report committed progress. Resuming an interrupted run is distinct from importing the same export again.
- Time-to-completion excludes approval and scheduling time. The support baseline is the 60 days before general availability, normalized to weekly volume.
