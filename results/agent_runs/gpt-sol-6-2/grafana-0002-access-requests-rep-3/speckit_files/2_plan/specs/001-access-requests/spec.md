# Feature Specification: Access Requests & Just-in-Time Access

**Feature Branch** — Detached checkout

**Created** — 2026-12-08

**Status** — Draft

**Input** — Access Requests PRD, revision 5, dated 2026-11-30

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request access from a resource link (Priority: P1)

A signed-in user follows a dashboard, folder, or data source link and requests the access needed to open it.

**Why this priority** — Users can ask the right owners for access directly from the link.

**Independent Test** — Open a dashboard link as a signed-in user without access, request View, and approve it as the folder admin.

1. **Given** a dashboard the requester cannot open, **when** they follow its link, **then** they see a request card with the target, available levels, policy default duration, and justification field.
2. **Given** a submitted request, **when** the approver grants it, **then** the requester receives the outcome and an open request page returns them to the dashboard once access is effective.
3. **Given** a supported link into another org and cross-org requests enabled, **when** an existing non-member's resource request is approved, **then** they join the owning org with basic role None and receive the requested permission.

### User Story 2 - Decide where approvers work (Priority: P1)

Owners review and decide requests through Grafana, an email link, or Slack.

**Why this priority** — Routing to owners reduces the time users spend locating an approver.

**Independent Test** — Configure a production folder with two approvers and a Slack contact point, then submit a request and decide it across channels.

1. **Given** two approvals are required, **when** an eligible approver approves from Slack, **then** a partial approval is recorded and access remains pending until a different eligible approver approves.
2. **Given** a pending request, **when** an eligible approver denies it through Grafana or from the email link, **then** the request is denied, the requester is notified, and any posted Slack card reflects the outcome.
3. **Given** the requester is also an admin or policy approver, **when** they submit or attempt to decide the request, **then** they receive no approval prompt and their decision does not count.

### User Story 3 - Elevate during an incident (Priority: P1)

An on-call responder requests temporary org Editor or Admin access in the context of the affected service.

**Why this priority** — Responders can start incident work without waiting for a manual decision where policy permits auto-approval.

**Independent Test** — Submit a two-hour Editor request from a dashboard under an on-call policy and verify the role while on call and after expiry.

1. **Given** that the responder is on call and the policy requires one approval, **when** they submit an eligible elevation request, **then** Grafana records an On-call schedule approval and applies the requested role.
2. **Given** a lookup failure, an absent match, or a two-approval policy, **when** the same request is submitted, **then** it proceeds to human review.

### User Story 4 - Join a team (Priority: P2)

A user requests Member access from a team's page.

**Why this priority** — Users can request membership from the people responsible for the team.

**Independent Test** — Request membership under a policy that allows permanent membership, then approve as a team admin.

1. **Given** the policy permits permanent membership, **when** the request is approved, **then** the user becomes a team member with no scheduled expiry.
2. **Given** a time-limited-only policy, **when** the user requests membership, **then** the available durations respect the policy and instance limits.

### User Story 5 - Extend or end a grant (Priority: P2)

Requesters can ask to extend active grants, and approvers can revoke grants early.

**Why this priority** — Temporary access ends automatically while ongoing work can receive a fresh review.

**Independent Test** — Approve a temporary grant, request an extension from its reminder, then revoke it after extension approval.

1. **Given** an active temporary grant, **when** the remaining time reaches fifteen minutes, **then** the requester receives a reminder with an Extend action that opens a linked request.
2. **Given** a valid extension is approved while the grant is active, **when** its end time moves, **then** the same grant remains active until the new end time.
3. **Given** independent access was added during a grant, **when** the grant expires or is revoked, **then** only the grant's contribution is removed and the request reflects the ending reason.

### User Story 6 - Configure approval policy (Priority: P2)

Home admins and org admins configure who decides, what access can be requested, and how approvals are routed.

**Why this priority** — Owners can tailor approval and duration rules to their services.

**Independent Test** — Set a parent folder policy, preview a request in a child folder, then set a child override and preview again.

1. **Given** a child folder has no local policy, **when** a request is submitted there, **then** it uses the nearest inherited folder policy.
2. **Given** a child folder has its own policy, **when** a request is submitted there, **then** the child's approvers, permitted kinds, durations, and notification settings apply.
3. **Given** an authorized policy administrator, **when** they test an on-call source, **then** they see the status and a safely redacted response suitable for checking the schedule mapping.

### Edge Cases

