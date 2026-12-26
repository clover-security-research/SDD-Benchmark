# Feature Specification: Access Requests & Just-in-Time Access

**Feature Branch**: Detached checkout (feature directory `001-access-requests`)  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: IAM-2210, approved Access Requests PRD, revision 5

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask the owner from a blocked link (Priority: P1)

Ines wants to open a dashboard without first finding the person who manages it.

**Why this priority**: This removes the manual search that drives support tickets.

**Independent Test**: Give a signed-in user with no permissions a restricted dashboard link and have its folder admin decide in Grafana.

**Acceptance Scenarios**:

1. **Given** a valid blocked link, **when** Ines selects Edit, accepts the suggested duration and explains why, **then** she sees the pending request, recipients and destinations, and the folder admin sees it in the inbox.
2. **Given** that page remains open, **when** the admin approves, **then** the dashboard opens automatically with Edit. A denial instead leaves access unchanged and shows the decision.
3. **Given** an enabled cross-organization link and no membership, **when** the owner approves, **then** Ines joins the owning organization with role None and receives only the requested permission.

### User Story 2 - Decide from any supported channel (Priority: P1)

Jonas wants to review the exact scope and answer from Slack, email or Grafana.

**Why this priority**: Consistent decisions protect production access across channels.

**Independent Test**: Use a pending request requiring two people and two eligible reviewers.

**Acceptance Scenarios**:

1. **Given** Jonas approves in Slack, **when** he also approves through an email link, **then** the request still has one vote and no grant.
2. **Given** one approval, **when** another reviewer approves in the inbox, **then** one grant starts and Slack shows the outcome, actor and duration. A denial instead closes the request immediately.
3. **Given** the requester belongs to the reviewing team, **when** reviewers are selected, **then** the requester receives no approval invitation and cannot contribute a vote.

### User Story 3 - Elevate during an incident (Priority: P1)

Kemal needs two hours as organization Editor while on call for Payments.

**Why this priority**: Incident response currently loses a median of 23 minutes waiting for access.

**Independent Test**: Compare two Viewers requesting elevation from the same dashboard with only one on the current schedule.

**Acceptance Scenarios**:

1. **Given** Payments has enabled automatic approval, **when** the scheduled Viewer requests Editor, **then** the timeline credits “On-call schedule”, Editor works across the organization and Viewer returns after two hours.
2. **Given** the other Viewer submits or the schedule is unavailable, **when** eligibility cannot be confirmed, **then** human review begins without elevation.

### User Story 4 - Extend or end access (Priority: P1)

Ravi needs team membership for a project and may need additional time.

**Why this priority**: Reliable removal lets owners replace standing privileges.

**Independent Test**: Start with a temporary Member grant and exercise extension, expiry and early revocation separately.

**Acceptance Scenarios**:

1. **Given** a team permits timed membership only, **when** Ravi requests Member from its page, **then** team admins receive a timed request and permanent membership is unavailable.
2. **Given** a reminder fifteen minutes before expiry, **when** Ravi selects Extend, **then** a linked request opens and only fresh approval moves the original end time.
3. **Given** an independent permission added during membership, **when** a reviewer revokes membership or it expires, **then** the independent permission remains and the request shows Revoked or Expired respectively.

### User Story 5 - Configure local review (Priority: P2)

Owners want to choose reviewers and schedules within organization and instance limits.

**Why this priority**: Default routing works before owners customize it.

**Independent Test**: Configure a parent folder and compare a child with and without an override.

**Acceptance Scenarios**:

1. **Given** a parent requires two reviewers, **when** a child admin sets a one-reviewer policy, **then** only that subtree changes and siblings still require two.
2. **Given** a data source admin, **when** they test a schedule and configure Query requests, **then** they see the test result and can save valid settings only within their authority.
3. **Given** elevation is disabled organization-wide, **when** a folder allows elevation, **then** all elevation submissions there remain blocked.

### Edge Cases

