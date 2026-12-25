# Feature Specification: Access Requests & Just-in-Time Access

**Feature Branch** — Existing checkout (detached HEAD)  
**Created** — 2026-12-25  
**Status** — Draft for planning  
**Input** — Approved Access Requests PRD, revision 5, IAM-2210

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask from a resource link (Priority: P1)

Ines opens a dashboard link from Payments. From the page where access stopped, she can ask the owner for four hours of View access.

**Why this priority** — This resolves the common support question of whom to ask.  
**Independent Test** — Open a restricted dashboard as a signed-in user with the None role and follow the request through approval.

**Acceptance Scenarios**

1. **Given** Ines cannot open the dashboard, **when** she follows its link, **then** she sees a request card, available levels, the policy's default duration and a justification field.
2. **Given** she submits the form, **when** the owner opens the inbox, **then** both parties can identify the same target, requested access and notification destination. Approval opens the dashboard automatically for Ines if she is still on the page.
3. **Given** the link identifies another organization and cross-org requests are enabled, **when** Ines submits, **then** the owning organization receives the request. Approval adds her there with basic role None and the requested resource permission.

### User Story 2 - Decide from the inbox, email or Slack (Priority: P1)

Jonas reviews the requested level, duration and reason before deciding on behalf of Payments.

**Why this priority** — A requester needs an accountable decision from someone authorized to make it.  
**Independent Test** — Give a folder a two-approval policy and have two different approvers act from different channels.

**Acceptance Scenarios**

1. **Given** one approval is required, **when** Jonas approves from Slack, **then** the requester receives the decision, the timeline identifies Jonas and Slack, and the original message shows his name, decision and grant duration.
2. **Given** two approvals are required, **when** Jonas approves and follows an email link to approve again, **then** the request stays pending. A distinct approver can approve to activate access or deny to close the request.
3. **Given** the requester also administers the home, **when** the request is submitted, **then** they receive no approval notification and contribute no vote.

### User Story 3 - End or extend access (Priority: P1)

A requester can ask for more time, and an approver can withdraw a grant before its deadline.

**Why this priority** — Automatic cleanup makes temporary access a viable alternative to standing privileges.  
**Independent Test** — Start with a temporary grant, independently assign another permission, then expire or revoke the grant and check effective access.

**Acceptance Scenarios**

1. **Given** fifteen minutes remain, **when** the requester selects Extend in the reminder, **then** a linked request opens for the same access. The current deadline holds until a fresh approval moves it.
2. **Given** a grant ends, **when** the change takes effect, **then** the requester sees Expired or Revoked and retains every independently held permission, membership and role.

### User Story 4 - Elevate during an incident (Priority: P2)

An on-call Viewer requests two hours as org Editor from the incident dashboard's menu.

**Why this priority** — The responder can work during the incident without waiting for someone to wake up.  
**Independent Test** — Submit as an on-duty responder and an off-duty colleague under the same authorized elevation policy.

**Acceptance Scenarios**

1. **Given** the responder matches the current schedule, **when** they submit, **then** the timeline credits On-call schedule, ordinary Editor actions become available within a minute, and their prior Viewer access returns after the window.
2. **Given** the colleague is off duty or the schedule cannot be verified, **when** they submit, **then** human approval is required and no elevation takes effect.

### User Story 5 - Join a team (Priority: P2)

Ravi requests Member from the team's page. Team admins can review his reason and the requested term.

**Why this priority** — Teams can handle membership directly using the same decision history.  
**Independent Test** — Request membership under a time-limited policy and under a policy allowing permanent membership.

**Acceptance Scenarios**

1. **Given** permanent membership is allowed, **when** Ravi requests it and an approver accepts, **then** he becomes an ordinary team member with no expiry.
2. **Given** the team permits only timed membership, **when** Ravi opens the page, **then** he can choose only a duration within the applicable limit.

### User Story 6 - Set local approval rules (Priority: P2)

A folder admin configures who can decide and where they receive requests. An org admin sets organization-wide limits.

**Why this priority** — Teams need local ownership while organization-wide privileges remain under organization control.  
**Independent Test** — Configure a parent folder policy, preview requests from two children, then override one child.

**Acceptance Scenarios**

