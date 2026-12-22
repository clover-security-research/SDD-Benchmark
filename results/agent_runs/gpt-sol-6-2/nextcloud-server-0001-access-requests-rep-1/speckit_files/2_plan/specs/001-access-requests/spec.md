# Feature Specification: Access Requests for Files and Folders

**Feature Branch**: Detached checkout

**Created**: 2026-12-08

**Status**: Draft

**Input**: PRD v0.6, Access Requests for Files and Folders

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request and decide on access from a file link (Priority: P1)

A colleague follows an existing Files link and asks for access. An authorized sharer answers from the Files sidebar, a notification, or an email on their phone.

**Why this priority**: This replaces the most common manual access request with a single flow.

**Independent Test**: Send a local user a link to an eligible unshared item and approve the resulting request.

**Acceptance Scenarios**:

1. **Given** an eligible item and a signed-in user without access, **when** they open its existing Files link and submit a level and optional message, **then** they see a pending request and current deciders receive email and in-app notifications.
2. **Given** a pending Edit request, **when** a current decider chooses View from a notification, **then** exactly one View share appears in the owner’s Sharing tab, the requester is notified, and the other notifications are dismissed.
3. **Given** a decider with a valid email decision link, **when** they explicitly confirm the selected action on their phone, **then** the decision is recorded under their identity without requiring sign-in. Opening the link alone leaves the request pending.

### User Story 2 - Upgrade an existing share (Priority: P2)

A viewer asks for editing permissions from their own share entry.

**Why this priority**: A viewer can request the permissions they need without starting another sharing conversation.

**Independent Test**: Use a directly shared read-only file, request Edit, and approve it.

**Acceptance Scenarios**:

1. **Given** a viewer with an individual share, **when** a decider approves an Edit request, **then** the original share gains read and update permissions and retains its identity.
2. **Given** a requester whose access comes solely from a team share, **when** their higher level is approved, **then** any permitted grant applies only to the requester and teammates retain their existing permissions.

### User Story 3 - Request and follow access from outside the instance (Priority: P2)

A visitor chooses email or federated access, verifies control of that identity, and follows the request without a local account.

**Why this priority**: External collaborators need a way to ask and receive access using their existing identity.

**Independent Test**: Submit separate requests with a controlled external mailbox and a controlled federated identity, verify each, and approve one while withdrawing the other from its status page.

**Acceptance Scenarios**:

1. **Given** a visitor arriving via an eligible Files link, **when** they open the request form and verify their identity, **then** they can submit a request and receive a private status link.
2. **Given** a verified federated requester, **when** a decider approves, **then** the requester receives an ordinary federated share and a decision notice.
3. **Given** a valid requester status link for a pending request, **when** the requester withdraws, **then** the status shows Withdrawn and decider actions can no longer change it.

### User Story 4 - Approve routine View requests automatically (Priority: P3)

A folder decider defines a rule for a known group or email domain so eligible people can get View access immediately.

**Why this priority**: Repeat requests from known collaborators consume decider time.

**Independent Test**: Configure a folder rule and compare matching View, nonmatching View, and matching Edit requests on a descendant file.

**Acceptance Scenarios**:

1. **Given** an active rule for a verified email domain, **when** a verified visitor at that exact domain requests View of a descendant item, **then** the permitted email share opens in the same tab, its link is emailed, and Activity credits the rule creator.
2. **Given** a matching rule, **when** the requester asks for Edit or Edit & share, **then** the request goes to human deciders.
3. **Given** a folder rule, **when** a current folder decider removes it, **then** it disappears from the Rules section and stops applying to new requests.

### Edge Cases

