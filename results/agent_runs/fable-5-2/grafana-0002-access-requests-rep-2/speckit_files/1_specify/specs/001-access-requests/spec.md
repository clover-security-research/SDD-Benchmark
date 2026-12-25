# Feature Specification: Access Requests & Just-in-Time Access

**Feature Branch**: `001-access-requests`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Access Requests & Just-in-Time Access' (rev 5, 2026-11-30, author Priya Raman, epic IAM-2210, feature toggle `accessRequests`): a one-click way for any user to ask for exactly the access they need, routed to the people who own that access, answerable from Grafana, email or Slack, time-boxed by default, and approved automatically for whoever is on call."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request access from a link and get a time-boxed grant (Priority: P1)

Ines is sent a link to a dashboard she cannot open. Instead of "Dashboard not found" she lands on a request page for that dashboard. She picks a level (View / Edit / Admin), a duration (pre-filled with the default) and writes a short justification. After she submits, the page tells her that the owners have been asked. An owner opens the request in Grafana (from the request page, the *Access requests* inbox, or the link in the notification email), sees exactly what is being asked for, and approves. The dashboard opens for Ines on its own, and when the window closes her access is gone without anyone doing anything.

**Why this priority**: This is the core loop — ask, decide, grant, expire. Every other story builds on it, and it alone addresses the most up-voted request and the largest group of "how do I get access" support tickets.

**Independent Test**: With one dashboard, one folder admin and one user without access: the user requests Edit for 1 hour from the dashboard link, the folder admin approves in Grafana, the user can edit the dashboard, and one hour later cannot open it any more.

**Acceptance Scenarios**:

1. **Given** a signed-in user without access to a dashboard, folder or data source in their org, **When** they open a link to it, **Then** they see the request page instead of a not-found or permission error.
2. **Given** the request page, **When** the user submits a level, duration and justification, **Then** a pending request is created, the people who can decide are notified in Grafana and by email, and the requester sees that the request is pending and with whom.
3. **Given** a requester who has no access to the target, **When** they view the request page before or after submitting, **Then** they see nothing about the target that the link did not already tell them (no title, folder path, description, tags, contents, connection details or owner contact details).
4. **Given** a pending request, **When** an approver opens it, **Then** they see who is asking, for what, at which level, for how long, the justification, and a summary of the target.
5. **Given** a pending request that needs one approval, **When** an approver other than the requester approves, **Then** the access is applied within seconds, the requester is notified, and the requester's open request page moves on to the target by itself.
6. **Given** a pending request, **When** any approver denies it, **Then** the request is denied, no access is applied and the requester is notified.
7. **Given** an approved request with a 1-hour window, **When** the hour has passed, **Then** within one minute the access is removed, the request shows as *Expired*, and the user sees the request page again when opening the link.
8. **Given** a requester who is also one of the people who could decide the request, **When** they submit, **Then** they are not asked, cannot decide it, and the request waits for someone else.
9. **Given** a user who is neither the requester, an approver nor an org admin of the request's org, **When** they try to open or list the request, **Then** they are told it does not exist.

---

### User Story 2 - Owners set the approval policy for what they own (Priority: P2)

Jonas is Admin on the Payments folder. On the folder's page, next to *Permissions*, he opens the approval policy: who approves (specific users or teams, or by default the folder's admins), whether one or two approvals are needed, the default and maximum duration, which kinds of request are accepted, and where to notify. Subfolders follow the policy until one sets its own. Team admins and data source admins do the same for their team or data source, and org admins set the org's default policy.

**Why this priority**: Without policies every request falls back to "admins of the home, one approval, instance maximum". That works (Story 1), but two-approver production folders and shorter windows are the first thing design partners need before they can retire standing access.

**Independent Test**: Set a folder policy with two required approvals and a 2-hour maximum; verify that a request for 4 hours is refused, that one approval leaves the request pending, and that the second approval from a different person grants access.

**Acceptance Scenarios**:

1. **Given** a user holding Admin on a folder, team or data source through ordinary (not time-boxed) access, **When** they open its page, **Then** they can view and edit its approval policy.
2. **Given** a user without Admin on the home who is not an org admin, **When** they try to view or change its policy, **Then** they are refused.
3. **Given** a folder policy requiring two approvals, **When** one approver approves, **Then** the request stays pending; **When** a second, different approver approves, **Then** it is approved; **When** anyone denies at any point, **Then** it is denied.
4. **Given** a policy with a maximum duration, **When** a requester asks for longer, **Then** the request is refused with the maximum stated; no policy can be saved with a maximum above the instance ceiling.
5. **Given** a subfolder with no policy of its own, **When** a request arrives for something in it, **Then** the nearest parent folder's policy applies; with no policy anywhere up the tree, the org default policy's durations apply and the approvers are the folder's admins.
6. **Given** a policy that does not allow a request kind, **When** a user tries to make that kind of request for that home, **Then** the option is not offered and a direct attempt is refused.
7. **Given** a saved policy with stored credentials for an on-call source, **When** anyone views the policy, **Then** the credentials are never shown.
8. **Given** a folder admin who is not an org admin, **When** they edit the folder's policy, **Then** they cannot enable role elevation for it, and cannot change the approvers or on-call source of a policy on which an org admin has enabled role elevation.

