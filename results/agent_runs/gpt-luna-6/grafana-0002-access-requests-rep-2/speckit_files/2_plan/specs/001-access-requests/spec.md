# Feature Specification: Access Requests

**Feature Branch**: `001-access-requests`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: “Access Requests & Just-in-Time Access” (approved PRD, revision 5)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request access to a resource (Priority: P1)

A signed-in user who follows a link to a dashboard, folder, or data source they cannot access can see what resource the link refers to, choose an allowed level of access and duration, provide a justification, and submit a request without first identifying an administrator. The requester can see who will review it and where the request was sent. After approval, the requested access becomes available; when its time window ends, it is removed automatically.

**Why this priority**: This addresses the primary discovery and access problem and delivers value to requesters and approvers without requiring the requester to know the resource owner.

**Independent Test**: As a signed-in user without access, open a resource link, submit a request, have an authorized approver approve it, and confirm that the user can open the resource for the approved period and loses only the access granted by that request when the period ends.

**Acceptance Scenarios**:

1. **Given** a signed-in user cannot view a dashboard, folder, or data source, **When** they follow its link, **Then** they can open a request page that identifies the resource and offers only access levels permitted by its policy.
2. **Given** a request page is available, **When** the user submits a request with a duration and justification, **Then** the request is recorded and the user sees its status, resolved approvers, and notification destination.
3. **Given** an authorized approver approves a pending request, **When** the grant takes effect, **Then** the requester receives the requested access and can use the resource as a holder of that access normally can.
4. **Given** a grant reaches its end time, **When** the grant expires, **Then** access supplied by the grant is removed while access independently supplied to the user remains.
5. **Given** the resource belongs to another organization on the same instance and cross-organization requests are enabled, **When** the user submits a request, **Then** the owning organization handles it and approval adds the user to that organization with no basic role plus the approved resource access.

---

### User Story 2 - Review and decide a request (Priority: P1)

A resource, team, or organization administrator receives a request routed to the owners of the requested access. They can review the requester’s justification, requested access and duration, resource summary, and other decisions, then approve or deny it in Grafana. They can also decide from an actionable Slack message when the policy uses a supported Slack contact point.

**Why this priority**: Requests only reduce access delays if the right owners can understand and decide them promptly, while preserving accountability.

**Independent Test**: Submit a request under a policy with known approvers; verify that only eligible approvers and organization administrators can view and decide it, that the decision is recorded with its channel, and that the requester is notified.

**Acceptance Scenarios**:

1. **Given** a request is submitted, **When** its approval policy is evaluated, **Then** the request goes to the policy’s approvers or, when none are specified, the administrators of its home; organization administrators can always decide requests in their organization.
2. **Given** a policy requires one approval, **When** an eligible approver approves or denies, **Then** that first decision resolves the request and the requester is notified.
3. **Given** a policy requires two approvals, **When** two eligible approvers approve, **Then** the request is approved; **When** any eligible approver denies, **Then** it is denied immediately.
4. **Given** a Slack message was sent for a request, **When** an eligible Grafana user chooses Approve or Deny in Slack, **Then** the decision is recorded for that user, the message reflects the outcome, and the requester is notified.
5. **Given** the requester is also among the policy’s approvers, **When** approvers are resolved, **Then** the requester cannot approve their own request and it is routed to other eligible approvers or organization administrators.

---

### User Story 3 - Manage approval policies (Priority: P2)

Administrators of a folder, team, or data source, and organization administrators, can set who approves requests, how many approvals are required, which request kinds are allowed, and the default and maximum grant durations. They can choose an existing Slack contact point and configure an on-call source where applicable.

**Why this priority**: Clear ownership and policy controls let organizations route decisions to the people who understand the access, while setting safe limits for temporary grants.

**Independent Test**: As an administrator of a supported home, create or update its policy, submit a request using that home, and verify that routing, allowed request types, duration choices, and notifications follow the policy.

**Acceptance Scenarios**:

1. **Given** a user has administrator rights on a folder, team, data source, or organization, **When** they manage that home’s policy, **Then** the policy fields they save govern requests routed to that home.
2. **Given** a folder policy is inherited by subfolders, **When** a subfolder has no policy of its own, **Then** requests use the nearest applicable parent policy; **When** it has its own policy, **Then** its policy takes precedence.
3. **Given** a policy sets a maximum duration, **When** a requester chooses a duration, **Then** the choice cannot exceed either the policy maximum or the instance maximum.
4. **Given** an organization administrator disables requests for the organization or disables role elevation, **When** a user attempts the disabled request type, **Then** the user cannot submit it.
5. **Given** an administrator configures an on-call source for a home, **When** they test the source, **Then** they see its status and response so they can verify the configuration.

---

### User Story 4 - Request membership or role elevation (Priority: P2)

A user can request membership in a team or a temporary Editor or Admin basic role for an organization. Elevation requested while viewing a dashboard is routed to that dashboard’s folder; elevation requested elsewhere is routed to the organization. Team membership can be permanent only when the team policy permits it.

