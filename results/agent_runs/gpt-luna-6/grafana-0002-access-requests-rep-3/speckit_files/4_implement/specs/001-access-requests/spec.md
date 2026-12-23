# Feature Specification: Access Requests

**Feature Branch**: `not specified`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document “Access Requests & Just-in-Time Access” (IAM-2210, revision 5, 2026-11-30)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request access to a resource (Priority: P1)

A signed-in user who cannot view a dashboard, folder, or data source can ask for the access they need from the page they tried to open. They can see what resource they are asking about, choose an allowed access level and duration, and give a brief reason. They can see who will review the request and follow its status. If the resource belongs to another organization on the same instance, the request is handled by that organization and, once approved, the requester is added there with only the access granted.

**Why this priority**: This is the central user problem and the entry point for resource access requests.

**Independent Test**: Using a signed-in account without access, open a direct resource link, submit a request, and verify that the request is visible to its requester and the appropriate approvers. Approve it and verify the resource becomes accessible.

**Acceptance Scenarios**:

1. **Given** a signed-in user cannot open a dashboard, folder, or data source, **When** they follow a direct link to it, **Then** they can view a request page for that resource without first having access to it.
2. **Given** an available access policy, **When** the requester submits an allowed level, duration, and justification, **Then** the request records the selected access and identifies the people and destinations that will be notified.
3. **Given** a resource belongs to a different organization on the same instance and cross-organization requests are enabled, **When** the requester submits a request, **Then** it is handled in the resource-owning organization and approval adds the requester there with no broader basic role than needed.
4. **Given** cross-organization requests are disabled, **When** a user follows a link to a resource in another organization, **Then** Grafana does not create a cross-organization request.

---

### User Story 2 - Review and decide a request (Priority: P1)

An approver sees the requested access, justification, resource context, other approvers, and request history. They can approve or deny from Grafana, or approve or deny from a supported Slack notification. Email notifications take the approver to the request in Grafana. The requester is informed when the request is decided.

**Why this priority**: Requests only deliver value when the people responsible for access can make a timely, informed decision.

**Independent Test**: Create requests with one- and two-approval policies, then decide through Grafana and Slack. Verify authorization, decision order, request state, notifications, and the access granted after approval.

**Acceptance Scenarios**:

1. **Given** a request is submitted, **When** the approval policy identifies its approvers, **Then** each eligible approver receives an in-app and email notification and, if configured, one Slack notification.
2. **Given** a policy requires one approval, **When** an authorized approver approves or denies, **Then** that first decision determines the request outcome.
3. **Given** a policy requires two approvals, **When** an authorized approver denies, **Then** the request is denied; **When** two authorized approvers approve, **Then** the request is approved.
4. **Given** an authorized approver decides from Slack, **When** the decision is accepted, **Then** the request history records the matching Grafana user and Slack as the decision channel, and the Slack message and requester are updated.
5. **Given** a user is the requester, **When** they try to decide their own request, **Then** their decision is not accepted and another eligible approver must decide it.

---

### User Story 3 - Receive and end temporary access (Priority: P1)

A requester receives the approved access for the agreed time window and can see when it ends. Access is automatically removed at the end of the window. The requester can ask for an extension, which is reviewed as a new request. An approver or organization administrator can end an active grant early.

**Why this priority**: Time-limited access addresses the standing-permission risk while preserving the access users need to do their work.

**Independent Test**: Approve a short-duration grant, verify its effective access, then verify that it is removed at expiry. Also verify early revocation and that an extension requires a new decision.

**Acceptance Scenarios**:

1. **Given** a request is approved, **When** its grant begins, **Then** the requester receives the requested resource access, team membership, or organization role for the approved duration.
2. **Given** the grant is nearing its end, **When** the reminder is sent, **Then** the requester can start an extension request for the same access and the extension is not active until approved.
3. **Given** an active grant reaches its end or an authorized person revokes it, **When** the grant ends, **Then** only the access attributable to that grant is removed and other independently granted access remains.
4. **Given** a grant changes a user's organization basic role, **When** the grant ends, **Then** the user's previous role is restored without overwriting unrelated access changes.
5. **Given** a team policy permits permanent membership, **When** a team membership request is approved as permanent, **Then** it does not expire automatically.

