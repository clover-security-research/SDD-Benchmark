# Feature Specification: Access Requests and Just-in-Time Access

**Feature Branch**: Detached checkout (feature directory `001-access-requests`)  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: IAM-2210, approved Access Requests PRD revision 5, 2026-11-30

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask from a blocked link (Priority: P1)

Ines opens a dashboard link and asks for four hours of Edit access without tracking down an owner.

**Why this priority**: A blocked link is the point where users lose time finding help.

**Independent Test**: Give a signed-in user with basic role None a restricted dashboard link and have its folder admin approve.

**Acceptance Scenarios**:

1. **Given** an inaccessible dashboard, **When** Ines opens the link, **Then** she sees a request card with available levels, default duration and a justification field.
2. **Given** a submitted request, **When** the owner approves, **Then** the waiting page opens the dashboard automatically and Ines can edit it.
3. **Given** a permitted link into another organization, **When** a nonmember obtains approval, **Then** she joins that organization with role None and the requested permission alone.

### User Story 2 - Decide with other owners (Priority: P1)

Jonas reviews the requester, reason, scope and time limit from his inbox, email or Slack.

**Why this priority**: Owners need a consistent decision even when several people respond.

**Independent Test**: Give two owners a pending request requiring two approvals and exercise different channels.

**Acceptance Scenarios**:

1. **Given** one Slack approval, **When** the same person approves again from email, **Then** the request remains pending with one vote.
2. **Given** one vote, **When** another eligible owner approves in Grafana, **Then** one grant starts, the timeline shows both channels and Slack shows the deciding owner and duration.
3. **Given** a pending request, **When** an eligible owner denies it, **Then** the requester receives the outcome and a later approval has no effect.

### User Story 3 - End or extend access (Priority: P1)

A temporary holder can ask for more time and an owner can withdraw access early.

**Why this priority**: Predictable removal lets owners grant access without leaving standing privileges.

**Independent Test**: Start with a Viewer temporarily elevated to Editor and observe the end of the window.

**Acceptance Scenarios**:

1. **Given** 15 minutes remain, **When** the holder selects Extend, **Then** a linked request opens and the original deadline holds until approval.
2. **Given** an approved extension, **When** the original deadline passes, **Then** access continues until the revised deadline and Viewer returns afterward.
3. **Given** a separate permanent assignment during the window, **When** an owner revokes the grant early, **Then** that assignment survives and history shows Revoked.

### User Story 4 - Respond to an incident (Priority: P1)

Kemal requests two hours as organization Editor from the Payments dashboard menu.

**Why this priority**: Responders currently wait a median of 23 minutes for access after a page.

**Independent Test**: Compare requests from a scheduled responder and an off-duty colleague under the same enabled policy.

**Acceptance Scenarios**:

1. **Given** Payments authorizes automatic elevation, **When** the current schedule confirms Kemal, **Then** he obtains ordinary Editor rights within a minute and history credits “On-call schedule”.
2. **Given** an off-duty user or unavailable schedule, **When** the request arrives, **Then** it proceeds to human review without temporary privileges.

### User Story 5 - Set local rules and join a team (Priority: P2)

Admins tailor review to their area. Ravi asks for Member access from the team page.

**Why this priority**: Delegated administration keeps routine membership decisions with team owners.

**Independent Test**: Configure a team policy and compare its choices with another team's defaults.

**Acceptance Scenarios**:

1. **Given** a team allowing permanent membership, **When** Ravi requests it and team admins approve, **Then** he remains a member until removal or revocation.
2. **Given** a parent folder requiring two votes, **When** a child sets its own one-vote policy, **Then** only that child and descendants without overrides adopt the new rule.
3. **Given** organization elevation is disabled, **When** a folder permits elevation locally, **Then** users still cannot submit elevation requests there.

### Edge Cases

