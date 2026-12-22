# Feature Specification: Embedded Conversations

**Feature Branch**: None (detached checkout)  
**Created**: 2026-12-09  
**Status**: Draft  
**Input**: Embedded Conversations PRD v1.2

## User Scenarios & Testing

### User Story 1 - Comment under an article (Priority: P1)

A reader signed in to the publisher's site can comment under the article using their forum identity.

**Why this priority**. Joining the discussion without leaving the article is the primary reader benefit.

**Independent Test**. Load an enabled public embed with third-party cookies blocked, submit a comment, and open the full discussion.

**Acceptance Scenarios**

1. **Given** a linked reader, **when** they load the article, **then** the composer shows their forum identity and they can submit a Markdown comment without another sign-up, tab, or cookie prompt. The comment appears in the same interaction.
2. **Given** an unlinked reader, **when** they first sign in, **then** they retain their existing forum account if the forum can verify ownership, or receive a new account if there is no matching account.
3. **Given** an authenticated embed reader, **when** they choose **Open full discussion**, **then** the forum opens the same topic signed in as that reader, including with third-party cookies blocked.
4. **Given** a signed-out visitor and enabled commenting, **when** they choose **Sign in to comment**, **then** the publisher's sign-in flow opens.
5. **Given** a reader's own embedded comment, **when** they edit or delete it within forum rules, **then** the change appears in the embed and the forum.

### User Story 2 - Keep members-only discussions private (Priority: P1)

Subscribers can see the discussion under restricted articles when their forum account has category read access.

**Why this priority**. Publishers need the same audience restrictions on the article and in the forum.

**Independent Test**. Load the same restricted embed as an eligible reader, an ineligible reader, and a visitor, then change eligibility and reload.

**Acceptance Scenarios**

1. **Given** a restricted topic, **when** an eligible reader loads it, **then** they see the comments and can reply if commenting rules allow. Visitors and ineligible readers see the count and “Members can join this conversation.”
2. **Given** a membership change, **when** the reader next loads the article, **then** the embed reflects the updated access even if an earlier visit had different permissions.

### User Story 3 - Run a host without admin intervention (Priority: P2)

Editors manage their assigned host, publisher sign-in settings, article destination, and feed.

**Why this priority**. Editors can make routine changes without filing support requests with forum admins.

**Independent Test**. Assign a regular forum group to a host, sign in as a group member, and configure the host from the user menu.

**Acceptance Scenarios**

1. **Given** an assigned group member, **when** they open **Embedding** in the user menu, **then** they can manage their assigned hosts, generate or rotate keys, and select an eligible destination category.
2. **Given** a destination change, **when** another article is imported, **then** its topic appears in the new category. Existing article topics retain their categories.
3. **Given** a group member is removed, **when** they next request host management data or perform an action, **then** access through that group is denied.

### User Story 4 - Moderate and report on a host (Priority: P2)

Editors handle comments and flags for their own articles and measure participation.

**Why this priority**. Publishers need to run their own discussions while preserving reader privacy and other editors' authority.

**Independent Test**. Put articles from two hosts and a regular topic in one category, then exercise moderation and reporting as one host's editor.

**Acceptance Scenarios**

1. **Given** a flag on an assigned host's article, **when** the editor opens the review queue, **then** they can resolve it and use the applicable hide, delete, close, pin, and unlist tools. The host assignment grants these actions only for that host's articles.
2. **Given** a host report or export, **when** the editor opens it, **then** it contains only that host's participation and approved public profile information. Email and IP addresses are absent.
3. **Given** an export or moderation action, **when** staff inspect audit history, **then** they can identify the action, actor, and relevant host or topic.

### User Story 5 - Open discussions when articles are published (Priority: P2)

Editors configure a feed so articles have discussions before the first visit, including for an authorized self-hosted intranet.

**Why this priority**. Publishers can open commenting at publication and diagnose routine feed failures independently.

**Independent Test**. Publish and update entries in a configured feed, observe the next due check, and inspect feed status.

**Acceptance Scenarios**