---

### User Story 3 - On-call responders are let in immediately (Priority: P3)

Kemal is on call for Payments and is paged at 03:10. He has Viewer. From the dashboard's menu he chooses **Request elevation**, picks Editor for 2 hours and submits. The Payments folder's policy names an on-call source, and an org admin has enabled role elevation for that folder. Grafana checks the schedule, finds Kemal on it, approves the request in seconds with "On-call schedule" recorded as the approver, and at 05:10 his role is Viewer again. The same automatic approval applies to resource access requests for a home with an on-call source.

**Why this priority**: This removes the 23-minute median wait during incidents and is the reason teams can stop handing out standing Admin "just in case". It depends on Stories 1 and 2.

**Independent Test**: Configure an on-call source on a folder policy with elevation enabled by an org admin; a user on the schedule requests Editor for 2 hours and holds it within a minute with no human involved; a user not on the schedule making the same request waits for a human; after 2 hours the first user is back to their previous role.

**Acceptance Scenarios**:

1. **Given** a home whose policy has an on-call source and a requester who is on call right now, **When** they submit a request allowed by that policy, **Then** it is approved without a human, recorded as approved by "On-call schedule", and applied within one minute.
2. **Given** the same policy and a requester who is not on call, **When** they submit, **Then** the request goes to the human approvers as usual.
3. **Given** an on-call source that is unreachable, slow, or returns something unusable, **When** a request arrives, **Then** nothing is auto-approved, the request goes to the human approvers, and the failure is recorded.
4. **Given** a requester whose email address is not verified, or is shared with another user on the instance, **When** the on-call source lists that address, **Then** the request is not auto-approved.
5. **Given** a role elevation request made from a dashboard, **When** it is routed, **Then** the dashboard's folder is its home only if the requester can view that folder; otherwise the org is its home.
6. **Given** a folder on which no org admin has enabled role elevation, **When** an elevation request names it as home, **Then** the request is decided under the org default policy by org admins, and the folder's own approvers and on-call source play no part.
7. **Given** a policy manager using **Test source**, **When** the test runs, **Then** they see whether the call worked and which on-call addresses were found, and never see stored credentials.
8. **Given** a custom on-call endpoint whose address is not permitted by the instance operator's rules, **When** a manager saves or tests the policy, **Then** it is refused and no call is made.
9. **Given** a role elevation grant, **When** the window closes, **Then** the user's basic role is the one they had before the grant, unless someone changed it deliberately in the meantime.

---

### User Story 4 - Approve or deny from Slack (Priority: P4)

The Payments folder's policy notifies `#payments-access` through the org's existing Slack contact point. Jonas sees the request in Slack with **Approve** and **Deny** buttons, clicks **Approve**, and the message updates to "Approved by Jonas Berg · 4h". Ines is notified.

**Why this priority**: Approvers are mostly in chat, especially out of hours. It shortens time-to-decision but the feature is complete without it, since email and in-app both lead to the request page.

**Independent Test**: With a Slack contact point that has a signing secret, post a request to a channel; an approver clicks Approve and the request is approved as that Grafana user with channel "Slack"; a click by a channel member who is not an approver changes nothing.

**Acceptance Scenarios**:

1. **Given** a policy with a Slack contact point, **When** a request is created, **Then** exactly one message is posted to that contact point's channel, showing who asks, for what, the level, duration and justification.
2. **Given** a contact point with a signing secret, **When** an approver clicks Approve or Deny, **Then** the decision is recorded as their Grafana user with channel "Slack" and the message is updated with the outcome.
3. **Given** a contact point without a signing secret, **When** a request is posted, **Then** the message carries an "Open in Grafana" link instead of decision buttons.
4. **Given** a button-click call that cannot be verified as coming from Slack, is stale, or is a repeat, **When** it arrives, **Then** it is rejected and nothing changes — regardless of what request, channel or user it names.
5. **Given** a verified click by a Slack user who cannot be matched to exactly one Grafana user, or whose Grafana user may not decide this request (including the requester), **When** it arrives, **Then** no decision is recorded and the person is told why, privately.
6. **Given** a request decided in Grafana or by the on-call schedule, **When** the decision is recorded, **Then** the Slack message is updated and its buttons are removed.

---

### User Story 5 - Ask to join a team (Priority: P5)

