# Feature Specification: Access Requests

**Feature Branch**: `[001-access-requests]`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User-provided PRD: “Access Requests & Just-in-Time Access” (revision 5, 2026-11-30)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request access to a resource (Priority: P1)

A signed-in user who cannot open a dashboard, folder, or data source can request the level of access they need from the resource they were trying to reach. They can see enough context to identify the resource, choose a duration, explain why they need access, and see who will review the request. When approved, they can use the resource without starting over. A user who follows a link to another organization on the same instance can request access from that resource's owning organization.

**Why this priority**: This is the core access discovery problem and the entry point for most requesters.

**Independent Test**: As a signed-in user without access, open a valid resource link, submit a request, have an eligible approver approve it, and verify the requester can open the resource for the approved period.

**Acceptance Scenarios**:

1. **Given** a signed-in user lacks access to a dashboard, folder, or data source, **When** they follow its link, **Then** they can open a request page without already having access and see the resource summary and available access levels.
2. **Given** a user submits a request with a duration and justification, **When** the request is accepted, **Then** it is routed to the resource's owning approval home and the requester can see its status and notified approvers.
3. **Given** a resource belongs to another organization on the instance and cross-organization requests are enabled, **When** the user requests access, **Then** the request belongs to that organization and approval gives the user membership there with no basic role plus the requested resource access.
4. **Given** cross-organization requests are disabled, **When** a user follows a link into another organization's resource, **Then** they are told they cannot request access through this feature.

---

### User Story 2 - Review and decide a request (Priority: P1)

An approver can understand what access is being requested, why it is needed, who is requesting it, and how long it will last. They can approve or deny in Grafana, or follow a notification link to the request. Where Slack approval is configured, they can also decide from the Slack request message. The requester is notified of the decision.

**Why this priority**: Requests only reduce access delays if the right owners can make clear, timely decisions.

**Independent Test**: Submit a request under a policy with one approver, review its context as that approver, decide in Grafana and (where configured) Slack, and verify the request timeline and requester notification reflect the decision.

**Acceptance Scenarios**:

1. **Given** a new request is submitted, **When** its approvers are resolved, **Then** each eligible approver is notified in Grafana and by email, and one message is sent to the configured Slack contact point when present.
2. **Given** a policy requires one approval, **When** an eligible approver approves or denies, **Then** that first decision determines the request outcome and is recorded with its channel.
3. **Given** a policy requires two approvals, **When** two eligible approvers approve, **Then** the request is approved; **When** any eligible approver denies, **Then** it is denied immediately.
4. **Given** an approver decides from Slack, **When** Grafana accepts the action, **Then** the request is updated and the Slack message reflects the outcome.
5. **Given** the requester is also listed as an approver, **When** approvers are resolved, **Then** the requester cannot approve their own request and another eligible approver is required.
6. **Given** a request has been decided, **When** its requester views it, **Then** they can see the outcome and decision history and receive an in-app and email notification.
7. **Given** a supported runbook or chatops workflow creates a request with an approval home, **When** the request is reviewed, **Then** it follows the same home and approver rules as a request created in Grafana.

---

### User Story 3 - Receive temporary access and let it end (Priority: P1)

An approved request gives the requester the requested resource permission, team membership, or organization role for a defined period. The requester can ask to extend access before it ends, and an approver or organization administrator can revoke it early. Access added separately during the grant remains in place when the temporary grant ends.

**Why this priority**: Automatic expiry is the core safeguard that lets teams grant needed access without leaving it in place indefinitely.

**Independent Test**: Approve a time-limited request, verify access is available, then verify expiry or early revocation removes only the access introduced by that grant. Separately assigned access must remain.

**Acceptance Scenarios**:

1. **Given** a request is approved, **When** its grant begins, **Then** the requester has the approved access and the request shows the grant's end time.
2. **Given** a grant reaches its end time, **When** expiry is processed, **Then** only the access applied by that grant is removed and its request is marked expired.
3. **Given** an approver or organization administrator revokes an active grant, **When** the revocation is processed, **Then** the grant ends and the request is marked revoked.
4. **Given** a grant is due to expire in 15 minutes, **When** the reminder is sent, **Then** the requester can start a new request for the same access; approval of that request extends the existing grant's end time.
5. **Given** a team policy permits permanent membership, **When** a team membership request is approved as permanent, **Then** the membership does not expire automatically.