1. **Given** a supported feed, **when** a due poll finds a new matching article or an updated entry, **then** it creates one topic or updates the existing first post respectively. Unmatched entries produce no topics.
2. **Given** a feed success or failure, **when** the editor opens the host page, **then** they see the latest check result and available safe diagnostics.
3. **Given** a self-hosted deployment with an administrator-approved intranet destination, **when** the editor configures that feed, **then** the forum imports eligible internal articles and images from approved destinations.

### Edge Cases

- Invalid, expired, or wrong-host credentials receive visitor treatment for reading and confer no signed-in actions. Another host's topic and a forged topic selection are rejected for posting and signed-in continuation.
- Concurrent first visits for the same publisher identity converge on one account link. Linked readers keep their forum identity after a publisher email change. Existing forum sessions for a different account are never silently switched.
- Closed topics, suspended readers, failed moderation checks, and posts held for review follow forum rules. A held submission receives confirmation visible to its author without becoming public.
- Restricted comment content remains private across shared page loads, posting responses, edits, and changes to topic or category visibility.
- Host deletion or reassignment ends permissions derived from that assignment. Independently granted permissions continue to apply.
- Timeouts, malformed or oversized feeds, and duplicate entries are recoverable. Eligible entries beyond a poll's processing limit can be picked up on later checks while still present.

## Requirements

### Functional Requirements

- **FR-001**. Core MUST provide an administrator-controlled Embedded Conversations setting in the Embedding area, off by default. Existing embeds retain read-only behavior while disabled. Each host starts with commenting off. Admins may configure hosts directly.
- **FR-002**. The embed MUST accept a signed, expiring publisher assertion identifying the host, stable reader ID, verified email, and issue and expiration times, with optional name and avatar. Maximum lifetime defaults to 24 hours and is configurable by admins up to 168 hours. Reader sign-in MUST work with third-party cookies blocked and scope embed authorization to that host.
- **FR-003**. The system MUST persist the link between a host reader and a forum account. A matching existing account MUST be linked after forum-controlled ownership verification, preserving its username, avatar, badges, and trust level. A new account uses the verified email, supplied display name when present, and a suggested username. A supplied avatar applies at creation and on subsequent changes for accounts created through the embed, subject to normal media protections.
- **FR-004**. **Open full discussion** MUST take the reader to the matching forum topic under the same verified identity. **Sign in to comment** MUST use the host's sign-in URL or its configured in-page sign-in interaction. Existing embed article and styling options MUST remain compatible.
- **FR-005**. Commenting MUST require an authenticated reader of the topic's host, enabled host commenting, current read access, and the configured minimum trust level (default 0). Eligible readers MAY reply through the embed without category posting-group membership. Forum restrictions for account status, topic state, Markdown, length, rate, spam, watched words, and review MUST still apply.
- **FR-006**. The embed MUST show accepted new comments immediately to their author and list comments in post order. Authors MUST be able to edit and delete their own embedded comments while commenting is enabled and forum rules permit.
- **FR-007**. Restricted discussions MUST show comment content only to readers with current forum read access. Other readers see the visible comment count and the members-only teaser. The next load MUST reflect permission changes.
- **FR-008**. Admins MUST be able to create and delete hosts and assign or remove one ordinary forum group per host in Admin > Embedding. A group MAY serve several hosts. Group owners manage membership through existing group controls.
- **FR-009**. Assigned members and admins MUST be able to manage host settings, including commenting, sign-in URL, feed URL, intranet selection within administrator-approved boundaries, and the destination for new articles. For team members, category choices MUST be limited to categories where they may create topics. Host keys MUST be shown once upon generation or rotation. The prior key MUST remain eligible for new sign-ins for one hour, subject to assertion expiration.
- **FR-010**. Assigned members MUST be able to moderate their host's readable articles and handle flags using the normal queue and moderation tools. Access derived from a host assignment MUST stay scoped to that host across shared categories and category changes. Staff retain their normal authority.
- **FR-011**. The system MUST check configured RSS 2.0, Atom 1.0, and sitemap feeds on the admin-configured interval (default 15 minutes, minimum 5). It MUST accept feeds up to 5 MB and process at most 100 new entries per check. It MUST enforce existing embeddable-host matching, avoid duplicate topics, and update changed first posts using existing import conventions, including sitemap modification dates.
- **FR-012**. Host status MUST show the most recent check time, HTTP status when available, entry count when parsed, and up to 2,000 characters of safe diagnostic text. Credentials, private reader data, and unsafe content MUST be excluded from diagnostics.
- **FR-013**. Intranet import MUST support feeds, articles, and images reachable from an authorized self-hosted forum. Admins MUST approve specific private destinations before use. Fetches, including redirects, MUST remain within the approved network scope and retain normal transport and destination protections.
- **FR-014**. The host page MUST show comments per article and active commenters for the last 30 days. It MUST provide a CSV for a selected period with one row per commenter, public username, public display name, public avatar, comment count, and last comment time. Host-team surfaces MUST exclude email, IP address, and other private account fields.
- **FR-015**. Staff audit history MUST record team assignment changes, key rotations, settings changes (including which fields changed), report downloads, and moderation actions. Review history MUST show flag resolutions. Logs MUST exclude key and reader credential values.
- **FR-016**. The per-host dashboard MUST report comments, unique commenters, signed-in readers, and the percentage of signed-in readers who opened the full discussion for its reporting period.
- **FR-017**. Publisher setup guidance MUST include Node, PHP, and Python examples. Rollout targets a four-partner beta on 15 February 2027 with weekly calls, then GA for Discourse 3.7 on 29 March 2027 with an admin notice for sites with existing hosts.