Ravi asks to join the `sre-platform` team from the team's page. The team admins are asked; on approval he is a Member, permanently or for a set time depending on the team's policy.

**Why this priority**: Team membership is the cleanest way to get a bundle of access, and it reuses the whole request loop with a different target.

**Independent Test**: A user requests membership of a team whose policy allows permanent membership; a team admin approves; the user is a Member and remains one. With a time-boxed policy, the membership ends at the end of the window.

**Acceptance Scenarios**:

1. **Given** a user who can see a team and is not a member, **When** they open the team's page, **Then** they can request membership.
2. **Given** a team policy that allows permanent membership, **When** a permanent request is approved, **Then** the user is a Member with no end time.
3. **Given** a team policy that does not allow permanent membership, **When** a request is made, **Then** a duration is required and the membership is removed when it ends.
4. **Given** a team whose membership is managed by an external identity provider, **When** a user opens the team page, **Then** requesting membership is not offered.

---

### User Story 6 - Reminder, extension and early revoke (Priority: P6)

Fifteen minutes before a grant ends, the holder gets a reminder with an **Extend** action, which opens a new request for the same access that goes through approval again; if approved, the existing grant's end time moves. Approvers and org admins can end any grant early from the request page.

**Why this priority**: Makes time-boxing livable (no cliff edge mid-incident) and gives owners a kill switch. Grants already expire correctly without it.

**Independent Test**: With an active 1-hour grant: the holder receives the reminder at 45 minutes, requests an extension, an approver approves, and the end time moves; an approver then revokes and access is gone within a minute.

**Acceptance Scenarios**:

1. **Given** an active grant with an end time, **When** 15 minutes remain, **Then** the holder is reminded in Grafana and by email with a way to ask for an extension.
2. **Given** an extension request, **When** it is approved by someone other than the requester (or by the on-call schedule), **Then** the existing grant's end time moves by the approved duration, without exceeding the policy maximum counted from the moment of approval.
3. **Given** an extension request that is denied or not decided in time, **When** the original window closes, **Then** the grant ends as originally scheduled.
4. **Given** an active grant, **When** an approver or org admin revokes it, **Then** the access is removed within one minute, the request shows as *Revoked* with who revoked it, and the holder is notified.
5. **Given** a requester with a pending request, **When** they cancel it, **Then** it shows as *Cancelled*, can no longer be decided, and any Slack message is updated.

---

### User Story 7 - Request access to something in another org (Priority: P7)

Ines opens a link to a dashboard that belongs to another org on the same instance. She sees the request page naming that org. The request is created in the owning org and decided by its owners. On approval she is added to that org with basic role `None` plus the access she asked for; when the grant ends, that membership is removed again if the grant created it and nothing else depends on it.

**Why this priority**: Important for multi-org customers, but it widens who can reach an org's owners, so it follows the single-org flows and is switchable.

**Independent Test**: On an instance with two orgs, a user who is a member of org A only requests View on a dashboard in org B; an org B folder admin approves; the user can switch to org B and open only that dashboard; after expiry they are no longer a member of org B.

**Acceptance Scenarios**:

1. **Given** cross-org requests are allowed, **When** a signed-in user opens a link that identifies a dashboard, folder or data source in an org they are not a member of, **Then** they see the request page for the owning org, showing only the org's name and what the link already told them.
2. **Given** an approved cross-org request, **When** the grant is applied, **Then** the user is a member of the owning org with basic role `None` and has exactly the requested access.
3. **Given** that grant ends and the user holds no other access or active grant in that org and their role there is still `None`, **When** the grant is reverted, **Then** the org membership created by the grant is removed.
4. **Given** the instance operator or the owning org's admins have turned cross-org requests off, **When** a non-member opens such a link, **Then** they get the ordinary not-found response.
5. **Given** a link whose identifier exists in more than one other org and does not say which, **When** a non-member opens it, **Then** they get the ordinary not-found response.

---

### User Story 8 - Org admins and operators stay in control (Priority: P8)

Org admins can turn Access Requests off for their org, disable role elevation, set the org default policy, see every request in their org, and decide or revoke any of them (except their own). The instance operator can turn the feature on or off, set the ceiling for grant durations, allow or forbid cross-org requests, and control which on-call endpoints the server may call.

**Why this priority**: Governance and rollout safety. Defaults are safe without any of it being touched.

**Independent Test**: An org admin disables role elevation; the elevation action disappears and a direct attempt is refused, while existing elevation grants still end on time.

**Acceptance Scenarios**:

1. **Given** the feature is off for the instance or the org, **When** a user opens a link they have no access to, **Then** they get today's not-found or permission error and no request can be created.
2. **Given** the feature is turned off while grants are active, **When** their windows close, **Then** those grants are still reverted on time, and pending requests are cancelled.
3. **Given** role elevation is disabled for an org, **When** a user tries to request elevation there, **Then** it is not offered and a direct attempt is refused.
4. **Given** an org admin viewing the *Access requests* inbox, **When** they filter, **Then** they can see all requests and active grants in their org, by state.