1. **Given** both children inherit the parent, **when** one sets its own policy, **then** subsequent requests use that child's rules there and the parent's rules in its sibling.
2. **Given** an org admin disables elevation, **when** a dashboard otherwise offers elevation under its folder policy, **then** neither interactive nor automated submissions can obtain it.

### Edge Cases

- A missing target or an ambiguous cross-org link grants nothing. Identical UIDs in different organizations require an unambiguous owning organization.
- Duplicate, concurrent and late decisions produce at most one final outcome and one grant. A denial while pending ends a two-vote request immediately.
- If all local approvers are ineligible, route to eligible org admins. If too few distinct people qualify, keep the request pending and show that approval is unavailable.
- If access is revoked while an extension is pending, a later extension decision cannot reactivate the ended grant. If expiry wins the race, the user may submit a fresh request.
- Overlapping grants ending in either order preserve the access still justified by the remaining grant. Restart or delivery failure must not lose an expiry or cause a second grant.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-001 | Any signed-in user, including a None-role user, can preview and request from a blocked dashboard, folder or data source link. Dashboard and folder levels are View, Edit and Admin. Data source levels are Query, Edit and Admin. Team pages offer Member. Elevation offers the org basic roles Editor and Admin. |
| FR-002 | Interactive and programmatic requests identify the kind, target, requested level or role, explicit home kind and identifier, duration and short justification. Grafana verifies the home and owner before accepting. Dashboard access belongs to its containing folder, folder and data source access to the target itself, and membership to the team. Elevation from a dashboard belongs to its folder, otherwise to the org. |
| FR-003 | Cross-org resource requests belong to the target org. Add a nonmember only after approval, with None plus the resource grant. Preserve an existing member's basic role. When the operator disables cross-org requests, decline submissions from nonmembers and withhold the cross-org preview. |
| FR-004 | Before submission show a target summary. Store the submission-time summary for later review with the request, resolved approvers and destinations. Show kind, title, folder path, description and tags according to viewer visibility. For authorized viewers include direct child dashboard count and titles for folders, type, URL, database and username for data sources, admin names, logins and emails, and the contact point and Slack channel name and ID. Redact restricted fields per viewer on both views. |
| FR-005 | Home admins and owning org admins can edit the home's policy beside Permissions. Org admins manage the org default. Use the nearest folder policy including inherited policies, then the org default. Policies specify users or teams, one or two approvals (default one), allowed request kinds, default and maximum durations, optional Slack destination and optional on-call source. Enforce these rules on every submission. |
| FR-006 | Resolve named users and members of named teams, deduplicated by person. With no named approvers, use admins of the home. Eligible org admins can always decide requests in their org. Exclude the requester from human decisions across all channels. Only org admins can authorize a home to confer an org role, including its maximum role and eligible decision makers or schedule. |
| FR-007 | Requesters, resolved approvers and owning org admins can view the request card and chronological decision history. Users can filter My requests or the approver inbox by state. Only currently authorized approvers and org admins may decide pending requests or revoke active grants. |
| FR-008 | Notify every eligible resolved approver in-app and by email at submission and send one message to the configured contact point. Email links open the request for an authenticated decision. Record actor, time, decision and originating channel for each vote. Notify the requester in-app and by email of decisions and update the Slack message. |
| FR-009 | Support Slack bot and incoming-webhook contact points. Accept direct button decisions only from a verified Slack interaction for the original workspace, channel, message and request. Match a verified Slack identity by email to one eligible Grafana account. Where verification or identity lookup is unavailable, direct the approver to sign in to the request page. |
| FR-010 | The first valid final decision closes voting. Apply an approved grant as ordinary Grafana access with identical rights throughout the product. Make the change visible on the user's next request after apply or revert. Track exactly what the grant contributed and remove only that contribution, including restoring the prior basic role unless independently superseded. |
| FR-011 | Accept positive durations up to the policy maximum, bounded by the instance maximum (default eight hours, hard ceiling 24 hours). Enforce the same bounds on defaults. Only team policies can explicitly allow a permanent Member grant. |
| FR-012 | Check for overdue grants at the configured interval (default 60 seconds). Revoke early on an authorized decision. Send a reminder 15 minutes before expiry with Extend. A separately approved extension updates the active grant's end time, preserving its identity and both requests in history. |
| FR-013 | Support current on-call membership from Grafana IRM, PagerDuty, Opsgenie (US or EU), and an operator-permitted custom rota destination with optional secret headers and configurable email-list selection. Scope cached answers to the policy (default 30 seconds). A verified current email match under an authorized policy approves immediately and records On-call schedule as the actor. Otherwise continue human review. |
| FR-014 | Policy admins can test the configured source using the same destination and selection rules used for decisions. Display status and a redacted response sample sufficient to check email selection. Protect stored keys and header values and keep secrets out of previews, diagnostics and logs. |
| FR-015 | Gate the feature with accessRequests. Instance operators control enablement (off by default), maximum duration, expiry check interval, cross-org requests (on by default) and schedule cache lifetime. Under Administration → Users and access → Access requests, org admins can disable the feature locally, disable elevation and set the org default. Existing grants continue to expire after disablement. |
| FR-016 | Operators can observe request totals by kind and state, time to decision by channel, active grant count and lookup errors by source. Record creation, decisions, application, reversion and policy changes in the accessrequests server log and in the Enterprise audit log where available. |