**Why this priority**: Membership and role elevation extend the access request experience to common needs beyond individual resources, including incident response.

**Independent Test**: Request team membership and organization role elevation under policies for each home; verify routing, approved access, and any required expiry or restoration.

**Acceptance Scenarios**:

1. **Given** a user is not a member of a team, **When** they request membership from that team’s page, **Then** the team’s policy determines its approvers and whether the membership is temporary or permanent.
2. **Given** a user requests role elevation while viewing a dashboard, **When** the request is submitted, **Then** the dashboard’s folder is its home; when submitted elsewhere, the organization is its home.
3. **Given** a temporary role elevation is approved, **When** the grant expires or is revoked, **Then** the user’s prior basic role is restored unless a separate change made during the grant requires preserving a different current role.

---

### User Story 5 - Receive on-call access and manage an active grant (Priority: P2)

A responder who is currently on call for a service can request access under that service’s policy and receive immediate approval. Requesters can ask to extend a grant through a new approval, and authorized approvers or organization administrators can revoke an active grant early.

**Why this priority**: Timely access supports incident response, while expiry, extensions, and revocation keep temporary access bounded.

**Independent Test**: Submit a request for a home with a configured on-call source as a current on-call responder and as a non-responder; verify the immediate decision for the responder, normal review for the other user, and grant lifecycle behavior.

**Acceptance Scenarios**:

1. **Given** a home has a working on-call source and the requester is currently on call, **When** the request is submitted, **Then** it is approved immediately and the decision history identifies the on-call schedule.
2. **Given** a home has an on-call source and the requester is not on call or the source cannot confirm on-call status, **When** the request is submitted, **Then** it follows the configured human approval process.
3. **Given** an active grant is nearing its end, **When** the reminder is sent, **Then** the requester can start a new request for the same access, and approval extends the existing grant’s end time.
4. **Given** a grant is active, **When** an authorized approver or organization administrator revokes it, **Then** the grant ends early and the access it applied is reverted.

### Edge Cases

- A resource is missing, deleted, or moved after a link is shared: the request page must explain that the target cannot be requested and must not create a grant for a different resource.
- The requester does not belong to the organization that owns a cross-organization resource: the request can proceed only when cross-organization requests are enabled, and approval must establish the required organization membership.
- No eligible approvers remain after excluding the requester, or a configured approver is unavailable: route to organization administrators; do not self-approve.
- A request policy disallows the requested kind or no permitted duration remains: prevent submission and explain the applicable restriction.
- A decision arrives after the request is already resolved, or concurrent approvers decide at nearly the same time: only valid decisions for the unresolved request affect its outcome; the required approval count and first decision rules are preserved.
- A grant expires or is revoked after the user independently received some of the same access: remove only access attributable to the grant.
- An on-call source is unavailable, returns invalid data, or does not identify the requester: continue through human approval and make the failure visible to policy administrators.
- A Slack action cannot be matched to the posted request, channel, or Grafana user: do not apply a decision; report that the action could not be verified.
- A resource summary contains sensitive configuration details: show it only to the requester and authorized reviewers, and never reveal stored credentials or secret values.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Signed-in users MUST be able to request resource access to dashboards and folders at View, Edit, or Admin level, and to data sources at Query, Edit, or Admin level.
- **FR-002**: Signed-in users MUST be able to request team membership and organization Editor or Admin role elevation.
- **FR-003**: A user who cannot access a dashboard, folder, or data source MUST be able to open a request page for that resource from its link without already having access to the resource.
- **FR-004**: Before submission, the request page MUST identify the target, show allowed access levels and durations, accept a justification, and identify the resolved approvers and notification destination.
- **FR-005**: The request summary MUST include relevant resource context, current administrators, and resolved approvers; it MUST be visible only to the requester and authorized reviewers and MUST exclude credentials and secret values.
- **FR-006**: A resource access request MUST be routed to its containing folder, to the folder itself when requesting folder access, or to the data source when requesting data source access. Team membership MUST route to the team. Role elevation MUST route to the dashboard’s folder when requested from a dashboard and otherwise to the organization.
- **FR-007**: Requests submitted through user interfaces or other supported entry points MUST identify the same home and be evaluated under that home’s policy.
- **FR-008**: Approvers MUST be resolved from the home’s policy; if it names no approvers, administrators of the home MUST be asked. Organization administrators MUST be able to view and decide any request in their organization.
- **FR-009**: A requester MUST NOT decide their own request. If the requester is among the resolved approvers, the requester MUST be excluded and the request routed to other eligible approvers or organization administrators.
- **FR-010**: An approval policy MUST support one or two required approvals, allowed request kinds, default and maximum duration, named user or team approvers, an optional existing Slack contact point, and an optional on-call source.
- **FR-011**: Folder policies MUST apply to descendant folders until a descendant defines its own policy. Team, data source, and organization policies MUST apply to their corresponding homes.
- **FR-012**: Administrators of a folder, team, or data source MUST be able to manage that home’s policy. Organization administrators MUST be able to manage organization policy and organization-wide Access Requests settings.
- **FR-013**: With one required approval, the first valid decision MUST resolve the request. With two required approvals, the request MUST be approved after two approvals and denied as soon as one approver denies it.
- **FR-014**: Requesters and approvers MUST be able to see the request’s status and decision history, including who decided, when, and through which channel.
- **FR-015**: The system MUST notify resolved approvers in-app and by email when a request is submitted, and notify the requester in-app and by email when it is decided. A configured Slack contact point MUST receive one request message and reflect the final decision.
- **FR-016**: When cross-organization requests are enabled, a request for a resource in another organization on the same instance MUST be handled by the owning organization. Approval MUST add a requester who is not already a member with no basic role and the approved resource access. When disabled, such requests MUST not be submitted.
- **FR-017**: An approved request MUST grant the requested resource access, team membership, or basic role for the approved duration, subject to policy limits and the instance maximum. The default instance maximum MUST be eight hours and MUST be configurable up to a hard ceiling of 24 hours.
- **FR-018**: Team membership MAY be permanent only if the applicable team policy allows it.
- **FR-019**: When a grant expires or is revoked, the system MUST remove only the access, membership, or role change applied by that grant and preserve independent access changes made during the grant.
- **FR-020**: A reminder MUST be sent to the requester 15 minutes before a grant expires. An extension MUST be requested and approved as a new request linked to the active grant; approval MUST move the existing grant’s end time.
- **FR-021**: Authorized approvers and organization administrators MUST be able to revoke a grant early.
- **FR-022**: A policy MAY configure an on-call source. If the source confirms that the requester is currently on call for the request’s home, the request MUST be approved immediately with the on-call schedule recorded as the approver. If on-call status cannot be confirmed, the request MUST follow human approval.
- **FR-023**: Supported on-call sources MUST include Grafana IRM, PagerDuty, Opsgenie, and a configurable custom endpoint. Administrators MUST be able to test a configured source and inspect its status and response.
- **FR-024**: Slack Approve and Deny actions MUST be accepted only when the request and originating Slack channel can be verified and the Slack actor can be matched to an eligible Grafana user.
- **FR-025**: Organization administrators MUST be able to disable Access Requests for their organization, disable role elevation, and set the organization default policy. Instance operators MUST be able to disable cross-organization requests and set the hard grant-duration ceiling.
- **FR-026**: Every request creation, decision, grant application, grant reversion, and policy change MUST be represented in the request history or administrative audit history.