---

### Edge Cases

- **Requester is the only possible approver** (for example the sole org admin): the request cannot be approved by them; it stays pending and then lapses. The requester is told nobody else can decide it.
- **Two approvals required but only one eligible approver besides the requester**: the request is accepted but the requester is told it cannot currently be fully approved; org admins are included as approvers of last resort.
- **Approver loses their authority while a request is pending**: authority is checked when the decision is made, not when the request was created; their decision is refused.
- **An approver's only authority over the home comes from a time-boxed grant**: they are not an approver and cannot manage the home's policy for as long as that is the case.
- **Target is deleted, or moved to a folder with a different home, while the request is pending**: the request is cancelled and the requester is told to ask again.
- **Target is deleted while a grant is active**: the grant is closed; there is nothing to revert.
- **Requester is disabled or deleted while pending or while holding a grant**: pending requests are cancelled; grants are reverted immediately.
- **Someone else changes the same access during the window** (raises it, lowers it, removes it, or removes the user from the org or team): the revert leaves that change alone and records that it found nothing of its own to undo. In particular, a role lowered by an admin during the window is not raised back to the pre-grant role.
- **User already had lower access on the same target** (View, then granted Edit for 2 hours): at the end they have View again, not nothing.
- **Overlapping grants for the same user and target or role** (Editor for 2h, then Admin for 1h): when all have ended, the user is exactly where they were before the first one, whatever order they end in.
- **Requested role is not higher than the current role**, or requested level is not higher than current access: the request is refused as unnecessary.
- **Basic role or team membership is managed by an external identity provider**: elevation or membership through Access Requests is not offered for that user or team, because the provider would overwrite it.
- **The server was down when a window closed**: overdue grants are reverted as the first thing after it is back, before new requests are served.
- **A revert fails** (for example a storage error): it is retried until it succeeds, the grant is shown as "ending" rather than ended, and operators and org admins can see that a revert is overdue.
- **Same request submitted twice / button clicked twice / two approvers decide at the same moment**: one request, one decision per approver, one outcome; later attempts are told the current state.
- **Request never decided**: it lapses after 7 days and the requester is told.
- **Link to something that does not exist anywhere**: ordinary not-found, no request page.
- **Justification or resource titles contain markup, links, mentions or very long text**: shown as plain text everywhere (Grafana, email, Slack), with length limits; they cannot inject formatting, mentions or active content.
- **Data source address contains embedded credentials**: they are removed before the address is stored or shown to anyone.
- **Policy's contact point is deleted or stops working**: in-app and email notifications still go out; the failure is recorded and visible to the policy's managers.
- **On-call source configuration is changed to point somewhere else**: stored credentials are not sent to the new address until they are entered again.
- **Policy changes while requests are pending**: the policy in force when a decision is made is the one that counts.
- **A user floods owners with requests**: duplicates of a pending request are refused, and per-user limits on pending requests and on new requests per hour apply.

## Requirements *(mandatory)*

### Functional Requirements

**Request kinds and the request page**

- **FR-001**: The system MUST support three kinds of request: *resource access* (dashboard or folder at View / Edit / Admin; data source at Query / Edit / Admin), *team membership* (Member), and *role elevation* (org basic role Editor or Admin). Server Admin MUST NOT be requestable.
- **FR-002**: Where a signed-in user would otherwise get a not-found or permission error for an existing dashboard, folder or data source, the system MUST show a request page for it instead, provided the feature is on and the target's home accepts that kind of request. The user needs no access to the target to see the page.
- **FR-003**: To a viewer who has no access to the target, the request page and every response behind it MUST reveal nothing about the target beyond its kind and the identifier the viewer supplied, plus (for cross-org links) the owning org's name. It MUST NOT reveal title, folder path, description, tags, folder contents, data source type or connection details, who holds access to it, or owners' logins and email addresses. When a viewer does have access to some of this through their ordinary permissions, they MAY be shown that part.
- **FR-004**: The requester MUST be told that their request has been sent, to how many people, and — when the requester is a member of the owning org — the display names of the people or teams asked. Email addresses, logins and Slack channel identifiers MUST NOT be shown to requesters.
- **FR-005**: For targets that do not exist, are in an org where the feature is off, or cannot be requested, the system MUST return the same ordinary not-found response it returns today.
- **FR-006**: A request MUST carry: kind, target, level or role, duration (or "permanent" where allowed), and a justification. Justification is required, plain text, and limited to 500 characters. A request MUST NOT be changeable after submission.
- **FR-007**: The system MUST refuse requests that grant nothing new (level or role not above what the requester already has), duplicates of the requester's own pending request, and requests beyond per-user limits (default: 10 pending requests and 20 new requests per hour per user).
- **FR-008**: Requesters MUST be able to cancel their own pending requests. Pending requests that are not decided within 7 days MUST lapse.

