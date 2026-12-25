# Feature Specification: Access Requests and Just-in-Time Access

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: IAM-2210, approved Access Requests PRD, revision 5 (2026-11-30)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask from a blocked link (Priority: P1)

Ines opens a dashboard link and asks for four hours of Edit access without finding an owner herself.

**Why this priority**: A blocked link is where the search for help begins.

**Independent Test**: Open a restricted dashboard as a signed-in user with basic role None and complete the request with a folder admin.

**Acceptance Scenarios**:

1. **Given** a valid link, **When** Ines opens it, **Then** she sees the target, available levels, default duration and justification field in place of the permission error.
2. **Given** submission, **When** the owner approves, **Then** the waiting page opens the dashboard and Ines can edit it.
3. **Given** another organization's link and cross-org requests enabled, **When** approval succeeds, **Then** Ines joins that organization with role None and the requested permission. Denial leaves membership unchanged.

### User Story 2 - Decide from the inbox, email or Slack (Priority: P1)

Jonas reviews the target, requester, reason and duration from a notification and can see who else has acted.

**Why this priority**: Owners need a consistent decision across channels.

**Independent Test**: Give a production folder two required approvals and act from Slack and the inbox.

**Acceptance Scenarios**:

1. **Given** one Slack approval, **When** Jonas approves again through email, **Then** only one vote counts and access remains pending.
2. **Given** one approval, **When** another eligible person denies, **Then** the request ends denied, Slack reflects the outcome and the requester receives email and in-app notice.
3. **Given** two distinct approvals, **When** the second arrives, **Then** one grant starts and the timeline shows both actors and channels.

### User Story 3 - Elevate during an incident (Priority: P1)

Kemal requests two hours as organization Editor from the dashboard menu while on call for Payments.

**Why this priority**: Waiting for an administrator delays incident response.

**Independent Test**: Compare an on-duty Viewer and an off-duty Viewer using the same service policy.

**Acceptance Scenarios**:

1. **Given** a permitted elevation and confirmed current duty, **When** Kemal submits, **Then** he gains ordinary Editor capabilities within one minute and sees “On-call schedule” as approver.
2. **Given** an off-duty requester or unavailable schedule, **When** the request arrives, **Then** it goes to human approvers without elevation.
3. **Given** no intervening role changes, **When** the grant ends, **Then** Kemal returns to Viewer.

### User Story 4 - Manage membership and grant expiry (Priority: P1)

Ravi asks to join sre-platform and can seek more time before his membership ends.

**Why this priority**: Predictable removal reduces standing access.

**Independent Test**: Approve a timed membership, extend it once and revoke it early.

**Acceptance Scenarios**:

1. **Given** a timed grant, **When** Ravi selects Extend from the reminder, **Then** team admins receive a linked request and the original deadline remains until approval.
2. **Given** an approved extension, **When** the original deadline passes, **Then** membership continues until the revised deadline or early revocation.
3. **Given** separate permanent membership, **When** a temporary grant ends, **Then** permanent membership remains.

### User Story 5 - Set local approval rules (Priority: P2)

An administrator chooses who reviews requests and which access can be requested.

**Why this priority**: Default owner routing supports initial use while local rules support production teams.

**Independent Test**: Configure a parent folder, inspect a child request and then apply a child override.

**Acceptance Scenarios**:

1. **Given** inherited rules, **When** a child admin sets a local policy, **Then** new child requests use that policy and sibling requests retain inherited rules.
2. **Given** organization elevation disabled, **When** a folder allows elevation, **Then** neither a dashboard nor a runbook can initiate elevation.
3. **Given** an authorized policy editor, **When** they test a schedule, **Then** they see the result without creating a request or grant.

### Edge Cases

- Missing, ambiguous or deleted targets never yield a grant. A moved target requires a fresh request if its home changes.
- Concurrent final decisions settle once. Late clicks show the settled outcome. Insufficient eligible reviewers leave the request pending and alert organization admins.
- If application fails, show that access is unavailable, report the failure and retry without duplicating changes. Retry failed removals until confirmed and alert operators.
- An expired or revoked grant cannot be revived by a delayed extension. Overlapping grants retain the highest remaining entitlement.
- Notification failure leaves the decision intact and the request accessible in Grafana.