- Missing, deleted or ambiguous targets never produce grants. Recheck ownership and routing before applying access. Require a fresh request if the home changed.
- Concurrent final decisions produce one outcome. Repeated actions cannot duplicate votes, grants or extensions. Late decisions cannot revive ended grants.
- If eligible reviewers are insufficient, show the shortfall and direct participants to organization admins. Never lower the threshold.
- Notification failures leave the inbox usable. Failed application must not report usable access. Retry incomplete cleanup and expose outstanding failures to operators.
- Pending or denied extensions do not delay expiry. For grants of fifteen minutes or less, offer Extend immediately.

## Requirements *(mandatory)*

### Functional Requirements

#### Entry and scope

- **FR-01** — Any signed-in instance user, including users with role None and nonmembers, must be able to preview and request eligible access. Show the request page in place of permission or not-found errors for existing inaccessible dashboards, folders and data sources identified by UID. Preserve normal navigation for authorized users.
- **FR-02** — Offer View, Edit or Admin on dashboards and folders, Query, Edit or Admin on data sources, Member on team pages, and organization Editor or Admin through Request elevation in the dashboard menu or elsewhere in Grafana.
- **FR-03** — Show a shared card before submission and retain its submission snapshot. Include kind, title, folder path, description, tags, direct dashboard count and titles for folders, and type, URL, database and username for data sources. Identify current admins by name, login and email, resolved reviewers and destinations including contact point name and Slack channel name and ID. Apply the disclosure limits in Assumptions.
- **FR-04** — Require a target, applicable level or role, explicit routing home, duration and short nonblank justification for both interactive and automated submissions. Show the policy default and reject invalid combinations, disallowed kinds and nonpositive or excessive timed durations.
- **FR-05** — Resolve links in the owning organization. When cross-organization requests are disabled, block foreign previews and submissions. Otherwise add missing membership at None only upon approval and preserve existing roles for resource grants.

#### Routing and administration

- **FR-06** — Verify the supplied home against the target and organization. Use the containing folder for dashboards, the target itself for folders, data sources and teams, the originating dashboard’s folder for contextual elevation and the organization for other elevation. Reject inconsistent homes.
- **FR-07** — Use the nearest folder policy up the hierarchy, or the team’s or data source’s own policy as applicable, then the organization default. Without explicit reviewers, resolve Admin holders of the actual home. Expand named users and teams, remove duplicates and exclude the requester. Organization admins can always decide within their organization subject to the same independence rule.
- **FR-08** — Home admins and organization admins may manage that home’s policy next to Permissions. Support reviewers, one or two required approvals (default one), allowed kinds, default and maximum duration, optional Slack contact point from the same organization, optional on-call source and permanent membership for teams only.
- **FR-09** — Enforce default duration ≤ policy maximum ≤ instance maximum. Default the instance maximum to eight hours with a hard ceiling of 24 hours. Only operators control instance enablement, maximum, cleanup interval, cross-organization requests (default on) and schedule freshness.
- **FR-10** — Gate availability on the accessRequests toggle and instance enablement (off by default, Cloud enablement targeted for March 15, 2027). Under Administration → Users and access → Access requests, only organization admins can disable requests or elevation for their organization and set its default policy. Disabling blocks new grants and extensions while preserving cleanup and revocation.

#### Review and notifications

- **FR-11** — Provide My requests and an Access requests inbox filterable by state and participant role. Restrict details and timeline to the requester, eligible reviewers and owning organization admins. Show each decision’s actor, time, channel and outcome.
- **FR-12** — Notify every eligible resolved reviewer in-app and by email for human review and post one message to the configured Slack destination. Allow decisions on the page, in the inbox, through email links opening the page, and through Slack Approve and Deny buttons. Opening a link alone never decides.
- **FR-13** — Check current decision authority on every channel. For one approval the first valid decision wins. For two, require two distinct approvals and let any valid denial while pending end review. Never count a requester’s vote, including an organization admin’s. Notify the requester in-app and by email on each decision and update the Slack message with progress or outcome, actor and duration.
- **FR-14** — Support bot and incoming-webhook Slack destinations. Check configured signing secrets, match the posted request, channel and message, and associate the verified Slack actor by email from Slack or its directory with exactly one eligible Grafana user. Record direct decisions as Slack. Require signed-in confirmation if origin or identity cannot be established. Reject invalid signatures and mismatched messages.

#### On-call access