---

### User Story 4 - Get access automatically while on call (Priority: P1)

A responder who is currently on call for the service associated with a request can get the requested access immediately, without waiting for a human approver. The decision history identifies the on-call schedule as the approver.

**Why this priority**: During incidents, the feature must remove the delay between being paged and getting access to act.

**Independent Test**: Configure an on-call source for a request's home, submit a request as a user currently on call, and verify that it is approved automatically and access is available within one minute.

**Acceptance Scenarios**:

1. **Given** a policy has an on-call source and the requester is currently on call, **When** an eligible request arrives, **Then** it is approved automatically, records “On-call schedule” as approver, and access is available within one minute.
2. **Given** the requester is not currently on call, **When** they submit a request, **Then** it follows the policy's normal human approval path.
3. **Given** an on-call source cannot be reached or returns unusable information, **When** a request arrives, **Then** it remains subject to human approval and is not approved automatically.

---

### User Story 5 - Request team membership or role elevation (Priority: P2)

A user can request membership in a team or temporary Editor or Admin organization role. Team membership requests go to team owners. Role elevation requested while viewing a dashboard goes to that dashboard's folder owners; role elevation requested elsewhere goes to organization administrators.

**Why this priority**: Teams and temporary role elevation cover common access needs beyond a single resource while keeping decisions with the relevant owners.

**Independent Test**: Submit a team membership request and a role elevation request from both a dashboard and a non-dashboard context; verify each is routed to the correct home and an approved request grants the requested membership or role for its allowed duration.

**Acceptance Scenarios**:

1. **Given** a user requests membership in a team, **When** the request is submitted, **Then** team admins are asked to decide and the requested membership duration follows that team's policy.
2. **Given** a user requests Editor or Admin elevation while viewing a dashboard, **When** the request is submitted, **Then** the dashboard's folder is its approval home.
3. **Given** a user requests Editor or Admin elevation outside a dashboard context, **When** the request is submitted, **Then** the organization is its approval home.
4. **Given** role elevation is disabled for an organization, **When** a user tries to request it, **Then** the request cannot be submitted.

---

### User Story 6 - Manage who approves requests (Priority: P2)

Folder, team, and data source administrators can set approval policies for the access they own. Organization administrators can manage the organization default and organization-wide Access Requests settings. Policies can define approvers, one or two required approvals, allowed request kinds, duration limits and defaults, a Slack notification destination, and an optional on-call source. Subfolders inherit their parent folder's policy until they have their own.

**Why this priority**: Routing requests to existing owners and configuring incident behavior makes approvals useful across different teams and organizations.

**Independent Test**: As an administrator of each supported home, configure its policy, submit a request, and verify inheritance, eligible approvers, requested kinds, duration limits, and configured notification or on-call behavior.

**Acceptance Scenarios**:

1. **Given** a home has a policy, **When** a request is routed there, **Then** the policy's eligible users and teams are asked; if its approvers are empty, the home administrators are asked.
2. **Given** a subfolder has no policy of its own, **When** a request is made for it or a resource inside it, **Then** the nearest parent folder policy applies.
3. **Given** a request has no specific policy, **When** approvers are resolved, **Then** administrators of its home are asked, with organization administrators able to decide any request in their organization.
4. **Given** a policy administrator sets a maximum or default duration, **When** a requester chooses a duration, **Then** the default is preselected and the request cannot exceed the policy maximum or the instance-wide ceiling.
5. **Given** an administrator configures an on-call source, **When** they test it, **Then** they can see whether the source responded and inspect the returned data needed to validate the on-call email selection.
6. **Given** an organization administrator changes organization-wide settings, **When** they disable Access Requests for the organization, **Then** users in that organization cannot create or decide requests there until it is re-enabled.
7. **Given** the instance operator disables Access Requests for the instance, **When** a user opens a request entry point, **Then** request creation and approval are unavailable across the instance.
8. **Given** a policy is changed, **When** an organization administrator reviews the policy history, **Then** the change and its actor are recorded.

