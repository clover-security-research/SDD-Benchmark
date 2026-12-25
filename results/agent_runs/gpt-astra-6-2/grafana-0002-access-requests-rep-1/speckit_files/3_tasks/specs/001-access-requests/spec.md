# Feature Specification: Access Requests & Just-in-Time Access

**Feature Branch**: No branch assigned (detached checkout)  
**Created**: 2026-12-24  
**Status**: Draft specification for approved epic IAM-2210  
**Input**: Access Requests PRD, revision 5, 2026-11-30

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a shared dashboard (Priority: P1)

Ines follows a dashboard link. From the page where she would have seen a permission error, she can ask for exactly the level she needs, explain why, and see who will decide. This is the primary journey for reducing access-related support tickets.

**Independent Test** — Share a restricted dashboard link with a signed-in Viewer and have its folder admin answer the resulting request.

1. **Given** Ines lacks View, **when** she follows the link, **then** she sees the request card, available levels and policy default duration. Submitting shows the approvers and notification destinations.
2. **Given** one approval is required, **when** the folder admin approves in Grafana, **then** the dashboard opens automatically for Ines and she receives email and in-app confirmation.
3. **Given** Ines belongs only to another org on the instance, **when** cross-org requests are enabled, **then** the owning org handles the request. Approval creates membership with basic role None and grants the requested dashboard permission. Denial creates neither.

### User Story 2 - End or extend temporary access (Priority: P1)

An owner can give access during an incident knowing it will end. A responder who needs longer can ask before the window closes.

**Independent Test** — Start with an active two-hour grant and observe separate runs for expiry, extension and early revocation.

1. **Given** fifteen minutes remain, **when** the requester selects Extend in the reminder, **then** a linked request goes through approval again. Approval moves the existing end time. A pending or denied extension leaves it intact.
2. **Given** a user received an independent permission during the window, **when** an approver revokes the temporary grant, **then** only its contribution ends. The timeline shows Revoked and the independent permission still works.
3. **Given** a Viewer temporarily became Editor, **when** the window expires without another role change, **then** the user returns to Viewer and the request shows Expired.

### User Story 3 - Elevate during an on-call incident (Priority: P1)

Kemal requests two hours of org Editor from a dashboard menu. Its folder's on-call policy can get him working without waiting for an awake administrator.

**Independent Test** — Compare two Viewers requesting elevation from the same dashboard while only one is on the configured rota.

1. **Given** Kemal is on call and the policy permits elevation, **when** he submits, **then** his request records “On-call schedule” and he can immediately perform the same actions as an ordinary org Editor.
2. **Given** the responder is off duty or the schedule cannot confirm their identity, **when** they submit, **then** access stays unchanged and the request goes to human approvers.

### User Story 4 - Decide wherever the request arrives (Priority: P2)

Jonas can answer from the Payments Slack channel or follow an email to the same request he sees in his inbox. This reduces the wait for a human decision.

**Independent Test** — Use a two-approval policy and two distinct approvers, one deciding from Slack and the other via an email link.

1. **Given** Jonas approves in Slack, **when** one more approval is required, **then** the timeline credits Jonas once and access stays pending. The second eligible person's approval activates the grant and updates the original message with the outcome, actor and duration.
2. **Given** one vote and a pending request, **when** another eligible approver denies, **then** the requester receives the denial, Slack shows the final outcome and subsequent clicks cannot change it.

### User Story 5 - Join a team under its own policy (Priority: P2)

Ravi requests Member from the team page. Team admins can decide whether membership should last beyond a project.

**Independent Test** — Compare requests at two teams, only one of which permits permanent membership.

1. **Given** the team permits permanent membership, **when** Ravi requests it and the team admin approves, **then** he joins with no scheduled expiry.
2. **Given** the team requires a duration, **when** Ravi requests a bounded membership, **then** approval adds him until the end of that window.

### User Story 6 - Set rules for a service (Priority: P2)

A folder admin can delegate approvals and choose a rota and Slack destination for their service. An org admin can set defaults and decide requests that have no available owner.

**Independent Test** — Set a parent-folder policy, preview a request from a child, then give the child its own policy and preview again.

