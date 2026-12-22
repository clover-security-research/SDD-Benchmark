# Feature Specification: Access Requests & Just-in-Time Access

**Feature Branch** | Detached checkout  
**Created** | 2026-12-08  
**Status** | Draft  
**Input** | Access Requests PRD, revision 5 (IAM-2210)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request access from a resource link (Priority: P1)

A signed-in user can request access directly from a dashboard, folder, or data source link, including links to resources in another organization.

**Why this priority** — Users can ask the right owners without tracking them down manually.

**Independent Test** — Open a restricted dashboard as a signed-in nonmember, submit a request, and approve it as a folder admin.

**Acceptance Scenarios**

1. **Given** a signed-in user with insufficient access, **when** they open a supported resource link, **then** they can choose an allowed level and duration, give a justification, and see the approval route after submission.
2. **Given** a permitted cross-org request, **when** it is approved, **then** the requester joins the resource's organization at basic role None, gains the requested access, and the dashboard opens automatically if the request page is still open.

### User Story 2 - Decide requests from Grafana, email, or Slack (Priority: P1)

An approver can decide a request from the Grafana inbox or detail page, follow an email link to that page, or use Slack buttons.

**Why this priority** — Owners can respond where they receive the request.

**Independent Test** — Submit a request under a two-approval policy and decide it using two different channels.

**Acceptance Scenarios**

1. **Given** a two-approval policy, **when** one eligible approver approves and a second distinct eligible approver approves via Slack, **then** the grant takes effect after the second decision and the timeline identifies both actors and channels.
2. **Given** a pending request, **when** an eligible approver denies it, **then** it closes without a grant, the requester gets email and in-app updates, and the Slack message reflects the outcome.
3. **Given** a requester who is also an approver, **when** they submit or attempt a decision, **then** they receive no approval notification and their own action contributes no approval.

### User Story 3 - Elevate during an incident (Priority: P1)

An on-call responder can request a temporary org Editor or Admin role from a dashboard's Request elevation action.

**Why this priority** — Incident responders can begin work without waiting for a human approval.

**Independent Test** — Use a schedule with one eligible responder and compare that person's request with one from an off-call colleague.

**Acceptance Scenarios**

1. **Given** an enabled single-approval policy and a verified on-call requester, **when** the requester asks for permitted elevation from a dashboard, **then** the dashboard folder's policy applies, access becomes usable within a minute, and the timeline credits On-call schedule.
2. **Given** a requester who cannot be verified on call, **when** they submit an eligible request, **then** the request follows the human approval route.

### User Story 4 - Join a team (Priority: P2)

A signed-in user can request Member access from a team's page.

**Why this priority** — Team administrators control who joins their teams, including temporary members.

**Independent Test** — Submit a team request, approve it as a team admin, and check the membership against the selected duration.

**Acceptance Scenarios**

1. **Given** a team policy that allows permanent membership, **when** an eligible approver approves a permanent Member request, **then** the requester joins without a scheduled expiry and an eligible approver can still revoke the grant.
2. **Given** a team policy that permits only temporary membership, **when** a requester chooses a duration, **then** the permanent option is unavailable.

### User Story 5 - Extend, expire, or revoke access (Priority: P1)

A requester can ask to extend a grant. Approvers and org admins can end it early.

**Why this priority** — Temporary access ends automatically and responders can request extra time when needed.

**Independent Test** — Start with an active temporary grant and independent access, then exercise the reminder, extension, expiry, and revocation.

**Acceptance Scenarios**

1. **Given** a grant approaching expiry, **when** the requester selects Extend from the reminder, **then** a linked request opens with the same access and approval of that request updates the existing grant's end time.
2. **Given** an active grant and access independently granted during its window, **when** it expires or is revoked, **then** the feature removes its own access, preserves the independent access, and shows the matching terminal state.

### User Story 6 - Set approval policies (Priority: P2)

Home admins manage local policies and org admins manage organization settings.

**Why this priority** — Ownership and approval requirements vary by service and resource.

**Independent Test** — Configure a parent folder, a child override, and an org default, then submit requests against each and test an on-call source.

**Acceptance Scenarios**

1. **Given** a parent folder policy and a child without an override, **when** a request uses the child as home, **then** it inherits the nearest parent policy. Saving a child policy changes routing for subsequent requests.
2. **Given** an admin and another signed-in user without policy privileges, **when** both try to edit a policy or test its source, **then** only the admin can perform those actions.