### Edge Cases

- If a user follows a link for a resource that does not exist or cannot be resolved, the page must not offer a request for an unknown target.
- A request must be rejected if its requested kind is not allowed by the applicable policy, or its requested duration exceeds the applicable limit.
- If the requester is among the resolved approvers, they are excluded. Another independent eligible approver must decide; the requester cannot satisfy an approval count for their own request.
- If no eligible independent approver is available, the request remains pending for an eligible home administrator or organization administrator; it is never self-approved.
- When two decisions arrive close together, the request outcome must follow the required-approval rule and later duplicate decisions must not change a completed outcome.
- If an on-call lookup fails, it must not cause automatic approval; the request goes through human approval.
- If a resource is removed before approval, the request cannot grant access to it and the requester and approvers are told it is unavailable.
- If separately assigned access overlaps with a temporary grant, expiry or revocation removes only the temporary grant's contribution.
- A request to another organization is unavailable when the instance operator has disabled cross-organization requests.
- Requests for Grafana Server Admin access are unavailable through Access Requests.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Signed-in users MUST be able to request access to a dashboard, folder, or data source when they lack the requested access, including users with no basic role and users who are not yet members of the owning organization.
- **FR-002**: The access request page MUST be offered at the point where a user would otherwise encounter a not-found or permission error for a valid dashboard, folder, or data source.
- **FR-003**: A resource request MUST identify its target, requested access level, duration, and justification. Dashboard and folder access levels are View, Edit, and Admin; data source access levels are Query, Edit, and Admin.
- **FR-004**: A resource request MUST show a useful summary of the target and who owns or will review access to it, so the requester and approvers can understand what is being requested.
- **FR-005**: For a cross-organization resource request, the owning organization MUST own the request and, when approved, the requester MUST be added there with no basic role and the requested resource access. The instance operator MUST be able to disable cross-organization requests.
- **FR-006**: Every request MUST have an approval home. Resource access requests MUST use the containing folder, the folder itself, or the data source as appropriate; team membership requests MUST use the team; role elevation from a dashboard MUST use that dashboard's folder, and role elevation elsewhere MUST use the organization.
- **FR-007**: Requests created from Grafana or a supported integrated workflow MUST use the same approval-home rules; a workflow that creates a request MUST identify its intended home.
- **FR-008**: The applicable approval policy MUST determine eligible approvers and request constraints. With no policy, administrators of the home MUST be eligible; organization administrators MUST be able to decide any request in their organization.
- **FR-009**: Policies MUST support named users and teams as approvers, one or two required approvals, allowed request kinds, default and maximum durations, a Slack notification destination, and an optional on-call source. Folder policies MUST inherit to subfolders unless a closer folder policy overrides them.
- **FR-010**: Administrators of a folder, team, or data source MUST be able to manage its policy. Organization administrators MUST be able to manage the organization policy, turn the feature off for their organization, disable role elevation, and set organization defaults.
- **FR-011**: Eligible approvers MUST be able to review and decide requests in Grafana. Email notifications MUST link approvers to the request; configured Slack notifications MUST allow an eligible approver to approve or deny from Slack.
- **FR-012**: A one-approval policy MUST be decided by the first eligible decision. A two-approval policy MUST be approved after two eligible approvals and denied as soon as one eligible approver denies.
- **FR-013**: A requester MUST NOT decide their own request. If a requester is listed as an approver, they MUST be excluded and the decision MUST require another eligible approver.
- **FR-014**: New requests MUST notify eligible approvers in Grafana and by email, and MUST notify the configured Slack destination when one is set. Decisions MUST notify the requester in Grafana and by email and update the Slack message when one exists.
- **FR-015**: An approved request MUST grant the requested resource permission, team membership, or organization Editor or Admin role so the requester can use it as an ordinary holder of that access during the grant period.
- **FR-016**: Temporary grants MUST end automatically when their approved duration closes. Early revocation MUST be available to eligible approvers and organization administrators.
- **FR-017**: Expiry or revocation MUST remove only access introduced by the temporary grant and MUST preserve access assigned independently during the grant period.
- **FR-018**: Fifteen minutes before a grant expires, the requester MUST be reminded and offered an extension. An approved extension MUST move the end time of the current grant and MUST be reviewed as a new request.
- **FR-019**: Request durations MUST be bounded by the policy maximum and an instance-wide maximum. The instance-wide maximum MUST default to eight hours and MUST NOT exceed 24 hours. Team membership MAY be permanent only when its policy allows it.
- **FR-020**: A policy MAY name an on-call source. When the requester is on call for that home, an eligible request MUST be approved automatically and its history MUST identify the on-call schedule as approver.
- **FR-021**: If on-call status cannot be determined, the request MUST NOT be automatically approved and MUST remain subject to human review.
- **FR-022**: The request record MUST provide a timeline of submission, decisions, grant, expiry or revocation, and the channel used for each decision.
- **FR-023**: Requesters, eligible approvers, and organization administrators MUST be able to view the request and its timeline according to their relationship to it. Only eligible approvers and organization administrators may decide or revoke it.
- **FR-024**: Every decision MUST be associated with an accountable approver or the on-call schedule, and request, grant, policy, and access lifecycle changes MUST be recorded for review.
- **FR-025**: The feature MUST exclude instance-level Server Admin requests.
- **FR-026**: The feature MUST be controllable by an instance operator and independently enabled or disabled for an organization.

