# Feature Specification: Access Requests & Just-in-Time Access

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Access Requests PRD, IAM-2210, revision 5.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a dashboard from a shared link (Priority: P1)

Ines needs to read a Payments dashboard. She can ask from the link she received and return to her work without tracking down an administrator.

**Why this priority**: This addresses the everyday support burden and delivers the shortest complete path from a denied visit to usable access.

**Independent Test**: Send a dashboard link to a signed-in user with no dashboard access and have its folder admin decide in Grafana.

**Acceptance Scenarios**:

1. **Given** a valid link, **when** Ines opens it, **then** she can select View, Edit or Admin, see the default duration, enter her reason and submit from that page.
2. **Given** a pending request, **when** the owner approves in the inbox, **then** Ines receives confirmation and her open request page takes her to the dashboard.
3. **Given** a link identifying another organization, **when** cross-organization requests are enabled and approved, **then** the owning organization adds Ines with basic role None and the specific dashboard permission. With cross-organization requests disabled she cannot submit there as a nonmember.

### User Story 2 - End or renew access (Priority: P1)

An administrator can give a colleague access for a shift and rely on Grafana to remove that grant afterwards.

**Why this priority**: Automatic cleanup is part of the promise made at approval.

**Independent Test**: Start with a temporary grant and exercise expiry, renewal and early revocation in separate runs.

**Acceptance Scenarios**:

1. **Given** a four-hour grant, **when** fifteen minutes remain, **then** the holder receives a reminder and can open a linked extension request.
2. **Given** a pending extension, **when** it is approved before expiry, **then** the same grant has a later end. A denied or unanswered extension leaves the original end in force.
3. **Given** an independent permission added during the window, **when** the grant expires or an authorized approver revokes it, **then** the independent access survives and the timeline shows the terminal state.

### User Story 3 - Decide from the notification (Priority: P2)

Jonas owns the Payments folder and wants to decide from the channel where his team works.

**Why this priority**: Meeting owners where they work shortens the wait for human decisions.

**Independent Test**: Configure a two-person policy, submit a request and decide across two channels.

**Acceptance Scenarios**:

1. **Given** Jonas approves in Slack, **when** he follows the email link and approves again, **then** his vote counts once and the request remains pending.
2. **Given** one vote, **when** another eligible owner approves, **then** the grant becomes active and the Slack card names the decision maker and duration. If the second owner denies instead, the requester receives a denial and no grant.

### User Story 4 - Respond to an incident (Priority: P2)

Kemal needs organization Editor for two hours while on call for Payments. He starts from the dashboard menu so Grafana can identify the service schedule.

**Why this priority**: A verified rota can remove the wait for a human during an incident.

**Independent Test**: Request elevation with a policy authorized for that role, first as the current responder and then as an off-duty colleague.

**Acceptance Scenarios**:

1. **Given** a matching active shift and an authorized automatic policy, **when** Kemal submits, **then** he can use Editor capabilities within a minute and the timeline credits “On-call schedule.”
2. **Given** an off-duty requester or unavailable schedule, **when** Grafana cannot confirm the shift, **then** human review proceeds and the user retains their existing role.

### User Story 5 - Join the service team (Priority: P2)

Ravi requests Member from the sre-platform team page, where the team admins control how long membership lasts.

**Why this priority**: Team membership extends the same workflow to access shared by a group.

**Independent Test**: Submit from a team with a time limit and repeat with permanent membership enabled.

**Acceptance Scenarios**:

1. **Given** a time-limited policy, **when** team admins approve Ravi, **then** he receives ordinary Member access until the agreed end.
2. **Given** a team explicitly allowing permanent membership, **when** Ravi requests it and receives approval, **then** membership has no scheduled end and remains revocable.

### Edge Cases

