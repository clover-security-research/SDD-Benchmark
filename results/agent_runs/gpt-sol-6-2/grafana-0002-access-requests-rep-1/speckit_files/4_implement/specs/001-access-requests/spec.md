# Feature Specification: Access Requests & Just-in-Time Access

**Feature Branch** — Unassigned (detached checkout)

**Created** — 2026-12-08  
**Status** — Draft  
**Input** — Access Requests PRD rev 5, IAM-2210

## User Scenarios & Testing

### User Story 1 - Request access from a resource link (Priority: P1)

As a signed-in requester, I can ask for access from the link I already have and return to the resource when approved.

**Why this priority** — This removes the need to find an owner by hand.

**Independent Test** — Open a restricted dashboard link as a signed-in user and have an eligible approver decide in Grafana.

**Acceptance Scenarios**

1. **Given** a requestable dashboard, folder or data source the requester cannot access, **when** they open the link, **then** they can select a permitted access level and duration, enter a short justification and submit from the request page.
2. **Given** a submitted request, **when** the final required approval is recorded and access takes effect, **then** the requester receives email and in-app notifications and the open request page returns them to the resource.
3. **Given** an eligible link into another org and cross-org requests enabled, **when** the request is approved, **then** the owning org grants the requested resource access and adds the requester with basic role None if needed.

4. **Given** two signed-in users with different visibility into a requestable target, **when** they view its request card, **then** each sees only permitted fields. A signed-in user who is neither requester, approver nor owning org admin cannot open the submitted record.
5. **Given** a submission from a runbook or chat workflow, **when** its stated home conflicts with the target or verified context, **then** Grafana refuses the submission before routing it.

### User Story 2 - Decide requests through existing channels (Priority: P1)

As an eligible approver, I can review a request and decide from Grafana, an email link, or an authenticated Slack action.

**Why this priority** — Service owners can respond where they already work.

**Independent Test** — Submit a request to a home requiring two approvals and decide using two independent eligible accounts.

**Acceptance Scenarios**

1. **Given** a pending request with a one-approval policy, **when** an eligible approver approves or denies it, **then** that decision is final and later actions cannot change it.
2. **Given** a two-approval policy, **when** two distinct eligible approvers approve, **then** access is granted. A denial while pending ends the request immediately.
3. **Given** a configured Slack contact point, **when** an authenticated eligible Slack actor decides, **then** the timeline attributes the decision to that actor and the posted message reflects the decision. An email link opens the request page for a signed-in decision.
4. **Given** the requester appears in the approver set, **when** the request is submitted, **then** they receive no approval solicitation and cannot contribute a decision. An eligible org admin can handle the request.

### User Story 3 - Elevate during an incident (Priority: P1)

As an on-call responder, I can request temporary org elevation and have a verified schedule authorize it under the applicable policy.

**Why this priority** — Responders can act promptly during incidents while reducing standing privileged access.

**Independent Test** — Request Editor from a dashboard as an eligible Viewer on a verified schedule, then check the role after expiry.

**Acceptance Scenarios**

1. **Given** an org has enabled elevation and delegated automatic Editor approval for a dashboard's folder, **when** an eligible current on-call responder submits, **then** the grant takes effect, with “On-call schedule” recorded in the timeline.
2. **Given** a responder is off call or the lookup fails, **when** they submit an otherwise valid request, **then** the request follows human approval.
3. **Given** a folder owner lacks authority over the requested org role, **when** they attempt to authorize it through a folder policy or decision, **then** the request requires an approver authorized by the org for that role.

### User Story 4 - Join a team (Priority: P2)

As a requester, I can ask to join a team from its page.

**Why this priority** — Team owners can manage membership through the same approval workflow.

**Independent Test** — Request Member on a team and approve as an eligible team admin.

**Acceptance Scenarios**

1. **Given** a team allows permanent membership requests, **when** a requester selects permanent membership and receives approval, **then** membership stays active until revoked.
2. **Given** a team permits timed membership only, **when** a requester opens its request form, **then** the form offers durations within policy limits.

### User Story 5 - Extend, expire or revoke access (Priority: P1)

As a grant holder, I can request more time. As an approver or org admin, I can end a grant early.

**Why this priority** — The workflow removes temporary access without disturbing independent grants.

**Independent Test** — Approve a timed grant, request an extension and revoke the grant while an independent entitlement exists.

**Acceptance Scenarios**

1. **Given** a timed grant has 15 minutes remaining, **when** the reminder is due, **then** the requester gets an Extend action that starts a linked request requiring fresh approval. Approval while the grant is active updates its end time.
2. **Given** an active grant and independent access to the same target, **when** the grant expires or an eligible actor revokes it, **then** the grant's contribution ends, independent access remains and the request reflects Expired or Revoked.
3. **Given** a temporary org role is the only change to the user's baseline role, **when** the grant ends, **then** the prior role is restored.

### User Story 6 - Configure request policy (Priority: P2)