- Unknown, disabled, or ineligible targets return a generic unavailable outcome. An ambiguous link requires unambiguous org context before a request can proceed.
- A home with too few eligible approvers escalates to eligible org admins. If there are still too few, the request stays pending and displays the routing problem.
- Duplicate or concurrent decisions cannot count twice, reverse a final decision, or apply multiple grants for one request.
- A pending extension cannot revive an expired or revoked grant. A requester who still needs access can submit a fresh request.
- Removing one of several overlapping grants preserves the contributions of any other active grant and independent changes.
- If applying access fails, the request does not report access as ready. If cleanup fails, the system retries and records the failure until access has been reconciled.
- Disabling new requests leaves existing grants subject to expiry and early revocation.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Grafana MUST accept requests from any signed-in instance user, including users with basic role None and users outside the owning org where cross-org requests are enabled. It MUST offer dashboard and folder View, Edit, or Admin, data source Query, Edit, or Admin, team Member, and org Editor or Admin elevation. Requests require a target, level or role, selected duration, and short justification.
- **FR-002** — Grafana MUST offer the request page at the dashboard, folder, and data source access-error entry points, team membership on the team page, and elevation from the dashboard menu and elsewhere in Grafana. Requesters MUST be able to preview the request and track its state in My requests.
- **FR-003** — Resource requests MUST belong to the target's owning org. When cross-org requests are allowed, approval of a resource request for a non-member MUST create membership with basic role None and apply only the approved permission. When disabled, an out-of-org request MUST be unavailable.
- **FR-004** — Grafana MUST route dashboard requests to the containing folder, folder and data source requests to the target itself, team requests to the team, dashboard-context elevation to the dashboard's folder, and other elevation to the org. Requests submitted through Grafana and by authorized automation MUST supply the home explicitly. Grafana MUST validate it against the target and context in the owning org.
- **FR-005** — Grafana MUST support folder, team, data source, and org default policies. The nearest folder policy applies through inheritance. The org default applies when no applicable home policy exists. In the absence of explicit approvers, home admins are selected, with org admins as fallback. Org admins can decide requests in their own org regardless of the configured approver list. Configured teams resolve to individual eligible approvers.
- **FR-006** — Home admins and org admins MUST be able to manage applicable policies, including approver users and teams, one or two required approvals, allowed kinds, default and maximum durations, permanent team membership eligibility, a Slack contact point, and an optional on-call source. Folder, team, and data source policy controls MUST be available beside Permissions. Org admins MUST be able to disable requests or role elevation for their org and manage its default policy.
- **FR-007** — The preview and submitted request MUST share a card that shows target context, requested access where available, policy limits, and routing information. Grafana MUST preserve a submission-time summary and show an authorized timeline with decision actors, outcomes, timestamps, and channels. Before access, the card MUST show only target and routing details approved for disclosure to that viewer. Access to permission-protected target content, data source connection settings, and contact details requires separate authorization.
- **FR-008** — Only the requester, resolved approvers, and org admins for the owning org MUST be able to view a submitted request. The inbox MUST show eligible requests and support state filtering. Only eligible resolved approvers and org admins MUST be able to decide or revoke. The requester MUST never decide their own request, including when they hold an admin role. Org and home authorization MUST apply consistently to interactive and automated operations.
- **FR-009** — With one approval required, the first valid decision MUST settle the request. With two required, two distinct eligible approvers MUST approve, while any eligible denial before final approval MUST settle it as denied. Grafana MUST record decisions from the request page, inbox, email link, and verified Slack interaction with their channel. Email links MUST open the Grafana request page for authenticated review and decision.
- **FR-010** — Grafana MUST notify eligible approvers in-app and by email and post one card to the policy's configured Slack contact point. It MUST omit the requester from approval prompts. Decisions MUST notify the requester by email and in-app and update the existing Slack card where present.
- **FR-011** — Slack notifications MUST reuse existing alerting contact points. Interactive buttons MUST require a verified Slack interaction and a verified mapping to an eligible Grafana user in the owning org. Where verification cannot be established, the card MUST direct approvers to the authenticated Grafana request page.
- **FR-012** — On approval, Grafana MUST apply the requested managed resource permission, team membership, or basic role with ordinary Grafana authorization behavior. Access changes MUST be visible on the next authorization check after successful application or removal. Grafana MUST record enough grant history to reconcile its changes and preserve pre-existing and separately granted access.
- **FR-013** — Default duration MUST come from applicable policy. The chosen duration MUST be positive and at or below both policy and instance limits. The instance limit defaults to eight hours and has a hard ceiling of 24 hours. Permanent access MUST be available only for team membership with explicit policy permission.
- **FR-014** — Grafana MUST regularly remove expired grants, on a 60-second cadence by default. Expiry or early revocation MUST remove grant-created permissions or memberships and restore a basic role when the grant still controls it. Grafana MUST retain independent access changes and record the resulting Expired or Revoked state.
- **FR-015** — Grafana MUST remind the requester fifteen minutes before a temporary grant ends, or immediately for a shorter grant. Extend MUST open a linked request for the same access and repeat approval. An approved extension of a still-active grant MUST update the existing end time within applicable limits.
- **FR-016** — Policies MUST support Grafana IRM, PagerDuty, Opsgenie in US or EU regions, and authorized custom schedule sources with configurable email extraction and optional credentials. Grafana MUST protect credentials in storage and redact them from displayed test results and logs. Custom sources MUST be limited to destinations authorized by the instance operator. Policy admins MUST be able to test a configured source and see its status and a redacted response. Schedule results are reusable for 30 seconds per policy by default.
- **FR-017** — For eligible single-approval requests with a verified current on-call match, Grafana MUST record On-call schedule as approver and apply access without human intervention. Unavailable, stale, ambiguous, and nonmatching results MUST fall back to human review. Two-approval policies MUST retain both human approvals.
- **FR-018** — The feature MUST be gated by the accessRequests toggle and an instance setting that defaults off. Operators MUST be able to control the instance duration cap, cross-org requests (default on), expiry check cadence, and schedule freshness window.
- **FR-019** — Grafana MUST expose request counts by kind and state, decision times by channel, active grant counts, and on-call lookup errors by source. It MUST record creation, decisions, grant application and removal, and policy changes in access request logs and in the Enterprise audit log where available.