### Edge Cases

- An invalid, ambiguous, or deleted target yields a generic unavailable state and cannot receive a grant. Cross-org requests are unavailable when disabled by the instance operator.
- If resolved home approvers cannot meet the threshold, route to eligible org admins as fallback. If too few eligible people remain, keep the request pending and surface the routing problem.
- Duplicate and concurrent decisions count an eligible actor once and produce at most one terminal outcome and one grant. A repeated revoke has no additional effect.
- If a source is unavailable or returns an invalid response, continue with human approval. An unavailable notification channel leaves the request accessible in Grafana.
- If the grant ends before an extension is approved, the extension closes without restoring access. A fresh request can be submitted.
- If access cannot be applied or reverted, surface the failure to operators and retry safely. Display approval only after access is applied and display expiry or revocation only after it is removed.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Grafana MUST offer dashboard and folder View, Edit, or Admin, data source Query, Edit, or Admin, team Member, and temporary organization Editor or Admin elevation. Server Admin, external identity-governance workflows, and content change approvals are outside scope.
- **FR-002** — Signed-in users, including users with basic role None and nonmembers, MUST be able to preview and request access to eligible targets. Resource request pages MUST replace access-denied or concealed not-found states for eligible links. Collect the target, level or role, duration, justification, and approval home.
- **FR-003** — A cross-org resource request MUST belong to the resource's organization. On approval, add a nonmember at basic role None and apply the requested access. Operators MUST be able to disable cross-org requests.
- **FR-004** — Grafana MUST use the containing folder for dashboards, the target itself for folders, data sources, and teams, and the dashboard's folder for dashboard-originated elevation. Other elevation and dashboards without a folder use the org. Interactive and automated submissions MUST declare their home and Grafana MUST validate it against the target and origin.
- **FR-005** — Grafana MUST resolve configured users and team members under the effective policy. Local policy takes precedence, followed by the nearest inherited folder policy and the org default. An empty approver list or missing effective policy uses home admins. Org admins can decide any request in their org subject to the four-eyes rule.
- **FR-006** — A home admin or org admin MUST be able to set approvers, one or two required approvals, default and maximum duration, allowed kinds, a Slack contact point, an on-call source, and permanent membership eligibility for teams. Home admins MUST be able to manage policies next to the applicable Permissions tab.
- **FR-007** — The shared card MUST show the requested target, access and duration, policy routing, submission status, and decision timeline. Before access, expose only approved request-safe labels and routing information. With existing read permission, show the available title, folder path, description, tags, direct dashboard count and titles for folders, and data source type. Owners' contact details, Slack routing details, and connection metadata require explicit permission to view them. Keep a submission-time summary and apply the same disclosure rules when showing it later.
- **FR-008** — Grafana MUST restrict request detail to the requester, resolved approvers, and org admins, and restrict decisions and early revocation to resolved approvers and org admins. The signed-in user's inbox and My requests MUST respect those scopes and support filtering by state.
- **FR-009** — Grafana MUST allow decisions on the request page and inbox, from email links to the authenticated request page, and from authenticated Slack actions. With one required approval the first valid decision wins. With two, distinct approvals count once each and any valid denial while pending closes the request. The requester MUST have zero decision votes even as an org admin.
- **FR-010** — On submission, Grafana MUST notify resolved eligible approvers in app and by email and send one Slack message when a contact point is configured. Decisions MUST notify the requester by email and in app and update the posted Slack message with the outcome and applicable actor and duration. The timeline MUST identify each accepted decision and its channel.
- **FR-011** — Slack MUST reuse existing contact points. Bot-token and incoming-webhook deliveries can offer approval buttons when authenticated interaction and verified identity are available. Grafana MUST verify action authenticity, freshness, message binding, and the actor's eligibility before accepting a decision. Contact points without authenticated interaction MUST provide a link to the Grafana request page.
- **FR-012** — Single-approval policies MUST support immediate approval when Grafana verifies the requester is currently on call for that home. Record On-call schedule as the actor and use human decisions when verification fails or the policy requires two approvers.
- **FR-013** — Supported sources MUST include Grafana IRM, PagerDuty, Opsgenie in US and EU regions, and approved custom schedule endpoints with configurable email selection and optional protected credentials. Only authorized policy managers MUST be able to test permitted sources. Show status and a sanitized result. Apply the same destination restrictions to lookups and tests, including redirects. Protect credentials in storage and exclude them from results and logs.
- **FR-014** — Upon approval Grafana MUST apply ordinary resource permission, team membership, or basic role changes, effective on the requester's next action. Revert the grant's own contribution on expiry or revocation, restoring the prior role when the grant still controls it and preserving independently assigned or overlapping access.
- **FR-015** — The request form MUST start at the policy default duration and enforce the policy maximum within the instance cap. The instance cap defaults to eight hours and cannot exceed 24 hours. Temporary access MUST end automatically within one configured expiry check interval, which defaults to 60 seconds.
- **FR-016** — Grafana MUST send an extension reminder 15 minutes before expiry, or immediately for shorter grants. Extension requires a new linked request through normal approval and moves the existing end time when approved while the grant is active. Measure the extension duration from approval and require the result to move the current end time forward.
- **FR-017** — The feature MUST be gated by the Access Requests toggle and instance setting, disabled by default on self-managed instances. Org admins MUST be able to turn off new requests, disable role elevation, and set the org default policy. Disabling intake MUST leave expiry and authorized cleanup operational. Cross-org requests default to enabled and on-call result reuse defaults to 30 seconds per policy.
- **FR-018** — Operators MUST be able to monitor request counts by kind and state, time to decision by channel, active grant count, and lookup errors by source. Grafana MUST log request creation, decisions, grant application and removal, and policy changes, and record them in the Enterprise audit log where available.

