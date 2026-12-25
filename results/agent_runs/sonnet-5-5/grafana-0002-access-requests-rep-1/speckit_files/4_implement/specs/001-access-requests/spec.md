# Feature Specification: Access Requests & Just-in-Time Access

**Feature Branch**: `001-access-requests`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Access Requests & Just-in-Time Access: a one-click way for any signed-in user to ask for exactly the access they need, routed to the people who own that access, decidable from Grafana, email or Slack, time-boxed by default, with automatic approval for on-call responders. Gated by the `accessRequests` feature toggle. Source: approved PRD (IAM-2210, rev 5)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request access to something I was linked to (Priority: P1)

A signed-in user opens a link to a dashboard, folder or data source they cannot open. Instead of "not found" or a bare permission error, they see a request page: a card describing what they were sent to, who owns it and who will be asked, a level picker (dashboard/folder: View / Edit / Admin; data source: Query / Edit / Admin), a duration defaulting to the policy default, and a short justification. After submitting, the card shows who has been asked and where. When the request is approved, the resource opens on its own.

**Why this priority**: This is the core of the feature and answers the largest source of "how do I get access" tickets. Everything else builds on request, decision and grant.

**Independent Test**: As a Viewer, open a dashboard link in a folder you cannot see, submit a request, approve it as the folder admin, and confirm the dashboard opens with the requested level and loses it when the window ends.

**Acceptance Scenarios**:

1. **Given** a user without access to a dashboard, **When** they open its link, **Then** they see the request page with the resource card and the request form instead of a not-found or permission error.
2. **Given** the request page, **When** the user submits a level, a duration within the policy maximum and a justification, **Then** a pending request is created and the card shows the resolved approvers and where they will be notified.
3. **Given** a pending request, **When** an approver approves it, **Then** the requester is treated as holding that access for the length of the window, and the open request page redirects to the resource.
4. **Given** a link to a resource in another org on the same instance, **When** the user opens it and cross-org requests are allowed, **Then** the request page is shown for the owning org, and on approval the user is added to that org with basic role `None` plus the requested access.
5. **Given** cross-org requests are disabled by the instance operator, **When** a user opens such a link, **Then** they cannot create a request and are told cross-org requests are not available.
6. **Given** a UID that does not exist (or exists in no org), **When** a user opens its request page, **Then** the page does not reveal whether the resource exists and no request can be created for it.

---

### User Story 2 - Owners decide, and nobody approves their own request (Priority: P1)

Requests go to the people who own the access: folder admins for resources in a folder, team admins for team membership, data source admins for data sources, with org admins always able to decide and acting as the fallback. Approvers decide from the request page or the *Access requests* inbox. Policies may require one or two approvals. A request is never decided by the person who made it.

**Why this priority**: Correct routing and four-eyes are the security backbone; without them the feature widens access instead of governing it.

**Independent Test**: Create requests for a folder, a team and a data source; verify each reaches the right approvers; verify a requester who is also an approver cannot approve their own request and the request is routed to other approvers.

**Acceptance Scenarios**:

1. **Given** a resource in a folder with no policy, **When** a request is created, **Then** the approvers are the users holding Admin on that folder (a folder's own admins for a folder request; the data source's admins for a data source), with org admins able to decide as well.
2. **Given** a subfolder with no policy of its own, **When** a request is created, **Then** the nearest ancestor folder policy applies; if none, the org default policy applies.
3. **Given** a policy requiring two approvals, **When** one approver approves, **Then** the request stays pending; **When** a second, different approver approves, **Then** it is approved; **When** any approver denies at any time, **Then** it is denied immediately.
4. **Given** a policy requiring one approval and two simultaneous decisions, **Then** the first decision wins and the later one is rejected with a clear message.
5. **Given** the requester is among the resolved approvers, **When** they create a request, **Then** they are removed from the approver list, are not notified, cannot decide it, and the request goes to the remaining approvers; if none remain, org admins other than the requester are asked.
6. **Given** the requester is the only person able to decide (e.g. the sole org admin) and no on-call auto-approval applies, **When** they create a request, **Then** the request stays pending, is clearly shown as having no eligible approver, and is never self-approved.
7. **Given** a user who is not a resolved approver or org admin, **When** they try to decide or revoke, **Then** the action is refused.
8. **Given** a request that asks for access higher than the deciding approver holds over the home, **Then** it can only be decided by approvers whose authority covers the home; approvers cannot grant access outside the scope of the home they own.