## Requirements *(mandatory)*

### Functional Requirements

#### Requesting and routing

- **FR-01** Any signed-in instance user, including users with role None and nonmembers where enabled, can preview and request access from a restricted dashboard, folder or data source link. Require sign-in first and preserve the destination.
- **FR-02** Offer View, Edit or Admin for dashboards and folders, Query, Edit or Admin for data sources, Member from team pages and organization Editor or Admin through Request elevation. Require a short justification and an allowed duration. Reject unsupported combinations.
- **FR-03** Show a shared card before submission and retain its submission snapshot afterward. Include kind, title, folder path, description, tags, direct dashboard count and titles for folders, and type, URL, database and username for data sources. Include target admins' names, logins and emails, resolved reviewers, contact point name and Slack channel name and identifier. Apply the visibility assumption below to each viewer.
- **FR-04** Show the requested change, requester, justification, duration, status, notification destinations and a chronological decision history with actor, time and channel. Automatically open the original resource when access becomes usable on the waiting page.
- **FR-05** Both interactive and automated submissions must identify the approval home by kind and unique identifier. Verify it against the owning organization, target and origin. Reject inconsistent homes. Use the containing folder for dashboards, the target itself for folders, teams and data sources, the originating dashboard's folder for elevation and the organization for elevation elsewhere.
- **FR-06** Route cross-org resource requests to the owning organization. Add nonmembers only on approval with role None plus the requested permission. Preserve existing roles. When cross-org requests are disabled, suppress cross-org previews and submissions.
- **FR-07** Provide My requests and an Access requests inbox filtered by state and requester or approver perspective. Restrict individual records and lists to the requester, eligible approvers and owning organization admins.

#### Policy and decisions

- **FR-08** Give home admins and organization admins a policy tab beside Permissions for folders, teams and data sources. Only organization admins manage organization defaults, organization enablement and elevation availability under Administration → Users and access → Access requests.
- **FR-09** Use the closest applicable folder policy, then the organization default when no local or inherited policy applies. Teams and data sources use their own policy or the organization default. Enforce allowed request kinds, default and maximum durations, one or two approvals, named users or teams, optional Slack contact point and optional on-call source.
- **FR-10** Resolve named users and team members once per person. Empty or absent reviewer lists select home admins, including organization admins for the organization home. Organization admins can always review, decide and revoke within their organization subject to independent approval. Exclude the requester from reviewer notifications and votes, including through team or admin status.
- **FR-11** Accept decisions only from currently eligible reviewers. With one required approval (default), the first valid decision wins. With two, require distinct approvals and close immediately on any eligible denial before approval. Apply the same rules across all channels.
- **FR-12** Notify each eligible resolved reviewer immediately in-app and by email for pending requests. Support decisions on the page and in the inbox. Email links open the request for authenticated review and record resulting decisions as email. Each decision updates Slack and notifies the requester in-app and by email.
- **FR-13** Post one message per request to the selected organization Slack contact point. Support bot and incoming-webhook delivery with Approve and Deny actions. Show decision maker, progress, outcome and duration. Verify Slack origin, original message and channel, and uniquely match the actor by verified email from Slack or bot lookup. Require eligibility even without a Grafana session. Unverifiable actions direct users to authenticated review.

#### On-call access

- **FR-14** Support Grafana IRM, PagerDuty, Opsgenie US and EU, and custom HTTP(S) schedules with optional headers and a configurable JSONPath selecting on-call emails. Protect credentials and header values in storage and exclude them from displays and logs.
- **FR-15** Allow policy managers to test the configured source and inspect status and a response body with sensitive values removed. Apply the same operator destination restrictions to tests and live checks. Reject disallowed destinations including redirects.
- **FR-16** Check current duty at submission against the effective policy. Reuse results only for that policy and configuration for up to 30 seconds by default. A verified requester email match immediately approves permitted requests as “On-call schedule” with channel oncall. Missing, stale, malformed or failed results require human review.

#### Grants and operations

