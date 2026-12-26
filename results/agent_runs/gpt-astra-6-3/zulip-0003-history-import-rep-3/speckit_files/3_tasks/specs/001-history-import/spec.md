# Feature Specification: History Import into an existing Zulip organization

**Feature Branch**: Detached checkout, feature directory `001-history-import`  
**Created**: 2026-12-26  
**Status**: Draft  
**Input**: Approved History Import PRD dated 2026-12-04, targeting Zulip Cloud on 2027-03-16 and Zulip Server 13.0.

Teams that used two chat systems during a pilot can bring their earlier conversations into the organization they already use, without downtime, deletion, or a support request.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Preview and import a workspace (Priority: P1)

An owner wants to see which channels will merge and leave selected channels behind.

**Why this priority**: A mistaken merge can affect years of conversations and cannot be undone as a unit.

**Independent Test**: Import a small export from each supported source into an active organization with one matching channel, one new channel and one exclusion.

**Acceptance Scenarios**:

1. **Given** an eligible owner and a valid upload, **when** the preview arrives, **then** the owner can review matches, counts and dates before any organization data changes.
2. **Given** an excluded channel, **when** the owner submits for immediate start, **then** no second approval is needed and only included channels, their content and applicable subscriptions are imported. Members can continue chatting throughout.

### User Story 2 - Delegate a scheduled migration (Priority: P1)

A migration manager prepares a large linked export and an owner reviews it from a phone.

**Why this priority**: Delegation requires meaningful owner control even when nobody is online at start time.

**Independent Test**: Use a delegated member, two owners and an unrelated member to exercise separate approved, declined and cancelled requests.

**Acceptance Scenarios**:

1. **Given** a manager submission, **when** either owner opens the bot message in a mobile browser, **then** they see the submitted preview and can approve or decline. The manager and unrelated member cannot decide.
2. **Given** approval, **when** the manager renews the same archive link and moves the start time, **then** approval and preview survive and the run starts automatically at the revised time.
3. **Given** a declined or cancelled request, **when** the scheduled time passes, **then** nothing is imported and an old approval link cannot restart it.

### User Story 3 - Find conversations across the move (Priority: P1)

A member wants to search one continuous history and open files after the old workspace closes.

**Why this priority**: Historical records are useful only if attribution, access and chronology survive.

**Independent Test**: Compare a known export with overlapping conversations, guests, former members and deactivated accounts against the resulting organization.

**Acceptance Scenarios**:

1. **Given** mixed-case email and channel matches, **when** import completes, **then** the existing identities and channel settings remain, current source members gain subscriptions, and offboarded Zulip users still cannot sign in.
2. **Given** messages dated before and between live messages, **when** participants search or browse topics and direct conversations, **then** they find a single chronological history without new alerts. Nonparticipants cannot read direct messages.
3. **Given** one available and one unavailable attachment, **when** the source closes, **then** the copied file opens for authorized readers and the other message retains its original link with a reported failure.

### User Story 4 - Reconcile the results (Priority: P2)

The manager follows the run and decides whether to announce completion.

**Why this priority**: Teams need to identify missing files before retiring the source.

**Independent Test**: Follow an interrupted run through recovery and compare its summary to known input totals.

**Acceptance Scenarios**:

1. **Given** an interruption after some messages are saved, **when** work resumes, **then** progress advances without duplicate records or inflated totals.
2. **Given** completion, **when** the manager and owners compare their reports, **then** counts and missing files agree and other members receive no automatic announcement.

### Edge Cases

- Reject oversized uploads, unreadable exports, missing required credentials and links that cannot support a partial preview with actionable explanations before submission.
- If a link expires before start, allow renewal. If the archive cannot be verified at start, report failure before merging. A different archive requires fresh review.
- If approval arrives after the scheduled time, start at the next available opportunity. Concurrent decisions produce one outcome and at most one run.
- Block ambiguous identities or channel destinations for correction before merging. Never guess a direct-message participant. Flag privacy differences and proposed access changes for owner review.
- If a source deactivation would remove the last active owner, block the merge and explain how to retain an active owner.

## Requirements *(mandatory)*

### Functional Requirements

#### Setup and preview