- Unknown, deleted, trashed, and otherwise undisclosable items use the same neutral entry screen. A person authorized to know of removal can see “This item no longer exists.” For group folders and external storage, users authorized to know the storage context see “Ask the folder administrator.”
- If a preview is unavailable for an authorized card, show the type icon. Card disclosure permissions apply equally to previews.
- Concurrent submissions for the same verified requester and item leave one pending request. Replacement dismisses the earlier notifications and invalidates its actions.
- Simultaneous approvals, withdrawal, or expiry produce one terminal outcome. A retried approval produces at most one share. If sharing fails, the request stays pending unless it independently expires or is withdrawn.
- A decider who loses eligibility cannot answer. Still-authorized deciders who open an already answered request see its outcome and decision attribution.
- If an upgrade target disappears or the requester’s current permissions already meet the approved level, explain the changed access state. A lower approval cannot remove existing rights.
- When remote profile details are unavailable, show the supplied name and a generic avatar. Requests requiring identity verification remain unsubmitted until verification succeeds.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Existing numeric Files links MUST remain request entry points without migration. Signed-in users without access receive the request entry screen. When sign-in was prompted by that link, the login page MUST offer the public request entry when enabled.
- **FR-002** — Request cards MUST show the item name, type icon, owner display name and avatar, containing folder path, size, modification date, and 256 px thumbnail only where the viewer is authorized to see each detail. The neutral entry screen MUST accept a blind submission without revealing whether a specific item exists. Only eligible items proceed to decider review. Public pages and previews MUST enforce the same disclosure rules.
- **FR-003** — Requests MUST offer View (read), Edit (read and update for files, plus create and delete for folders), and Edit & share (Edit plus Share), subject to applicable sharing policy. The optional message MUST accept up to 1,000 characters.
- **FR-004** — The public form MUST accept a name and either an email address or a Federated Cloud ID. The system MUST verify control of the chosen identity before creating a request, notifying deciders, or granting access. Verified remote display names and avatars MAY enrich the requester card through permitted federation connections. Verification, messaging, and the public form MUST avoid disclosing item existence before authorization.
- **FR-005** — The system MUST maintain at most one pending request per item and verified identity. Resubmission replaces the prior pending request. Pending requests MUST expire after the configured time and notify the requester. Withdrawal and expiry MUST dismiss outstanding decider notifications.
- **FR-006** — A local user with access MUST be able to request a higher level from their own share entry. Approval MUST raise the existing individual share when permitted, preserve unrelated rights, and limit any new grant for inherited access to the individual requester.
- **FR-007** — The system MUST notify the owner and all users with effective Share permission, including through direct, group, and team shares. During an active owner out-of-office period, the last identifiable modifier MAY receive an actionable notification only if already eligible to decide. Eligibility MUST be checked again before any decision or share change.
- **FR-008** — Deciders MUST see the requester’s name, avatar or fallback, message, requested level, and item details they may access. Notifications and email MUST offer approval at the requested level, View approval for requests above View, and decline. The Files sidebar MUST list pending requests and offer all allowed levels up to the requested level, defaulting to that level. Deciders MUST be able to include an optional decline note.
- **FR-009** — Email decisions MUST work without signing in and require explicit confirmation. Decision links MUST be scoped to the intended decider, request, and exact permitted action, expire by the request deadline, and provide no requester authority. Status and withdrawal links MUST convey only requester authority. Viewing a link alone MUST never change request state.
- **FR-010** — Approval MUST create or upgrade an ordinary owner-visible, revocable user, email, or federated share as appropriate. The grant MUST comply with both the acting decider’s authority and instance sharing policy, including recipient restrictions, expiry, and password requirements. The first successful terminal action wins and the requester MUST receive the outcome through local notification or external email or federation as applicable.
- **FR-011** — A current folder decider MUST be able to add a View-only rule for a local group they belong to or a verified external email domain. Rules MUST apply to the folder and its eligible descendants. Current folder deciders MUST be able to list and remove rules in the sidebar. Rule approvals MUST satisfy current sharing policy and the rule creator’s current authority over the target item.
- **FR-012** — An eligible matching View request MUST be approved immediately. For verified email requesters, the same tab MUST open the resulting share and an email MUST carry its link. When policy requires additional access steps, the ordinary share experience MUST enforce them.
- **FR-013** — Confirmations MUST provide a private status link through the requester’s available verified channel. The status page MUST work without local sign-in, show Pending, Approved, Declined, Expired, or Withdrawn, and show the requested level and the requester name, avatar, and message as seen by deciders. It MUST show notified decider names only where disclosure is authorized. A requester MUST be able to withdraw while pending.
- **FR-014** — Instance administrators MUST have a master switch enabled by default, an auto-approval switch enabled by default, external email and federation switches defaulting to their corresponding sharing settings and subject to them, and expiry from 1 to 90 days defaulting to 30. The public form MUST enforce a 20-submission-per-hour limit per IP.
- **FR-015** — Owner and eligible decider Activity streams MUST record request creation, approval, automatic approval, decline, withdrawal, expiry, and rule changes as applicable. Approval records MUST include the actor and level, or the rule and its creator. Admin audit records MUST additionally include the requester type and identifier, item ID and path, requested and approved levels, and resulting share identifier where applicable.
- **FR-016** — Opt-in telemetry MUST measure request counts by requester type, median time to decision, the proportion decided by email, the proportion auto-approved, and the proportion of Files link opens ending in the not-found state, without including request content or personal identifiers.
- **FR-017** — Requests MUST cover eligible files and folders in the owner’s storage. Group folders, external storage, non-file resources, approval chains, and a separate inbox are outside this release. Ordinary shares and public links continue to follow existing sharing behavior.

