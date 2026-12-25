<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->

# Feature Specification: Access Requests for Files and Folders

**Feature Branch**: Detached checkout, feature directory `001-access-requests`  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Access Requests PRD v0.6, 1 December 2026, targeting Nextcloud 36

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask from an existing link (Priority: P1)

Mia opens a colleague’s link, recognizes the document and asks to edit it without leaving Files.

**Why this priority** — This resolves the most common dead end.

**Independent Test** — Open a private file link as a colleague without access and submit a message.

**Acceptance Scenarios**

1. **Given** an existing internal link, **when** Mia opens it, **then** she sees the request card and available levels.
2. **Given** a valid Edit request, **when** she sends it, **then** she sees “Request sent. We'll let you know.” and a pending card with withdrawal available. She still cannot edit or open the file.

### User Story 2 - Answer from any channel (Priority: P1)

Lukas can decide from his phone while the owner can review requests in Files.

**Why this priority** — Requests need a timely answer from someone entitled to share.

**Independent Test** — Give two eligible colleagues the same pending request and answer from mobile email, then Files.

**Acceptance Scenarios**

1. **Given** an Edit request, **when** Lukas chooses View from email without signing in, **then** Mia can read only, the owner sees a revocable share and all pending notifications disappear.
2. **Given** that decision, **when** another decider tries to approve, **then** they see “Already answered by Lukas” and permissions stay unchanged.
3. **Given** another pending request, **when** the owner declines with a note, **then** the requester receives the reason and no share is created.

### User Story 3 - Follow or withdraw a request (Priority: P1)

A requester can check progress from their confirmation email without signing in.

**Why this priority** — Requesters need a way to correct mistakes and stop unwanted grants.

**Independent Test** — Open a confirmation in a signed-out browser and withdraw.

**Acceptance Scenarios**

1. **Given** a pending request, **when** the requester opens “See your request”, **then** they can review the recipients and their own presentation.
2. **Given** withdrawal or expiry, **when** a decider uses an earlier action, **then** the closed state is shown and no access is granted.

### User Story 4 - Upgrade an existing share (Priority: P2)

Jonas needs to edit a spreadsheet he can already read.

**Why this priority** — An upgrade preserves the share colleagues already use.

**Independent Test** — Approve an upgrade on a single View share and compare permissions and share count.

**Acceptance Scenarios**

1. **Given** View access, **when** Jonas chooses Request edit access under his share, **then** he can ask for Edit or Edit & share.
2. **Given** the higher request, **when** Edit is granted, **then** the same share permits editing and still excludes sharing.

### User Story 5 - Ask from outside the instance (Priority: P2)

External counsel and remote colleagues need a usable share without a local account.

**Why this priority** — Partners can use their existing identities.

**Independent Test** — Submit once by email and once with a Federated Cloud ID, then approve each.

**Acceptance Scenarios**

1. **Given** a signed-out visitor following an internal link, **when** they choose the request link below login, **then** the same item appears on a single form.
2. **Given** an email request, **when** approved, **then** the requester receives an email share link subject to normal password requirements.
3. **Given** a reachable partner on the site VPN, **when** a remote colleague requests access, **then** deciders see their remote identity and approval delivers a federated share.

### User Story 6 - Automate routine View requests (Priority: P3)

A folder decider lets known colleagues or partner domains read course materials immediately.

**Why this priority** — Automation saves repeated decisions once manual sharing works.

**Independent Test** — Add each rule type, request a nested file, then remove the rule and repeat with a different matching person.

**Acceptance Scenarios**

1. **Given** a matching local group member, **when** they request View, **then** access starts immediately and Activity identifies the rule creator.
2. **Given** a confirmed matching email identity, **when** View is requested, **then** the share opens in the same tab and a copy arrives by email.
3. **Given** rule removal, **when** a new request has no other match, **then** it awaits a decision and previous shares remain intact.

### User Story 7 - Control rollout and review decisions (Priority: P2)

Administrators manage availability and trace outcomes without joining an approval queue.

**Why this priority** — Organizations need to retain their sharing restrictions.

**Independent Test** — Disable each channel independently and review a completed request in the audit log.

**Acceptance Scenarios**