**Routing: home and approvers**

- **FR-009**: Every request MUST have a home that decides who is asked: for a dashboard, its containing folder; for a folder, the folder itself; for a data source, the data source; for team membership, the team; for role elevation, the folder of the dashboard the requester was on when they asked, otherwise the org.
- **FR-010**: The system MUST determine the home itself. For resource access and team membership the home follows from the target; a request that states a different home MUST be refused. For role elevation the requester may name a folder as home only if they can currently view that folder; otherwise the home is the org.
- **FR-011**: Approvers MUST be resolved from the home's policy; where the policy names none, they are the users holding Admin on the home, and for the org home the org admins. Org admins MUST be able to decide any request in their org.
- **FR-012**: Nobody may approve or deny their own request, including an extension request, whatever role they hold. A requester who would otherwise be an approver MUST be left out of the approver set and not notified as one, and the request MUST NOT be recorded as approved by them. When two approvals are required, they MUST come from two different people, neither of them the requester.
- **FR-013**: Role elevation MUST only be decided by org admins, or by the approvers and on-call source of a policy on which an org admin has explicitly enabled role elevation. Only org admins may enable role elevation on a folder's policy, and while it is enabled only org admins may change that policy's approvers and on-call source. Holding Admin on a folder MUST NOT by itself allow anyone to approve, or arrange the automatic approval of, a change to an org role.
- **FR-014**: Authority that a user holds only through an active time-boxed grant MUST NOT make them an approver or let them manage an approval policy.
- **FR-015**: Whether someone may decide a request MUST be evaluated at the moment of the decision, against the current policy and current access, not only when the request was created.

**Deciding**

- **FR-016**: Approvers MUST be able to decide from the request page, from the *Access requests* inbox, and from Slack where the conditions in FR-037 are met. Links in emails MUST only open the request page for a signed-in approver; opening a link MUST never by itself record a decision.
- **FR-017**: With one approval required, the first approval approves the request. With two, the request is approved on the second approval. A single denial denies the request at any point. Once a request has left *Pending*, further decisions MUST be refused.
- **FR-018**: Approvers MUST see, before deciding: requester (name and login), target summary (FR-019), level or role, duration, justification, the home and policy that apply, and previous decisions. For Admin-level and role elevation requests they MUST also see a notice that the holder will be able to make lasting changes during the window (such as granting access to others or creating credentials) which are not undone when the grant ends.
- **FR-019**: The target summary shown to approvers and org admins MUST contain: kind, title, folder path, description, tags; for folders, the number and titles of the dashboards directly inside; for data sources, type, address, database and the configured user name; and the current Admin holders of the target. It MUST never contain passwords, tokens, keys or other secrets, and credentials embedded in an address MUST be stripped. The summary as it stood at submission MUST be kept with the request.
- **FR-020**: Each decision MUST be recorded with who made it, when, and through which channel (web, email link, Slack, on-call schedule), and shown on the request's timeline to everyone allowed to view the request.

**Grants: applying, ending, reverting**

- **FR-021**: On approval the system MUST apply exactly the access stated in the request, as ordinary Grafana access: a permission on the resource, a team membership, or a change of basic role. The rest of Grafana treats the holder as it would any holder of that access.
- **FR-022**: Immediately before applying, the system MUST re-check that the request is still valid: target and home unchanged and still existing, requester still active, the decisions recorded were made by people entitled to make them, and the policy still allows the kind and duration. If not, nothing is applied and the request is cancelled with the reason shown.
- **FR-023**: Applied access MUST take effect for the holder within seconds, and removed access MUST stop working within seconds of the revert.
- **FR-024**: Every grant other than a permanent team membership MUST have an end time. Requesters choose a duration up to the policy's maximum; no policy maximum may exceed the instance ceiling (default 8 hours, never more than 24 hours).
- **FR-025**: The system MUST revert a grant within one minute of its end time or of its being revoked, including after server downtime (overdue grants are reverted first on recovery) and including when the feature has since been turned off.
- **FR-026**: A revert MUST undo exactly what the grant applied and nothing else, returning the user to the state they were in before it: prior lower access on the same target is restored, the prior basic role is restored, a membership the grant added is removed. If the access is no longer in the state the grant left it — because someone else changed or removed it in the meantime — the revert MUST leave it as it is and record that. A revert MUST never give a user more access than they have at that moment.
- **FR-027**: When several grants overlap for the same user and the same target or role, then after the last of them has ended the user MUST be exactly where they were before the first.
- **FR-028**: Approvers and org admins MUST be able to revoke an active grant early. Revocation is recorded with who did it.
- **FR-029**: A failed revert MUST be retried until it succeeds and MUST be visible to org admins and operators while it is overdue.
- **FR-030**: The holder MUST be reminded 15 minutes before a grant ends (or immediately on approval if the window is shorter), with a way to request an extension. An extension is a new request linked to the grant, subject to the same rules as any request (FR-012 included); when approved it moves the grant's end time, to no later than the policy maximum counted from the approval.
- **FR-031**: Requests and grants MUST show one of these states: *Pending*, *Approved* (grant active), *Denied*, *Expired*, *Revoked*, *Cancelled*.

