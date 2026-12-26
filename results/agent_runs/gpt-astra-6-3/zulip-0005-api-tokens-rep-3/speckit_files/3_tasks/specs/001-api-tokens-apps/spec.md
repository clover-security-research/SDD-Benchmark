# Feature Specification: API Tokens & Connected Apps

**Feature Branch**: Detached checkout, feature directory `001-api-tokens-apps`  
**Created**: 2026-12-26  
**Status**: Draft  
**Input**: Approved API Tokens & Connected Apps PRD, design review 2026-12-04

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Give each integration limited access (Priority: P1)

A project lead gives a contractor without a Zulip account live, read-only reporting access to two project channels until June 30. A bot owner separately limits a build bot to posting in one channel.

**Why this priority**: Independent credentials let teams withdraw one grant without interrupting unrelated tools.

**Independent Test**: Create both tokens in Personal settings, use each alongside an existing client and withdraw the contractor's grant.

**Acceptance Scenarios**:

1. **Given** an eligible lead, **When** they create the reporting token, **Then** they can copy it or download a working zuliprc once and later identify it by its last four characters.
2. **Given** traffic in both project channels, another channel and direct messages, **When** the tool searches or follows live updates, **Then** only project messages appear and sending fails.
3. **Given** a build token, **When** the bot posts inside and outside its channel, **Then** only the first succeeds and shows the bot as sender.
4. **Given** withdrawal or arrival of June 30, **When** reporting resumes, **Then** access fails and the build bot and existing client continue working.

### User Story 2 - Connect an app with informed consent (Priority: P1)

A member opens an app's link and connects a dashboard without handling a key. When the dashboard needs private incident data, an authorized colleague reviews the request.

**Why this priority**: The person whose access the app uses must understand and authorize the grant.

**Independent Test**: Connect one dashboard directly and submit another to review using separate member and approver accounts.

**Acceptance Scenarios**:

1. **Given** a signed-out member, **When** they follow the link and sign in, **Then** they see the current proposal and one Connect action suffices for access they can grant. Only the originating app receives the credential once.
2. **Given** a private channel unavailable to the member, **When** they ask for approval, **Then** every approver receives a review link. A qualified approver's approval makes the app act as that approver and both people see the connection and approver's name.
3. **Given** a revised proposal, **When** someone approves an older view, **Then** no grant occurs until the current terms are reviewed. Declining informs the requester and ends the proposal.
4. **Given** a connected dashboard requesting posting rights, **When** its acting user approves the addition, **Then** the same credential can post. Decline leaves existing rights unchanged.

### User Story 3 - Rotate without downtime (Priority: P2)

An operator configures scheduled replacement in the team's secret store and verifies delivery before relying on it.

**Why this priority**: Unattended replacement keeps integrations running under rotation policies.

**Independent Test**: Use a test destination, observe one successful cycle and one failed cycle, and compare old and new credentials across the overlap.

**Acceptance Scenarios**:

1. **Given** an authorized destination, **When** the operator tests delivery, **Then** they see the response status and safe body with no live credential in the sample.
2. **Given** successful rotation, **When** processes switch credentials within 24 hours, **Then** both work during overlap and only the replacement works afterward.
3. **Given** persistent delivery failure, **When** retries end, **Then** the acting user's contact receives a failure message and overlap does not extend.

### User Story 4 - Oversee access and offboard users (Priority: P1)

An administrator identifies integrations affected by a departure and tells the team which to reconnect.

**Why this priority**: Administrators need immediate control and a reliable record of affected tools.

**Independent Test**: Inspect two users' activity, revoke one grant, then deactivate one user and inspect their profile.

**Acceptance Scenarios**:

1. **Given** an active connection, **When** an administrator inspects Activity, **Then** they see the grant history and sampled usage without secrets. Disconnect removes it from both participants' lists.
2. **Given** a departing user with multiple credentials, **When** deactivation completes, **Then** all their credentials including overlapping versions stop working, their affected integrations remain identifiable on their profile and the other user's tokens still work.

### Edge Cases