1. **Given** the child has no override, **when** a request is previewed, **then** the parent policy supplies the choices and approvers. A child override takes precedence on the next request.
2. **Given** role elevation is disabled for the org, **when** a folder policy would allow it, **then** neither the dashboard menu nor a runbook can create an elevation request.

### Edge Cases

- An unknown or deleted target cannot receive a grant. An ambiguous cross-org link requires an unambiguous owning org before submission.
- An org admin requesting access cannot vote on their own request. If too few independent approvers are available, the request remains pending and the inbox identifies the missing approval.
- Concurrent decisions and repeated notifications or clicks yield one final outcome and at most one grant. A failed application must not be reported to the requester as usable access.
- Overlapping grants end independently. A newer standing role assignment survives expiry or revocation. Revoking a grant twice has no additional effect.
- Expiry wins over an extension decided after the grant ends. The requester may submit a fresh request. A grant of fifteen minutes or less receives its reminder on activation.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Any signed-in instance user, including one with role None, can preview and request access from an inaccessible dashboard, folder or data source link. Requests support dashboard/folder View, Edit or Admin, data source Query, Edit or Admin, team Member, and temporary org Editor or Admin. A request includes its target, level, home, duration and short justification.
- **FR-002** — When cross-org requests are enabled, resolve the target within the owning org and apply its settings throughout. Add a nonmember only on approval, initially with basic role None. Preserve existing memberships. When disabled, a nonmember cannot preview or submit across that boundary.
- **FR-003** — Use the dashboard's containing folder, the requested folder itself, the data source itself or the requested team as home. Elevation from a dashboard uses its folder and other elevation uses the org. Both interactive and programmatic submissions identify their home explicitly. Validate its association with the target, context and owning org before accepting the request.
- **FR-004** — Apply the nearest folder policy, the team or data source policy where applicable, then the org default. Named approvers can be users or teams. An empty list or absent policy resolves to admins of the home, including org admins for an org home. Org admins can decide any other user's request in their org and are the fallback when home owners are unavailable.
- **FR-005** — Home admins and org admins can manage the home's policy alongside Permissions. They can select eligible kinds, one or two approvals (default one), default and maximum duration, Slack contact point and optional on-call source. Validate a positive default at or below the policy maximum and enforce the instance ceiling on every request. Only team policies may offer permanent membership.
- **FR-006** — Preview and submitted requests share a card. Capture a submission-time summary of kind, title, folder path, description, tags, direct dashboard count and titles for folders, and type, URL, database and configured username for data sources. Identify target admins by name, login and email, resolved approvers and notification destinations by contact point and Slack channel name and ID. Apply the disclosure assumption below before displaying any field. A submitted card includes the decision timeline and channel.
- **FR-007** — Requesters see their own requests. Resolved approvers and owning-org admins can view and decide in the inbox or on the request page. Support inbox filtering by state and requester or approver perspective. Email opens the request page for an authenticated decision. Opening a link alone cannot cast a vote.
- **FR-008** — Exclude the requester from approval notifications and votes in every channel. The first eligible decision settles a single-approval request. With two required, count two distinct eligible people and accept any eligible denial while pending. Verify eligibility at decision time. Record the actor, outcome, channel and time.
- **FR-009** — Notify each resolved eligible approver in-app and by email and post one message to the configured Slack contact point. Notify the requester of decisions in-app and by email and update the original Slack message. Delivery failure leaves the inbox usable and cannot decide a request.
- **FR-010** — Support bot-token and incoming-webhook Slack contact points. Offer Approve and Deny buttons where Grafana can verify the Slack action, associate it with the posted message, and resolve the Slack member's verified email to one eligible Grafana account. Support contact point signing secrets and bot-assisted identity lookup. Otherwise link to a signed-in decision on the request page.
- **FR-011** — A policy may delegate approval to its on-call schedule. For an eligible request, confirmed current duty for the requester's verified identity immediately satisfies the policy, including a two-human-approval rule. Record “On-call schedule” as the independent decision source. Support Grafana IRM, PagerDuty, Opsgenie US/EU and an operator-permitted custom rota endpoint with optional headers and a configurable on-call email selection.
- **FR-012** — Home and org admins can test a source with the same connection and selection rules used for real requests. Show response status and response content suitable for validating the selection, with secrets redacted. Protect stored credentials and header values. Reuse a schedule answer only within the same policy and its freshness window (default 30 seconds).
- **FR-013** — Apply approved access as an ordinary managed resource permission, team membership or org basic role. The approval authorizes exactly the recorded change even when the decider cannot personally administer the target. Apply and revert changes must affect the user's next access check.
- **FR-014** — Record what each grant contributed. On expiry or early revocation by an eligible approver or org admin, remove that contribution, preserve independent and overlapping access, and restore the prior basic role where applicable. Process overdue grants within one configured expiry-check interval under normal operation, including after service resumes.
- **FR-015** — Remind the requester fifteen minutes before a timed grant ends and offer Extend for the same access. Require a fresh decision under the applicable policy and duration limits. An approved extension changes the active grant's end time once.
- **FR-016** — The instance operator controls the accessRequests toggle and feature settings. Default to off, an eight-hour maximum (hard ceiling 24 hours), a 60-second expiry check, cross-org requests enabled and 30-second schedule freshness. Under Administration → Users and access → Access requests, org admins can disable requests, disable role elevation or set the default policy. Disabling requests must still allow outstanding grants to expire or be revoked.
- **FR-017** — Expose request counts by kind and state, decision latency by channel, active grant count and on-call lookup errors by source type. Record creation, decisions, application, reversion and policy changes in identifiable accessrequests server log entries and the Enterprise audit log. Records identify the org, event, affected request or policy, actor and outcome without disclosing credentials.