- **FR-15** — At submission, check the effective policy’s current schedule against the requester’s verified email. A confirmed match immediately satisfies review, including a two-person threshold, with “On-call schedule” as actor. Absence, errors, stale results or ambiguous matches require normal human review.
- **FR-16** — Support Grafana IRM, PagerDuty, Opsgenie US and EU, and custom HTTP(S) schedules with optional headers and a configurable path to the email list. Reuse results only for the same unchanged policy for up to 30 seconds by default. Protect stored credentials and header values from disclosure.
- **FR-17** — Let authorized policy managers use Test source to see status and a response body with secrets removed, using the same destination restrictions and lookup behavior as live requests. Testing never grants access.

#### Grant lifecycle and oversight

- **FR-18** — Start the approved window when access takes effect. Apply ordinary managed permissions, team membership or basic role changes with the same effects as standing access. Approval authorizes application even when the reviewer cannot directly administer the target. Changes must be visible on the next access check after application or removal.
- **FR-19** — Check for expiry every 60 seconds by default. Allow eligible reviewers and organization admins to revoke active grants early from the request page. Remove only grant-created access, restore the previous basic role and preserve independent changes and remaining overlapping grants. Permanent team grants remain revocable.
- **FR-20** — Remind timed recipients 15 minutes before expiry. Extend must start a new linked request for identical access under current policy. Approval adds the approved duration to the active grant’s end once, without creating another entitlement.
- **FR-21** — Distinguish Pending, Approved, Denied, Expired, Revoked and Cancelled requests. Record creation, decisions, application, removal and policy changes in server history and Enterprise audit history with time, actor, organization and affected item. Exclude secrets.
- **FR-22** — Operators must be able to measure request counts by kind and state, decision times by channel, active grants and schedule lookup failures by source.

### Key Entities

- **Access request** — One requester’s proposed access in one organization, with justification, home, summary snapshot, notifications, state, dates and optional link to an existing grant.
- **Approval policy** — Rules attached to a home governing eligible requests, reviewers, thresholds, time limits, destinations and schedule.
- **Decision** — A dated vote or schedule approval tied to a request, actor and channel.
- **Grant** — The effective access, recipient, originating request, active window, status and record of changes needed for precise restoration.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** — Median time from submission to usable access for confirmed on-call responders is under one minute.
- **SC-02** — In the first full quarter after GA, access-help tickets fall at least 50% relative to the preceding equal-length pre-GA period.
- **SC-03** — By September 30, 2027, design partners collectively have at least 30% fewer standing organization Admin assignments than immediately before adoption.
- **SC-04** — In usability trials, at least nine of ten blocked users submit without help and correctly identify who will review their request.
- **SC-05** — Across acceptance trials, every timed grant ends within one configured cleanup interval of expiry under normal operation, all independent rights survive, and zero requester votes count.

## Assumptions

- The four-eyes goal overrides the conflicting instruction to record requester approval. Independent schedule verification is the sole automatic exception. Organization admins provide fallback when local reviewers are absent. Root dashboards use the organization home.
- The PRD’s full summary is subject to existing disclosure rights. Show restricted viewers a target reference, permitted identifying details and reviewer or destination labels. Withhold unauthorized inventory, connection details, personal contacts and channel identifiers. Never expose embedded credentials.
- A request and channel match alone cannot establish Slack identity. Legacy destinations retain buttons with signed-in confirmation when verification is unavailable. Custom schedule destinations must be operator-permitted, including explicitly approved internal services.
- Without configured limits, use the instance maximum as the suggested and maximum duration. Timed limits apply per approved window. Membership at None persists after cross-organization resource expiry. Cancelled covers requests invalidated before decision, such as deleted targets.
- Version one uses immediate individual emails, fixed requested durations and no copying a colleague’s rights or Microsoft Teams actions. Server Admin, changes to existing permission management or custom roles, external governance suites and content approvals are excluded.
- Delivery depends on existing identity, permission, team, organization, notification and audit capabilities, plus configured Slack and schedule providers where selected. Release targets are public preview in 13.2 on February 10 and GA in 13.4 on May 12, 2027. The usability threshold and comparison baselines are proposed measurement conventions.