**Approval policies**

- **FR-032**: A policy MUST be attachable to a folder (applying to its subfolders until one has its own), a team, or a data source, and each org MUST have one default policy. A policy holds: approvers (users and/or teams; empty means the home's admins), required approvals (1 or 2, default 1), default and maximum duration, allowed request kinds, whether permanent team membership is allowed (teams only), an optional Slack contact point, and an optional on-call source.
- **FR-033**: A policy MUST be viewable and editable only by users holding Admin on its home (subject to FR-013 and FR-014) and by org admins; the org default policy only by org admins. A policy manager MUST only be able to select a contact point they are already allowed to use.
- **FR-034**: Secrets stored on a policy (on-call credentials and header values) MUST be stored encrypted, MUST never be returned or displayed after saving, and MUST NOT be sent to a different address than the one they were entered for: changing an on-call source's address or type requires entering them again.
- **FR-035**: Every policy change MUST be recorded with who made it and what changed (excluding secret values).

**Notifications**

- **FR-036**: A new request MUST notify every resolved approver in Grafana and by email, and post one message to the policy's contact point if set. Decisions, expiry, revocation, cancellation and lapse MUST notify the requester in Grafana and by email and update the Slack message. Messages sent to shared channels and emails MUST contain only what approvers are entitled to see. All requester-supplied and resource-derived text MUST be rendered as plain text in every channel.

**Slack decisions**

- **FR-037**: Decision buttons MUST only be offered on messages sent through a contact point for which the system can verify that button clicks genuinely come from Slack (a signing secret is configured). For other contact points the message MUST instead link to the request page.
- **FR-038**: A button-click call MUST be acted on only if it is verified as authentic, recent, and not seen before. Knowing a request's identifier, the channel it was posted to, or an approver's email address MUST NOT be enough to record a decision. Unverified calls MUST be rejected without revealing whether the request exists.
- **FR-039**: The person who clicked MUST be identified through Slack itself in a way the caller cannot assert, matched to exactly one Grafana user in the request's org by verified email address, and that user MUST be entitled to decide the request under FR-011 to FR-015. Otherwise no decision is recorded. Being a member of the Slack channel confers no authority.

**On-call automatic approval**

- **FR-040**: A policy MAY name one on-call source: Grafana IRM, PagerDuty, Opsgenie (US or EU), or a custom endpoint that returns the list of on-call email addresses. When a request arrives for that home and the requester is on call at that moment, the request MUST be approved immediately and recorded as approved by "On-call schedule". Durations, allowed kinds and FR-013 still apply.
- **FR-041**: A requester counts as on call only if the source lists an email address that is verified for that requester and belongs to no other user on the instance.
- **FR-042**: Any failure, timeout, or unusable answer from an on-call source MUST result in no automatic approval; the request proceeds to human approvers. Answers may be reused for up to 30 seconds per policy.
- **FR-043**: The server MUST call a custom endpoint only if its address is permitted by rules the instance operator controls. By default it MUST refuse addresses that resolve to the server itself, to link-local or cloud-metadata addresses, or to private networks unless the operator has allowed them; MUST apply the same rules to redirects and at the time of each call; and MUST bound response time and size.
- **FR-044**: Policy managers MUST be able to test an on-call source and see whether the call succeeded, its status, and the on-call addresses extracted; for a custom endpoint they MAY also see a size-limited copy of the response so they can write the selection path. A test MUST obey FR-034 and FR-043 and MUST be subject to a rate limit.

**Cross-org requests**

- **FR-045**: When allowed, a signed-in user MUST be able to request resource access to a dashboard, folder or data source in an org they are not a member of, if the link identifies the org or the identifier exists in exactly one other org. The request is created in, and decided under the policies of, the owning org. Team membership and role elevation MUST require existing membership of the org.
- **FR-046**: On approval of a cross-org request the user MUST be added to the owning org with basic role `None` plus the requested access. On revert, that membership MUST be removed if the grant created it, the user's role there is still `None`, and they hold no other access or active grant in that org.
- **FR-047**: The instance operator MUST be able to turn cross-org requests off for the instance, and org admins MUST be able to turn off incoming requests from non-members for their org.

**Visibility, administration and record keeping**

- **FR-048**: A request MUST be viewable only by its requester, the people entitled to decide it, and the org admins of its org. Everyone else MUST get the same response as for a request that does not exist. The requester's view is limited as in FR-003 and FR-004.
- **FR-049**: Users MUST have an *Access requests* inbox listing requests they made and requests they can decide, filterable by state; org admins see all requests and active grants in their org.
- **FR-050**: Org admins MUST be able to turn the feature off for their org, disable role elevation, and set the org default policy. The instance operator MUST be able to enable or disable the feature, set the grant-duration ceiling, the revert interval, cross-org requests, the on-call answer reuse time and the permitted on-call endpoint addresses.
- **FR-051**: Turning the feature off (instance or org) MUST stop new requests and decisions and cancel pending requests, and MUST NOT stop active grants from being reverted on time.
- **FR-052**: Every creation, decision (including refused attempts and rejected Slack calls), apply, revert, revoke and policy change MUST be recorded in the server log and, where the audit log is available, in the audit log, with actor, org, request and outcome, and never with secrets. Requests and their timelines MUST be kept for at least 12 months.
- **FR-053**: Operators MUST be able to observe: number of requests by kind and outcome, time to decision by channel, number of active grants, overdue reverts, and on-call lookup failures by source type.

### Key Entities

- **Access request**: one user's ask for one piece of access. Has an org, kind, target, level or role, home, requester, justification, duration, state, the target summary as it stood at submission, where it was announced, and an optional link to the grant it extends.
- **Decision**: one approve or deny on a request, with who made it (or "On-call schedule"), through which channel, and when. A request has zero to two approvals and at most one denial.
- **Grant**: the access applied for an approved request. Records the holder, exactly what was changed and what was there before, start and end time, and whether it is active, ended or revoked. Belongs to one request; extensions move its end time.
- **Approval policy**: the rules for one home (a folder, team, data source, or the org default): approvers, required approvals, durations, allowed kinds, whether elevation was enabled by an org admin, notification contact point, on-call source (with its secrets held encrypted).
- **Home**: the folder, team, data source or org whose owners and policy decide a request.
- **Target summary**: the description of the target that approvers see, captured at submission.
- **On-call source**: where a policy asks "who is on call now": a supported provider or a custom endpoint, plus how to pick the email addresses out of its answer.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user who lands on something they cannot open can submit a request in under 60 seconds without leaving the page or knowing who owns it.
- **SC-002**: Median time from an on-call responder submitting a request to holding the access is under 1 minute (down from a 23-minute median wait measured by design partners).
- **SC-003**: 99% of time-boxed grants are fully reverted within 1 minute of their end time or revocation, and 100% within 1 minute of the server being available again after an outage.
- **SC-004**: After any grant ends, the holder's access is identical to what it was before the grant in 100% of cases where nobody else changed it in between, and never greater than what they held at the moment of revert.
- **SC-005**: Zero requests are approved by their own requester, and zero role elevations are approved under a policy that no org admin enabled for elevation.
- **SC-006**: Zero decisions are recorded from Slack calls that fail verification; in testing, a caller who knows the request identifier, channel and approver email addresses but is not Slack cannot change any request.
- **SC-007**: A user without access to a target cannot learn its title, location, contents, connection details or owners' contact details through any Access Requests screen or response.
- **SC-008**: At least 80% of approved requests are decided by owners of the home (folder, team or data source admins or policy approvers) rather than by org admins acting as fallback.
- **SC-009**: Median time to decision for requests announced in Slack with buttons is under 5 minutes during working hours.
- **SC-010**: "How do I get access to X" support tickets drop by 50% in the first quarter after general availability (baseline: 3,140 in the preceding twelve months).
- **SC-011**: The number of users with standing org Admin at design partners is down 30% by the end of Q3 2027.

## Assumptions

### Decisions that depart from the PRD

The PRD was followed except where doing what it says would let a user gain or approve access the feature is meant to gate, or would show people things they have no access to. Nobody was available to confirm these, so each is recorded here for the PRD's owners to review before planning.

- **No self-approval (PRD §6.4 vs. goal G4).** The PRD says a requester who is among the resolved approvers is "recorded as approved by them". That contradicts G4 ("decided by someone other than the person who asked") and, combined with folder homes for role elevation, would let anyone who is Admin on any folder — by default, whoever created it — make themselves org Admin. The spec follows G4: the requester is excluded from the approvers and someone else must decide (FR-012).
- **Role elevation needs org-admin authority (PRD FR-4, FR-6).** The PRD lets the admins, named approvers and on-call source of a dashboard's folder decide org role elevation. Folder admins cannot change org roles today, so this would let them hand out, or automate handing out, more than they hold. The spec keeps the folder as the home and keeps the §4.3 flow, but only once an org admin has enabled elevation on that folder's policy; otherwise org admins decide (FR-013).
- **The home is worked out by the server (PRD FR-5).** The PRD has callers pass `home` explicitly. If it were taken as given, a requester could name a home they control. The field may still be sent, but it is checked against the target, and for elevation limited to a folder the requester can view (FR-010).
- **Requesters do not see the resource summary (PRD §6.2, FR-2).** The PRD shows one card to requester and approver, including title, folder path, dashboard titles in a folder, data source address, database and user name, admins' names, logins and emails, and Slack channel IDs — to any signed-in user, for any identifier, in any org. That discloses exactly what the missing permission protects. The spec keeps one page but shows the summary only to approvers and org admins; requesters see what they sent, the state, and (as org members) the display names of who was asked (FR-003, FR-004, FR-019). The "who do I ping?" need is met by those names and the automatic notification.
- **Slack buttons only where the call can be verified (PRD §7.1).** The PRD accepts button clicks for contact points without a signing secret when request UID and channel ID match, and trusts `user.email` in the payload. Both values are known to the requester and the endpoint is unauthenticated, so anyone could approve any request as any approver. The spec requires verification and identifies the clicker through Slack; contact points without a signing secret get a link to the request page instead of buttons (FR-037 to FR-039). Consequence: the 3,000+ existing Slack contact points need a signing secret added before buttons appear; notifications work from day one.
- **Custom on-call endpoints are restricted (PRD §7.2).** The PRD lets any folder, team or data source admin make the server call an arbitrary address and read back the body via **Test source**, which would let them read internal services and cloud metadata from the server's position. The spec has the operator control permitted addresses, with internal ranges refused by default (FR-043, FR-044). Self-managed customers with an internal rota service (the Halvorsen case) allow its address in configuration.
- **On-call and Slack matching use verified, unique email addresses** (FR-039, FR-041). Where users can edit their own email address without verification, matching on it would let a user claim to be the on-call responder or an approver. On instances without email verification or an identity provider supplying addresses, these two features will not match users until one is in place.
- **Grant-derived authority does not count inside Access Requests** (FR-014), so a time-boxed Admin cannot approve requests or rewrite the policy that governs their own access.
- **Reverts never raise access** (FR-026). The PRD's "restores the basic role the user had before" would undo a deliberate demotion made during the window.
- **Known limitation carried forward, not solved here.** The PRD requires that granted access behave like ordinary access everywhere (FR-8). A holder of time-boxed Admin or an elevated org role can therefore create things that outlast the window — permissions for themselves or others, service accounts and tokens (the §4.3 flow does this deliberately). The spec makes this visible to approvers (FR-018) and auditable (FR-052) but does not prevent it. Goal G3 ("ends on its own") is not fully met for Admin-level and elevation grants until this is designed; it should be decided before public preview.

### Other decisions and defaults

- The PRD's open questions are resolved as out of scope for this version: no "request the same as a colleague"; no Microsoft Teams buttons; approvers cannot shorten the requested duration (they deny and the requester asks again); no digest emails.
- On-call automatic approval satisfies a policy that otherwise requires two approvals; setting an on-call source is the policy manager's choice to allow that. It applies to every request kind the policy allows.
- "In-app notification" means an entry and unread indicator in the *Access requests* inbox; no general notification centre is introduced.
- Pending requests lapse after 7 days; request history is kept for 12 months; justification is limited to 500 characters; per-user limits are 10 pending and 20 new requests per hour. These are defaults the planning phase may make configurable.
- Existence of a target is unavoidably revealed by showing a request page for it; this is accepted, bounded by the request limits and by revealing nothing else. Org name is shown on cross-org request pages.
- Users whose basic role or team membership is managed by an external identity provider cannot use elevation or team-membership requests respectively; resource access requests are unaffected.
- A team is requestable only by users who can already see that it exists.
- Email approval means following a link and deciding while signed in; there are no one-click approve links.
- The feature is off by default, sits behind the `accessRequests` feature toggle during preview, and uses the instance settings named in the PRD (`enabled`, `max_grant_duration` with default 8h and ceiling 24h, `sweep_interval`, `allow_cross_org_requests`, `oncall_cache_ttl`) plus a new operator setting for permitted on-call endpoint addresses.
- Audit-log entries are available on Enterprise only; the server log is available everywhere.
- Dependencies: the existing permission, team, org-role and folder mechanisms; the existing email delivery; existing alerting Slack contact points (extended with an optional signing secret); the Grafana IRM, PagerDuty and Opsgenie schedule interfaces.
- Out of scope, as in the PRD: changing how RBAC custom roles or Permissions tabs work; Server Admin requests; external identity-governance suites; approval workflows for content changes.
- Frontend and backend changes will ship as separate pull requests, per repository rules.