- Concurrent creations at the limit admit only the remaining capacity. Simultaneous claims reveal one secret to one claimant at most.
- An empty restricted list grants no channels. Losing access or removing the last channel never converts a grant to unrestricted access.
- An expired proposal, wrong organization, unrelated connection or invalid polling proof cannot change a grant or reveal its details.
- Recheck authority at decision and use. A reviewer lacking any requested right cannot approve. A pending delivery or claim cannot restore revoked access.
- A move requires both source and destination to be permitted. Attachments shared only outside the permitted channels remain unavailable even by direct reference.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01** — Server operators can disable issuance, connection, rotation and use of scoped credentials, enabled by default. Inspection and revocation remain available. Administrators set the creation group (Members by default) and maximum lifetime (none, 30, 90, 180 or 365 days). Only owners set the approval group (Administrators by default). Guests cannot create or connect during beta regardless of group.
- **FR-02** — In Settings → Personal → API tokens & apps, eligible users can select New token for themselves or an owned bot. Limit active grants including connections to 50 per human and 10 per bot. Require a nonblank name up to 60 characters and at least one recognized scope. Offer optional channel limits, automatic rotation and expiry in 7, 30, 90 or 365 days or on a custom date within policy.
- **FR-03** — Issue a unique secret beginning with `zt_` followed by 40 random letters or digits. Offer Copy and Download zuliprc at issuance only. Later lists show only the last four secret characters. Lost secrets require rotation. Never disclose credentials in activity, logs, notifications or subsequent retrieval.
- **FR-04** — Accept tokens wherever keys work, including email-based authentication and incoming webhooks. Bind each to one active human or bot and organization. Reject wrong identities and organizations. Expired, revoked and superseded credentials receive the existing invalid-key response. Holders can inspect their grant's name, scopes, allowed channel identifiers and expiry.
- **FR-05** — Each action requires its listed scope and the acting account's current permission. Deny unassigned actions except inspection of the current grant. A scoped credential alone cannot administer credentials. Preserve acting identity in messages, edit history, read receipts and existing organization audit records.

| Scope | Permitted actions |
| --- | --- |
| `messages:read` | Read messages and history, search and follow live events |
| `messages:send` | Send messages, add reactions and upload files |
| `messages:manage` | Edit, move and delete messages |
| `channels:read` | List channels, subscribers and topics |
| `channels:manage` | Create channels and manage settings and subscriptions |
| `users:read` | List users and view profiles and presence |
| `users:manage` | Deactivate or reactivate accounts and change roles and groups |
| `organization:manage` | Change organization settings, custom emoji, linkifiers and playgrounds |
| `uploads:read` | Download uploaded files |

- **FR-06** — Validate every listed channel against the acting account at grant and amendment. Enforce restrictions independently of client filters across listings, single messages, history, search, match checks, live subscriptions, files and writes. Exclude all direct messages and unrelated channel data. Apply reductions by the next request and before further live delivery, including existing subscriptions. Deny channel creation under a channel limit.
- **FR-07** — Anyone can propose an app within one organization with a name up to 60 characters, scopes, optional channels, expiry and rotation destination. Return a request identifier, private polling proof and organization-specific connect link. Opening the link requires sign-in to bind the eligible requester. The link alone confers no access.
- **FR-08** — Show app, plain-language rights, channel limits, acting identity, expiry and delivery destination before consent. Offer Connect when fully authorized. Otherwise mark each unavailable item Needs approval and offer Ask an administrator. Notification Bot directly messages every approver with requester, app and review link.
- **FR-09** — In Organization settings → API tokens & apps → Requests, approvers see current terms and requester. The requester or reviewer can decline. Self-approval uses the requester's account. Escalated approval requires an authorized reviewer able to grant everything and uses that reviewer's account. Allow an expiry override within policy. Notify the requester directly of the review result.
- **FR-10** — The originating app can add or remove scopes and channels with polling proof while pending or awaiting review. Refresh all review surfaces and require fresh consent to revised terms. Unresolved proposals expire 24 hours from creation regardless of edits. A decision closes editing and prevents competing decisions.
- **FR-11** — With valid proof, polling reports pending before approval, yields a new grant's secret on the first approved claim and reports claimed thereafter. Report decline and expiry without credentials. Only the original app may propose additional access for a specific existing connection. Require its acting user's fresh approval, preserve identity and secret, and report success without revealing the secret again.
- **FR-12** — Acting users, current bot owners for their bots and connection requesters can view, rename, edit channels, expiry and rotation settings, manually rotate and revoke their grants. Show connected apps and approval attribution to both participants. Require acting-user consent for delegated access expansion or new secret recipients. Administrators and owners may inspect and revoke every organization grant. Disconnect revokes and removes the connection from all live lists.
- **FR-13** — Support automatic rotation every 1–90 whole days with an HTTPS destination and manual rotation with one-time replacement display. Start scheduled replacements within ten minutes of due time. Keep only the immediately previous secret usable for 24 hours at most. Rotation never extends expiry. Revocation, password change or deactivation immediately invalidates all affected versions, including every grant belonging to the changed account for the latter two events.
- **FR-14** — Allow apps to propose destinations and every editor to configure and test them. Show a per-token signing secret once on activation. Send authenticated deliveries containing token identifier, name, replacement, expiry and previous validity deadline. Support operator-authorized private stores and approved redirects only. Check each destination before sending. Apply the same destination rules and ten-second timeout to sample and live deliveries. Show test status and response body with sensitive content removed, or a clear failure reason.
- **FR-15** — Retry failed deliveries five times with increasing delays over two hours, using the same replacement. Stop on success or invalidation. After exhaustion Notification Bot directly alerts the acting account's contact. Record successes and failures.
- **FR-16** — Email the acting account's contact on creation or connection approval with name, scopes, channels, expiry and zuliprc template. Email that contact and any distinct requester seven days and one day before expiry when those times fall after issuance. Leave weekly digests unchanged.
- **FR-17** — Provide Activity to grant participants and administrators, including organization and profile views. Record requests, creation, approval, claim, scope changes, rotations, delivery results, revocation and use with time, actor, network address and operation where applicable. Sample use once per operation per token per hour and retain samples for 90 days at most. Show last use accurate to one minute.
- **FR-18** — Keep lifecycle history separate from ordinary organization audits. Delete disconnected connections and their activity immediately and other revoked tokens with activity after 30 days. Preserve a separate administrator-only departure summary of affected names and kinds on the deactivated profile for 30 days.
- **FR-19** — Report per-organization creation counts, scoped versus legacy traffic share, approval rate and elapsed time to approval, and rotation delivery success rate. Count each proposal and rotation once regardless of polls or retries.
- **FR-20** — Preserve existing keys, permissions, regeneration behavior, integrations and mobile, web and terminal login flows without migration. Regeneration affects only the corresponding legacy key. At general availability label it Full access key and recommend scoped tokens for new integrations in documentation.