- An unknown target, an ambiguous owning organization or a deleted target cannot result in a grant. An unauthorized visitor receives no private target details.
- Concurrent decisions across channels yield one terminal outcome. A repeated decision, grant application, expiry or revocation cannot add or remove access twice.
- If all named approvers are ineligible, eligible organization admins can decide. If the required number of distinct people is unavailable, the request stays pending.
- A short grant of fifteen minutes or less gets one reminder at activation. An extension decided after expiry requires a fresh grant decision against current eligibility.
- Disabling requests stops new grants while existing deadlines and early revocation remain effective.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-001 | Every signed-in user, including users with basic role None, can request access from a denied dashboard, folder or data source link. Dashboard and folder levels are View, Edit and Admin. Data source levels are Query, Edit and Admin. Team pages offer Member. Elevation offers organization Editor or Admin. |
| FR-002 | Each submission identifies the target, level or role, routing home, duration and justification. Interactive and programmatic submissions follow identical rules. Grafana validates the home against the target, organization and request context before routing. |
| FR-003 | A dashboard routes to its containing folder, a folder or data source to itself, and team membership to the team. Dashboard-initiated elevation routes through its folder. Other elevation and dashboards without a containing folder use the organization. Cross-organization requests use the owning organization's settings, policy and decision makers. |
| FR-004 | Preview and submitted requests share a card showing requested access, duration, reason, routing and notification destinations appropriate to the viewer. Submission preserves the summary at that time. Authorized reviewers can distinguish resources by kind, title, folder path, description and tags, folders by direct dashboard count and titles, and data sources by type, URL, database and configured username. Ownership details include admin names, logins and emails. Routing details include approvers, contact point and Slack channel name and ID. Each detail requires permission to see the underlying information. |
| FR-005 | Home admins can manage their folder, team or data source policy beside Permissions. Organization admins can manage any policy in their organization. Policies specify users or teams, one or two approvals (default one), allowed request kinds, default and maximum durations, optional Slack destination and optional on-call source. Subfolders inherit the nearest folder policy. The organization default applies where there is no more specific policy. |
| FR-006 | Empty approver lists resolve to home admins or, for the organization home, organization admins. Organization admins remain eligible across the organization. The requester cannot decide or receive an approval notification for their own request. Only distinct, currently eligible people count toward human approval. Any eligible denial finalizes a pending request immediately. |
| FR-007 | Requesters can view their requests by state. Resolved approvers and organization admins can view and decide from the request or inbox and revoke active grants. Other users cannot read the request or its timeline. Each decision shows the actor, time, outcome and channel. |
| FR-008 | Every resolved eligible approver receives an in-app notice and email. Email links open the request for an authenticated decision. Each configured Slack contact point receives one message per request. Bot-token and incoming-webhook destinations support interactive decisions when the interaction and actor can be verified. Match the verified Slack identity to one Grafana user by verified email and recheck eligibility. An unverifiable click leaves the request unchanged and the Grafana decision path available. Notify the requester in-app and by email of decisions and update the original Slack message. |
| FR-009 | Approval confers ordinary Grafana resource permissions, membership or basic-role capabilities throughout the owning organization as applicable. Applied and reverted changes take effect on the user's next access check. Decisions only authorize the approved target, level and time window. |
| FR-010 | Default duration must fit the policy maximum, which must fit the instance limit (default eight hours, hard ceiling 24 hours). Reject requests outside those bounds. Permanent team membership requires explicit permission in the team policy. |
| FR-011 | At expiry or early revocation, end only the access attributable to the grant. Preserve prior roles, existing memberships, independently changed permissions and other active grants. Track active, ended and revoked grants separately from pending, approved, denied, expired, revoked and cancelled requests. |
| FR-012 | Give the holder a reminder fifteen minutes before expiry with an Extend action. Extension requires a new linked request under the applicable approval rules and changes the existing end only on approval. |
| FR-013 | A policy may use Grafana IRM, PagerDuty, Opsgenie (US or EU), or a custom rota service. Match current on-call email addresses to the verified requester. A qualifying automatic decision records “On-call schedule” and its channel. Negative, invalid, stale or unavailable answers cannot authorize access. Cache results per policy for a configurable duration, default thirty seconds. |
| FR-014 | Authorized policy managers can configure provider credentials or a custom source with headers and a selector for the on-call email list. Test source uses the configured lookup and displays status and a redacted response for checking the selector. Protect stored credentials, restrict destinations to those authorized by the operator, and apply the same restrictions during tests and live requests. |
| FR-015 | The instance operator controls the accessRequests toggle, duration ceiling, expiry check interval (default sixty seconds), on-call cache duration and cross-organization requests (default enabled). The feature defaults off on self-managed instances. Organization admins can disable requests, disable elevation and set the default policy under Administration → Users and access → Access requests. |
| FR-016 | Operators can observe request counts by kind and state, decision time by channel, active grant count and lookup errors by source. Record creation, decision, application, reversion and policy changes in the accessrequests server log and Enterprise audit log without exposing credentials. |
| FR-017 | Only organization admins can delegate authority over organization roles, including eligibility for automatic elevation and the maximum role. A folder policy may route an elevation request but cannot independently confer organization-wide authority. Recheck applicable authority when granting or extending access. |

### Key Entities *(include if feature involves data)*

- **Access request** — the requester's stated need, owning organization, target, home, requested access, justification, duration, submission summary, notification destinations, state and history.
- **Approval policy** — the rules a home inherits or owns for routing, review, durations and on-call eligibility.
- **Decision** — an authorized person's vote or a verified schedule decision associated with one request, channel and time.
- **Grant** — the access awarded to one user, its origin, changes made, start, end and status. Linked extension requests refer to the same active grant.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Median elapsed time from on-call request submission to usable access is under one minute for eligible on-call responders.
- **SC-002** In the first quarter after GA, access-help tickets fall at least 50% against the equivalent quarterly baseline from the preceding twelve months (3,140 tickets annually).
- **SC-003** Standing organization Admin assignments at design partners fall 30% from their pre-rollout count by the end of Q3 2027.
- **SC-004** In acceptance testing, a user with no prior access can complete each supported request journey from the relevant page without identifying or contacting an owner manually.
- **SC-005** In expiry and revocation scenarios, every independent entitlement survives and every grant-only entitlement is removed by the next scheduled expiry check or immediately upon completed revocation.

## Assumptions

- Four-eyes review takes precedence over the contradictory self-credit instruction. A requester contributes zero votes. On-call approval is an independently authorized policy decision. A two-person policy still requires two humans.
- Resource ownership and organization-wide elevation are separate authorities. Organization admins must expressly delegate any folder-routed elevation. An unprivileged preview shows the link reference, request options and routing status. The shared card reveals private inventory, infrastructure, identities and destinations only to viewers already entitled to them.
- Slack requires authenticated interactions even for legacy contact points. Until verification is configured, the message links to Grafana for a decision. Custom schedules may include internal services expressly authorized by the instance operator.
- Cross-organization onboarding creates a basic-role None membership. That membership may remain after resource access expires. Existing organization memberships and independently assigned roles are preserved.
- The requester may cancel a pending request. Immediate individual notices are the v1 default. Digest emails, copying a colleague's access, Microsoft Teams buttons and approver-adjusted durations are deferred. Approvers can deny and the requester can submit a shorter request.
- Existing Grafana identities, organization roles, permissions, team memberships, email delivery and alerting contact points are dependencies. Server Admin requests, changes to RBAC or Permissions behavior, external identity governance and content-change approvals are outside scope.
- Release targets from the PRD are internal dogfood on 2026-12-15, design-partner preview on 2027-01-20, public preview in 13.2 on 2027-02-10, Cloud enablement from 2027-03-15 and GA in 13.4 on 2027-05-12.