- **FR-01** Owners and authorized managers must be able to start Slack imports with a Slack bot token, Microsoft Teams imports with Microsoft Graph credentials and Mattermost bulk imports without credentials.
- **FR-02** Accept exactly one upload within the server's web import size limit or one HTTPS direct-download link. Links have no upload cap and must support customer storage, including signed links.
- **FR-03** For links, read only the archive directory and necessary metadata during preview, retain no full setup copy and stream the archive anew at run time.
- **FR-04** Allow renewal of a link for the same archive before running without losing preview, approval, exclusions or schedule. Reject substitutions.
- **FR-05** Prepare the preview in the background and notify the initiating manager when ready.
- **FR-06** Show new channel count, every source-to-existing channel pairing, matched and new account counts, estimated message count based on dated message file sizes where available, file count and date range. Distinguish estimates from actual totals.
- **FR-07** Allow individual channel exclusions only before submission. Reflect them in the reviewed scope and skip their messages, memberships and exclusive files entirely.

#### Approval and scheduling

- **FR-08** On non-owner submission, Notification Bot must privately send every owner the preview summary and a link to review and explicitly approve or decline. Owner submissions count as approved. Opening a link alone never decides.
- **FR-09** Offer start as soon as approved or a scheduled time with visible time zone. Never start before both approval and the chosen time.
- **FR-10** Start automatically when eligible and capacity permits. Allow rescheduling and link renewal until running. Owners can cancel until running, initiating managers only before approval. Decline and cancellation are final.

#### People

- **FR-11** Match every exported person within the destination organization by real email ignoring case, even when displayed email is hidden. Create one account per unmatched identity. Active source users are active unless already deactivated in Zulip. Deleted or deactivated source users become inactive, including matches.
- **FR-12** Create accounts with source name, avatar and time zone, no password and no invitation email. Support existing organization sign-in methods including single sign-on or password reset where enabled. Offer the manager an optional “Welcome to your history” announcement after completion.
- **FR-13** Assign new accounts the role below. For matches and multiple applicable roles use the highest rank, ordered owner, administrator, moderator, member, guest. Role changes must never reactivate an account.

| Source role | Zulip role |
|---|---|
| Slack Primary Owner, Workspace Owner or Grid Org Owner | Organization owner |
| Slack Workspace Admin or Grid Org Admin | Administrator |
| Slack Member | Member |
| Slack single-channel or multi-channel guest | Guest |
| Mattermost system_admin | Administrator |
| Mattermost team_admin | Moderator |
| Mattermost system_user | Member |
| Mattermost system_guest | Guest |
| Teams owner | Administrator |
| Teams member | Member |
| Teams guest | Guest |

- **FR-14** Preserve matched Zulip names, avatars, time zones and personal settings.

#### Conversations

- **FR-15** Import every included source channel into the current organization. Preserve existing conversations, groups, integrations and unrelated configuration.
- **FR-16** Match channel names ignoring case. Preserve matched privacy, history visibility, permissions, folder and description. Create unmatched channels with source name, description and privacy.
- **FR-17** Subscribe current source members to the destination, including merged private channels. Do not add former members or remove existing subscriptions. Destination visibility rules apply to the combined history.
- **FR-18** Use existing thread-to-topic conventions for Slack threads and Mattermost reply chains. Place unthreaded channel messages in `imported from <source>` using the source name.
- **FR-19** Combine individual and group direct messages with conversations having exactly the same mapped participants. Keep distinct participant sets separate.
- **FR-20** Preserve mapped sender and original sent time. Interleave messages by sent time in conversation views, search and recent conversations. Display them like ordinary messages without an import badge.
- **FR-21** Imported messages must generate no email, push, unread badges, Mentions entries or edit history. Preserve existing unread state.
- **FR-22** Carry over reactions, used custom emoji and pinned or starred state wherever the source import already supports them.

#### Files and reporting

- **FR-23** During the run, copy attachments into Zulip under the mapped sender's ownership. Link messages to durable copies with the conversation's access restrictions.
- **FR-24** Authenticate Slack private downloads with the bot token and Teams downloads with Graph credentials only at authorized destinations. Never disclose credentials to unrelated file hosts.
- **FR-25** Attempt referenced attachments across providers and customer domains, including authorized private storage reachable from the installation. Support external Slack file stores for this feature only.
- **FR-26** Allow 120 seconds per file attempt and three retries with increasing delays. On exhaustion retain the original link, list the failure and continue.
- **FR-27** Show phase and counts for archive download, conversion, file downloads and writing. Report failures with reasons and preserve completed work for duplicate-free recovery.
- **FR-28** On completion send the initiator and every owner a Notification Bot direct message with created and merged channels, created and matched accounts, imported message and file counts and a list of unsuccessful files.

