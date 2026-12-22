# Feature Specification: Access Requests & Just-in-Time Access

**Feature Branch**: `001-access-requests`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Access Requests & Just-in-Time Access' (rev 5, 2026-11-30): one-click requests for dashboard, folder, data source, team and org-role access; routing to the owners of that access; decisions in Grafana, email and Slack; time-boxed grants that revert on their own; on-call auto-approval."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request access to a resource from a link and get it once approved (Priority: P1)

A signed-in user opens a link to a dashboard, folder or data source they cannot open. Instead of "not found" or a bare permission error, they see a request page for that item. They pick an access level (View / Edit / Admin for dashboards and folders; Query / Edit / Admin for data sources), a duration (pre-filled with the policy default) and a short justification, and submit. The page then shows that the request is pending and who has been asked. An owner of that access (folder admin, data source admin, or org admin as fallback) opens the request in Grafana and approves or denies it. On approval the requester gets exactly the requested access for the requested window, and the item opens for them without further action; when the window closes, the access is removed automatically.

**Why this priority**: This is the core loop (ask → owner decides → time-boxed grant → automatic clean-up). It delivers goals G1, G2, G3 and G4 on its own and is the basis every other story builds on.

**Independent Test**: With the feature enabled, a Viewer opens a dashboard URL in a folder they cannot see, submits a 1-hour View request, a folder admin approves it from the in-Grafana inbox; the requester can then open the dashboard; after the window ends the requester is again unable to open it and all other access is unchanged.

**Acceptance Scenarios**:

1. **Given** an org Viewer without access to dashboard D in folder F, **When** they open D's URL, **Then** they see the request page for D (not a not-found/permission error) with a level picker, a duration pre-filled with the applicable policy default, and a justification field.
2. **Given** a submitted request, **When** the requester views it, **Then** they see its state (pending), the requested level and duration, and the names of the people asked (approvers' names, not their contact details).
3. **Given** a pending request whose home needs one approval, **When** a resolved approver other than the requester approves it, **Then** the requester holds the requested access within seconds, the request is *Approved*, and the requester is notified in-app and by email.
4. **Given** a pending request, **When** an approver denies it, **Then** no access is granted, the request is *Denied*, and the requester is notified.
5. **Given** an active grant, **When** its end time passes, **Then** within one sweep interval (default 60 s) the access added by the grant is removed, the request moves to *Expired*, and any access the user received from other sources during the window remains.
6. **Given** a requested duration longer than the home's maximum, **When** the requester submits, **Then** the request is rejected with a message stating the maximum allowed duration.
7. **Given** a requester who already holds the requested level or higher, **When** they open the request page, **Then** they are taken to the item instead of being offered a request.

---

### User Story 2 - Approvers decide from wherever they are (Priority: P1)

Approvers are told about new requests in-app and by email, and — when the home's policy names a Slack contact point — in that Slack channel. They can decide from the request page, from the *Access requests* inbox, by following the email link to the request page, or with Approve/Deny buttons in Slack. The request page shows the same card to requester and approver so the approver understands what is being asked for.

**Why this priority**: Without timely decisions the core loop stalls; Slack and email decisions (G5) are explicitly requested by design partners (Brightline Health) and drive the time-to-access metric.

**Independent Test**: Create a request whose home policy names a Slack contact point configured with a signing secret; click *Approve* in Slack; verify the grant is applied, the Slack message updates to "Approved by <name> · <duration>", and the decision appears in the request timeline with channel *Slack*.

**Acceptance Scenarios**:

1. **Given** a new request, **When** approvers are resolved, **Then** every resolved approver except the requester is notified in-app and by email, and exactly one message is posted to the policy's contact point if one is set.
2. **Given** an approval email, **When** the approver follows its link, **Then** the request page opens and the approver must decide there while signed in; the email link alone never approves or denies anything.
3. **Given** a Slack message with buttons from a contact point that has a signing secret, **When** a Slack user whose verified email matches a Grafana user who is a resolved approver clicks *Approve*, **Then** the decision is recorded as that Grafana user with channel *Slack* and the Slack message is updated.
4. **Given** a Slack button click whose signature is missing or invalid, or that arrives more than 5 minutes after its timestamp, **When** Grafana receives it, **Then** it is rejected and no decision is recorded.
5. **Given** a Slack contact point without a signing secret, **When** a request notification is posted to it, **Then** the message contains an *Open in Grafana* link to the request page instead of Approve/Deny buttons.
6. **Given** a Slack click from a user who does not map to a Grafana user, or maps to a user who is not allowed to decide this request, **When** Grafana receives it, **Then** no decision is recorded and the clicker receives an ephemeral "you are not an approver for this request" response.
7. **Given** a request already decided, **When** another approver tries to decide it (any channel), **Then** they are told it has already been decided and by whom.

---

### User Story 3 - On-call responder gets elevated access in under a minute (Priority: P2)

An on-call responder paged during an incident needs more than they have — for example, the org Editor role to silence and re-route alerts. They choose **Request elevation** (from a dashboard's menu or elsewhere), pick a role and duration, and submit. If the policy governing the request names an on-call source and the responder is on call right now, the request is approved automatically and recorded with "On-call schedule" as the approver. When the window ends, the role reverts.

**Why this priority**: Delivers G6 and the headline incident metric (23-minute median → under 1 minute), but depends on Story 1's grant/revert machinery.

**Independent Test**: Configure the org default policy with a Custom endpoint on-call source returning the responder's email; as an org Viewer request Editor for 2 hours; verify approval within 10 s, the role is Editor, and after 2 hours (or a simulated clock) the role is back to Viewer.

**Acceptance Scenarios**:

1. **Given** the governing policy has an on-call source and the requester's email is in the current on-call list, **When** they submit a request of a kind that policy allows, **Then** the request is approved within 10 seconds, recorded with approver "On-call schedule", channel *On-call*.
2. **Given** the requester is not on call, or the on-call source fails or times out, **When** they submit, **Then** the request falls back to normal human approval and approvers are notified; a lookup failure is logged and counted.
3. **Given** a role-elevation request submitted from a dashboard's menu, **When** it is created, **Then** it is decided by org admins (org home) under the org default policy, and the dashboard and its folder are shown on the card as context.
4. **Given** a role-elevation grant to Editor from Viewer, **When** it ends, **Then** the user's role returns to Viewer — unless an admin changed the user's role during the window, in which case that change is kept and nothing is reverted.
5. **Given** an org admin has disabled role elevation for the org, **When** a user tries to request elevation, **Then** the option is not offered and the request is rejected if submitted directly.

---

### User Story 4 - Owners manage approval policies (Priority: P2)

A folder admin, team admin, data source admin or org admin opens a new *Access requests* tab next to *Permissions* and configures who approves, how many approvals are needed (1 or 2), default and maximum durations, which request kinds are allowed, an optional Slack contact point and an optional on-call source. Folder policies apply to subfolders until a subfolder sets its own. Org admins also set the org default policy and org-wide switches.

**Why this priority**: Routing to owners (G2) and two-approver production folders (Kestrel Payments) need policies, but sensible defaults ("Admins of the home", 1 approval) make Story 1 usable without them.

**Independent Test**: As a folder admin, set a policy with two required approvals and a 4-hour maximum on folder F; request access to a dashboard in a subfolder of F; verify both limits apply and the request needs two distinct approvers.

**Acceptance Scenarios**:

1. **Given** a policy requiring two approvals, **When** one approver approves, **Then** the request stays pending; **When** a second, different approver approves, **Then** it is approved; **When** anyone denies at any point before that, **Then** it is denied.
2. **Given** a policy maximum higher than the instance's `max_grant_duration`, **When** an admin saves it, **Then** the save is rejected (or capped) with an explanation.
3. **Given** a subfolder without its own policy, **When** a request targets a dashboard in it, **Then** the nearest ancestor folder's policy applies; with none, the org default policy applies with approvers "Admins of the home".
4. **Given** a policy with an on-call source, **When** the admin clicks **Test source**, **Then** they see whether the call succeeded and the list of emails the configured path selected (or the error), but not the raw response body or response headers.
5. **Given** a user without Admin on the home and who is not an org admin, **When** they try to view or change its policy, **Then** they are refused.

---

### User Story 5 - Expiry reminder, extension and early revoke (Priority: P2)

Fifteen minutes before a grant ends, the requester gets a reminder with an **Extend** button that opens a new request for the same access, linked to the current grant, which goes through approval again. Approvers and org admins can end any grant early from the request page.

**Why this priority**: Makes time-boxing tolerable for longer tasks and gives owners a kill switch; not needed for first value.

**Independent Test**: Create a 30-minute grant; verify the reminder arrives 15 minutes before end; extend it and approve; verify the end time moved; then revoke it and verify access is removed immediately and the request is *Revoked*.

**Acceptance Scenarios**:

1. **Given** an active time-boxed grant, **When** 15 minutes remain, **Then** the requester receives an in-app and email reminder with an Extend action.
2. **Given** an approved extension, **When** it is applied, **Then** the existing grant's end time moves to the approval time plus the extension duration, still bounded by the policy maximum; no second grant is created.
3. **Given** an active grant, **When** an approver or org admin revokes it, **Then** the access it added is removed immediately, the request is *Revoked*, and the requester is notified.
4. **Given** a grant that ends before its extension is decided, **When** the extension is later approved, **Then** it is applied as a fresh grant starting at approval time.

---

### User Story 6 - Join a team (Priority: P3)

A user asks to join a team from the team's page as Member, either time-boxed or permanent if the team's policy allows it. The team's admins (or the policy's approvers) decide.

**Why this priority**: Useful, but lower volume than resource access and elevation.

**Independent Test**: Request membership of team T for 1 hour; team admin approves; user is a member; after an hour the membership is removed unless it existed before the grant.

**Acceptance Scenarios**:

1. **Given** a team policy that allows permanent membership, **When** the requester picks *Permanent*, **Then** on approval the membership is added with no end time and is never reverted automatically.
2. **Given** a team policy that does not allow permanent membership, **When** the requester picks *Permanent*, **Then** the option is not offered and a direct submission is rejected.

---

### User Story 7 - Request access to something in another org (Priority: P3)

A user is sent a link to a dashboard in another org on the same instance. They see a request page for the org that owns it; on approval they are added to that org with basic role `None` plus the requested access. Instance operators can turn this off.

**Why this priority**: Requested by Northwind Freight (12 orgs); a narrower population than in-org requests.

**Independent Test**: With `allow_cross_org_requests = true`, a user who is a member of org A only opens a dashboard link in org B, requests View for 1 hour, an org B folder admin approves, the user can open the dashboard in org B; after expiry both the permission and the org B membership added by the grant are removed.

**Acceptance Scenarios**:

1. **Given** cross-org requests are enabled, **When** a non-member opens a link to a resource in org B, **Then** a request page for org B is shown and the request is created in org B.
2. **Given** cross-org requests are disabled, **When** a non-member opens such a link, **Then** they get today's behaviour (not found) and no request page.
3. **Given** a cross-org grant ends, **When** it is reverted, **Then** the org membership it added is removed too, unless the user was added to that org by other means during the window.

---

### Edge Cases

- **Self-approval**: The requester is never an approver of their own request — not in any channel, not via a policy listing them, not as an org admin. If removing the requester leaves no approver, the request routes to the org admins (excluding the requester); if no one remains, the request is rejected at submission with a message explaining no one else can approve it.
- **Two approvals and one person**: The same user approving twice (e.g., once in Slack, once in Grafana) counts once.
- **Approver authority**: An approver can only authorize what they could grant directly: folder/data source/team admins decide only resource access or membership within their home; role elevation is decided only by org admins. A request whose kind is not in the home's `allowedKinds` is rejected at submission.
- **Home supplied by the client**: The home sent by the UI or API is checked against the target; a home that does not match the target's actual folder/team/data source (or the org, for elevation) is rejected, so a requester cannot route their request to approvers of their choosing.
- **Requesting a higher level than the approver's home grants**: e.g., Admin on a dashboard is allowed only if the home permits it; the managed permission is created on the target only.
- **Resource moved, deleted or renamed while pending**: A pending request whose target was deleted is cancelled; if moved to another folder, it is re-routed to the new home and the new approvers are notified, and previous approvals no longer count.
- **Target deleted during an active grant**: The grant ends; revert treats already-missing permissions as reverted.
- **Requester deleted, disabled or removed from the org while pending/active**: Pending requests are cancelled; active grants end.
- **Revert conflicts**: If the user's basic role was changed by someone else during the window, the revert leaves it alone. If the user already was a team member before the grant, no membership is added and none is removed. If the user already held a managed permission of equal or higher level, the grant records "nothing applied" and revert does nothing.
- **Overlapping requests**: A second pending request for the same target and kind by the same user is not created; the user is pointed to the existing one.
- **Duplicate/replayed decisions**: Slack retries and double clicks produce at most one decision.
- **Sweeper downtime**: If the server was down past an end time, overdue grants are reverted at the next run after startup; access is never extended because of downtime.
- **Concurrent decisions**: A deny and an approve arriving together yield exactly one final state; access is applied only if the final state is *Approved*.
- **No email on the requester's account**: On-call auto-approval cannot match and the request goes to human approval.
- **On-call source configured by a folder admin**: It can only auto-approve requests whose home is that folder and whose kinds the folder policy allows — never role elevation.
- **Feature disabled for an org after grants exist**: Pending requests are cancelled; active grants continue to expire and revert normally.
- **Requester cancels**: The requester may cancel their own pending request (state *Cancelled*); approvers are no longer prompted and the Slack message is updated.

## Requirements *(mandatory)*

### Functional Requirements

**Request kinds and the request page**

- **FR-001**: System MUST support three request kinds: *resource access* (dashboard or folder at View / Edit / Admin; data source at Query / Edit / Admin), *team membership* (Member), and *role elevation* (org basic role Editor or Admin). Grafana Server Admin MUST NOT be requestable.
- **FR-002**: System MUST show a request page wherever a signed-in user would otherwise receive a not-found or permission error for a dashboard, folder or data source, and MUST offer request entry points on team pages and a *Request elevation* action (including in the dashboard menu).
- **FR-003**: Before a request exists, the request page MUST reveal to the requester only: the item's kind and title, its folder path (titles only), the levels that may be requested, the duration limits, and the names of the people who will be asked. It MUST NOT reveal data source connection details (URL, database, user name), dashboard lists, descriptions, tags, email addresses, or contact point / Slack channel identifiers to anyone who cannot already read the item.
- **FR-004**: The full resource summary (kind, title, folder path, description, tags; for folders the number and titles of dashboards directly inside; for data sources type, URL and database; current Admin holders' names; resolved approvers and the notification destination name) MUST be shown only to the request's approvers and org admins, and MUST be captured at submission time so approvers see what the item was when it was requested. Data source credentials and user names are never included.
- **FR-005**: The request page and preview MUST NOT let a user discover items in orgs they are not a member of: for another org, a UID that does not exist and one that does MUST look the same to the user until a request is submitted. Within the user's own org, an item's existence and title may be shown.
- **FR-006**: When cross-org requests are enabled by the instance operator, a link to a resource in another org on the same instance MUST produce a request created in the owning org; on approval, the requester MUST be added to that org with basic role `None` plus the requested access. When disabled, no cross-org request page is shown.
- **FR-007**: System MUST prevent duplicate pending requests by the same user for the same target and kind, and MUST let a requester cancel their own pending request.
- **FR-008**: Requests MUST be creatable via the API with the same fields and the same validation as the UI (kind, target, level or role, home, duration, justification).

**Routing and approvers**

- **FR-009**: Every request MUST have a home that determines its approvers: resource access → the folder containing the resource (a folder's own home is the folder itself; a data source's home is the data source); team membership → the team; role elevation → the org.
- **FR-010**: System MUST derive or verify the home server-side from the target; a home supplied by a client that does not match MUST be rejected.
- **FR-011**: When a role-elevation request is made from a dashboard, the dashboard and its folder MUST be recorded and shown as context on the card; this context does not change who decides.
- **FR-012**: Approvers MUST be resolved from the home's approval policy; folder policies MUST be inherited by subfolders until a subfolder sets its own; without a policy, the approvers are the users holding Admin on the home (for the org home, the org admins). Org admins can always decide any request in their org.
- **FR-013**: The requester MUST be excluded from the approver set of their own request in every channel. If no approver remains, the request MUST route to the org admins other than the requester; if none remain, submission MUST fail with an explanatory message.
- **FR-014**: A request kind not listed in the home policy's allowed kinds MUST be rejected at submission.

**Deciding**

- **FR-015**: Approvers MUST be able to approve or deny from the request page and from an *Access requests* inbox in Grafana. Email notifications MUST link to the request page; following the link MUST NOT itself record a decision.
- **FR-016**: With one required approval the first decision is final. With two required approvals the request is approved when a second, distinct approver approves, and denied as soon as any approver denies. Each approval and denial MUST be recorded with the deciding user, time and channel (web, email link, Slack, on-call).
- **FR-017**: A decision MUST only be accepted from a user who is, at decision time, a resolved approver of that request or an org admin of its org, and who is not the requester.
- **FR-018**: Approvers MAY optionally add a comment when deciding; the comment is shown on the timeline and in the requester's notification.

**Granting and reverting**

- **FR-019**: On approval, System MUST apply the grant as ordinary Grafana access — a managed permission on the target, a team membership, an org membership (cross-org) or a change of the user's basic role — so that the requester is treated exactly as any permanent holder of that access for the window. Granted access MUST be effective on the requester's next action, not after a cache delay.
- **FR-020**: System MUST record exactly what each grant changed (and what the user had before) and, when the window ends or the grant is revoked, MUST revert only those changes. Revert MUST NOT remove or alter access that someone else granted or changed during the window: a basic role is restored only if it still equals the role the grant set; memberships that existed before the grant are never removed.
- **FR-021**: System MUST revert every grant whose end time has passed within one sweep interval (default 60 s), including grants that became overdue while the server was down.
- **FR-022**: Requested durations MUST NOT exceed the home policy's maximum, which MUST NOT exceed the instance's `max_grant_duration` (default 8 h, hard ceiling 24 h). Team membership MAY be permanent only if the team's policy allows it; no other kind may be permanent.
- **FR-023**: Approvers and org admins MUST be able to revoke an active grant early; the revert MUST happen immediately and the request moves to *Revoked*.
- **FR-024**: System MUST send the requester a reminder 15 minutes before a time-boxed grant ends, with an Extend action that opens a new request for the same access, linked to the current grant and subject to approval again. An approved extension moves the existing grant's end time; the new end time MUST be no later than approval time plus the policy maximum.
- **FR-025**: The authority to apply a grant MUST be limited to the specific change described by the approved request; the act of applying a grant MUST NOT be usable to make any other change.

**On-call auto-approval**

- **FR-026**: A policy MAY name an on-call source: Grafana IRM, PagerDuty, Opsgenie (US or EU region) or a custom HTTPS endpoint whose JSON response is filtered by a configured path to a list of on-call emails.
- **FR-027**: When a request arrives for a home whose policy has an on-call source, System MUST check whether the requester's email is currently on call and, if so, approve it immediately, recorded with "On-call schedule" as the approver. Lookups MUST be cached per policy for the configured TTL (default 30 s) and MUST time out quickly (5 s) and fall back to human approval on failure.
- **FR-028**: Role-elevation requests MUST only be auto-approved by an on-call source configured on the org default policy (managed by org admins).
- **FR-029**: Calls to custom on-call endpoints MUST be made only to HTTPS URLs, MUST be refused for destinations resolving to loopback, link-local (including cloud metadata), private or otherwise internal addresses unless the instance operator has explicitly allow-listed them, MUST NOT follow redirects to disallowed destinations, and MUST cap response size.
- **FR-030**: **Test source** MUST run the same lookup and show success/failure, the HTTP status, and the list of emails selected — never the raw response body or headers.
- **FR-031**: On-call API keys and custom header values MUST be stored encrypted and MUST never be returned by any read operation (write-only; shown as "configured").

**Approval policies and settings**

- **FR-032**: Policies MUST be attachable to folders, teams and data sources, plus one org default policy, with fields: approvers (users and/or teams; empty means "Admins of the home"), required approvals (1 or 2), default and maximum duration, allowed request kinds, optional Slack contact point, optional on-call source.
- **FR-033**: A policy MUST be viewable and editable only by users holding Admin on its home and by org admins; the org default policy and org-wide settings only by org admins. The editor MUST appear as a tab next to *Permissions* on folder, team and data source pages.
- **FR-034**: Org admins MUST be able to turn the feature off for their org, disable role elevation, and set the org default policy. Instance operators MUST be able to enable/disable the feature, set `max_grant_duration`, the sweep interval, `allow_cross_org_requests`, and the on-call cache TTL.
- **FR-035**: Policy changes MUST NOT alter requests already decided; pending requests are re-evaluated against the new policy (approvals already given remain only if the approver is still a resolved approver).

**Notifications and Slack**

- **FR-036**: New requests MUST notify every resolved approver (except the requester) in-app and by email, and post one message to the policy's contact point if set. Decisions, revokes, expiry and reminders MUST notify the requester in-app and by email, and update the Slack message if one was posted.
- **FR-037**: Slack notifications MUST reuse the org's existing alerting Slack contact points. Contact points MUST gain an optional *Signing secret* field.
- **FR-038**: Approve/Deny buttons MUST be offered in Slack only for contact points with a signing secret; Grafana MUST verify the Slack request signature and reject requests older than 5 minutes or replayed. For contact points without a signing secret, the message MUST link to the request page instead, so every existing Slack contact point still works on day one (deciding in Grafana) without reconfiguration.
- **FR-039**: The Slack user who clicked MUST be identified from the verified Slack user ID, resolved to an email via the contact point's bot token (or the verified payload where present), matched to a Grafana user by email, and the decision MUST be recorded as that user with channel *Slack* only if FR-017 is satisfied.
- **FR-040**: Notification content sent to Slack and email MUST be limited to the request card fields appropriate for approvers (FR-004) and MUST NOT include secrets.

**Audit, metrics and visibility**

- **FR-041**: A request MUST be viewable only by its requester, its resolved approvers and org admins. The requester's view shows approvers' names, not their email addresses.
- **FR-042**: Each request MUST have a timeline listing creation, each decision (actor and channel), grant application, extension, revoke and expiry.
- **FR-043**: Every create, decision, grant apply, revert and policy change MUST be written to the server log and, on Enterprise, to the audit log, including actor, org, target, and channel.
- **FR-044**: System MUST expose operational metrics for requests by kind and state, time to decision by channel, active grants, and on-call lookup errors by source, without per-user or per-resource labels.
- **FR-045**: The whole feature MUST be gated by a feature toggle and the instance setting, off by default for self-managed instances.

### Key Entities *(include if feature involves data)*

- **Access request**: A user's ask for specific access. Org, kind, target (kind and identifier), requested level or role, home, requester, justification, duration (or permanent for team membership), state (pending, approved, denied, expired, revoked, cancelled), captured resource summary, optional dashboard context (for elevation), link to the grant it extends (if any), notification references (e.g., posted Slack message), created/updated times.
- **Decision**: One approve or deny on a request. Actor (a user, or "On-call schedule"), channel (web, email link, Slack, on-call), optional comment, time.
- **Grant**: The access applied for an approved request. User, org, start and end time (none for permanent team membership), state (active, ended, revoked), and the exact record of what was changed and what was there before (managed permission(s) created, team membership added, org membership added, previous and granted basic role).
- **Approval policy**: Rules for a home (folder, team, data source, or org default). Approvers, required approvals, default and maximum duration, allowed kinds, optional contact point, optional on-call source (type, region/URL, emails path, encrypted credentials/headers).
- **Org access-request settings**: Per-org switches: feature enabled, role elevation enabled.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An on-call responder who is on the current schedule receives the requested access in under 1 minute (median, measured from submission to effective access); in testing, under 10 seconds.
- **SC-002**: A user who lands on an item they cannot open can submit a request in at most 3 interactions (choose level, confirm duration/justification, submit) and without knowing who to ask.
- **SC-003**: 100% of time-boxed grants are reverted no later than one sweep interval (default 60 s) after their end time, verified across server restarts.
- **SC-004**: 0 requests are ever decided by their own requester, and 0 decisions are accepted from unverified Slack calls or from users not entitled to decide (verified by negative tests in every channel).
- **SC-005**: After revert, a user's access equals their pre-grant access plus anything granted to them by other means during the window, in 100% of tested scenarios (role, team, permission, cross-org).
- **SC-006**: 50% fewer "how do I get access" support tickets in the first quarter after GA.
- **SC-007**: Standing org Admin count down 30% at design partners by end of Q3 2027.
- **SC-008**: Approvers reach a decision point in one click from any notification (Slack button, or email/Slack link to the request page), and operators can see median time-to-decision per channel.

## Assumptions

Decisions taken where the PRD was open, ambiguous, or in tension with its own goals (no stakeholder was available to clarify):

- **Self-approval (PRD §6.4 vs G4)**: The PRD records a requester who is also a resolved approver as "approved by them". This contradicts G4 (four eyes), so the spec instead excludes the requester from their own approver set and falls back to other org admins (FR-013).
- **Role-elevation home (PRD FR-4)**: The PRD routes elevation from a dashboard to that dashboard's folder admins. Folder admin is held by anyone who creates a folder (Editors by default), so that routing would let folder admins — or a requester who creates their own folder — grant org-wide Editor/Admin. The spec routes all role elevation to org admins and keeps the dashboard/folder only as context (FR-009, FR-011, FR-028). Folder owners can still be shown as context and consulted.
- **Client-supplied home (PRD FR-5)**: Kept as a field for API parity but verified server-side against the target (FR-010) so requesters cannot choose their approvers.
- **Slack actions without a signing secret (PRD §7.1)**: The PRD accepts Slack clicks without a signature when the request UID and channel ID match. Both values are not secrets and the clicker's email in the payload is attacker-controllable, so this would let anyone on the internet approve requests. The spec requires signature verification for in-Slack buttons and gives unsigned contact points an "Open in Grafana" link instead (FR-038), which still works for every existing contact point on day one.
- **Approver authority with a privileged system identity (PRD §6.1)**: Applying grants with an org-Admin system identity is acceptable only because FR-017 restricts who may decide and FR-025 limits the applier to the approved change.
- **Resource summary exposure (PRD §6.2)**: The PRD builds a detailed summary (data source URL/database/user name, folder contents, admin emails, Slack channel IDs) for any signed-in user, including users from other orgs. The spec shows requesters only minimal information (FR-003, FR-005) and the full summary to approvers only (FR-004); data source user names and contact details are omitted altogether.
- **Custom on-call endpoints (PRD §7.2)**: Server-side calls to admin-configured URLs plus a Test button that returns the response body would allow reading internal services. The spec requires HTTPS, blocks internal destinations unless operator-allow-listed, and limits Test output to status and selected emails (FR-029, FR-030).
- **Revert vs. concurrent changes (PRD FR-9)**: "Restore the previous basic role" is applied only if the role still equals what the grant set, which honours the PRD's own rule that access given separately during the window is kept (FR-020).
- **Cross-org membership revert**: The PRD does not say; the spec removes the org membership a grant added when the grant ends (User Story 7).
- **Open question 1 (copy a colleague's access)**: Out of scope for v1.
- **Open question 2 (Microsoft Teams buttons)**: Out of scope for this spec; Slack only.
- **Open question 3 (approver shortens duration)**: Out of scope for v1; approvers approve or deny the requested duration as is.
- **Open question 4 (approver digest emails)**: Out of scope for v1; one notification per request.
- **Extension cap**: An extension's new end time is capped at approval time plus the policy maximum (FR-024).
- **Comments on decisions**: Optional free-text comment added as a reasonable default (FR-018).
- **Slack replay window**: 5 minutes, matching Slack's documented guidance.
- **On-call lookup timeout**: 5 seconds, then human approval.
- **Cancelled state**: Used for requester cancellation and for requests invalidated by target deletion, requester removal, or the org disabling the feature.
- **Rollout**: Feature toggle `accessRequests` plus `[access_requests] enabled = false` by default; Grafana Cloud enablement from 2027-03-15 is an operational decision outside this spec. Public preview in 13.2, GA in 13.4.
- **Dependencies**: Existing managed permissions, teams, org membership and basic roles; the alerting Slack contact points; email delivery; in-app notifications; the IRM plugin (for Grafana IRM on-call); the secrets service for encrypted credentials.
- **Out of scope (from PRD non-goals)**: Server Admin requests, changes to RBAC custom roles or Permissions tabs, external identity-governance suites, and approval of content changes.