As a home admin, I can configure approval and notifications for my resources. As an org admin or instance operator, I can control broader availability.

**Why this priority** — Local owners can use the workflow within org and instance limits.

**Independent Test** — Set an org default and a parent-folder override, then submit requests at several nested folders.

**Acceptance Scenarios**

1. **Given** a folder policy and a child without an override, **when** a request is submitted for the child, **then** the inherited policy governs it. Once the child defines its own policy, that policy governs future requests.
2. **Given** a configured on-call source, **when** an authorized administrator tests it, **then** they receive connection and matching diagnostics with sensitive values redacted.
3. **Given** instance or org settings disable new requests, **when** a signed-in user attempts to submit one in that scope, **then** the submission is refused and existing temporary grants still end.

4. **Given** a policy sets a default and a maximum, **when** a requester opens the form, **then** the default is preselected and a submission above either applicable ceiling is rejected. Disabling role elevation suppresses elevation requests while other allowed kinds remain available.
5. **Given** an administrator changes a policy and a request then goes through submission, decision, grant and reversal, **when** an operator inspects operational history, **then** each event is visible, with corresponding Enterprise audit entries where supported and request and grant measurements reflecting the lifecycle.

### Edge Cases

- Unknown, deleted or non-disclosable resources use the ordinary unavailable response. If a target disappears before approval takes effect, no grant is created and the requester sees that the request cannot be fulfilled.
- Approval attempts are counted once per actor. Concurrent decisions and retried actions produce at most one grant and one terminal decision.
- A pending extension confers no extra access. If its linked grant ends first, the extension closes and the requester must submit a fresh request.
- Overlapping grants end independently. An expiry or revoke preserves access supported by another active grant or a separate change to ordinary permissions, membership or role.
- For grants of 15 minutes or less, send the reminder when access takes effect. Permanent grants have no expiry reminder.
- A notification delivery failure leaves the request actionable in Grafana. Unverified Slack actions leave the request unchanged.

## Requirements

### Functional Requirements

- **FR-001** — Offer signed-in users, including users with basic role None, resource requests for dashboard or folder View, Edit and Admin, and data source Query, Edit and Admin. Offer team Member and org Editor or Admin requests. Provide a request action at eligible resource access errors, a team join request on the team page, and elevation from the dashboard menu and org context.
- **FR-002** — Apply cross-org resource requests in the owning org when the instance permits them. On approval, create org membership with basic role None if absent, preserve any existing basic role and add the approved resource access. When disabled, use the ordinary unavailable response for cross-org access failures.
- **FR-003** — Resolve the request home as the dashboard's containing folder, the folder itself, the data source itself or the team itself, respectively. Dashboard-context elevation uses the dashboard's folder and other elevation uses the org. Require an explicit home for UI and programmatic submissions and verify it against the target, owning org and verified request context.
- **FR-004** — Apply a direct policy, the nearest inherited folder policy, or the org default in that order. Without an applicable policy or with an empty approver list, resolve Admin holders of the home. Resolve configured users and team members as distinct individuals. Org admins retain authority to decide requests in their own org, subject to the requester exclusion.
- **FR-005** — Allow home admins and org admins to manage policies within their authority. Expose policy editing alongside Permissions on folder, team and data source pages. Policies control eligible request kinds, approvers, one or two approvals, default and maximum durations, permanent team membership, Slack contact point and optional on-call source.
- **FR-006** — Show a shared review card before submission and the submitted record with a decision timeline afterward. Show only approved disclosure fields to users lacking resource access. Subject to existing visibility, include kind, title, path, description, tags, direct dashboard titles and count for folders, data source type and distinguishing metadata, responsible admins and approvers, and notification destinations. Show the requester which approvers were contacted and where, subject to the same disclosure rules. Capture the permitted summary at submission and enforce viewer-specific disclosure on every view.
- **FR-007** — Limit request details to the requester, resolved approvers and owning org admins. Provide state-filtered My requests and approver inbox views. Notify each eligible resolved approver in-app and by email and post one Slack message to the configured contact point. Notify the requester of the outcome in-app and by email and update the Slack message after decisions.
- **FR-008** — Allow eligible approvers to decide through the request page, inbox or signed-in page reached from email. Accept Slack actions only when Grafana can verify the action's origin, freshness, message binding and actor identity, and confirm that the actor is currently eligible. Support bot-token and incoming-webhook contact points for notices, with interactive actions when verification is available. Record the actor, decision, channel and time.
- **FR-009** — Exclude the requester from human approval and deny actions on their request. For one approval, finalize on the first eligible decision. For two, require two distinct eligible approvals and finalize on any eligible denial while pending. A folder's elevation routing does not confer authority to grant an org role. Org admins must explicitly authorize any delegation for that role.
- **FR-010** — Apply approved access as ordinary Grafana permission, membership or basic role within the owning org. Show access as granted only after it takes effect and refresh permission visibility for subsequent requests after apply or revert. On expiry or early revoke by an eligible approver or org admin, remove only the grant's contribution. Record application and reversal outcomes and retry recoverable failures without duplicate or lost grants.
- **FR-011** — Default to the policy duration and enforce its maximum and the instance maximum on each request. The instance maximum defaults to eight hours and cannot exceed 24 hours. A team policy may allow permanent membership. Remind the requester 15 minutes before timed expiry and allow a linked extension requiring fresh approval. Apply approved extensions to the existing active grant within the current policy limits.
- **FR-012** — Support Grafana IRM, PagerDuty, Opsgenie (US and EU) and approved custom schedule services. Match a verified requester identity to current on-call membership. An org-authorized one-approval policy may immediately grant matching access and attribute it to “On-call schedule.” A two-approval policy follows the human workflow. Failed or ambiguous lookups follow the human workflow.
- **FR-013** — Support authorized policy source testing with sanitized diagnostics. Protect integration credentials at rest and from disclosure. Restrict custom source access to destinations explicitly approved by instance operators, apply the same restrictions to tests and live lookups, and accept only the configured on-call identity data. Default lookup result reuse to 30 seconds.
- **FR-014** — Gate the feature with accessRequests and instance enablement, off by default. Allow operators to control cross-org resource requests (on by default), timed grant ceiling, expiry processing interval (60 seconds by default) and on-call lookup reuse. Allow org admins to disable new requests, disable role elevation and set the org default policy.
- **FR-015** — Record creation, decisions, grant application, reversal and policy changes in operational history and Enterprise audit history where available. Track request volumes by kind and state, time to decision by channel, active grant count, and failed schedule lookups by source without exposing sensitive details.