#### Access, operations and launch

- **FR-29** Only owners may set **Who can import history** under Organization permissions to any group, initially Administrators. Owners always qualify. Restrict Organization settings → Import history and equivalent programmatic actions to current authorized users in that organization. Managers can inspect all its imports but submit or modify only their own. Owners can manage any, subject to the same state limits. Only owners decide approval.
- **FR-30** Follow Export organization’s table layout with Start import, initiator, approver, schedule and status for current and past imports. Distinguish setup, previewing, ready for submission, awaiting approval, approved, running, completed, failed, cancelled and declined. Use standard banners for preview, decision and completion.
- **FR-31** Record creation, submission, approval or decline, start, completion, failure and cancellation with import identity, actor where applicable, time and available counts. Track phase durations, conversion warnings, failed file locations and response status where available. Protect stored credentials with encryption, delete them at terminal outcomes and omit secrets and signed access parameters from reports and logs.
- **FR-32** Report weekly starts and completions, durations, message totals and failure reasons. Limit simultaneous runs to two per server and simultaneous file transfers to eight per import. Queue excess eligible runs.
- **FR-33** Enable selected Cloud partners on 2027-02-01 and Cloud by default on 2027-03-16. Provide server opt-in in 13.0, off by default until 13.1. Disabled installations must prevent new imports through all entry points.
- **FR-34** Publish **Import history into an existing organization** and link it from all four source import articles in place of deletion advice. Make Rocket.Chat’s new-organization-only restriction explicit.

### Key Entities

- **History import** belongs to one organization and records initiator, source, archive reference, temporary credentials, exclusions, preview, status, decision maker and time, schedule, completion time and outcome.
- **Preview and decision** describe the proposed scope an owner reviews. A completion summary records actual results and exceptions separately.
- **Person and channel matches** associate source identities with destination accounts and channels, determining attribution, access and role changes.
- **Conversation history** consists of ordinary messages, topics, participants, reactions and attachments subject to Zulip visibility rules.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** Within 60 days of Cloud launch, deflect at least 70% of existing-organization import support requests relative to the prelaunch rate.
- **SC-02** Median elapsed time from run start to completion for one million messages is under four hours. Median setup-to-preview time is under two minutes.
- **SC-03** At least 20 distinct Cloud organizations complete an import in the first 30 days.
- **SC-04** Fewer than 5% of approved runs that start end in failure. Individual missing files count separately.
- **SC-05** In acceptance trials for each source, members can find a known earlier thread and direct conversation alongside live history and open a copied attachment after source shutdown. No trial reactivates an offboarded account or generates historical message alerts.
- **SC-06** Demonstrate a linked 118 GB export with 2,300 people, 3.1 million messages and 410,000 files while members continue sending and reading messages.

## Assumptions

- Offboarding takes precedence over source activity. The last-owner safeguard, ambiguous-match checks and privacy warnings protect existing organizations. Review includes proposed promotions, deactivations and private-channel access changes. Material changes to reviewed effects require renewed preview and approval. Renewing an unchanged archive or rescheduling alone does not.
- Approval depends on who initiated the request, even if an owner submits on their behalf. The first valid owner decision stands. Ready for submission is the setup stage with a finished preview.
- Exclusions affect channel content only. All exported people and independent direct conversations remain in scope. Existing Zulip emoji win name conflicts. Teams threads follow existing Teams import conventions.
- Customers supply readable exports, valid credentials, links supporting partial reads and access to authorized file stores. Private storage requires operator-authorized connectivity. Unreachable attachments follow FR-26.
- Compare ticket volume per day over the first 60 days with the preceding 60 days. Exclude approval and scheduled waiting time from run duration.
- Each workspace is a separate one-time import. No ongoing sync, conversion-only dry run, automatic organization-wide announcement, completed-run rollback, Rocket.Chat merge, Slack apps, workflows, Huddles recordings or Mattermost plugin data. Existing new-organization imports and moderation tools remain unchanged.
