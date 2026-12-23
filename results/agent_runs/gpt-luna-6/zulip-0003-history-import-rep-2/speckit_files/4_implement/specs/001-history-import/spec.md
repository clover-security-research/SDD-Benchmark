# Feature Specification: History Import into an Existing Organization

**Feature Branch**: `not created (no branch hook configured)`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Import Slack, Mattermost, or Microsoft Teams history into an existing Zulip organization, preserving conversations, people, channels, and files.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Prepare and submit a history import (Priority: P1)

An organization owner or authorized import manager starts an import into the organization people already use. They choose Slack, Mattermost, or Microsoft Teams, provide the source access details when required, and upload an archive or link to one. After reviewing the preview, they can exclude channels and choose when the import should run. If an owner starts it, it can proceed directly; otherwise an owner approves it first.

**Why this priority**: An import that can be safely prepared and submitted into the existing organization is the essential path that addresses the migration problem.

**Independent Test**: An authorized user can set up an import, review its preview, exclude a channel, and submit it; an owner can approve an import submitted by another user.

**Acceptance Scenarios**:

1. **Given** an organization with history imports enabled and a user with import permission, **When** they provide a supported source and archive, **Then** the organization creates an import and prepares a preview without creating another organization.
2. **Given** an import preview, **When** the import manager reviews it, **Then** it shows channels that will be created or merged, people that will match or be created, estimated message and file counts, and the date range.
3. **Given** an import preview, **When** the import manager excludes one or more channels and submits the import, **Then** those channels and their content are excluded from the import.
4. **Given** an import submitted by a non-owner, **When** it is submitted, **Then** every organization owner receives an approval request with the preview summary and can approve or decline it.
5. **Given** an import submitted by an owner, **When** the owner submits it, **Then** it does not wait for a second owner's approval.

---

### User Story 2 - Find legacy conversations in the existing organization (Priority: P1)

Organization members find imported messages in the channels and direct-message conversations they already use. History appears under its original authors and timestamps, and imported files remain accessible from Zulip after the source service is shut down.

**Why this priority**: Preserving useful and attributable history is the main value of migration; history must coexist naturally with the organization's existing conversations.

**Independent Test**: Complete an import containing existing and new channels, existing and new people, threaded messages, direct messages, and attachments; verify that each is available in the intended place with its source author and time.

**Acceptance Scenarios**:

1. **Given** a source channel whose name matches an existing Zulip channel without regard to case, **When** the import runs, **Then** its messages are added to that channel and its existing settings remain unchanged.
2. **Given** a source channel without a matching Zulip channel, **When** the import runs, **Then** a channel is created with the source name, description, and privacy, and its source members are subscribed.
3. **Given** a source direct-message conversation, **When** the import runs, **Then** its messages appear in the Zulip direct-message conversation for the same people, including an existing conversation when one is already present.
4. **Given** imported messages with threads or replies, **When** the import runs, **Then** threaded conversations become topics, and messages outside a thread appear in the source-specific imported-history topic.
5. **Given** an imported message, **When** a member views it, **Then** it is attributed to the mapped source author and displays its original timestamp, without an import badge, notification, unread badge, mention entry, or edit-history entry.
6. **Given** an attached file that can be retrieved, **When** the import completes, **Then** the message links to a Zulip copy of the file.
7. **Given** an attached file that remains unavailable after retries, **When** the import completes, **Then** the message retains its source link and the completion summary identifies the file as unavailable.
8. **Given** a source person whose email matches an existing Zulip account, **When** the import runs, **Then** the messages use that account and its existing profile details remain unchanged; a person's mapped role never lowers an existing higher role.
9. **Given** a source person with no matching account, **When** the import runs, **Then** Zulip creates an account using the source identity and role information without sending an invitation email or assigning a password.
10. **Given** a source person deactivated or deleted at the source, **When** the import runs, **Then** their resulting account remains deactivated.

---

### User Story 3 - Keep import authority and progress visible (Priority: P2)

Owners control who may import history and retain approval and cancellation authority. Import managers can monitor setup, approval, scheduled runs, progress, and results from the organization's import history page.

**Why this priority**: Imports affect an organization's membership and history, so owners need control and import managers need clear status to coordinate a long-running migration.

**Independent Test**: Verify permission boundaries, approval and cancellation behavior, scheduled execution, progress updates, and completion notices using imports started by both owners and other import managers.

**Acceptance Scenarios**:

1. **Given** an owner, **When** they configure who can import history, **Then** they can select an organization group, with Administrators selected by default.
2. **Given** an approved import with a scheduled start time, **When** that time arrives, **Then** it starts without further action by the import manager.
3. **Given** an approved import that has not started, **When** its owner or import manager changes its scheduled time or refreshes its archive link, **Then** the updated schedule or link is used; when an owner cancels it, the import does not run.
4. **Given** an import manager's own import awaiting approval, **When** they cancel it, **Then** the import does not run.
5. **Given** an import in progress, **When** the manager views its status, **Then** they can see its current phase and progress counts.
6. **Given** a completed or failed import, **When** processing ends, **Then** the import manager and all owners receive a summary of created and matched channels and accounts, imported messages and files, and files that could not be retrieved.
7. **Given** a member without owner or import-manager permission, **When** they try to access or manage imports, **Then** they cannot see or change import details.

---

### Edge Cases

- A pre-signed archive link expires before approval or its scheduled start; the import manager can replace it with a fresh link for the same archive while preserving the preview, approval, and schedule.
- An archive exceeds the configured upload size limit; the import manager can use an HTTPS archive link instead.
- A source person has no matching Zulip account; the import creates an account without a password or invitation email, using the source identity details and organization sign-in methods.
- A source person matches a Zulip account by case-insensitive real email; the import preserves that account's Zulip name, avatar, time zone, and settings.
- A source person is deactivated or deleted, or their matching Zulip account is already deactivated; the account remains deactivated after import.
- A matching Zulip account already has a higher role than the source role; the person's Zulip role does not decrease.
- A source channel has no members, or a former source member is no longer in that channel; the import does not subscribe former members solely because they once belonged to it.
- A message's file is hosted outside the source provider's domain, or the host cannot be reached; supported file retrieval is attempted, and failures are reported without failing the entire import.
- A source custom emoji conflicts with an emoji already in the organization; the existing Zulip emoji is kept.
- An owner declines an import; it does not run.
- An import fails or is cancelled; its status and any available outcome are visible to authorized users.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The feature MUST allow an organization owner or a member of the configured history-import permission group to create an import into their current organization.
- **FR-002**: The feature MUST support one-time imports from Slack, Mattermost, and Microsoft Teams. It MUST NOT create a new organization as part of a history import.
- **FR-003**: The feature MUST accept an archive upload subject to the server's configured import size limit, or an HTTPS link to the archive without applying that upload limit.
- **FR-004**: For a linked archive, the feature MUST let the manager prepare a preview and later run the import without requiring the archive to be copied into Zulip storage during setup.
- **FR-005**: The feature MUST request the source credentials needed for Slack and Microsoft Teams and MUST protect those credentials and remove them after the import run.
- **FR-006**: The feature MUST let an import manager replace an archive link before a run starts without invalidating the preview, approval, or scheduled start.
- **FR-007**: The feature MUST prepare and display a preview with channel creation and merge counts, the channels that will merge, matched and new account counts, estimated messages and files, and the date range.
- **FR-008**: The feature MUST let an import manager exclude individual source channels before submission and MUST omit excluded channels and their content from the run.
- **FR-009**: The feature MUST require an owner to approve or decline an import submitted by a non-owner and MUST allow an owner-submitted import to proceed without a separate approval.
- **FR-010**: The feature MUST allow an import manager to select an immediate start after approval or a scheduled start time. An approved import MUST start at its scheduled time without further action.
- **FR-011**: Before an import starts, owners MUST be able to change its scheduled time, update its archive link, and cancel it. An import manager MUST be able to change the schedule or archive link for their own import until it starts, and cancel their own import before approval.
- **FR-012**: The organization MUST have a configurable group permission for starting and managing history imports, editable by owners and defaulting to Administrators.
- **FR-013**: The feature MUST provide an organization settings page where authorized users can see past and in-progress imports, their statuses, who started them, who approved them, and their scheduled times.
- **FR-014**: The feature MUST match source people to existing organization accounts by case-insensitive comparison with the account's real email address.
- **FR-015**: The feature MUST create accounts for unmatched source people without passwords or invitation emails, using the organization's existing sign-in methods.
- **FR-016**: For new accounts, the feature MUST carry over the source person's display name, avatar, time zone, active/deactivated status, and mapped role when those values are available.
- **FR-017**: For matched accounts, the feature MUST preserve the Zulip name, avatar, time zone, and settings; keep the higher of the existing and mapped roles; and ensure a deactivated Zulip account remains deactivated.
- **FR-018**: The feature MUST map source roles to Zulip roles as follows:
  - Slack Primary Owner, Workspace Owner, and Organization Owner → Organization owner; Workspace Admin and Organization Admin → Administrator; Member → Member; multi-channel and single-channel guest → Guest.
  - Mattermost `system_admin` → Administrator; `team_admin` → Moderator; `system_user` → Member; `system_guest` → Guest.
  - Microsoft Teams owner → Administrator; member → Member; guest → Guest.