### Key Entities

- **Access request** — Owning org, requester, target, home, requested entitlement and duration, justification, status, submitted resource summary, delivery references and optional link to the grant being extended.
- **Decision** — Request, actor or verified schedule, outcome, channel and time.
- **Grant** — Approved entitlement, beneficiary, start and optional end, state, and the changes attributable to that approval.
- **Approval policy** — Home, approvers, threshold, permitted kinds, durations, notification destination and optional on-call source.
- **Resource summary** — Submitted context for the target and routing, displayed according to the viewer's permissions.

## Success Criteria

### Measurable Outcomes

- **SC-001** — Median elapsed time from submission to usable access for eligible on-call requests is below one minute.
- **SC-002** — Access-seeking support tickets fall 50% in the first full quarter after GA compared with the last full quarter before GA.
- **SC-003** — Design partners reduce standing org Admin assignments 30% from their pre-rollout baseline by the end of Q3 2027.
- **SC-004** — In moderated testing, at least 90% of signed-in participants successfully submit a request from an eligible restricted link on their first attempt without contacting an admin.
- **SC-005** — In acceptance testing, every timed grant loses its grant-specific access within one configured expiry processing interval after its end under normal operation. Independently assigned access remains usable in every expiry and revoke test.

## Assumptions

- V1 excludes copy access from a colleague, Microsoft Teams actions, approval with a shortened duration, and digest emails. Each eligible approver receives immediate individual notices. Grafana Server Admin requests, identity-governance suite integrations and content approval workflows are outside scope. Existing RBAC and Permissions workflows remain available.
- The PRD gives conflicting instructions for requesters listed as approvers. Four-eyes takes precedence. The requester is skipped without recording an approval on their behalf. Schedule approval represents standing authorization by an authorized policy owner, applies only to eligible one-approval policies and never treats the requester as the deciding actor.
- If a resource's title or existence is sensitive, the ordinary access error remains. A requestable but restricted target can use a generic label and routing summary. Internal data source addresses, database and account identifiers, dashboard inventories, personal emails and private Slack channel details require independent visibility. Credentials are excluded from every card and diagnostic.
- Existing Slack contact points can deliver notifications. Interactive decisions require verified Slack identity and origin. Where that verification is unavailable, the notice links to Grafana for a signed-in decision.
- A custom schedule source is a trusted identity input, so instance operators approve its destination and org admins authorize its use for org elevation. The source test exposes status and sanitized match information. Lookup reuse cannot extend an affirmative answer beyond a known schedule boundary.
- A cross-org approval leaves the baseline None membership in place when the resource grant ends. Team membership and role elevation requests assume current membership of the owning org. Dashboards outside a folder use the org home.
- Approver eligibility is checked again at decision and revoke time. A newly added home approver is resolved for future requests. If a two-approval request lacks two eligible people, the inbox shows that it is waiting for eligible approvers, including org admins.
- An extension requests a replacement end time subject to the current maximum measured from extension approval, and must move the end time forward. The grant retains its original start time. Each separately authorized change remains effective according to its own lifetime.
- Rollout targets from the PRD are internal dogfood on 2026-12-15, design-partner preview on 2027-01-20, public preview in 13.2 on 2027-02-10, Grafana Cloud enablement from 2027-03-15 and GA in 13.4 on 2027-05-12. Slack and schedule flows depend on configured integrations. Support and design-partner measurements depend on comparable baselines.