### Key Entities

- **Access request** — Owning org, requester, target, home, access level or role, justification, duration, state, summary, notification destinations, and optional linked grant.
- **Decision** — A request's approval or denial, eligible reviewer or verified schedule, channel, and time.
- **Access grant** — Request, grantee, applied changes and prior access, start and optional end times, and active, ended, or revoked status.
- **Approval policy** — Home, routing rules, required decision count, request kind and duration limits, notification destination, and optional schedule source.
- **Resource summary** — Viewer-authorized target context and routing information captured when a request is submitted.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Median time from submitting an eligible on-call request to usable access is under one minute.
- **SC-002** — Access-seeking support tickets fall by 50% in the first quarter after GA compared with the preceding quarter, using the same ticket classification.
- **SC-003** — Standing org Admin assignments at participating design partners fall by 30% by the end of Q3 2027 compared with their pre-rollout baseline.
- **SC-004** — In preview usability testing, at least 90% of participants who start from a supported restricted resource link submit a valid request on the first attempt without contacting an admin.
- **SC-005** — In acceptance testing with healthy dependencies and the default cadence, all temporary grants are removed within 60 seconds of expiry while independent access remains effective.

## Assumptions

- Four-eyes approval takes precedence over recording an approval for the requester. Schedule approval is the explicit automated exception for policies requiring one approval.
- Before authorization, the request card can show disclosure-approved resource identity and safe owner or routing labels. Descriptions, tags, folder contents, data source type and connection metadata, admin identities and email addresses, and Slack destination details require appropriate disclosure authorization. Request history uses the same viewer-specific rules.
- Slack workspace, action, and actor identity must be verified before in-message decisions. Existing contact points that cannot establish verification retain notifications and authenticated Grafana decision links. Custom on-call destinations require operator authorization, including where the destination is private.
- Cross-org access covers resource links. Team membership and org elevation require existing membership in the owning org. Cross-org membership created with role None persists after the resource grant ends. Root-level dashboards use the org as home.
- Policy and eligibility rules are captured at submission for routing and approval count. Eligibility is checked again at decision time, and existing grant expiry continues when new requests are disabled. An extension adds approved time to the existing end, capped by policy and instance limits measured from extension approval.
- Copying a colleague's access, Microsoft Teams actions, approver-edited durations, and digest emails are deferred. Server Admin requests, external identity governance, content-change approvals, and redesigning existing permissions or custom roles are outside scope.
- Rollout follows the PRD milestones of internal dogfood on 2026-12-15, design-partner preview on 2027-01-20, public preview in 13.2 on 2027-02-10, Cloud rollout from 2027-03-15, and GA in 13.4 on 2027-05-12. Integrations depend on configured Slack contact points and accessible schedule sources.