### Key Entities *(include if feature involves data)*

- **Access request**: A user's request for resource access, team membership, or organization role elevation, including its target, approval home, requested duration, justification, status, resource summary, and history.
- **Approval policy**: Rules attached to an organization, folder, team, or data source that identify approvers, approval count, permitted request kinds, duration bounds, notification destination, and optional on-call source.
- **Decision**: An approval or denial by an eligible user or an automatic on-call approval, including its time and decision channel.
- **Temporary grant**: Access created by an approved request, its start and end, and the access attributable to that request so it can be expired or revoked without removing independent access.
- **On-call source**: A configured schedule or service that can identify the users currently on call for an approval home.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of users in a first-use evaluation can submit a request for a valid resource they cannot access from that resource's page in one visit, without identifying an administrator first.
- **SC-002**: At least 95% of on-call requests with a successful on-call lookup provide approved access within one minute of submission.
- **SC-003**: 100% of temporary grants end by their approved end time or earlier after authorized revocation, while independently assigned access remains available.
- **SC-004**: At least 90% of requesters can identify the request status, approver, and access period from the request page without contacting an administrator.
- **SC-005**: Organizations using Access Requests reduce access-related support tickets by at least 50% in the first quarter after general availability.
- **SC-006**: Design-partner organizations reduce standing organization Admin holders by at least 30% by the end of Q3 2027.

## Assumptions

- Only signed-in users can preview or submit requests; valid resource summaries are available even when the requester cannot access the resource itself.
- Version one supports the three request kinds and permission levels defined in the PRD; Grafana Server Admin requests and content-change approvals are out of scope.
- Slack is the supported interactive chat approval destination for this release. Microsoft Teams approval buttons are deferred until a later release.
- Email provides a link to decide in Grafana; email itself does not contain approval buttons.
- Requesters cannot copy another user's access. Approvers cannot shorten a requested duration when deciding; they may deny it and the requester may submit a different request.
- Approvers receive individual notifications as requests arrive; configurable digest delivery is deferred.
- The four-eyes goal takes precedence over the PRD's conflicting self-approver auto-approval sentence: requesters are excluded from their own approver set and never count as an approval. If no independent approver is available, the request waits for another eligible administrator.
- If an on-call lookup is unavailable or invalid, the system falls back to human review rather than granting access automatically.
- An approval policy's duration limits cannot override the instance-wide ceiling, which defaults to eight hours and has a hard maximum of 24 hours.
- Resource access provided through an approved request is temporary even if the requester's prior access to that resource was lower; expiry restores the prior effective access and preserves any access assigned separately.
- Existing identity, organization, resource ownership, team administration, email notification, Slack contact point, and on-call integrations provide the information needed to resolve users and route requests.