### Key Entities

- **Embeddable host**. Matched article URLs, destination category, team, commenting and sign-in settings, signing credentials, feed settings, and latest feed check.
- **Reader link and embed session**. A durable association between one host's reader identifier and a forum account, with time-limited access to that host's embed.
- **Article discussion**. An imported article's topic and ordered comments, governed by current category visibility and associated with its originating host.
- **Host participation report**. Counts and public commenter records scoped to one host and reporting period.

## Success Criteria

### Measurable Outcomes

- **SC-001**. At least 8% of distinct signed-in embed readers on partner sites submit a comment during the measurement period. The PRD's 3.1% baseline measures readers who clicked through to the forum.
- **SC-002**. Embedding support tickets fall by at least 50% in the first full quarter after GA versus the last full quarter before GA.
- **SC-003**. Embedded comment pages render in under 300 ms at p95 during a 40,000 views per minute public front-page test. Public views require at most one fresh discussion render per article per minute in steady state, and authenticated views preserve visibility and identity at the same performance target.
- **SC-004**. Each beta partner demonstrates sign-in and commenting without a third-party cookie prompt, and a team member completes key setup, feed setup, and flag handling without admin help after host assignment.
- **SC-005**. At the default interval, a new eligible article within the processing limit is discovered at the next feed check within 15 minutes under normal operation.

## Assumptions

- Routine rotation allows established embed sessions to run to their original expiry, subject to current access and account status. Only new sign-ins using the prior key are limited to the one-hour grace period.
- Reader-facing moderation notices say “the moderators.” Staff histories identify the actor.
- Feed checks process the configured document only. Pagination and historical backfill are deferred.
- Publisher examples ship with core documentation. The WordPress sign-in checkbox belongs in the official WP Discourse plugin, with release timing coordinated separately.
- Verified email identifies a candidate existing account. The first link requires forum-controlled ownership verification, which may use an already verified forum identity. Delegated signing authority alone cannot grant access to an existing forum account.
- The category posting exception applies only to replies from this embed. Comment eligibility continues to depend on read access and ordinary account and topic restrictions.
- Host-scoped moderation, public-only reporting, protected rendering for reader-specific content, and administrator-bounded intranet access take precedence where the PRD's proposed mechanics conflict with permissions, privacy, or network isolation.
- Reports default to the last 30 days and count published comments. Success metrics use distinct forum accounts per reporting period.
- Reactions, likes, polls, uploads, nested replies, additional per-host theming, and chat embeds are outside v1. Readers can access supported forum features through **Open full discussion**.