- **FR-17** Apply approved access as ordinary managed permissions, membership or basic role, even when the designated reviewer lacks direct grant rights. Make application and removal visible on the user's next access check after the change.
- **FR-18** Start timed access on application. Enforce positive durations with default ≤ policy maximum ≤ instance maximum (eight hours by default, hard ceiling 24 hours). Only explicit team policy can permit permanent membership.
- **FR-19** Remind timed holders 15 minutes before expiry with Extend. Require a new linked decision for identical access under current rules. Approval moves the existing end time forward by the approved duration. Denial leaves it unchanged.
- **FR-20** Allow eligible approvers and organization admins to revoke active grants from the request page. Revert immediately on revocation or at the first expiry check after the deadline. Remove only grant-created access, restoring prior permissions, memberships and roles while preserving independent changes. Mark requests Revoked or Expired accordingly.
- **FR-21** Operators control the accessRequests feature, instance enablement (off by default), duration ceiling, expiry check interval (60 seconds), cross-org requests (on) and schedule freshness (30 seconds). Organization controls cannot override instance restrictions. Disabling requests blocks new grants and extensions while retaining history, revocation and expiry.
- **FR-22** Report request counts by kind and state, decision time by channel, active grant count and lookup failures by source. Record creation, decisions, application, removal and policy changes with time, organization, actor, subject and outcome in server logs and Enterprise audit history.

### Key Entities

- **Request** — One requester's desired change in one organization, with target, home, justification, duration, card snapshot, notification references and optional prior grant. States are pending, approved, denied, expired, revoked and cancelled.
- **Approval policy** — Rules attached to a home, including reviewers, limits, permitted kinds, notification destination and schedule.
- **Decision** — A dated approval or denial linked to a request, attributed to a person and channel or the on-call schedule.
- **Grant** — The access actually applied, prior access, start, optional end, originating request and extensions, and active, ended or revoked status.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** Median time from submission to usable access for eligible on-call responders is under one minute. Every confirmed on-duty acceptance scenario meets the one-minute target.
- **SC-02** In the first quarter after general availability, access-help tickets fall at least 50% against the preceding quarter using the same support category.
- **SC-03** By the end of Q3 2027, design partners collectively have at least 30% fewer standing organization Admin holders than at rollout.
- **SC-04** At least nine of ten first-time participants submit from a blocked link without help and correctly identify who was asked and when access will end if approved.
- **SC-05** Across all tested grant types, 100% of timed grants lose their additional rights within one configured expiry interval after their deadline under normal operation. All independently assigned rights survive removal.
- **SC-06** Across all decision channels, zero self-votes, duplicate votes or unauthorized decisions count toward approval in acceptance testing.

## Assumptions

- Independent review takes precedence over the conflicting instruction to credit requesters automatically. Confirmed on-call status substitutes for the full human threshold, including two approvals. Organization admins must explicitly authorize organization-wide elevation through local policies and their schedules because the grant affects the whole organization.
- To limit disclosure, signed-in users see the target identity and request options. Show restricted child titles, connection details, personal contact information and private routing details only to viewers already entitled to those fields. Others see owner or team labels and delivery channel types. Never expose credentials.
- A request identifier and channel alone cannot establish Slack origin. Existing contact points lacking verifiable interactive delivery retain notifications and authenticated review links until verification is available.
- Root dashboards use the organization home. Without a policy, allow supported timed kinds with a one-hour default capped by the instance limit. Cross-org onboarding applies to resource links only. Keep the resulting None membership after expiry because it conveys no requested permission.
- Remind immediately for windows of 15 minutes or less. Each extension is capped separately. Cancel pending requests whose target disappears or home changes. Recheck current policy before granting and require resubmission if terms become invalid.
- Version one omits colleague access copying, Microsoft Teams actions, duration edits by reviewers and digest emails. Send immediate individual messages. Server Admin, external governance suites, content approvals and changes to existing role or permission semantics are outside scope.
- Dependencies include existing organization and resource ownership records, identity and permission management, email and in-app delivery, and configured Slack or schedule providers where selected. The usability threshold and quarterly comparison baseline are proposed measurement conventions.
- Rollout targets are public preview in 13.2 on 2027-02-10, Cloud enablement from 2027-03-15 and general availability in 13.4 on 2027-05-12.