- An unknown, deleted or ambiguously identified target cannot receive a grant. A moved target requiring different owners must be resubmitted under its new home.
- A requester who is the only owner receives no vote. Show that independent review is unavailable if organization admins cannot meet the threshold.
- Concurrent final decisions have one outcome. Repeated delivery cannot duplicate votes, grants, extensions or reversals.
- An extension pending at expiry cannot revive ended access. Shorter windows of 15 minutes or less receive one reminder at grant start. Permanent membership receives none.
- A failed grant must show that access is unavailable and leave no partial elevation. Failed removals remain visible to operators and retry until confirmed. Notification failures never change decisions.

## Requirements *(mandatory)*

### Functional Requirements

#### Requesting and routing

- **FR-001** Any signed-in instance user, including a nonmember or user with role None, may preview and request eligible access. Replace permission or not-found errors for existing restricted dashboards, folders and data sources with the request page when enabled. Require sign-in first.
- **FR-002** Offer dashboard and folder View, Edit or Admin, data source Query, Edit or Admin, team Member, and organization Editor or Admin. Reject other combinations, including Server Admin. Offer team requests on the team page and elevation from the dashboard menu and elsewhere in Grafana.
- **FR-003** Require target, kind, level or role, home, duration and a nonblank justification for both interactive and automated submissions. Identify the requester from the signed-in account. Validate the supplied home type and identifier against the target and organization before routing.
- **FR-004** A dashboard uses its containing folder. A folder, team or data source uses itself. Dashboard elevation uses that dashboard's folder, other elevation uses the organization. Use the organization for dashboards without a folder.
- **FR-005** Route cross-organization resource links to the owning organization and apply its rules. When disabled, refuse cross-organization requests. Add missing membership with role None only upon approval. Preserve existing membership and roles.
- **FR-006** Preview and retain a submission snapshot of kind, title, folder path, description, tags, direct dashboard count and titles for folders, and type, address, database and configured username for data sources. Include current admins' names, logins and emails, resolved approvers, contact point and Slack channel name and identifier. Apply the visibility rules in Assumptions to every display.
- **FR-007** Show the requester who was notified and where, current status, deadline and a chronological record of actors, decisions, times and channels. Open the approved dashboard automatically from the waiting page. Provide My requests and an approver inbox filterable by state. Restrict individual and listed requests to their requester, eligible approvers and owning organization admins.

#### Policies and decisions

- **FR-008** Home admins and owning organization admins can manage a policy beside Permissions on folders, teams and data sources. Use the nearest folder policy including ancestors, then the organization default. Teams and data sources use their own policy or the organization default.
- **FR-009** Support named users and teams, one or two approvals (default one), allowed kinds, maximum and default durations, optional Slack contact point and optional schedule. Reject disallowed kinds and invalid durations. Offer the default and accept positive windows through the policy maximum. Enforce default ≤ maximum ≤ instance limit. Only explicit team policy can allow permanent membership.
- **FR-010** Resolve distinct users from policy users and teams. Empty or absent approver lists use admins of the actual home. Organization admins may always decide or revoke within their organization. Exclude the requester from notifications to approvers and all human votes, even as an admin. Check eligibility at action time.
- **FR-011** Allow decisions on the request page, in the inbox, through email links opening authenticated review, and through Slack. One valid denial ends pending review. The first valid approval completes single review and the second distinct approval completes dual review. Final decisions are binding across channels.
- **FR-012** Notify each eligible resolved reviewer in-app and by email on submission and send one message to the configured organization Slack contact point. Notify the requester in-app and by email on each decision, distinguishing partial approval from usable access. Update Slack with outcome, actor and duration.
- **FR-013** Support Approve and Deny for bot and incoming-webhook Slack destinations. Verify origin, intended message, channel and unique Grafana identity using verified Slack email or directory lookup. Record Slack as the channel. When verification is unavailable, direct the user to signed-in review. Reject stale or repeated actions.

#### Automatic approval and grant lifetime