- **FR-019**: The feature MUST merge source channels into existing channels with the same name ignoring case. A merge MUST preserve the existing Zulip channel's settings. A new channel MUST retain the source name, description, and privacy.
- **FR-020**: The feature MUST subscribe current source channel members to the corresponding Zulip channel and MUST NOT subscribe people solely because they previously belonged to the source channel.
- **FR-021**: The feature MUST import source direct and group direct messages into the Zulip conversation involving the same people, joining an existing conversation when available.
- **FR-022**: Imported messages MUST retain their source author mapping and original sent time, and MUST be ordered by that time. Threaded messages MUST retain their thread grouping as topics, and messages outside a thread MUST be grouped in a topic identifying their source.
- **FR-023**: Imported messages MUST NOT send email or push notifications, create unread badges, appear in Mentions, or create edit-history entries. They MUST display like other messages without an import-specific label.
- **FR-024**: The feature MUST carry over reactions, custom emoji, and pinned or starred state where supported by the source import. When a source custom emoji conflicts with an existing Zulip emoji, the existing emoji MUST take precedence.
- **FR-025**: The feature MUST retrieve files attached to imported messages from the locations referenced by the source data, including customer-hosted file locations, and store successful downloads as Zulip uploads linked from the imported messages.
- **FR-026**: Slack file retrieval MUST use the Slack credential provided for the import, and Microsoft Teams file retrieval MUST use the supplied Microsoft credentials.
- **FR-027**: A file that cannot be retrieved after retries MUST NOT fail the entire import. The source link MUST remain on the message, and the file MUST be listed in the completion summary.
- **FR-028**: The feature MUST show progress by import phase, including archive processing, conversion, file retrieval, and writing, with progress counts.
- **FR-029**: On completion, the feature MUST notify the import manager and all owners with the summary of created and merged channels, created and matched accounts, imported messages and files, and files that could not be retrieved.
- **FR-030**: The feature MUST support an organization-wide announcement about imported history only when explicitly initiated by an authorized user; it MUST NOT send one automatically.
- **FR-031**: The feature MUST be controlled by a server-level setting. It is enabled by default on Zulip Cloud and disabled by default on self-hosted servers until the stated 13.1 availability, where an administrator can opt in.
- **FR-032**: The feature MUST NOT provide ongoing synchronization, import Slack apps, workflows, Huddles recordings, or Mattermost plugin data, support Rocket.Chat history merging, or provide rollback of a completed import in this release.
- **FR-033**: Help content MUST include an article titled “Import history into an existing organization.” The existing source-specific import articles MUST direct readers with an existing organization to this feature where applicable.

### Key Entities *(include if feature involves data)*

- **History import**: A one-time transfer request associated with an organization, source service, archive, creator, optional approver, schedule, status, exclusions, preview, and outcome summary.
- **Source archive**: An uploaded export or HTTPS link, along with source access details required to interpret or retrieve its contents.
- **Import preview**: A review of source channels, account matches, estimated volume, date range, and proposed channel merges before submission.
- **Person mapping**: The relationship between a source person and a new or existing Zulip account, including email match, account status, and role.
- **Channel mapping**: The relationship between a source channel and an existing or newly created Zulip channel, including exclusions and source membership.
- **Imported conversation content**: Messages, threads, direct-message conversations, reactions, emoji, pinned or starred state, and attached files brought into the organization.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 70% of support requests asking to import history into an existing organization are avoided within 60 days of launch.
- **SC-002**: For an import containing 1 million messages, the median time from starting the import to completion is under 4 hours.
- **SC-003**: At least 20 Zulip Cloud organizations complete an import within the first 30 days after general availability.
- **SC-004**: Fewer than 5% of imports fail after owner approval.
- **SC-005**: In a review of completed imports, organization members can locate imported messages in the expected channels or direct-message conversations and identify their original author and time in at least 95% of sampled cases.
- **SC-006**: In a review of completed imports, at least 95% of sampled files that remain accessible from the source are available through their imported Zulip messages.

## Assumptions

- An import is a one-time transfer; keeping the source and Zulip synchronized is outside this release.
- The supported source services for this release are Slack, Mattermost, and Microsoft Teams. Rocket.Chat continues to use its existing new-organization import path and is not included in history merging.
- An owner announcement about imported history is optional and must be initiated by an authorized user; completion notices go only to the import manager and owners.
- Existing organization custom emoji take precedence over same-name emoji from the source.
- A dry-run conversion and rollback of completed imports are deferred beyond this release.
- Supported import data excludes Slack apps, workflows, Huddles recordings, and Mattermost plugin data.
- The rollout and default availability follow the stated targets: Cloud feature-flag rollout and general availability on 2027-03-16, and self-hosted availability with Zulip Server 13.0 while remaining opt-in until 13.1.
- Archive links remain valid and accessible when preview or import processing needs them; an import manager is responsible for refreshing an expired link before the run.
- New accounts use the organization's established authentication methods; account creation does not send invitation emails.