### Key Entities

- **Request** — One requester's justification for a specific level, target, owning org, home and duration. Its summary and notification destinations describe what reviewers saw. States are pending, approved, denied, expired, revoked and cancelled.
- **Decision** — One attributed approval or denial on a request, with time and origin (web, email, Slack or on-call).
- **Grant** — The access an approved request contributed for a user in an org, its prior access context, start, optional end and active, ended or revoked status. Extension requests refer to this grant.
- **Approval policy** — The rules, delegates, contact point and optional schedule belonging to one home in one org.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Median elapsed time from submission to usable access for eligible on-call responders is under one minute.
- **SC-002** — In the first quarter after GA, access-help ticket volume is at least 50% below the quarterly average of the 3,140 tickets in the baseline year (at most 392 whole tickets).
- **SC-003** — By the end of Q3 2027, design partners have at least 30% fewer standing org Admin assignments than at rollout, measured across the same orgs.
- **SC-004** — In acceptance testing, a requester can identify who was asked and an approver can identify the target, level, duration and reason from the same request, without asking another person.
- **SC-005** — Across all three grant kinds, every timed-grant expiry and early-revocation scenario removes only the grant's contribution. Every human-approved scenario has the required number of distinct approvers other than the requester.

## Assumptions

- Four eyes takes precedence over the PRD's conflicting instruction to credit a requester with approval. An independently configured on-call schedule is the explicit automated exception to human voting.
- The shared card uses the same layout for both audiences. Before approval, a requester sees enough to identify the linked target and whom to contact. Private inventory, connection settings, personal contact details and internal routing identifiers require existing permission to see them. A UID or channel ID alone does not authenticate a Slack action. Existing contact points lacking verified interactivity retain the signed-in decision path.
- Home policy delegation for org elevation is intentional. Only an org admin or operator can authorize which external rota destinations the instance may contact. A home admin can configure and test a permitted source within that boundary.
- For a dashboard without a containing folder, use the org home. A requester may cancel a pending request. Cross-org membership created with role None persists after resource grant expiry, granting no continuing resource permission of its own.
- For v1, requesters select access explicitly. Copying a colleague's access and Microsoft Teams buttons are deferred. Approvers approve the submitted duration or deny it and invite a shorter request. Approvers receive immediate individual emails; digest frequency is deferred.
- Existing Grafana sign-in, org roles, resource permissions, team membership, alerting contact points, mail delivery and configured schedule providers are dependencies. Existing Permissions tabs and custom roles retain their current purpose. Server Admin, external identity-governance suites and approvals for content changes are outside scope.
- Release targets from the PRD are dogfood on December 15, 2026, design-partner preview on January 20, 2027, public preview in 13.2 on February 10, Cloud enablement from March 15, and GA in 13.4 on May 12, 2027. Dates describe rollout targets.