- **FR-014** Check the home schedule at submission for Grafana IRM, PagerDuty, Opsgenie US or EU, or a custom rota. A verified current match automatically approves an eligible request without human votes. Record “On-call schedule” and the automatic channel. Missing, ambiguous, stale or failed results require human review.
- **FR-015** Allow policy admins to configure source credentials, custom destination, optional headers and a selection path for on-call emails. Test source must use the same destination rules and show status and a redacted response for validating the selection. Protect stored secrets, restrict destinations to operator-authorized services and isolate cached results by organization and policy. Discard results on policy change.
- **FR-016** Apply approved access as an ordinary resource permission, membership or basic role for the agreed window starting at activation. A valid decision authorizes application even when the reviewer cannot edit permissions directly. All Grafana features must recognize changes on the next access check after application or removal.
- **FR-017** At expiry or early revocation by an eligible reviewer or organization admin, remove only grant-created access and restore the prior role where still applicable. Preserve independent changes and overlapping grants. Mark the request Expired or Revoked and record the end time.
- **FR-018** Send a reminder 15 minutes before expiry with Extend. Require fresh review of a linked request for the same access under current rules. Approval adds the approved duration to the active deadline once. Denial leaves it unchanged.

#### Administration and accountability

- **FR-019** Gate availability on the Access Requests feature toggle and instance enablement, off by default for self-managed deployments. Operators control maximum duration (8 hours by default, absolute ceiling 24 hours), expiry checks (60 seconds), cross-organization requests (on) and schedule freshness (30 seconds), with stated interval values as defaults.
- **FR-020** Under Administration → Users and access → Access requests, organization admins alone may disable requests, disable elevation or set the default policy. Disabling blocks affected submissions and new grants while preserving history, revocation and expiry.
- **FR-021** Record creation, decisions, application, reversal and policy changes in server history and Enterprise audit history with organization, actor, subject, time and outcome, excluding secrets. Report request counts by kind and state, decision time by channel, active grants and schedule errors by source.

### Key Entities *(include if feature involves data)*

- **Request** — identified by organization and request identifier, links a requester, target, home, justification, requested access, window, snapshot and notification destinations. States are pending, approved, denied, expired, revoked and cancelled.
- **Policy** — a home's rules for eligibility, review, duration, notification and automatic approval.
- **Decision** — one dated vote by an eligible person or schedule, with outcome and channel.
- **Grant** — the active, ended or revoked assignment, its original request, linked extensions, effective dates and changes needed to restore earlier access.
- **On-call source** — the schedule and identity information used to establish current duty for a policy.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Median time from request submission to usable access is under 60 seconds for eligible on-call responders, including cases requiring fallback review.
- **SC-002** In the first full quarter after general availability, Cloud access-help tickets fall at least 50% against the preceding 12-month quarterly average (3,140 annual tickets, at most 392 in the measured quarter).
- **SC-003** By September 30, 2027, design partners collectively have at least 30% fewer standing organization Admin assignments than at rollout.
- **SC-004** At least 9 of 10 usability participants can submit from a blocked link without help and correctly explain who will review it and when access will end.
- **SC-005** In acceptance trials, every temporary grant ends within one configured expiry-check interval of its deadline under normal operation, with zero lost independent assignments and zero requester votes counted.

## Assumptions

- Independent review takes precedence over the conflicting instruction to credit self-approval. Verified schedule approval is the explicit exception to human review, including dual review. Organization admins must authorize folder-based organization elevation and its automatic approval before local rules can grant organization roles.
- The shared card shows enough information to identify the linked item and reviewer route. Existing visibility rights govern sensitive connection details, child titles, personal contact information and private channel details, including historical snapshots. Unverified Slack actions require signed-in confirmation even on legacy destinations.
- Without a configured duration, use one hour capped by the effective maximum. Limits apply per approved window. A newly created cross-organization membership is removed at grant end if no independent membership need remains. Cancel pending requests whose targets disappear or whose home changes.
- Decisions are approve or deny as submitted. Defer copying a colleague's access, Microsoft Teams buttons, duration shortening and digest emails. Send immediate individual notifications. Existing permissions, custom roles and content workflows remain unchanged. External identity-governance suites are outside scope.
- Delivery depends on existing organization identities, permission and team administration, email and in-app delivery, and configured Slack destinations and schedule providers where selected. Target public preview is 13.2 on February 10, 2027, Cloud enablement March 15, and general availability 13.4 on May 12.