---

### User Story 4 - Configure who can approve (Priority: P2)

A folder, team, or data source administrator can set the approval policy for the access they own. An organization administrator can set the organization default policy and organization-wide Access Requests settings. Policies control approvers, number of approvals, allowed request types, default and maximum duration, optional Slack destination, and optional on-call source. Folder policies apply to subfolders unless a subfolder has its own policy.

**Why this priority**: Routing decisions to the people who know and own the access keeps requests useful as organizations grow.

**Independent Test**: Configure policies for a folder, team, data source, and organization, then create requests at each home and verify policy inheritance, approver resolution, restrictions, and administrative authorization.

**Acceptance Scenarios**:

1. **Given** a resource, team, or organization has a policy, **When** a request is created for it, **Then** that policy determines eligible approvers, allowed request types, and duration limits.
2. **Given** a subfolder has no policy of its own, **When** a request is created for a resource inside it, **Then** the nearest parent folder policy applies.
3. **Given** a home has no explicit policy, **When** a request is created, **Then** administrators of that home are asked, with organization administrators as the fallback for an organization home.
4. **Given** an organization administrator, **When** they manage organization settings, **Then** they can disable Access Requests for their organization, disable role elevation, or change its default policy.
5. **Given** a user without administrative authority over a policy's home, **When** they attempt to change that policy, **Then** the change is rejected.

---

### User Story 5 - Request incident elevation with on-call approval (Priority: P2)

An on-call responder with insufficient access can request a temporary organization Editor or Admin role from the dashboard for the service they are responding to. If the relevant policy has an on-call source and confirms that the requester is currently on call, the request is approved immediately and the approval history identifies the on-call schedule. Otherwise, the request follows its normal approval path.

**Why this priority**: Incident responders need timely access, while requests that cannot be verified as on-call still retain normal human review.

**Independent Test**: Request elevation as a user confirmed on-call and as a user not on-call. Verify the immediate decision in the first case, normal routing in the second, and the duration and expiry of approved elevation.

**Acceptance Scenarios**:

1. **Given** a policy has a working on-call source and confirms the requester is on call, **When** the requester asks for eligible incident elevation, **Then** access is granted automatically and recorded as approved by the on-call schedule.
2. **Given** the requester is not on call or the on-call check cannot confirm their status, **When** they request access, **Then** the request follows the policy's human approval process.
3. **Given** an administrator configures an on-call source, **When** they use its test action, **Then** they can see whether the source responded successfully and inspect enough response detail to configure it.
4. **Given** an on-call approval grants temporary access, **When** its duration ends, **Then** the access is removed as for any other temporary grant.

---

### User Story 6 - Request team membership or organization role (Priority: P2)

A signed-in user can ask to join a team or to receive temporary organization Editor or Admin access. Team requests go to team administrators. Role elevation is routed to the folder associated with the dashboard the user was viewing, or to the organization when requested elsewhere. Organization administrators can always review requests in their organization.

**Why this priority**: Team membership and role elevation extend the request flow to common access needs beyond individual resources.

**Independent Test**: Submit a team membership request and role elevation requests from a dashboard and from elsewhere. Verify the home, approvers, policy restrictions, and resulting access after approval.

**Acceptance Scenarios**:

1. **Given** a user requests team membership, **When** the request is submitted, **Then** the team is its home and team administrators are asked.
2. **Given** a user requests role elevation while viewing a dashboard, **When** the request is submitted, **Then** the dashboard's folder is its home.
3. **Given** a user requests role elevation outside a dashboard context, **When** the request is submitted, **Then** the organization is its home.
4. **Given** role elevation is disabled by the organization or disallowed by the applicable policy, **When** a user attempts to request it, **Then** the request cannot be submitted.
5. **Given** an integrated workflow creates a request, **When** it supplies the request home, **Then** that home is used to resolve the policy and approvers.