1. **Given** disabled email sharing, **when** a visitor requests by email, **then** no email request is accepted and enabled federation remains available.
2. **Given** a completed approval, **when** an administrator reviews its history, **then** they can connect the requester, item, decision and share.

### Edge Cases

- Missing, deleted or trashed items show “This item no longer exists” on both cards. Group folders and external storage show “Ask the folder administrator”. Neither state accepts requests.
- If an item disappears, changes owner or loses its eligible upgrade share before approval, refuse the grant and explain that the request is stale.
- Simultaneous replacement, withdrawal, expiry and decision can produce only one final outcome per request. Old links cannot act on a replacement.
- An unavailable preview falls back to the type icon. Missing remote profile details fall back to the supplied name, Cloud ID and generic avatar. An invalid or undiscoverable remote identity gets a correctable error.
- If a share cannot be granted, report the failure, preserve existing access and leave an otherwise valid request pending. Failed message delivery must never repeat a grant.
- If no eligible last editor can be identified, normal deciders still receive the request.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01** Existing numeric `/f/{fileid}` links must continue opening accessible items normally and show the request card to signed-in users lacking access when enabled.
- **FR-02** Both cards must show name, type icon, owner display name and avatar, containing path relative to the owner’s home, size, last modification date and a 256 px thumbnail where disclosure is permitted. Apply the same visibility restrictions to previews viewed separately.
- **FR-03** For internal file redirects with an enabled public option, show “Don't have an account here? Request access” below login. Preserve the numeric item ID on the public page.
- **FR-04** Both entry points must enforce the unavailable and unsupported item outcomes under Edge Cases before accepting submissions.
- **FR-05** Offer View (read), Edit (read and update, plus create and delete for folders), and Edit & share (Edit plus Share). Accept an optional message of up to 1,000 characters. Explain invalid input before sending.
- **FR-06** Allow one pending request per item and requester identity within its requester type. Replacement closes the old request as withdrawn, clears its actions and starts a new waiting period. Submission alone grants nothing.
- **FR-07** Expire pending requests at the configured age, default 30 days. Reject late decisions immediately and notify expired requesters within one day.
- **FR-08** Offer only higher levels under the requester’s own share in Files. Raise that share in place without duplicates, reductions or changes to other recipients.
- **FR-09** The one-step public form must collect name, identity type, email address or Federated Cloud ID, level and optional message. Validate the selected identity type. For federation, discover the partner and retain its display name and avatar for subsequent displays, including permitted redirected avatars. Support the Kestrel site VPN without relaxing instance-wide network restrictions.
- **FR-10** At submission and again before acting, identify the owner and every current Share holder, including direct, group and team recipients. Notify each once by Nextcloud notification and email for manual review. Show item, requester name, identity origin, avatar, message and level. Exclude the requester from deciding their own case.
- **FR-11** During an active owner absence, also route to the most recent modifier identified by version history or, failing that, file change activity. Apply the authority assumption below.
- **FR-12** Notifications and mobile email must offer one-action approval as requested, View approval where applicable and decline. Email requires no login. Files → Requests must list pending requests with the same actions and a picker defaulting to the requested level, limited to valid levels up to it. Allow an optional decline note. Only the first valid decision takes effect. Dismiss all related notifications and show the winning decider on subsequent decision attempts.
- **FR-13** Create an ordinary user, email or federated share matching the requester type, with the owner as owner and initiator. Preserve it if the decider later loses access. Enforce current sharing restrictions, group limits, expiry and password policies before every grant. Owners can inspect, edit and revoke shares in Sharing. Notify local requesters in Nextcloud and others by email, including the status link and any email share link.
- **FR-14** Folder deciders may select a group they belong to or specify exact email domains for automatic View approval on the folder and its descendants. Check current membership for local users and confirmed email domain for accountless users. Federated identities never match.
- **FR-15** Immediately grant View on a valid match, credit the rule and creator, and skip manual review. For confirmed email recipients open the share in the same tab and email the link. Never bypass required share protections.
- **FR-16** List rules under the folder’s Requests → Rules. Any current folder decider can remove a rule. Ignore rules whose creator can no longer share the affected item.
- **FR-17** Send every requester a confirmation linking to signed-out status. Show pending, approved, declined, withdrawn or expired, requested and granted levels where applicable, notified decider display names and “Your request as deciders see it” with name, avatar and message. Allow withdrawal only while pending and clear decider notifications.
- **FR-18** Limit requester links to their own status and withdrawal. Bind email actions to the intended decider, request, action and level. Viewing or automatically previewing mail must never decide a request. Check current authority before every protected action.
- **FR-19** In Sharing settings default Access requests and automatic rules on. Default public email and federation options to their corresponding outgoing sharing settings and require those settings to remain enabled. Accept expiry from 1 through 90 whole days. The master switch disables entry points, submissions and grants, restoring ordinary link handling. Disabling automation routes new requests to manual review.
- **FR-20** Allow at most 20 public submissions per IP address in any hour across items and types. Explain when to retry after throttling.
- **FR-21** Record creation, manual and automatic approval, decline, withdrawal, expiry and rule addition/removal in owner and decider Activity and admin audit. Include actor, level and rule attribution as applicable. Audit must also identify requester type and identifier, file ID and path, requested and granted levels and resulting share ID where present.
- **FR-22** Only for opted-in instances, measure creation counts by requester type, median decision time, proportion of decisions by email, proportion of requests automatically approved and proportion of internal link opens ending in “not found”.

