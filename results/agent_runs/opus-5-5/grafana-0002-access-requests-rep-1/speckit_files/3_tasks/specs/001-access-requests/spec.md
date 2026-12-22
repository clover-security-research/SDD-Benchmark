# Feature Specification: Access Requests & Just-in-Time Access

**Feature Branch**: `001-access-requests`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Access Requests & Just-in-Time Access' (rev 5, 2026-11-30): one-click requests for dashboard, folder, data source, team and org-role access; routing to the owners of that access; decisions in Grafana, email or Slack; time-boxed grants that revert on their own; on-call auto-approval."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request access to a resource from the page I can't open (Priority: P1)

Ines, an org Viewer, opens a link to the dashboard `Payments / Prod / Settlement latency` that she cannot see. Instead of "Dashboard not found" she lands on a request page for that dashboard. The page shows what she was sent a link to, a level picker (View / Edit / Admin), a duration that defaults to the policy's default, and a justification field. She submits; the page then shows who has been asked and where. A folder admin approves in Grafana. Ines is notified and, if she still has the page open, the dashboard opens on its own. When the window ends, her access is removed without anyone doing anything.

**Why this priority**: This is the core loop: ask → owner decides → time-boxed grant → automatic cleanup. It delivers goals G1–G4 on its own and is the foundation every other story builds on.

**Independent Test**: With only in-app decisions enabled, a user without access to a dashboard requests View for 1 hour, a folder admin approves, the user can open the dashboard, and after the window closes the user can no longer open it.

**Acceptance Scenarios**:

1. **Given** a user with no access to a dashboard, **When** they open its link, **Then** they see the request page for that dashboard instead of a not-found or permission error.
2. **Given** the request page, **When** the user submits a request for View for 2 hours with a justification, **Then** a pending request is created, the resolved approvers are notified in-app and by email, and the page lists the approvers (by display name) and the channels they were notified on.
3. **Given** a pending request, **When** an eligible approver approves it, **Then** the requester can use the requested access on their next page load and both parties see the decision in the request timeline.
4. **Given** an approved grant, **When** its end time passes, **Then** the access the grant added is removed within 2 minutes, the request shows *Expired*, and any access the user had before the grant is unchanged.
5. **Given** a pending request, **When** an approver denies it, **Then** the requester is notified by email and in-app and no access is added.
6. **Given** a pending request, **When** the requester cancels it, **Then** it moves to *Cancelled* and approvers can no longer act on it.
7. **Given** a data source the user cannot query, **When** they request *Query* access, **Then** the request is routed to that data source's approvers.

---

### User Story 2 - Owners, not org admins, decide (Priority: P1)

Requests are routed to the people who own the access in question: the folder that contains a dashboard, the folder itself, the data source, or the team. Owners can attach an approval policy to their folder, team or data source that names approvers, requires one or two approvals, sets default and maximum durations, limits which request kinds are allowed, and names a contact point to notify. Org admins are always the fallback and can decide any request in their org.

**Why this priority**: Without correct routing every request lands on org admins, which is the status quo the feature exists to fix (G2), and without enforced policy rules the time-box and four-eyes guarantees (G3, G4) don't hold.

**Independent Test**: Attach a policy requiring two approvals to a folder; a request for a dashboard in a subfolder (with no policy of its own) is routed to that policy's approvers, stays pending after the first approval, is approved after a second distinct approver approves, and is denied immediately if anyone denies.

**Acceptance Scenarios**:

1. **Given** a folder with no policy, **When** a user requests access to a dashboard in it, **Then** the approvers are the users holding Admin on that folder (excluding the requester), and org admins can also decide.
2. **Given** a parent folder with a policy and a subfolder without one, **When** a request targets the subfolder, **Then** the parent's policy applies.
3. **Given** a policy with `requiredApprovals = 2`, **When** one approver approves, **Then** the request stays pending; **When** a second, different approver approves, **Then** it is approved; **When** anyone denies at any point, **Then** it is denied.
4. **Given** a policy with a maximum duration of 4h, **When** a user requests 6h, **Then** the request is rejected with a message stating the 4h maximum.
5. **Given** a policy that does not allow a request kind, **When** a user requests that kind for that home, **Then** the request is rejected with a clear message.
6. **Given** a user who holds Admin on a folder (or the org), **When** they open the folder's policy tab, **Then** they can view and edit the policy; users without Admin on the home cannot.
7. **Given** a request whose requester is also one of the home's admins, **When** approvers are resolved, **Then** the requester is excluded from the approvers and can never approve their own request.