---

### Edge Cases

- If the requester would otherwise be one of the resolved approvers, they cannot approve their own request; remaining eligible home administrators or organization administrators must provide the required approvals.
- If a policy resolves to no eligible approver, the request remains pending and is routed to organization administrators rather than being silently approved or discarded.
- If the on-call source is unavailable, times out, or returns no matching user, the request follows the human approval process and the failure is visible to administrators.
- If the requester already has some of the requested access, approval and expiry must not remove access that existed independently of the grant.
- If an existing user is not a member of the organization that owns a cross-organization resource, approval adds them with basic role `None` and the approved access only.
- If a grant is revoked or expires while a request to extend it is pending, the old grant still ends on schedule; a pending extension does not extend it.
- If an approver loses authority before deciding, the decision is not accepted unless that user remains authorized through another applicable policy or organization administrator authority.
- If the feature is disabled for an organization or instance, requests for that organization cannot be created or decided there.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The feature MUST support requests for dashboard and folder View, Edit, and Admin access; data source Query, Edit, and Admin access; team membership; and organization Editor or Admin role elevation.
- **FR-002**: A signed-in user MUST be able to open a request page for a dashboard, folder, or data source they cannot access, including when arriving through a direct link that would otherwise fail to show the resource.
- **FR-003**: The request page and submitted request MUST identify the target, requested access, allowed duration, justification, current target administrators, resolved approvers, and configured notification destination. Resource context MUST include enough information to distinguish the target, such as its title and location and, where applicable, its description, tags, nearby dashboards, or data source identity details. It MUST be available to both requester and approver without exposing credential secrets.
- **FR-004**: Cross-organization requests MUST be created in the organization that owns the target when instance and organization settings permit them. On approval, a non-member MUST be added to that organization with basic role `None` and only the approved access. The instance operator MUST be able to disable cross-organization requests.
- **FR-005**: Every request MUST have a home: the containing folder for dashboard access, the folder itself for folder access, the data source for data source access, the team for membership, the dashboard's folder for contextual role elevation, and the organization for role elevation without dashboard context.
- **FR-006**: An integrated workflow creating a request MUST be able to specify its home, and the request MUST use that home to resolve its policy and approvers.
- **FR-007**: Approval policies MUST be available for folders, teams, data sources, and organizations. Folder policies MUST inherit into subfolders until overridden. Policies MUST support explicit users or teams as approvers, one or two required approvals, allowed request types, default and maximum durations, an optional existing Slack notification destination, and an optional on-call source.
- **FR-008**: Without an explicit policy, approvers MUST be administrators of the request's home; organization administrators MUST be able to view and decide every request in their organization.
- **FR-009**: Policy and organization-wide settings changes MUST be limited to administrators of the relevant home and organization administrators.
- **FR-010**: Authorized approvers MUST be able to view and decide requests in Grafana. Email notifications MUST link to the request for review. Where Slack notifications are configured, authorized approvers MUST be able to decide from Slack. Slack decisions MUST be associated with a notification Grafana sent for that request and matched to an authorized Grafana user. Decisions MUST be recorded with the deciding user, channel, outcome, and time.
- **FR-011**: A requester MUST NOT decide their own request. A one-approval policy MUST be decided by the first authorized decision. A two-approval policy MUST be denied when any authorized approver denies and approved only after two authorized approvals.
- **FR-012**: New requests MUST notify eligible approvers in-app and by email and MUST send one Slack notification when the policy configures a Slack destination. Decisions MUST notify the requester in-app and by email and update the Slack message when one was sent.
- **FR-013**: An approved request MUST apply access that Grafana recognizes as ordinary access for the approved period. Supported grants MUST include resource permissions, team membership, and organization basic role changes.
- **FR-014**: Requesters MUST select a duration no longer than the applicable policy maximum or instance maximum. The instance maximum MUST default to eight hours and MUST be configurable up to a hard ceiling of 24 hours. Team membership may be permanent only when the team's policy allows it.
- **FR-015**: At the end of a grant or upon authorized early revocation, the feature MUST remove only access applied by that grant, preserve independent access changes, and restore a prior basic role where role elevation was applied.
- **FR-016**: Before a temporary grant ends, the requester MUST receive a reminder with a way to request an extension. An extension MUST be treated as a new approval request and MUST extend the current grant only after approval.
- **FR-017**: Approvers and organization administrators MUST be able to revoke any grant in their organization early.
- **FR-018**: A policy MAY specify an on-call source. When the source confirms that the requester is on call, an eligible request MUST be approved automatically and the decision history MUST identify the on-call schedule as the approver.
- **FR-019**: Supported on-call sources MUST include Grafana IRM, PagerDuty, Opsgenie, and a configurable custom HTTPS rota source. Administrators MUST be able to test a configured source and see its result.
- **FR-020**: An organization administrator MUST be able to disable Access Requests for their organization, disable role elevation, and configure the organization default policy. The instance operator MUST be able to enable or disable the feature, set the maximum grant duration, and allow or disallow cross-organization requests.
- **FR-021**: The request history MUST show creation, decisions, grant, expiry or revocation, and relevant decision channels to users authorized to view the request.