### Key Entities

- **Access request** — Requester, owning organization, target, approval home, access level or role, duration, justification, state, protected target summary, and notification references. States include pending, approved, denied, expired, revoked, and cancelled.
- **Decision** — Approval or denial, actor or on-call attribution, channel, and time, linked to the request.
- **Grant** — Effective access, beneficiary, originating request, applied change, start and optional end, and active, ended, or revoked state. Extensions reference this grant.
- **Approval policy** — Rules attached to a home, including eligible approvers, thresholds, duration bounds, allowed kinds, notification destination, and optional schedule source.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Verified on-call responders using eligible single-approval policies can use granted access within one minute of submission in acceptance testing. Production median time from submission to usable access is under one minute for the same cohort.
- **SC-002** — Access-related help tickets fall 50% in the first quarter after GA compared with the prior equivalent quarter for the same ticket category.
- **SC-003** — Standing org Admin assignments at design partners fall 30% from their pre-rollout baseline by the end of Q3 2027.
- **SC-004** — At least 90% of participants in acceptance sessions submit a request from a restricted link on their first attempt without contacting an admin.
- **SC-005** — All expiry and revocation acceptance cases remove the grant's access and preserve independent access.

## Assumptions

- Four eyes takes precedence over the PRD's self-approval notification language. On-call schedule approval applies to single-approval policies. Two-approval policies require two eligible humans.
- Request-safe resource labels are limited to metadata the owning organization explicitly approves for disclosure to signed-in users. Unknown targets and targets with no approved labels use generic messaging. This takes precedence over showing unrestricted owner, connection, or folder details in previews.
- Slack actions require verified provenance and actor identity. Contact points that cannot establish both use authenticated Grafana links. Custom schedule endpoints require operator-approved destinations and sanitized test output.
- When independent access overlaps an active grant, the user retains the effective union. Any organization membership added solely for a cross-org grant is removed once no independent membership or active grant needs it.
- Copying a colleague's access, Microsoft Teams buttons, shortening a request during approval, and digest email are deferred. Approvers decide the requested duration and notifications are per request.
- Root-level dashboard requests use the org home. Permanent team membership requires explicit policy permission. The cancelled state covers a pending request that becomes ineligible, including a stale extension. Requester cancellation is outside v1.
- Dependencies include existing Grafana permission management, team and organization membership, email and in-app delivery, Slack contact points, and configured schedule providers.
- PRD rollout targets are internal dogfood on 2026-12-15, design-partner preview on 2027-01-20, public preview in 13.2 on 2027-02-10, Grafana Cloud enablement from 2027-03-15, and GA in 13.4 on 2027-05-12.