---

### User Story 3 - Incident elevation with on-call auto-approval (Priority: P2)

Kemal is on call for Payments. Paged at 03:10, he opens the `Settlement latency` dashboard, needs to silence alerts and create a service account, and only has Viewer. From the dashboard's **⋯** menu he chooses **Request elevation**, picks *Editor* for *2 hours*, and submits. An on-call source (PagerDuty) has been configured for elevations from the Payments folder; Kemal is on the current schedule, so the request is approved within seconds and recorded with "On-call schedule" as the approver. At 05:10 his role goes back to Viewer.

**Why this priority**: Delivers G6 and the 23-minute → under-1-minute incident improvement, but depends on Story 1/2 mechanics.

**Independent Test**: Configure a test on-call source that lists a user as on call; that user's elevation request is approved within 10 seconds; a user not on call gets a normal pending request; after expiry, both users' basic roles are what they were before.

**Acceptance Scenarios**:

1. **Given** an on-call source configured for the request's home and the requester currently on call, **When** they submit an eligible request, **Then** it is approved within 10 seconds and the timeline records "On-call schedule" as the approver.
2. **Given** the requester is not on call, **When** they submit, **Then** the request follows normal approval.
3. **Given** the on-call source is unreachable or returns an error, **When** a request arrives, **Then** the request falls back to normal approval, the requester is told auto-approval was unavailable, and the lookup error is counted.
4. **Given** an elevation grant from Viewer to Editor, **When** it ends, **Then** the user's basic role returns to Viewer, unless someone else changed the user's role during the window, in which case the role is left as they set it and the timeline notes it.
5. **Given** elevation is requested from a page that is not a dashboard, **When** the request is created, **Then** its home is the org.
6. **Given** a policy editor with an on-call source, **When** the admin clicks **Test source**, **Then** they see the call's status and the response (and the emails it extracted), so they can correct the emails selector.

---

### User Story 4 - Approve or deny from Slack and email (Priority: P2)

The Payments folder's policy notifies `#payments-access` through the org's existing "Payments Slack" contact point. Jonas, a folder admin, sees the request in Slack with **Approve** and **Deny** buttons, clicks **Approve**, and the message updates to "Approved by Jonas Berg · 4h". Ines gets an email and an in-app notification. Approvers who receive the email can follow its link to the request page and decide there.

**Why this priority**: Meets approvers where they are (G5) and is a design-partner ask, but the core feature works without it.

**Independent Test**: With a Slack contact point configured for verified interactivity, a policy-linked request posts one Slack message; clicking Approve as a Slack user whose email matches an eligible approver approves the request and updates the message; clicking as a non-approver is refused and the message is unchanged.

**Acceptance Scenarios**:

1. **Given** a policy with a Slack contact point, **When** a request is created, **Then** exactly one message is posted to that contact point with the request summary and Approve/Deny buttons (or an "Open in Grafana" button when button clicks can't be verified, see FR-040).
2. **Given** a verified button click from a Slack user whose identity resolves to an eligible approver, **When** they click Approve, **Then** the decision is recorded as that Grafana user with channel *Slack* and the Slack message is updated with the outcome.
3. **Given** a button click from a Slack user who is not an eligible approver, or who can't be matched to a Grafana user, **When** they click, **Then** no decision is recorded and the clicker sees an ephemeral explanation.
4. **Given** a button click that cannot be verified as coming from Slack, **When** it reaches Grafana, **Then** it is rejected and no decision is recorded.
5. **Given** an approval email, **When** the approver follows its link, **Then** they land on the request page (after signing in, if needed) and decide there.
6. **Given** a decision made in any channel, **When** it is recorded, **Then** the Slack message (if any) is updated and the requester is notified by email and in-app.

---

### User Story 5 - Expiry reminders, extension and early revoke (Priority: P2)

Fifteen minutes before a grant ends, the requester gets a reminder with an **Extend** button that opens a new request for the same access; it goes through approval again and, if approved, moves the existing grant's end time. Approvers and org admins can end any grant early from the request page.

**Why this priority**: Makes time-boxing tolerable for real work and gives owners a kill switch; builds on Story 1.

**Independent Test**: Create a 30-minute grant, observe the reminder 15 minutes before the end, approve an extension and verify the end time moved; separately revoke a grant and verify access is removed immediately.

**Acceptance Scenarios**:

1. **Given** an active grant, **When** it is 15 minutes from ending, **Then** the requester receives an in-app and email reminder with an Extend action.
2. **Given** the requester uses Extend, **When** the extension is approved, **Then** the original grant's end time moves to the new end and no second grant is created; the total window never exceeds the policy maximum measured from the moment of approval.
3. **Given** an active grant, **When** an approver or org admin revokes it, **Then** the access is removed on the requester's next page load and the request shows *Revoked* with who revoked it.
4. **Given** someone else separately gave the user the same access during the window, **When** the grant ends or is revoked, **Then** that separately given access is kept.

---

### User Story 6 - Join a team (Priority: P3)

Ravi asks to join the `sre-platform` team from the team's page, as Member, permanently or time-boxed depending on the team's policy. The team admins are asked.

**Why this priority**: Useful and low-risk, but less urgent than resource and incident access.

**Independent Test**: A non-member requests membership; a team admin approves; Ravi appears as a member; for a time-boxed membership, he is removed at the end of the window.

**Acceptance Scenarios**:

1. **Given** a team whose policy allows permanent membership, **When** a request for permanent membership is approved, **Then** the user is added as Member and no end time is set.
2. **Given** a team whose policy does not allow permanent membership, **When** a user requests it, **Then** the request is rejected and the user is offered a time-boxed duration.
3. **Given** a time-boxed membership grant, **When** it ends, **Then** the membership the grant added is removed; if the user was already a member before, nothing is removed.

---

### User Story 7 - Request access to a resource in another org (Priority: P3)

Ines opens a link to a dashboard that belongs to another org on the same instance, of which she is not a member. She sees the request page for the org that owns the dashboard. When the request is approved she is added to that org with basic role `None` plus the requested access.

**Why this priority**: A top ask from multi-org design partners, but restricted to multi-org instances and switchable off by operators.

**Independent Test**: On an instance with two orgs, a member of org A requests View on a dashboard in org B; after approval by org B's folder admin, the user is a member of org B with role `None` and can open only that dashboard; after expiry, the membership added by the grant is removed.

**Acceptance Scenarios**:

1. **Given** cross-org requests are enabled, **When** a user opens a link to another org's dashboard, **Then** the request page for the owning org is shown and the request is created in that org.
2. **Given** an approved cross-org grant, **When** it is applied, **Then** the user becomes a member of the owning org with basic role `None` plus the requested access.
3. **Given** the cross-org grant ends, **When** it is reverted, **Then** the org membership is removed if the grant added it and nothing else in that org was given to the user meanwhile.
4. **Given** the operator disabled cross-org requests, **When** a user opens a link to another org's resource, **Then** they get the existing not-found behavior and no request page.

---

### User Story 8 - Org admins manage Access Requests for their org (Priority: P3)

Under *Administration → Users and access → Access requests*, org admins can turn the feature off for their org, disable role elevation, set the org default policy, and see an inbox of all requests in their org.

**Why this priority**: Required for safe rollout and governance; small in scope.

**Independent Test**: Turn off role elevation for an org; elevation requests are refused with a clear message while resource requests continue to work.

**Acceptance Scenarios**:

1. **Given** an org admin disables Access Requests for the org, **When** users hit a page they cannot access, **Then** they see the existing error behavior; existing active grants still end on schedule.
2. **Given** role elevation is disabled for the org, **When** a user tries to request elevation, **Then** the option is not offered and API attempts are rejected.
3. **Given** any user, **When** they open the *Access requests* inbox, **Then** they see requests they made and requests they can decide, filterable by state.

---

### Edge Cases

- **Requester is the only admin of the home**: they are excluded; the request falls back to org admins (excluding the requester). If nobody else is eligible, the request stays pending, is flagged "no approver available" and is visible to all org admins.
- **Requester already has the requested access (or more)**: the request page says so and links to the resource instead of offering a request.
- **Duplicate request**: a second pending request for the same target and kind by the same user is refused and the existing one is shown; if an active grant already covers it, the user is directed to Extend.
- **Approver loses their Admin between notification and decision**: eligibility is checked again at decision time; the decision is refused.
- **Target or home deleted while pending**: the request is cancelled automatically with reason "target removed". If deleted while a grant is active, the grant is marked ended and nothing is left to revert.
- **Policy changes while pending**: the policy in effect when the request was created governs required approvals and maximum duration; approver eligibility is evaluated at decision time.
- **Grant revert fails** (e.g., transient storage error): it is retried every sweep until it succeeds; the grant shows "ending overdue" and an error is logged and counted. The grant is never silently left in place.
- **User's basic role changed by someone else during an elevation window**: the role is not overwritten at the end of the window (FR-026).
- **Two grants overlapping on the same access**: prevented by the duplicate rule; extension is used instead.
- **Feature disabled (instance, org or toggle) while grants are active**: active grants still end on schedule and are reverted.
- **Pending request never decided**: auto-cancelled after 7 days and the requester is notified.
- **Two approvers decide at the same moment**: exactly one outcome is recorded; the later decision is told the request is already decided.
- **On-call source returns a huge, slow or malformed response**: the lookup times out within 5 seconds, response size is bounded, and the request falls back to normal approval.
- **Slack user's email matches no Grafana user, or several**: no decision is recorded; the clicker is told to decide in Grafana.
- **Justification containing markup or Slack mentions (`@channel`, `<!here>`)**: displayed as plain text everywhere; mentions are neutralised in Slack.
- **Requester is deleted or removed from the org while a grant is active**: the grant is ended; nothing further to revert.
- **Request for a UID that doesn't exist, or that the user is not allowed to request (cross-org disabled)**: the user sees the same response as today's not-found, so the request page does not confirm a resource's existence beyond what today's behavior reveals.

## Requirements *(mandatory)*

### Functional Requirements

**Request kinds and request page**

- **FR-001**: The system MUST support three request kinds: *resource access* (dashboard or folder at View / Edit / Admin; data source at Query / Edit / Admin), *team membership* (Member), and *role elevation* (org basic role Editor or Admin). Requests for Grafana Server Admin MUST NOT be possible.
- **FR-002**: The system MUST show a request page for any dashboard, folder or data source UID exactly where the user would otherwise get a not-found or permission error. A user MUST NOT need any access to the resource to open its request page.
- **FR-003**: The request page MUST offer a level picker, a duration (defaulting to the policy's default), and a required justification (1–500 characters). Users MUST be able to request elevation from a dashboard's menu and from org-level navigation, and team membership from the team's page.
- **FR-004**: After submission, the request page MUST show the request's state, the approvers asked (display names) and the channels they were notified on, and MUST open the resource automatically once access is granted if the page is still open.
- **FR-005**: Requesters MUST be able to cancel their own pending requests. Pending requests MUST be auto-cancelled after 7 days without a decision, with the requester notified.
- **FR-006**: The system MUST refuse duplicate pending requests from the same user for the same target and kind, and MUST refuse requests for access the user already holds or that an active grant already covers (directing them to Extend instead).

**Cross-org requests**

- **FR-007**: When a link points to a resource in another org on the instance and the operator has not disabled cross-org requests, the request MUST be created in the org that owns the resource and routed by that org's rules. On approval, the requester MUST be added to that org with basic role `None` plus the requested access.
- **FR-008**: Only resource-access requests MAY be cross-org. Role elevation and team membership MUST only be requestable within an org the user already belongs to.

**Routing**

- **FR-009**: Every request MUST have a **home** that determines who decides it. The system MUST derive the home from the target itself: resource access → the folder containing the resource (a folder's home is itself; a data source's home is the data source); team membership → the team.
- **FR-010**: For role elevation, the request MUST record the dashboard (and its folder) the user was looking at as **context**. The home used for authority is the org; the context folder's elevation settings (FR-015) may route and auto-approve only where an org admin has configured them. Elevation requested from anywhere other than a dashboard has the org as both home and context.
- **FR-011**: Requests created through the API (runbooks, chatops) MUST use the same derivation. A client-supplied `home` MUST be ignored for resource access and team membership, and for role elevation MUST only be accepted as context if it names a folder containing a dashboard; it MUST never let a requester choose who approves their request.
- **FR-012**: Approvers MUST be resolved from the home's approval policy. Without a policy, approvers are the users holding Admin on the home; for the org home, the org admins. Org admins MUST always be able to decide any request in their org. The requester MUST always be excluded from the resolved approvers.
- **FR-013**: Approver eligibility MUST be re-checked at decision time against current permissions and policy.

**Approval policies**

- **FR-014**: Admins of a folder, team or data source, and org admins, MUST be able to attach an approval policy to it, with: approvers (users and/or teams; empty means "Admins of the home"), required approvals (1 or 2, default 1), default and maximum duration (capped by the instance maximum), allowed request kinds, an optional notification contact point, and an optional on-call source. Folder policies MUST be inherited by subfolders until one sets its own. Each org MUST have one default policy, editable by org admins.
- **FR-015**: A policy MUST only authorise access within its owner's authority: folder, team and data source policies govern access to that folder/team/data source. Settings that route or auto-approve **role elevation** (approvers for elevation, required approvals for elevation, and an on-call source for elevation) MUST only be editable by org admins, whether they sit on the org default policy or on a folder's policy as "elevation from this folder".
- **FR-016**: Elevation to org Admin MUST only be decided by org admins (or approvers an org admin named for elevation) and MUST NOT be auto-approved by an on-call source unless an org admin explicitly enabled that for the policy.
- **FR-017**: The policy editor MUST be a tab next to *Permissions* on folder, team and data source pages, plus the org-level settings page.

**Deciding**

- **FR-018**: Eligible approvers MUST be able to approve or deny in Grafana (request page or the *Access requests* inbox), from email (links open the request page; no action is taken by merely following a link), or from Slack (FR-038–FR-043).
- **FR-019**: With one required approval, the first decision MUST win. With two required, the request MUST be approved only when two **different** eligible approvers have approved, and MUST be denied as soon as any eligible approver denies.
- **FR-020**: No request MUST ever be approved by its requester, in any channel. The PRD rule "record the requester's request as approved by themselves" is NOT adopted (see Assumptions).
- **FR-021**: Concurrent decisions MUST produce exactly one outcome; later decisions on a decided request are refused with an explanation.

**Grants**

- **FR-022**: On approval, the grant MUST be applied as ordinary Grafana access — a managed permission on the resource, a team membership, or a change of basic role — so every part of Grafana treats the requester like a permanent holder for the length of the window.
- **FR-023**: The applied change MUST be exactly the requested access on the requested target for the requested user — never broader — and MUST be visible on the requester's next page load (not after a cache delay).
- **FR-024**: The system MUST apply grants on behalf of the decision, so approvers deciding from Slack or email need not personally be able to edit permissions on the target; the authority comes from the approver's eligibility (FR-012, FR-013, FR-015) verified at decision time. The applying identity MUST NOT be able to grant Server Admin or anything outside the request's org.
- **FR-025**: Requesters MUST pick a duration up to the policy maximum, which MUST NOT exceed the instance maximum (default 8h, hard ceiling 24h). Team membership MAY be permanent only if the team's policy allows it; no other kind may be permanent.
- **FR-026**: When a grant ends or is revoked, the system MUST revert exactly what it applied and nothing else: remove the managed permission it created, remove the team membership (and cross-org org membership) it added, and restore the previous basic role **only if** the user's current role is still the one the grant set. Access given separately during the window MUST be kept.
- **FR-027**: Grants MUST be reverted within 2 minutes of their end time, including while the feature is disabled for the org or instance. Failed reverts MUST be retried until they succeed and MUST be surfaced to org admins.
- **FR-028**: Approvers and org admins MUST be able to revoke an active grant early; the access MUST be removed on the requester's next page load.
- **FR-029**: Fifteen minutes before a grant ends, the requester MUST receive an in-app and email reminder with an Extend action. Extend MUST open a new request linked to the grant that goes through approval again; an approved extension MUST move the existing grant's end time, never beyond the policy maximum measured from the moment the extension is approved.

**On-call auto-approval**

- **FR-030**: A policy MAY name an on-call source: Grafana IRM, PagerDuty, Opsgenie (US or EU region), or a custom HTTP(S) endpoint whose JSON response is filtered by an emails selector.
- **FR-031**: When a request arrives for a home with an on-call source, the system MUST check whether the requester is currently on call; if so, the request MUST be approved immediately and recorded with "On-call schedule" as the approver. The match MUST use the requester's verified Grafana account email, compared case-insensitively.
- **FR-032**: On-call answers MAY be cached per policy for up to the configured TTL (default 30s). Lookups MUST time out within 5 seconds and fall back to normal approval on any error.
- **FR-033**: Custom endpoints MUST only call destinations permitted by the instance operator. Loopback, link-local (including cloud metadata addresses) and private-network destinations MUST be refused unless the operator explicitly allows them, and redirects MUST NOT lead to a refused destination.
- **FR-034**: The policy editor MUST offer **Test source**, running the same lookup and showing the status, the response body (truncated to 64 KB and shown as plain text) and the emails extracted. It MUST be available only to those who can edit the policy and subject to FR-033.
- **FR-035**: API keys and header values for on-call sources MUST be stored encrypted and MUST never be returned after being saved (write-only; the editor shows only whether a value is set).

**Notifications**

- **FR-036**: New requests MUST notify every resolved approver (except the requester) in-app and by email, and post one message to the policy's contact point if one is set. Decisions MUST notify the requester by email and in-app and update the Slack message.
- **FR-037**: User-provided text (justification, titles) MUST be rendered as plain text in Grafana, email and Slack; Slack mentions and broadcast tokens in that text MUST be neutralised.

**Slack actions**

- **FR-038**: Slack notifications MUST reuse the org's existing Slack alerting contact points; no separate Slack setup is required to receive notifications.
- **FR-039**: A Slack button click MUST be accepted only if its signature verifies against a signing secret known to Grafana (the contact point's new optional **Signing secret**, or the Grafana Slack app's secret for webhook-based contact points routed through it) and its timestamp is within 5 minutes. Matching request UID and channel ID alone MUST NOT be sufficient (see Assumptions).
- **FR-040**: For contact points where button clicks cannot be verified, the Slack message MUST instead carry an **Open in Grafana** button linking to the request page, so every existing Slack contact point still works on day one for notifications.
- **FR-041**: The clicking Slack user MUST be matched to a Grafana user by email, taken from the verified payload or looked up via the contact point's bot token. The match MUST be to exactly one Grafana user who is an eligible approver at that moment; otherwise no decision is recorded.
- **FR-042**: Slack decisions MUST be recorded as the matched Grafana user with channel *Slack*.
- **FR-043**: The Slack actions endpoint MUST be usable without a Grafana session and MUST be rate-limited.

**Request card and visibility**

- **FR-044**: The request card MUST be the same page for requesters and approvers but MUST show each viewer only what they are allowed to see:
  - *Requester (before and after submission)*: kind, title and folder path of the target, the approvers' display names, and the names of the channels they were notified on.
  - *Approvers and org admins*: additionally the description and tags, for folders the number and titles of dashboards directly inside, for data sources the type, name and URL host and database name, and the current Admin holders of the target with their logins and emails.
  - Credentials, secret fields and data source user names MUST never be shown in the card.
- **FR-045**: A snapshot of the approver-level summary MUST be stored with the request at submission so approvers see what was asked for even if the target later changes.
- **FR-046**: A request MUST be visible only to its requester, its eligible approvers and org admins. The timeline MUST list each event (created, each decision with actor and channel, auto-approval, apply, extension, revoke, expiry, revert failures).
- **FR-047**: Users MUST be able to list their requests and the requests they can decide, filtered by state (pending, approved, denied, expired, revoked, cancelled).
- **FR-048**: Each user MUST be limited to 20 pending requests at a time, and request creation and previews MUST be rate-limited per user, to prevent notification spam and UID probing.

**Administration and configuration**

- **FR-049**: The feature MUST be behind the `accessRequests` feature toggle and an instance setting (off by default), with instance settings for maximum grant duration (default 8h, ceiling 24h), sweep interval (default 60s), cross-org requests (default on), on-call cache TTL (default 30s), and allowed custom on-call destinations (default none).
- **FR-050**: Org admins MUST be able to turn the feature off for their org, disable role elevation, and set the org default policy.

**Permissions**

- **FR-051**: Any signed-in user on the instance MUST be able to open request pages and create requests (subject to FR-008 and FR-048). Viewing a request is limited per FR-046; deciding and revoking to eligible approvers and org admins; managing a policy to Admins of the home and org admins (subject to FR-015); org-wide settings to org admins.
- **FR-052**: New permissions for reading requests, deciding requests and writing policies MUST be granted to the matching Admin levels through the existing permission sets so existing folder, team and data source admins get them without configuration.

**Observability**

- **FR-053**: The system MUST record counts of requests by kind and state, time to decision by channel, active grants, on-call lookup errors by source, and revert failures, following the repository's metric naming and cardinality conventions.
- **FR-054**: Every create, decision, auto-approval, apply, revert, revoke, policy change and rejected Slack action MUST be written to the server log under the access-requests logger and, on Enterprise, to the audit log. Logs MUST NOT include secrets or full on-call responses.

### Key Entities

- **Access Request**: one user's ask for one piece of access. Org, kind, target (kind + UID), level or role, home (kind + UID), context (for elevation), requester, justification, requested duration, state (pending, approved, denied, expired, revoked, cancelled), stored resource summary snapshot, notification references (contact point, Slack channel, message), optional link to the grant it extends, timestamps.
- **Decision**: an approve/deny on a request. Actor (a Grafana user, or "On-call schedule"), channel (web, email, Slack, on-call), timestamp.
- **Grant**: the access actually applied for an approved request. User, org, what was changed (managed permission(s), team membership, org membership, previous and granted basic role), start, end (none for permanent team membership), state (active, ended, revoked), revert attempts.
- **Approval Policy**: attached to a folder, team, data source or the org default. Approvers, required approvals, default/max duration, allowed kinds, notification contact point, optional on-call source (type, endpoint/region, encrypted credentials and headers, emails selector), and org-admin-only elevation settings.
- **Org Access Requests Settings**: per-org enablement, role-elevation enablement, default policy.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user who lands on something they can't open can submit a request in under 30 seconds and in at most 3 interactions after landing (pick level, enter justification, submit).
- **SC-002**: Median time from page to access for on-call responders with a configured on-call source is under 1 minute; auto-approved requests are usable within 10 seconds of submission.
- **SC-003**: 100% of grants with an end time are reverted within 2 minutes of that time, verified by sampling grants after expiry in testing and in dogfood.
- **SC-004**: 0 requests are approved by their own requester, and 0 role elevations are approved by anyone other than an org admin, an org-admin-named approver or an org-admin-configured on-call source (verified by audit of the decision history).
- **SC-005**: 0 accepted Slack actions without a valid signature (verified by negative tests and production logs).
- **SC-006**: At least 80% of resource-access requests are decided by folder, team or data source owners rather than by org admins at design partners during preview.
- **SC-007**: 50% fewer "how do I get access" support tickets in the first quarter after GA.
- **SC-008**: Standing org Admin count down 30% at design partners by end of Q3 2027.
- **SC-009**: Grant expiry never removes access that was given outside the grant during the window (0 incidents in testing and during preview).

## Assumptions

**Decisions on PRD open questions**

- Copy-access ("request the same as <colleague>") is out of scope for v1.
- Microsoft Teams buttons are out of scope for this release; Slack is the only chat integration.
- Approvers cannot shorten the requested duration in v1; they deny with a note and the requester re-requests. Revisit when the design mock is estimated.
- No approver digest emails in v1; each request notifies individually. The 20-pending-request cap (FR-048) limits volume.

**Deliberate deviations from the PRD (security)** — these were decided without being able to consult the PRD author and should be confirmed with Access Control before planning is finalised:

- **Self-approval (PRD §6.4)**: the PRD records a request as approved by the requester when they are among the resolved approvers. This contradicts G4 ("four eyes") and would let any folder admin grant themselves anything that folder's policy governs, including elevation. Decision: the requester is always excluded and the request goes to other approvers or org admins (FR-012, FR-020).
- **Client-chosen home (PRD FR-4/FR-5)**: letting the client pass `home` and routing org-role elevation to a folder's admins means any user who can create a folder (and thus becomes its Admin) could route their own org Admin elevation to themselves or an accomplice, and attach an on-call source they control. Decision: the home is derived server-side; for elevation the dashboard folder is context only, and elevation routing/auto-approval settings are editable only by org admins (FR-009–FR-011, FR-015, FR-016). The PRD's incident flow (§4.3) still works once an org admin configures the Payments folder's elevation on-call source.
- **Unsigned Slack actions (PRD §7.1)**: accepting button clicks when the request UID and channel ID match would let anyone who knows those values (both visible to every channel member) forge an approval, and trusting `user.email` from an unverified payload would let them choose who it is recorded as. Decision: only signature-verified actions are accepted; unverifiable contact points get an "Open in Grafana" button instead (FR-039–FR-041). Every existing Slack contact point still receives notifications on day one.
- **Resource summary exposure (PRD §6.2)**: the PRD shows data source URL, database, data source user name and Admin holders' emails to any signed-in user for any UID, including users with role `None` and users from other orgs. Decision: requesters see only kind, title, folder path and approver names; richer detail is for approvers and org admins; data source user names and secrets are never shown (FR-044).
- **Custom on-call endpoints and Test source (PRD §7.2)**: server-side calls to admin-supplied URLs, with the response body shown back, are a server-side request forgery risk (e.g., cloud metadata endpoints) open to any folder admin. Decision: custom destinations must be allowed by the instance operator; private, loopback and link-local destinations are refused unless allowed (FR-033, FR-034). Self-managed partners such as Halvorsen configure their rota service's host once.
- **Basic-role revert (PRD FR-9)**: restoring the "previous role" unconditionally would undo a role change an admin made during the window. Decision: restore only if the role is still the one the grant set (FR-026).

**Other assumptions**

- Signed-in users only; anonymous and service-account identities cannot create requests. Request pages are shown to users who are signed in to the instance; unauthenticated users go through sign-in first.
- The folder creator holding Admin on the folder (existing behavior) is unchanged; FR-015 is what prevents this from becoming an elevation path.
- Grants revert within 2 minutes (60s sweep plus processing); "visible on next page load" relies on clearing the affected user's cached permissions after apply and revert.
- Pending requests auto-cancel after 7 days; justification is required and limited to 500 characters; the per-user pending cap is 20. These are defaults chosen for this spec.
- Email notifications require SMTP to be configured; without it, in-app notifications still work.
- Slack bot-token lookups require the contact point's token to have permission to read user emails; if it doesn't, users decide in Grafana.
- Org admin is the highest role requestable; Server Admin is out of scope (PRD non-goal).
- Disabling the feature never strands granted access: sweeping and reverting continue while any active grant exists.
- Users matched by email (Slack, on-call) are matched on the Grafana account's email; instances whose users' emails are not verified/trusted should not enable on-call auto-approval or Slack actions — this is called out in the documentation.
- Out of scope (PRD non-goals): replacing RBAC custom roles or Permissions tabs, identity-governance integrations, approval workflows for content changes.
- Depends on existing Grafana capabilities: folder, team, data source and org membership management; managed permissions; alerting Slack contact points; email notifications; secret encryption; IRM plugin (for the IRM on-call source).