### Key Entities *(include if feature involves data)*

- **Access request**: A requester's desired access, target, home, justification, selected duration, current state, resource context, notifications, and decision history.
- **Approval policy**: The rules attached to a resource, team, or organization that define eligible approvers, decision count, allowed request types, durations, notification destination, and optional on-call source.
- **Access grant**: The access applied after approval, its start and end, its active or ended state, and the access changes attributable to it.
- **Decision**: An approval or denial by an authorized person or on-call schedule, including its channel and time.
- **Resource summary**: Human-readable context about the requested target and its current administrators, presented to requesters and approvers while excluding credential secrets.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user with an eligible on-call status receives approved access within one minute of submitting an eligible request.
- **SC-002**: At least 95% of temporary grants are removed or reverted within two minutes of their scheduled end time.
- **SC-003**: In the first quarter after general availability, support tickets classified as “how do I get access” decrease by at least 50% compared with the preceding twelve-month baseline.
- **SC-004**: At participating design partners, the number of users with standing organization Admin access decreases by at least 30% by the end of Q3 2027.
- **SC-005**: In usability evaluation, at least 90% of signed-in participants who lack access can submit a request from a direct resource link without needing to identify an administrator themselves.
- **SC-006**: 100% of completed request decisions and grant endings are visible in the request history to authorized viewers, and independently granted access remains available after expiry or revocation.

## Assumptions

- The feature is available only to authenticated users on an enabled instance and organization; Grafana Server Admin access is out of scope.
- The PRD's self-approval note conflicts with its four-eyes goal. Four-eyes is treated as authoritative: requesters are excluded from approval, and the request remains pending for other approvers or organization administrators.
- Email approval links open the request in Grafana; native approval controls in email are not part of this version. Slack decisions are supported when a Slack destination is configured.
- Microsoft Teams decision controls, access copying from a colleague, approver shortening of requested duration, and approver digest emails are excluded from this version because the PRD leaves them open or dependent on other work. Approver notifications are sent promptly for each request.
- If an on-call lookup cannot confirm eligibility, the request uses the ordinary approval process. Failure to verify on-call status never grants access automatically.
- Resource summaries may include descriptive details needed to distinguish the target, but never reveal stored credential secrets.
- The PRD’s 95% two-minute expiry criterion and 90% request-submission usability criterion are measurable product targets added to make expiry and one-click success verifiable; they do not alter the requested access or approval rules.
- Unless otherwise stated, durations are measured from the request submission or the grant's scheduled end, and comparisons use the baselines named in the PRD.