---

### User Story 3 - Approve or deny from Slack and email (Priority: P2)

Approvers are notified in-app and by email, and, if the policy names an alerting contact point, with one Slack message carrying **Approve** and **Deny** buttons. Email links open the request page. After a Slack decision the message updates to show who decided and the duration, and the requester is notified by email and in-app.

**Why this priority**: Decision speed depends on meeting approvers where they are, but the feature works without it via the request page.

**Independent Test**: Configure a folder policy with a Slack contact point, create a request, click Approve in Slack as a user whose email matches a Grafana user, and verify the decision is recorded for that user via channel Slack and the message updates.

**Acceptance Scenarios**:

1. **Given** a policy with a Slack contact point, **When** a request is created, **Then** exactly one message with Approve and Deny buttons is posted and approvers are notified in-app and by email.
2. **Given** a genuine Slack button click from a user whose email matches an eligible approver, **When** processed, **Then** the decision is recorded as that Grafana user with channel Slack and the message is updated.
3. **Given** a click from a Slack user who cannot be matched to a Grafana user, or matches a user who is not an eligible approver or is the requester, **When** processed, **Then** no decision is recorded and the clicker is told why.
4. **Given** a call to the Slack actions endpoint that fails authenticity verification (missing or invalid signature, or stale timestamp), **When** processed, **Then** it is rejected and nothing changes.
5. **Given** a Slack contact point that has no signing secret configured, **When** a request is created for its policy, **Then** the Slack message links to the request page instead of offering decision buttons, and the policy editor explains that a signing secret is required for in-Slack decisions. (Rationale: a request identifier and channel ID are not secrets, so unauthenticated button calls would let anyone approve.)
6. **Given** a decision already made or a request no longer pending, **When** a later button click arrives, **Then** it has no effect and the clicker is told the current state.

---

### User Story 4 - Incident elevation with on-call auto-approval (Priority: P2)

An on-call responder asks for a higher basic role (Editor or Admin) or resource access while handling an incident. If the request's policy names an on-call source and the requester is on the current schedule, the request is approved immediately and recorded as approved by the "On-call schedule". At the end of the window the role returns to what it was.

**Why this priority**: It is the headline incident benefit (G6) but depends on Stories 1–2 and carries the most risk.

**Independent Test**: With a policy using an on-call source that lists the requester, submit a request and verify approval within seconds, the history showing "On-call schedule", and the revert at window end. Repeat with a requester not on call and verify it goes to humans.

**Acceptance Scenarios**:

1. **Given** a policy with an on-call source listing the requester's email, **When** they submit a resource or team request for that home, **Then** it is approved immediately, the timeline shows "On-call schedule" with channel on-call, and the requester gets access within one minute of submitting.
2. **Given** the on-call source is unreachable, slow, returns invalid data, or the requester is not listed, **When** a request arrives, **Then** auto-approval does not happen and the request proceeds to human approvers; the failure is counted and logged.
3. **Given** a role elevation request, **When** it is created, **Then** it is decided by org admins (or the org default policy's approvers), not by the folder admins of the dashboard the user was viewing; the viewed dashboard's folder is recorded as context and approvers of that folder are informed. (Rationale: an org-wide role is broader than anything a folder owner controls.)
4. **Given** a role elevation to Admin, **Then** it is never auto-approved by an on-call source, and a role elevation to Editor is auto-approved only if the org default policy has an on-call source and lists the requester.
5. **Given** the "Test source" action in the policy editor, **When** an authorized policy manager runs it, **Then** they see the status and a bounded excerpt of the response so they can write their email path; secrets are never shown.
6. **Given** a custom endpoint URL pointing at a loopback, link-local, cloud-metadata or other internal network address, **When** saved, tested or called, **Then** it is refused unless the instance operator has explicitly allowed that destination.
7. **Given** an on-call answer cached within the cache window, **Then** the cached answer is used and the cache never outlives the configured time-to-live.

---

### User Story 5 - Time-boxed grants: expiry, reminders, extension and early revoke (Priority: P2)

Every grant ends on its own. Fifteen minutes before the end, the requester is reminded with an **Extend** button that opens a new request for the same access, decided like any other request. Approvers and org admins can end any grant early. When a grant ends, exactly what it applied is reverted and the request becomes Expired or Revoked.

**Why this priority**: Time-boxing is the feature's reason for existing (G3), but it only matters once grants exist.

**Independent Test**: Approve a short grant of each kind (resource permission, team membership, role change), advance time past its end, and verify each is reverted and unrelated access given meanwhile is untouched.

**Acceptance Scenarios**:

1. **Given** an active grant, **When** its window closes, **Then** within the sweep interval the managed permission is removed, the team membership added by the grant is removed, or the basic role is restored, and the request state becomes Expired.
2. **Given** an early revoke by an eligible approver or org admin, **Then** the same revert happens immediately and the state becomes Revoked.
3. **Given** the user separately received equal or broader access (or was already a team member, or had a role change by an admin) during the window, **When** the grant ends, **Then** that separate access is kept and only what the grant itself added is removed; a basic role is restored only if it is still the role the grant set.
4. **Given** a grant that added the user to another org, **When** it ends, **Then** the org membership added by the grant is removed unless the user has since been given other access in that org.
5. **Given** the server was down when a grant ended, **When** it restarts, **Then** overdue grants are reverted on the first sweep; and an expired grant never extends access beyond its end time for authorization decisions.
6. **Given** an approved extension, **Then** the existing grant's end time moves to the new end and no second grant is created; a denied extension leaves the original end time unchanged. Each extension is capped by the policy maximum measured from the moment of approval, and extension approval follows current approver rules.
7. **Given** a pending request not decided within the pending lifetime, **Then** it moves to Cancelled (expired unanswered) and approvers can no longer act on it; requesters can also cancel their own pending requests.
8. **Given** a change of access (apply or revert), **Then** the user sees the effect on their next action without waiting for any permission cache delay.

---

### User Story 6 - Request to join a team (Priority: P3)

A user asks to join a team from the team's page as Member, for a time-boxed window or permanently if the team's policy allows. The team's admins are asked.

**Why this priority**: Valuable but narrower than resource access.

**Independent Test**: Request membership of a team, approve as team admin, verify membership and (for time-boxed) removal at the end.

**Acceptance Scenarios**:

1. **Given** a team whose policy allows permanent membership, **When** the requester chooses permanent and it is approved, **Then** membership has no end date and is not swept.
2. **Given** a team whose policy does not allow permanent membership, **Then** only durations up to the policy maximum can be chosen.
3. **Given** a user already in the team, **When** they request membership, **Then** the request is refused as redundant.

---

### User Story 7 - Manage approval policies and org settings (Priority: P3)

Folder, team and data source admins manage the approval policy on a new tab next to *Permissions*; org admins manage any policy, the org default policy and org-wide settings (turn the feature off for the org, disable role elevation). A policy defines approvers (users and/or teams, empty meaning the home's admins), required approvals (1 or 2), default and maximum duration, allowed request kinds, an optional alerting contact point and an optional on-call source (Grafana IRM, PagerDuty, Opsgenie or custom endpoint).

**Why this priority**: Defaults work without policies; policies tune behaviour for teams that need it.

**Independent Test**: As a folder admin edit the policy (two approvals, max 2h, Slack contact point) and verify new requests follow it, and that a non-admin cannot edit it.

**Acceptance Scenarios**:

1. **Given** a user with Admin on a folder, **When** they edit its policy, **Then** it is saved and applies to new requests only; pending requests keep the policy in force when they were created.
2. **Given** a user without Admin on the home and not an org admin, **When** they try to view secrets or edit a policy, **Then** it is refused.
3. **Given** a policy with a maximum duration above the instance ceiling, **Then** the effective maximum is the ceiling and the editor shows it.
4. **Given** a policy that disallows a request kind, **Then** requests of that kind for that home are refused.
5. **Given** stored API keys and header values, **Then** they are stored encrypted, never returned by any API or shown after saving (replace-only), and never written to logs.
6. **Given** a policy manager who is also a requester for that home, **Then** policy changes they make do not let them approve their own request (Story 2 still applies), and every policy change is recorded in the audit trail with who changed what.
7. **Given** an org admin has turned the feature off for their org, **Then** no new requests can be created in that org and existing active grants are still reverted at their end.

---

### User Story 8 - Request card, history and inbox (Priority: P3)

The requester and approvers see the same card: what is being asked, the resource summary, who owns it, who has been asked and where, and a timeline of every decision with its channel. Users see "my requests"; approvers see an inbox of requests awaiting them.

**Why this priority**: Improves clarity and speed but not required for the core loop.

**Independent Test**: Create and decide a request; verify card and timeline for requester, approver and org admin, and that an unrelated user cannot see it.

**Acceptance Scenarios**:

1. **Given** a request, **When** its requester, a resolved approver or an org admin opens it, **Then** they see the card and the timeline; **When** anyone else does, **Then** access is refused.
2. **Given** the preview shown before submission to a user with no access, **Then** it shows only what that user needs to decide whom to ask: resource kind, title, folder path and the display names of owners and the approvers/notification destination names. It does not show data source URL, database, user name, owners' email addresses, folder contents or tags.
3. **Given** a request after submission, **When** viewed by an approver or org admin, **Then** the card additionally includes the resource summary captured at submission (description, tags, number and titles of dashboards in a folder, data source type, URL, database and user name) so they can tell similar resources apart. The data source password and secrets are never included.
4. **Given** the inbox, **When** filtered by state and role (requester or approver), **Then** it lists only requests the user is entitled to see.

---

### Edge Cases

- A requester asks for a level they already hold or lower than what they hold: refused as redundant; a duplicate pending request for the same user, target and level is refused.
- The requested duration exceeds the policy or instance maximum, is zero, or is negative: refused with the allowed maximum; instance ceiling of 24 hours is never exceeded regardless of configuration.
- A client supplies a home that differs from the home the system derives for the target: the system-derived home is authoritative; a mismatched home is rejected, so a requester cannot choose a more lenient policy or friendlier approvers.
- The resource is deleted, moved to another folder, or the requester is deleted or disabled while a request is pending or a grant is active: pending requests are cancelled when the target is deleted; moving a resource does not change the approvers of an already-created request but the grant is applied to the resource wherever it is; grants for deleted or disabled users are ended.
- Approvers or teams named in a policy are deleted or empty: the request falls back to the home's admins, then org admins.
- A user's roles or permissions change between request and decision: decision eligibility is evaluated at decision time.
- A grant is applied to a user who is a Grafana Server Admin or is already org Admin: refused as redundant; Server Admin elevation can never be requested.
- Role elevation requested from outside any dashboard has the org as its home and is decided by org admins.
- Failure part-way through applying or reverting a grant: the operation is retried and never leaves a half-applied state silently; the failure is logged, surfaced to org admins, and counted.
- Two instances or processes sweeping at once must not revert twice or fail.
- Email address changes or shared/missing email on the Slack account: matching is by verified, case-insensitive email; ambiguity or no match means no decision is recorded.
- Requester has no email, or notification delivery fails: the request still exists and shows up in the inbox; delivery failures are logged and do not block creation.
- Users with basic role `None`, or who belong to no org that owns the resource, can still open the request page and create requests (subject to cross-org setting).
- The feature toggle is off or the instance setting is disabled: no request pages, APIs or notifications are exposed and existing behaviour for missing resources is unchanged.
- Rate abuse: a user cannot create an unbounded number of pending requests; excess creation is refused with a clear message.

## Requirements *(mandatory)*

### Functional Requirements

**Request kinds and the request page**

- **FR-001**: System MUST support three request kinds: resource access (dashboard or folder at View / Edit / Admin; data source at Query / Edit / Admin), team membership (Member), and role elevation (basic org role Editor or Admin).
- **FR-002**: System MUST show a request page wherever a user would otherwise get a not-found or permission error for a dashboard, folder or data source, and MUST NOT require any access to the resource to open it; it MUST NOT reveal whether a non-existent identifier exists.
- **FR-003**: System MUST NOT support requests for Grafana Server Admin.
- **FR-004**: When a link points to a resource in another org on the instance and cross-org requests are allowed, the request MUST be created in the owning org; on approval the requester MUST be added to that org with basic role `None` plus the requested access. Instance operators MUST be able to disable this.

**Routing and approvers**

- **FR-005**: Every request MUST have a home determined by the system: for resource access, the containing folder (for a folder, itself; for a data source, itself); for team membership, the team; for role elevation, the org (org admins decide), with the dashboard's folder, if the user was viewing one, recorded as context and its admins informed.
- **FR-006**: API-created requests MUST pass the home explicitly, and the system MUST reject any home that does not match the one it derives for the target.
- **FR-007**: Approvers MUST be resolved from the home's approval policy; without a policy, from the users holding Admin on the home (org admins for the org home). Org admins MUST always be able to decide any request in their org.
- **FR-008**: The requester MUST NEVER be an approver of their own request, in any channel, including when they are an org admin, a folder admin, or on the approver list; the request MUST be routed to the remaining eligible approvers.
- **FR-009**: An approver MUST only be able to decide requests whose home they have authority over, and MUST NOT be able to grant access beyond the scope of that home.

**Deciding**

- **FR-010**: Approvers MUST be able to decide from the request page or inbox, from email links that open the request page, and from Slack buttons.
- **FR-011**: With one required approval, the first decision wins. With two, the request is approved on the second distinct approver's approval and denied as soon as anyone denies. The same approver cannot count twice.
- **FR-012**: Every decision MUST be recorded with who decided (or on-call schedule), channel (web, email, Slack, on-call), decision and time.
- **FR-013**: Decision eligibility MUST be evaluated at the time of the decision.

**Granting and reverting**

- **FR-014**: On approval, access MUST be applied as ordinary Grafana access (a managed permission, a team membership or a basic role change) so all of Grafana treats the requester like a permanent holder for the window. The decision, not the approver's own rights, authorizes the change, within FR-009.
- **FR-015**: Apply and revert MUST take effect for the user's next action without waiting for any permission cache expiry.
- **FR-016**: When a window closes or a grant is revoked, the system MUST revert exactly what the grant applied and nothing else, preserving any access the user obtained separately, and restoring a basic role only if it is still the one the grant set.
- **FR-017**: Grants MUST be reverted within the configured sweep interval after their end time, including after downtime.
- **FR-018**: Durations MUST NOT exceed the policy maximum, which MUST NOT exceed the instance maximum (default 8 hours, ceiling 24 hours). Team membership MAY be permanent only if the team's policy allows it.
- **FR-019**: Extensions MUST create a new request linked to the current grant, decided under normal rules; approval moves the existing grant's end time. A reminder with an Extend action MUST be sent 15 minutes before the end of any grant of 30 minutes or longer.
- **FR-020**: Eligible approvers and org admins MUST be able to end a grant early.
- **FR-021**: Pending requests MUST expire if undecided after a pending lifetime (default 24 hours) and requesters MUST be able to cancel their own pending requests.

**On-call auto-approval**

- **FR-022**: A policy MAY name an on-call source (Grafana IRM, PagerDuty, Opsgenie US/EU, or a custom endpoint with a path selecting on-call emails). If the requester is currently on call, the request MUST be approved immediately and recorded with "On-call schedule" as approver.
- **FR-023**: Auto-approval MUST fail closed: any error, timeout, malformed response or ambiguity means human approval. It MUST NOT apply to role elevation to Admin and MUST apply to Editor elevation only under the org default policy.
- **FR-024**: Custom endpoints MUST be restricted from reaching internal network destinations unless an operator explicitly allows them; answers MUST be cached for the configured TTL (default 30 seconds) per policy; email matching MUST be case-insensitive on the requester's verified email.
- **FR-025**: Policy managers MUST be able to test a source and see status and a bounded response excerpt. Stored credentials MUST be encrypted at rest, write-only through the API, and excluded from logs and responses.

**Policies and settings**

- **FR-026**: Policies MUST be attachable to folders (inherited by subfolders until overridden), teams and data sources; each org MUST have one default policy. Fields: approvers, required approvals (1 or 2), default and maximum duration, allowed kinds, optional alerting contact point, optional on-call source.
- **FR-027**: Policies MUST be manageable by Admin on the home and by org admins, with a policy editor next to *Permissions* on folder, team and data source pages.
- **FR-028**: Org admins MUST be able to turn the feature off for their org, disable role elevation, and set the org default policy. Instance operators MUST control the feature switch, maximum grant duration, sweep interval, cross-org requests and on-call cache TTL, in server configuration.
- **FR-029**: New permissions MUST exist to read requests, decide requests and write policies, granted through existing Admin-level role mechanisms for the matching scopes.

**Notifications and integrations**

- **FR-030**: New requests MUST notify every eligible approver in-app and by email and, if the policy has a contact point, post one Slack message; decisions MUST notify the requester by email and in-app and update the Slack message. Approvers MUST NOT be sent in-app/email notifications about their own requests.
- **FR-031**: The Slack actions endpoint MUST verify authenticity of every call using the contact point's signing secret, MUST reject unverifiable, replayed or stale calls, and MUST match the clicker to a Grafana user by verified email (from the payload where present, otherwise via the contact point's bot token). Contact points offer an optional signing secret field; without it Slack messages link to the request page without decision buttons.
- **FR-032**: Slack notifications MUST reuse existing alerting contact points, supporting both bot-token and incoming-webhook contact points.

**Visibility and privacy**

- **FR-033**: The pre-submission preview MUST expose only minimal information (kind, title, folder path, owners' display names, approvers and notification destination names). Sensitive details (data source URL, database, user name, email addresses, folder contents, tags, description) MUST be shown only to the requester's approvers and org admins after submission, and secrets MUST never be included.
- **FR-034**: Requests and timelines MUST be visible only to the requester, the resolved approvers and org admins.

**Observability and audit**

- **FR-035**: System MUST expose metrics for requests by kind and state, time to decision by channel, active grants and on-call lookup errors by source, and MUST log every create, decision, apply, revert and policy change with enough detail to attribute it, and write them to the audit log where available.

### Key Entities

- **Access request**: a user's ask for one kind of access to one target, with level or role, home, duration, justification, state (pending, approved, denied, expired, revoked, cancelled), resource summary captured at submission, and notification destinations.
- **Decision**: one approve or deny by a person or the on-call schedule, with channel and time; a request can have several.
- **Access grant**: the time-boxed access created by an approval, recording exactly what was changed so it can be reverted, with start, end and state.
- **Approval policy**: rules attached to a folder, team, data source or the org default controlling approvers, approvals, durations, allowed kinds, contact point and on-call source.
- **Home**: the folder, team, data source or org whose owners decide a request.
- **On-call source**: the external or built-in schedule used to decide whether a requester is currently on call.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user who lands on a resource they cannot open can submit a request in under one minute and without knowing who to ask.
- **SC-002**: Median time from page to access for on-call responders with an on-call source is under 1 minute (versus 23 minutes today).
- **SC-003**: 100% of grants end on their own: no grant remains in effect more than one sweep interval after its end time.
- **SC-004**: 0 requests are ever approved by their own requester, across all channels.
- **SC-005**: 100% of Slack decisions come from calls whose authenticity was verified; 0 decisions recorded from unverifiable calls.
- **SC-006**: Support tickets tagged "how do I get access" fall by 50% in the first quarter after general availability.
- **SC-007**: Standing org Admin count at design partners falls by 30% by the end of Q3 2027.
- **SC-008**: Approvers can reach a decision from the channel where they were notified without opening any other tool in at least 90% of requests with Slack or email configured.
- **SC-009**: In an access review, 100% of grants can be traced to a requester, decision-makers, channels and times.

## Assumptions

- Scope is the PRD's three request kinds; copy-access, Microsoft Teams buttons, approver-shortened durations and digest emails (PRD open questions) are out of scope for this version.
- Server Admin requests, identity-governance suite integrations and approval workflows for content changes are out of scope.
- **Decision (conflict with four-eyes)**: the PRD's "requester who is an approver is recorded as approved by themselves" is not adopted; it contradicts the four-eyes goal, so self-approval is never allowed (FR-008).
- **Decision (privilege scope)**: role elevation is decided at org level because an org-wide role exceeds a folder owner's authority; the PRD's folder-based routing is kept as context and notification only. Admin elevation is never auto-approved.
- **Decision (Slack security)**: Slack decisions require signature verification. Contact points without a signing secret still receive notifications, but with links instead of decision buttons, rather than accepting forgeable button calls. Existing Slack contact points keep working for notifications on day one.
- **Decision (information exposure)**: the pre-submission preview is minimal; the richer summary in the PRD is shown only to approvers and org admins.
- **Decision (home)**: homes are derived by the system and validated against client input rather than trusted.
- **Decision (on-call)**: failures fail closed; internal network destinations are blocked by default for custom endpoints; the 30-second on-call cache is accepted as the freshness window.
- Pending requests expire after 24 hours; extensions are each capped by the policy maximum from approval time; the reminder is sent only for grants of 30 minutes or longer; a requester may have a limited number of pending requests at once (default 20).
- The "Test source" response excerpt is limited in size and credentials are write-only.
- Sweeping uses the instance's configured interval (default 60 seconds); multi-instance deployments tolerate concurrent sweepers.
- Rollout: gated by the `accessRequests` feature toggle and the instance setting (off by default; on for Grafana Cloud from 2027-03-15), with public preview 13.2 and GA 13.4.
- The feature depends on existing Grafana capabilities: folder, team and data source permissions, org membership, email delivery, alerting contact points, and IRM/PagerDuty/Opsgenie availability for on-call sources.
