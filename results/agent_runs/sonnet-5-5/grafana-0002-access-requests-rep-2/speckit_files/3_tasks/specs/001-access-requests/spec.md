# Feature Specification: Access Requests & Just-in-Time Access

**Feature Branch**: `001-access-requests`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Access Requests & Just-in-Time Access: a one-click way for users to ask for the access they need, routed to the people who own that access, decided from Grafana, email or Slack, always time-boxed, with automatic approval for on-call responders. Gated by the `accessRequests` feature toggle." (Full PRD rev 5, IAM-2210.)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request access from a link (Priority: P1)

A user opens a link to a dashboard, folder or data source they cannot open. Instead of "not found" or a bare permission error, they see a request page. It shows what they were sent to, who owns it and who will be asked. They pick a level (dashboards and folders: View / Edit / Admin; data sources: Query / Edit / Admin), a duration (defaulting to the policy's default) and a short justification, then submit. When the request is approved, the resource opens on its own.

**Why this priority**: This is the core value (goal G1). Without it nothing else matters, and it alone replaces the manual "who do I ask" hunt.

**Independent Test**: As a user with no access to a dashboard, open its link, submit a request, approve it as a folder admin, and confirm the requester can open the dashboard at the requested level until the window ends.

**Acceptance Scenarios**:

1. **Given** a Viewer with no access to a dashboard, **When** they open its link, **Then** they see the request page instead of a not-found or permission error.
2. **Given** the request page, **When** the user submits a level, duration and justification, **Then** the request is created as pending and the page shows who was asked and where they are notified.
3. **Given** a pending request, **When** an approver approves it, **Then** the requester gets the access at the requested level, is notified, and the page they were waiting on opens automatically.
4. **Given** a pending request, **When** an approver denies it, **Then** no access is granted and the requester is notified.
5. **Given** a requested duration longer than the policy maximum, **When** the user submits, **Then** the request is rejected with a clear message stating the maximum.
6. **Given** a link to a resource that does not exist, **When** the user opens it, **Then** they see the same generic page and response as for an existing resource they cannot see, so existence cannot be probed.
7. **Given** a link to a resource in another org on the same instance, and cross-org requests are allowed, **When** the user submits and the request is approved, **Then** the request belongs to the owning org and the user is added to that org with basic role `None` plus the requested access.
8. **Given** the instance disallows cross-org requests, **When** the user opens a cross-org link, **Then** they see the generic not-available page and cannot submit.

---

### User Story 2 - Time-boxed grants that end on their own (Priority: P1)

Every grant lasts only for its approved window. When the window closes, or an approver or org admin revokes it early, exactly what the grant added is removed and nothing else. The requester is reminded 15 minutes before the end and can extend.

**Why this priority**: Time-boxing (G3) is the security reason for the feature. Without reliable reversion, it creates more standing access instead of less.

**Independent Test**: Approve a short grant, let it expire, and confirm the user's access returns to its prior state, including when other access was given separately in the meantime.

**Acceptance Scenarios**:

1. **Given** an active resource grant, **When** the window closes, **Then** the access it added is removed and the request becomes *Expired*.
2. **Given** an active grant, **When** an approver or org admin revokes it, **Then** access ends promptly and the request becomes *Revoked*.
3. **Given** a grant that raised a user's basic role, **When** it ends, **Then** the role returns to what it was before, unless an admin has since changed the role on purpose, in which case that change is kept.
4. **Given** a user who already held access, team membership or a role before or during the window, **When** the grant ends, **Then** only the access the grant itself added is removed.
5. **Given** a grant 15 minutes from ending, **When** the reminder is sent, **Then** it offers an **Extend** action that opens a new request for the same access and goes through approval again.
6. **Given** an approved extension, **When** it is applied, **Then** the existing grant's end time moves; if the extension is denied, the original end time stands.
7. **Given** the server restarts or an instance is down when a grant is due to end, **When** it is next running, **Then** overdue grants are still reverted. A failed revert is retried and surfaced to operators.
8. **Given** a grant whose target (resource, team, user, org membership) was deleted during the window, **When** the grant ends, **Then** it closes cleanly without errors and the request is marked ended.

---

### User Story 3 - Owners decide, with four eyes (Priority: P1)

Requests go to the people who own the access (folder, team or data source admins), with org admins as the fallback. A requester can never decide their own request. If the policy requires two approvals, two different people must approve; any single denial denies it.

**Why this priority**: Routing to owners (G2) and separation of duties (G4) are what make the feature safe to turn on.

**Independent Test**: Create requests against homes with no policy, a one-approval policy and a two-approval policy. Confirm who is notified and who can decide, and that a requester who is also an admin cannot decide their own request.

**Acceptance Scenarios**:

1. **Given** a home with no policy, **When** a request is made, **Then** its approvers are the users holding Admin on that home, and for the org home they are the org admins. Org admins can decide any request in their org.
2. **Given** a policy with named approvers (users and/or teams), **When** a request is made, **Then** only those people (plus org admins) can decide it.
3. **Given** a folder with no policy of its own, **When** a request targets it, **Then** the nearest ancestor folder's policy applies, then the org default policy.
4. **Given** a requester who is also a resolved approver or org admin, **When** they submit, **Then** they are excluded from the approvers and cannot decide their own request, and others are asked. If nobody else can decide, the request stays pending and the requester sees that clearly.
5. **Given** a two-approval policy, **When** two different approvers approve, **Then** the request is approved. One person approving twice counts once.
6. **Given** a two-approval policy with one approval, **When** anyone denies, **Then** the request is denied immediately.
7. **Given** a one-approval policy, **When** two approvers decide at nearly the same moment, **Then** the first decision wins and the second is told the request was already decided.
8. **Given** a request for role elevation, **When** it is routed, **Then** only users who hold org-wide admin authority can approve it (see Assumptions on role elevation).
9. **Given** an approver, **When** they try to approve access at a level above their own authority on that home, **Then** the approval is refused.
10. **Given** a requester who has no policy-allowed kind for the home (`allowedKinds`), **When** they try to submit that kind, **Then** it is refused with an explanation.

---

### User Story 4 - Approve from Slack or email (Priority: P2)

Approvers can decide from where they already are. The email links to the request page. In Slack, the notification carries **Approve** and **Deny** buttons. After a click, the message updates to show the decision, who made it and the duration. The requester is notified by email and in-app.

**Why this priority**: Faster answers (G5), but Grafana's own page is a working path without it.

**Independent Test**: Configure a policy with a Slack contact point, submit a request, click **Approve** in Slack as a mapped user, and confirm the decision is recorded as that Grafana user with channel Slack.

**Acceptance Scenarios**:

1. **Given** a policy with a Slack contact point, **When** a request is created, **Then** exactly one message with Approve and Deny buttons is posted.
2. **Given** a genuine Slack button click from a user whose email matches a resolved approver, **When** it is received, **Then** the decision is recorded as that Grafana user on the Slack channel and the Slack message updates.
3. **Given** a click whose signature cannot be verified, **When** it is received, **Then** it is rejected and nothing changes.
4. **Given** a click from a Slack user whose email matches no Grafana user, or a user who is not a resolved approver, **When** it is received, **Then** it is refused and the clicker is told why.
5. **Given** a contact point with no signing secret, **When** a request notifies it, **Then** the message links to the Grafana request page, where the approver signs in and decides. It does not offer buttons that Grafana could not authenticate. See Assumptions.
6. **Given** a request already decided elsewhere, **When** a Slack button is clicked, **Then** the clicker is told it was already decided and nothing changes.
7. **Given** a decision made in any channel, **When** the timeline is viewed, **Then** it lists each decision with its actor and channel (web, email link, Slack, on-call schedule).

---

### User Story 5 - On-call auto-approval (Priority: P2)

A policy can name an on-call source: Grafana IRM, PagerDuty, Opsgenie or a custom endpoint. When a request arrives for that home and the requester is currently on call, it is approved immediately and recorded with "On-call schedule" as the approver. Admins can press **Test source** to see whether the source works and what it returns before relying on it.

**Why this priority**: It delivers G6 (access within a minute during an incident), but depends on the core flow.

**Independent Test**: Configure a source whose schedule includes the requester, submit a request, and confirm approval within seconds. Then remove them from the schedule and confirm the request waits for a human.

**Acceptance Scenarios**:

1. **Given** a policy with an on-call source and a requester currently on call, **When** they submit an allowed request, **Then** it is approved without a human and the timeline shows "On-call schedule".
2. **Given** a requester not on call, **When** they submit, **Then** the request follows normal approval.
3. **Given** the on-call source is unreachable, slow or returns an unusable answer, **When** a request arrives, **Then** nothing is auto-approved, the request follows normal approval, and the failure is counted for operators.
4. **Given** a custom endpoint, **When** a lookup runs, **Then** the on-call emails are selected from the JSON answer using the policy's configured path, and answers are reused for a short window (default 30 seconds).
5. **Given** an admin editing a policy, **When** they press **Test source**, **Then** they see success or failure with the status and the emails found, with output size-limited and with stored credentials never shown.
6. **Given** a custom endpoint URL that points at a destination the instance does not permit (such as internal or metadata addresses), **When** it is saved, tested or called, **Then** it is refused.
7. **Given** an on-call requester asking for something the policy does not allow (kind, level or duration above the maximum, or Admin-level role elevation), **When** they submit, **Then** auto-approval does not apply.

---

### User Story 6 - Incident role elevation (Priority: P2)

An on-call responder with only Viewer opens a dashboard and chooses **Request elevation** from its menu. They pick Editor or Admin and a duration, then submit. The request is routed using the dashboard's folder. Elevation requested from elsewhere in Grafana is routed to the org. When approved, the user's org role is raised until the window ends, then restored.

**Why this priority**: This is the headline incident scenario, but it carries the highest risk and depends on stories 2, 3 and 5.

**Independent Test**: As a Viewer, request Editor for two hours from a dashboard, get it approved, confirm editor-level abilities across Grafana, and confirm return to Viewer at the end.

**Acceptance Scenarios**:

1. **Given** a Viewer on a dashboard, **When** they request Editor for 2 hours and it is approved, **Then** they have the Editor role everywhere in the org for those 2 hours and then return to Viewer.
2. **Given** an org admin has disabled role elevation, **When** a user looks for it, **Then** the option is unavailable and API requests for it are refused.
3. **Given** a request for Grafana Server Admin or any instance-level right, **When** submitted, **Then** it is refused. This is out of scope.
4. **Given** a user whose current role is already equal to or higher than the one requested, **When** they submit, **Then** it is refused as unnecessary.
5. **Given** a user with no org membership requesting elevation, **When** submitted, **Then** it is handled as a cross-org or join request and not as an elevation.

---

### User Story 7 - Join a team (Priority: P3)

A user asks to join a team from the team's page, as Member, permanent or time-boxed as the team's policy allows. The team admins decide.

**Why this priority**: A smaller, self-contained variant of the core flow.

**Independent Test**: Request membership of a team, approve it as a team admin, confirm membership, and confirm it is removed when the window ends (or persists if permanent).

**Acceptance Scenarios**:

1. **Given** a team whose policy allows permanent membership, **When** the user picks permanent and it is approved, **Then** no end time applies and the membership persists.
2. **Given** a team whose policy does not allow permanent membership, **When** the user tries, **Then** a duration is required.
3. **Given** the user was already a member, **When** they request membership, **Then** it is refused as unnecessary.

---

### User Story 8 - Manage approval policies and org settings (Priority: P2)

Folder, team and data source admins manage the approval policy for their home from a new tab next to *Permissions*. A policy sets approvers, required approvals (1 or 2), maximum and default duration, allowed request kinds, a notification contact point and an optional on-call source. Org admins also manage the org default policy and can turn the feature off for their org, or turn role elevation off. Instance operators set the instance-wide limits.

**Why this priority**: Owners need to configure routing, but defaults (admins of the home) work without any policy.

**Independent Test**: As a folder admin, set a two-approver policy with a maximum duration and verify new requests honor it. As a non-admin, verify the tab and changes are refused.

**Acceptance Scenarios**:

1. **Given** a folder admin, **When** they save a policy on their folder, **Then** new requests use it and the change is recorded in the log.
2. **Given** a user without Admin on the home, **When** they try to view or change its policy, **Then** it is refused.
3. **Given** a policy maximum above the instance ceiling, **When** saved, **Then** it is rejected or capped, and the effective value is shown.
4. **Given** stored on-call credentials (API keys, header values), **When** the policy is reopened, **Then** the values are never displayed and can only be replaced or kept.
5. **Given** a policy changed while requests are pending, **When** an approver decides, **Then** their eligibility is judged against the policy in force at that moment.
6. **Given** the feature is off for an org, **When** users visit missing or forbidden resources there, **Then** Grafana behaves exactly as it does without the feature.

---

### User Story 9 - Request visibility and inbox (Priority: P3)

Requesters and approvers see the same request card: what is asked, who owns it, who was asked and where, and a timeline of decisions with channels. Users have an *Access requests* inbox with "my requests" and "waiting for my decision" views, filterable by state. Requests can also be created by runbooks or chatops through the API, which pass the home explicitly.

**Why this priority**: Visibility makes the core flow trustworthy, but a request can be decided without a full inbox.

**Independent Test**: Create requests as several users and confirm each user sees only the requests they are allowed to see, in the right inbox view.

**Acceptance Scenarios**:

1. **Given** a request, **When** the requester, a resolved approver or an org admin opens it, **Then** they see the card and the timeline. Anyone else is refused.
2. **Given** a pre-submission preview, **When** a requester views it, **Then** they see only what they need to ask well: the target's kind and title, the home's owners by display name, and where approvers will be notified. Sensitive details (data source URL, database, user name, and the titles and counts of folder contents) are shown to approvers only.
3. **Given** a request made through the API with an explicit home, **When** the home is not valid for the target, **Then** it is refused. A caller cannot route a request to a home that would not normally own it.
4. **Given** a user with many requests, **When** they filter by state and role, **Then** only matching requests are listed.
5. **Given** a user who already has a pending request for the same target and level, **When** they submit another, **Then** the duplicate is refused, and the number of pending requests per user is limited to deter flooding of approvers.

---

### Edge Cases

- The folder holding a resource is moved, renamed or deleted while a request is pending or a grant is active.
- A resolved approver loses admin rights, or is removed, before deciding.
- The requester is deleted or disabled while pending or granted.
- The resource summary goes stale between submission and decision, so the card shows when it was captured.
- Several instances run at once: a request must not be applied or reverted twice, and not by two instances at the same time.
- Approving a request whose requester already holds equal or greater access: the grant is recorded but changes nothing, and ending it removes nothing.
- A grant ending at the same moment as an extension is approved.
- An approver decides after the requested window would already have ended: the window is measured from approval, not from submission.
- A Slack contact point that is later deleted or changed while requests are pending: approvers are still reachable in Grafana and by email.
- Email addresses that are unverified or differ in case: on-call and Slack matching use normalized addresses, and match only accounts that Grafana can attribute to one person.
- A requester who is an org admin: they already hold the authority, so the request is refused as unnecessary.
- Cancelling: a requester can withdraw a pending request.
- The feature is switched off while grants are active: active grants still end on time.

## Requirements *(mandatory)*

### Functional Requirements

**Request kinds and the request page**

- **FR-001**: The system MUST support three kinds of request: resource access (dashboard or folder at View / Edit / Admin; data source at Query / Edit / Admin), team membership (Member), and role elevation (org basic role Editor or Admin).
- **FR-002**: The system MUST show a request page wherever a signed-in user would otherwise get a not-found or permission error for a dashboard, folder or data source, without requiring any access to it. The page and its responses MUST NOT reveal whether the target exists.
- **FR-003**: The system MUST create a request in the org that owns the target. If the target is in another org on the instance and cross-org requests are allowed, approval MUST add the requester to that org with basic role `None` plus the requested access. An instance operator MUST be able to turn cross-org requests off.
- **FR-004**: Any signed-in user on the instance, including users with role `None` or no membership in the owning org, MUST be able to open the request page and create requests, subject to the limits in FR-025.
- **FR-005**: The system MUST refuse requests that are unnecessary (the user already holds equal or greater access), out of scope (Grafana Server Admin or any instance-level right) or of a kind the home's policy does not allow.
- **FR-006**: A requester MUST be able to withdraw their own pending request.

**Routing**

- **FR-007**: Every request MUST have a home that decides who is asked. For resource access, the home is the containing folder (for a folder, itself; for a data source, itself). For team membership, it is the team. For role elevation, it is the folder of the dashboard the user was viewing, or the org when requested from anywhere else.
- **FR-008**: Requests created through the API MUST state the home explicitly, and the UI MUST use the same field. The system MUST refuse a home that is not valid for the target and kind.
- **FR-009**: Approvers MUST be resolved from the home's approval policy. With no policy, they are the users holding Admin on the home (for the org home, the org admins). Org admins MUST always be able to decide any request in their org.
- **FR-010**: A folder with no policy of its own MUST inherit the nearest ancestor's policy, then the org default policy.
- **FR-011**: Role elevation MUST be decided only by users with org-wide admin authority, regardless of the folder's approvers, because granting an org role exceeds a folder admin's authority. The folder's policy still determines who is notified.

**Deciding**

- **FR-012**: Approvers MUST be able to approve or deny in Grafana (request page or *Access requests* inbox), from the notification email (links open the request page), and from Slack (buttons).
- **FR-013**: A requester MUST NOT be able to decide, or count toward, their own request, in any channel, even if they are a resolved approver or an org admin. They MUST be excluded from the approvers and not asked.
- **FR-014**: When one approval is required, the first decision wins. When two are required, the request is approved only after two different approvers approve, and denied as soon as anyone denies.
- **FR-015**: The system MUST NOT let an approver approve access above the authority they hold on the home. Org admins are exempt within their org.
- **FR-016**: Every decision MUST be recorded with the deciding user (or the on-call schedule), the channel and the time, and shown in the request timeline.
- **FR-017**: An approver's eligibility MUST be checked at the moment of decision against the policy then in force.

**Granting and reverting**

- **FR-018**: On approval, the system MUST apply the grant as ordinary Grafana access (a managed permission on the resource, a team membership, or a change of the user's basic role). While the window is open, the requester MUST be treated exactly as a permanent holder of that access, and the access MUST be effective on the requester's next action, not after a delay.
- **FR-019**: The system MUST record what each grant changed, including the prior role and whether the user already held the access, so that it can be reverted precisely.
- **FR-020**: When a grant ends, by expiry or early revoke, the system MUST revert only what the grant added: remove the permission it created, remove the team membership it added, and restore the previous role only if the user's role is still the one the grant set. Access given separately by someone else, before or during the window, MUST be kept.
- **FR-021**: Access MUST end no later than 2 minutes after its end time under normal operation, including after restarts and when running several instances. Failed reverts MUST be retried and visible to operators.
- **FR-022**: Requesters MUST pick a duration up to the home policy's maximum, which MUST NOT exceed the instance maximum (default 8 hours, hard ceiling 24 hours). Team membership MAY be permanent if the team's policy allows it. No other grant may be open-ended. The window starts when the grant is applied.
- **FR-023**: Approvers and org admins MUST be able to end any active grant early from the request page.
- **FR-024**: Fifteen minutes before a grant ends, the requester MUST receive a reminder with an **Extend** action. Extending MUST open a new request linked to the current grant that goes through approval. An approved extension MUST move the existing grant's end time, within the same duration limits.
- **FR-025**: The system MUST limit abuse: no duplicate pending requests for the same target and level, and a cap on pending requests per user, so approvers cannot be flooded.

**Notifications**

- **FR-026**: A new request MUST notify each resolved approver in-app and by email, and post one message to the policy's contact point if one is set. The requester MUST NOT be notified as an approver.
- **FR-027**: Decisions MUST notify the requester by email and in-app, and update the Slack message.
- **FR-028**: Slack notifications MUST reuse the org's existing alerting contact points. Both bot-token and incoming-webhook contact points MUST be supported.
- **FR-029**: Contact points MUST gain an optional signing secret. Slack actions MUST be accepted only when Slack's signature verifies against it. Contact points without a signing secret MUST NOT accept button actions. Their messages MUST link to the Grafana request page instead.
- **FR-030**: The Slack user who clicked MUST be matched to a Grafana user by email, taken from the action payload where present or otherwise looked up through the contact point. An unmatched or non-approver user MUST be refused. A decision from Slack MUST be rejected if the request was already decided, is not for the message's request, or the message's channel does not match.

**On-call auto-approval**

- **FR-031**: A policy MAY name one on-call source: Grafana IRM, PagerDuty, Opsgenie (US or EU) or a custom HTTP(S) endpoint whose JSON answer yields the on-call emails through a configured path.
- **FR-032**: When a request arrives for such a home and the requester is on call, and the request is within what the policy allows, the system MUST approve it immediately and record "On-call schedule" as the approver. Auto-approval MUST NOT apply to Admin-level role elevation.
- **FR-033**: If the on-call lookup fails, times out or returns an unusable answer, the system MUST NOT auto-approve. It MUST fall back to normal approval and count the failure.
- **FR-034**: Lookup answers MUST be reused for a short, configurable period (default 30 seconds) per policy.
- **FR-035**: Policy admins MUST be able to test a source and see its status and the emails it returned. Secrets (API keys, header values) MUST be encrypted at rest and never returned after saving.
- **FR-036**: Custom endpoint calls, including tests, MUST be restricted from reaching destinations the instance does not allow for outbound calls, with bounded response size and time.

**Policies, permissions and settings**

- **FR-037**: Policies MAY be attached to a folder, a team or a data source. The org has one default policy. A policy has approvers (users and/or teams, empty meaning admins of the home), required approvals (1 or 2), maximum and default duration, allowed request kinds, a contact point and an optional on-call source.
- **FR-038**: Policies MUST be managed by users holding Admin on the home and by org admins, from a new tab beside *Permissions* on the folder, team and data source pages. A policy MUST NOT be able to weaken instance limits or the org default's guardrails (duration ceiling, role-elevation switch).
- **FR-039**: A request MUST be viewable only by its requester, its resolved approvers and org admins. Deciding and revoking MUST be limited to resolved approvers and org admins.
- **FR-040**: Org admins MUST be able to turn the feature off for their org, turn role elevation off, and set the default policy. Instance operators MUST be able to enable the feature on the instance and set the maximum grant duration, sweep interval, cross-org switch and on-call cache period. The feature MUST be off unless enabled.
- **FR-041**: Existing Admin-level users MUST gain the matching new rights (read requests, decide requests, manage policies) through the existing permission model, without changing how roles or Permissions tabs work.
- **FR-042**: When the feature is off (instance or org), Grafana MUST behave as it does today.

**Visibility, history and observability**

- **FR-043**: The request card MUST be the same for requesters and approvers and MUST show the target, who owns it, the resolved approvers and where they are notified. A resource summary MUST be captured when the request is submitted and show when it was captured.
- **FR-044**: The summary shown to requesters before approval MUST be limited to the target's kind and title, its owners' display names and the notification destinations. Technical details (data source URL, database, user name; folder content titles and counts; owners' emails and logins) MUST be shown to approvers and org admins only.
- **FR-045**: The system MUST list requests per user by state and by role (requester or approver).
- **FR-046**: Every create, decision, apply, revert and policy change MUST be written to the server log, and to the audit log where available. The same events MUST be visible to users as the request timeline.
- **FR-047**: The system MUST expose metrics for request counts by kind and state, time to decision by channel, active grants and on-call lookup errors by source.

### Key Entities

- **Access request**: One user's ask for specific access: kind, target, level or role, home, justification, duration, state (pending, approved, denied, expired, revoked, cancelled) and the captured resource summary and notification details.
- **Decision**: A single approve or deny on a request, with the deciding user (none for the on-call schedule), channel (web, email, Slack, on-call) and time.
- **Access grant**: The access applied after approval: user, org, start and end, state (active, ended, revoked) and a record of exactly what it changed.
- **Approval policy**: The rules for a home (folder, team, data source or org): approvers, required approvals, durations, allowed kinds, contact point and on-call source.
- **Home**: The folder, team, data source or org whose owners decide a request.
- **On-call source**: The external or built-in schedule used to tell whether a requester is on call.
- **Resource summary**: The snapshot shown on the card.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user with no access can go from opening a link to a submitted request in under 1 minute, with no need to know who to ask.
- **SC-002**: For policies with an on-call source, the median time from submission to access for a requester who is on call is under 1 minute, and 95% are under 1 minute.
- **SC-003**: 100% of grants end within 2 minutes of their end time, with zero cases of access outlasting its window in testing and design-partner use.
- **SC-004**: After a grant ends, 100% of tested cases leave the user with exactly the access they would have had without the grant, including cases with separately given access.
- **SC-005**: 0 requests in testing are decided, or counted toward the required approvals, by their own requester.
- **SC-006**: Approvers can decide from Grafana, email or Slack, and each decision is recorded with the right actor and channel in 100% of tested cases.
- **SC-007**: No unauthenticated or forged Slack action changes a request's state in testing.
- **SC-008**: Users without approver rights cannot see technical details of a target through preview, and a nonexistent target is indistinguishable from an existing one they cannot see.
- **SC-009**: Median time-to-access for on-call responders falls from 23 minutes to under 1 minute at design partners.
- **SC-010**: "How do I get access" support tickets fall 50% in the first quarter after general availability.
- **SC-011**: Standing org Admin counts at design partners fall 30% by the end of Q3 2027.

## Assumptions

- **Role elevation approvers (resolved from PRD ambiguity)**: The PRD routes elevation to the dashboard's folder admins. Folder admins have no authority over org roles, so letting them approve would let a folder admin grant org Admin. Decision: the folder's policy decides who is *notified* and whether on-call auto-approval applies, but approval of role elevation needs org-wide admin authority, except for on-call auto-approval of Editor (FR-011, FR-032). Org Admin elevation always needs an org admin.
- **Four eyes vs. self-approval (resolved from PRD conflict)**: The PRD says a requester who is a resolved approver is "recorded as approved by them". That contradicts goal G4. Decision: no self-approval ever (FR-013). The on-call schedule is the only automated approver. The policy's admins accept that trade-off in setting it up.
- **Slack without a signing secret (resolved from PRD risk)**: The PRD accepts button clicks when only the request UID and channel ID match. Both values are visible to anyone in the channel, so this allows forgery. Decision: unsigned contact points get a link to the request page instead of buttons (FR-029). Teams that want buttons add a signing secret, a one-time step. This costs the "works on day one" convenience but not the core flow.
- **Preview disclosure (resolved from PRD risk)**: The PRD exposes data source URLs, users, folder contents and admin emails to any signed-in user. Decision: requesters get a minimal card, and technical details go to approvers only (FR-044).
- **Outbound on-call calls**: Policy admins are not instance operators. Custom endpoints are subject to the instance's outbound restrictions, and test output is bounded and never shows stored secrets (FR-035, FR-036).
- **PRD open questions**: "Request the same as a colleague", Microsoft Teams buttons, approvers shortening the requested duration, and approver digest emails are all out of scope for this release. Approvers who want a shorter window deny and ask the requester to resubmit.
- **Window timing**: The grant window starts when access is applied, not when the request is submitted.
- **Pending requests**: Pending requests do not expire on their own in this release. Requesters can withdraw them. A reasonable pending cap is 10 per user.
- **Prior-access handling**: If a user already holds equal or greater access when a grant is approved, the grant changes nothing and ending it removes nothing (FR-020).
- **Reminder channel**: The 15-minute reminder goes by email and in-app.
- **Scope exclusions**: Server Admin requests, external governance suites (SailPoint, Saviynt), and approval workflows for content changes are out of scope.
- **Dependencies**: Existing org, folder, team, data source and permission models, alerting contact points, email delivery, the IRM plugin (only for the IRM source) and the feature toggle `accessRequests`. The feature is off by default and enabled on Grafana Cloud from 2027-03-15, in public preview 13.2 and GA 13.4.
- **Roles for notification**: A user holding the Admin role on the home counts as an approver even if their admin rights come through a team.