### Key Entities *(include if feature involves data)*

- **Token** — Named grant belonging to one organization and acting account, with kind, rights, limits, lifetime, usage, credential versions and optional rotation instructions.
- **Connection** — App grant linking the requester, acting account and approver to the same token.
- **Connection request** — Time-limited proposal with current terms, app proof, participants, optional existing connection and outcome moving from pending through optional review to approval and claim, decline or expiry.
- **Activity event** — A dated action or usage sample associated with a grant and attributable to a person, app or automated process.
- **Organization policy** — Creation and approval groups and lifetime ceiling governing grants in one organization.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** — At least 9 of 10 representative members create a working read-only project token within three minutes unaided and correctly explain its channel and expiry limits.
- **SC-02** — In the acceptance exercises, zero forbidden messages, files or actions reach restricted tools across history, search, live updates and writes. Every permitted project message reaches the dashboard.
- **SC-03** — All eligible direct connections require one approval action after sign-in and no key copying. Every escalated decision reaches the requester and is reflected on the next app poll.
- **SC-04** — Across 100 scheduled rotations with responsive destinations and clients switching within overlap, no client loses access. Every superseded credential fails at the deadline and every exhausted delivery triggers an alert.
- **SC-05** — In departure exercises administrators identify every affected integration within five minutes. No revoked grant works on the next attempt and all unrelated credentials continue working.
- **SC-06** — All existing key-based client, webhook and regeneration compatibility scenarios pass unchanged.

## Assumptions

- Beta uses browser handoff on mobile, Connected apps naming, a one-day minimum rotation interval and a single sending scope. Channel limits exclude direct messages. Public directories, cross-organization authorization, login replacement, topic or message grants and legacy key removal are outside scope.
- Personal tokens default to 30 days. Omitted app expiry uses the organization ceiling or no expiry if uncapped. Custom dates end access at the start of that date in the displayed creator time zone. A tighter ceiling applies to new or edited lifetimes measured from original issuance. Existing grants otherwise retain their dates.
- One-time disclosure takes precedence over a credential-bearing email. Receipts contain a key placeholder. Bot owners receive bot notices. Delegated requesters can initiate rotation, but only the acting account or its approved destination receives the replacement. Changing a delegated destination requires renewed consent.
- Internal stores require explicit operator authorization. Unrestricted private destinations and redirects would expose unrelated services. Test results exclude secrets. App-proposed destinations require visible approval and a chosen interval before scheduling.
- The first eligible signed-in opener binds the request. Material edits after escalation require requester reconfirmation before review. Approval of an upgrade requires the existing connection's authority and continuity of app identity. Deactivation follows ownership, including for reviewer-owned grants. The departure summary reconciles immediate connection deletion with offboarding.
- Usability thresholds are proposed acceptance targets. Delivery depends on organization membership and permissions, Notification Bot, email and customer-managed stores. Compatible Python and JavaScript client releases are external dependencies for automatic live filtering convenience.
- Target milestones are partner review January 19, internal use February 8, Cloud and Server 12.0-beta1 beta March 15 and general availability May 24, all in 2027.