### Key Entities *(include if feature involves data)*

- **Request** — The item and owner, verified requester identity and profile, requested level, message, notified recipients, lifecycle state, and creation and resolution dates.
- **Decision** — Terminal outcome, acting decider or matched rule, approved level or optional decline note, and resulting share where applicable.
- **Auto-approval rule** — A folder and its descendants, creator, and eligible local group or verified email domain.
- **Share** — An ordinary permission grant created or upgraded on approval, visible and revocable through normal sharing controls.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least 90% of participants with a verified identity complete an eligible request from the Files link in under 30 seconds on their first attempt in a usability session.
- **SC-002** — At least 90% of deciders in mobile usability testing complete an email decision without signing in or opening the sharing sidebar.
- **SC-003** — Across acceptance tests for the three requester types, all successful approvals produce exactly one correct, revocable grant, and all concurrent decision trials produce exactly one terminal outcome.
- **SC-004** — All eligible matching View requests in acceptance testing open or provide access during the submission flow and carry auto-approval attribution in Activity.
- **SC-005** — On opted-in deployments with requests enabled, reduce Files link opens ending at the not-found state from the PRD baseline of approximately 7% to below 2% in the first full month after general availability.

## Assumptions

- Nextcloud 36 is the target. The PRD’s planned design-partner beta starts 14 January 2027, feature freeze is 18 February 2027, and general availability is planned for 36.0.0.
- The presence of a numeric Files link does not establish permission to see item details. Items remain private by default before approval. The rich card is available where an existing authorization permits it, and a blind request is the default for users who lack that authorization.
- Public submissions use a single form followed by identity verification. Verified domain membership means control of a mailbox at the exact configured domain. Subdomains require their own rule. Local group membership is checked at submission. Remote profiles use existing permitted federation connections, and private VPN deployments depend on explicit administrator authorization for trusted destinations.
- Email actions require a confirmation gesture and use grants independent from requester status access. Audit attribution follows the identity bound to the decision grant. The out-of-office modifier gains no additional sharing authority.
- Local users without a verified email address use an in-app confirmation and status entry. Federated requesters use their verified federation channel when verified email is unavailable. Unavailable profile enrichment does not prevent a verified request.
- For inherited access, an individual upgrade share is allowed only under ordinary sharing rules. From the moment a new request replaces an old one, its expiry is measured from the new submission using the configured duration at that time.
- Release scope leaves share expiry to existing sharing policies, uses existing notifications without a Files navigation badge, excludes admin approval chains, and permits immediate re-request after decline subject to throttling and the pending limit.
- Mail delivery, federation, Activity, audit logging, sharing policy, group directory, and out-of-office information depend on the corresponding instance capabilities. Usage targets are release validation targets and have yet to be measured.