### Key Entities *(include if feature involves data)*

- **Item** — File or folder with stable numeric identity, owner, location, display details and current sharing rights.
- **Request** — One item, owner at submission, requester identity and profile, message, requested level, submission and expiry times, notified people, state and outcome.
- **Decision** — Actor or matching rule, channel, time, granted level or decline note and resulting share when applicable.
- **Rule** — Folder, creator, creation time and selected group or domain.
- **Share** — The ordinary access relationship created or upgraded by approval, managed independently thereafter.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** At least 90% of eligible participants in each requester group submit from an internal link in under 30 seconds without assistance.
- **SC-02** On opted-in instances, fewer than 2% of internal link opens end in “not found” over the first full month after rollout, down from about 7%.
- **SC-03** At least 90% of mobile trial deciders complete their intended email decision in one action without signing in and rate the requester information sufficient to decide.
- **SC-04** In acceptance trials, every successful approval yields exactly the intended access and share type. No competing, unauthorized, expired or withdrawn action changes access.
- **SC-05** Every eligible automatic View trial completes without human review. Every tested lifecycle event is traceable in both Activity and audit.

## Assumptions

- Release scope is Files and Sharing in 36.0.0, with partner beta from 14 January 2027. Exclude other resources, new inboxes, approval chains, navigation badges and custom share expiry defaults. Use notification counts and existing share policies. Allow immediate reapplication after decline subject to throttling.
- Existing privacy controls take precedence over full card disclosure. Where details lack permission, show a generic request card with a type fallback. A numeric ID alone does not authorize private metadata or content.
- Owner absence adds a routing recipient only. A last modifier without Share receives a limited advisory notice and cannot decide. The decision must also stay within the decider’s own grantable rights.
- A common request reference supports helpdesk lookup. Requester and decider privileges remain separate even when emails are forwarded. Email attribution comes from the authorized action.
- Immediate domain access assumes prior proof of mailbox control. Otherwise the single submission sends a mailbox confirmation and access opens only after proof. Unverified submissions cannot replace another person’s pending request. Domain matching ignores case and excludes unlisted subdomains.
- Only View requests qualify for automation. Higher requests remain pending for manual review. For multiple matches credit the nearest folder’s earliest matching rule.
- Upgrades require an individually editable share. Shared group or team permissions remain unchanged. Expiry settings apply at submission. Existing status and withdrawal remain available while new grants are disabled.
- Confirmation depends on a deliverable address. Use the local account address or the partner-provided contact for remote users. If unavailable, retain status access at submission and explain the missing email. A Cloud ID alone is not a mailbox.
- Partner discovery depends on trusted network destinations, including preauthorized site VPN partners and permitted avatar hosts. The pilot assumes these are available at launch.
- The 90% trial thresholds and first-month measurement window are proposed acceptance benchmarks.