### Key Entities *(include if feature involves data)*

- **Access request**: A request by a signed-in user for a defined resource access level, team membership, or organization role elevation; includes its target, home, justification, requested duration, status, summary, and decision history.
- **Approval policy**: Rules for a home that define eligible approvers, required approvals, allowed request types, duration limits, notifications, and optional on-call verification.
- **Access grant**: Time-bounded or policy-permitted permanent access resulting from an approved request; records the change it applied so that expiry or revocation can reverse that change without removing independent access.
- **Decision**: An approval or denial by an eligible reviewer, or an on-call determination, with actor, time, and decision channel.
- **Home**: The folder, team, data source, or organization whose policy determines who reviews a request.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user who follows a link to a resource they cannot access can reach and submit a request from that resource’s page in under two minutes without contacting an administrator first.
- **SC-002**: For requests resolved by approval, the requester receives access within one minute when confirmed on call, and receives a decision notification within one minute of a human decision.
- **SC-003**: At least 90% of requesters can identify the requested resource, expected approvers, and request status without contacting an administrator.
- **SC-004**: At least 95% of grants are removed or reverted within two minutes of their scheduled end time, while independently granted access remains available.
- **SC-005**: The median time from an on-call responder submitting an eligible request to receiving access is under one minute.
- **SC-006**: Access-related support tickets decrease by 50% in the first quarter after general availability compared with the preceding quarter.
- **SC-007**: Design-partner organizations reduce standing organization Administrator assignments by 30% by the end of Q3 2027.

## Assumptions

- The feature is available only to signed-in users; unauthenticated visitors must sign in before requesting access.
- The PRD’s four-eyes goal takes precedence over its conflicting self-approver note: a requester is never an approver of their own request, and the request falls back to other eligible approvers or organization administrators.
- “Approve from email” means the email provides a secure link to review and decide in Grafana; the email itself does not approve or deny a request.
- Slack is the only external messaging channel with interactive decisions in the initial scope. Microsoft Teams actions are deferred.
- Approvers cannot change a requested duration while deciding; a different duration requires a new request.
- Approver notifications are sent immediately; daily or hourly digest delivery is outside the initial scope.
- “Request the same access as a colleague” is excluded from the initial scope.
- Cross-organization requests apply only between organizations on the same Grafana instance and can be disabled by the instance operator.
- Resource summaries omit credentials and secret values even when the underlying resource settings contain them.
- Temporary grants restore the pre-grant access state while preserving access changes made independently during the grant.
- Instance operators configure the maximum grant duration, with an eight-hour default and a 24-hour hard ceiling; policies and requesters may select shorter periods.