### Key Entities

- **Request** — One person's proposed access in one organization, its home, justification, term, summary, notification destinations and history. Its states are Pending, Approved, Denied, Expired, Revoked and Cancelled.
- **Decision** — A dated approval or denial attributed to a person and channel (web, email or Slack), or to the on-call schedule.
- **Grant** — The access applied for an approved request, its beneficiary, start and end, prior access and changes attributable to it. A grant can be active, ended or revoked.
- **Approval policy** — The rules attached to an org, folder, team or data source that determine eligibility, term, routing and decision threshold.
- **Home** — The owning organizational context used to select the effective policy. For dashboard-originated elevation, the home and the scope of the resulting privilege differ.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Median elapsed time from an eligible on-call submission to usable access is under one minute, compared with the design partners' 23-minute incident baseline from page to access.
- **SC-002** — In the first quarter after GA, access-help tickets fall at least 50% against the pre-launch quarterly average (3,140 tickets in the preceding twelve months).
- **SC-003** — Across design partners, the number of users with standing org Admin falls at least 30% from the pre-launch count by the end of Q3 2027.
- **SC-004** — In acceptance sessions, each requester can identify what they requested and who was asked from the card, then reach the approved resource without contacting an admin separately.
- **SC-005** — Across the expiry, early-revocation and overlapping-grant scenarios, every temporary entitlement ends within one configured expiry check interval of its deadline or on completed revocation, and every independent entitlement survives.

## Assumptions

- Four-eyes takes precedence over the PRD passage crediting requesters with their own approval. On-call approval is a separately authorized policy decision and satisfies the human vote threshold, including a two-vote policy.
- Folder routing for an org role identifies the service context. An org admin must explicitly delegate the elevation authority used there. A local policy change cannot expand that delegation.
- The shared card uses the same layout for both audiences. Users lacking read access see an identifying request label and routing information approved for requester display. Restricted inventory, connection settings, personal contact details and private notification destinations require independent visibility.
- A matching request and channel alone cannot authenticate a Slack decision. Legacy contact points remain usable for notification and signed-in decisions. Custom source testing obeys operator destination restrictions and shows sanitized results.
- A dashboard without a containing folder uses the owning org as home. After a cross-org resource grant ends, basic membership at None remains. A requester may cancel a pending request. For terms of 15 minutes or less, deliver the reminder at activation. An approved extension runs for the approved term from the former end time.
- Release scope excludes copying a colleague's access, Microsoft Teams actions, approval-time duration edits and digest emails. Send individual notifications. Server Admin, content-change approvals, external identity governance and redesign of RBAC or Permissions are also outside scope.
- Delivery depends on existing Grafana identity, permission, team, org, notification and contact-point capabilities. Schedule-based approval requires a configured provider and a verifiable requester email.
- Rollout targets from the PRD are internal dogfood on 2026-12-15, partner preview on 2027-01-20, public preview in 13.2 on 2027-02-10, Cloud enablement from 2027-03-15, and GA in 13.4 on 2027-05-12.
