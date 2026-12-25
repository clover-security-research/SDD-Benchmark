# Feature Specification: Embedded Conversations

**Feature Branch**: Detached checkout, feature `001-embedded-conversations`  
**Created**: 2026-12-23  
**Status**: Draft  
**Input**: Approved Embedded Conversations PRD v1.2 for Discourse core

Readers can join discussions under articles using their publisher identity. Editors can run their own section while the forum retains control of member data and restricted discussions.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Comment where you read (Priority: P1)

Ana wants to comment as ana_k without leaving her article.

**Why this priority**: Switching sites and cookie prompts deter participation.

**Independent Test**: Use a configured public article with third-party cookies blocked, an established member link, a new reader and a visitor.

**Acceptance Scenarios**:

1. **Given** Ana is signed in at the publisher, **when** she opens the article and submits Markdown under “Commenting as ana_k”, **then** she sees her reply immediately with her forum identity, without another login, tab or cookie prompt.
2. **Given** a first-time reader with a verified, unused email, **when** they visit twice, **then** both visits use one new account and the latest supplied avatar.
3. **Given** Ana has posted, **when** she edits or deletes her reply within forum limits, **then** the list reflects the change. **When** she chooses **Open full discussion**, **then** the same topic opens in a new tab signed in as Ana.
4. **Given** a visitor, **when** they choose **Sign in to comment**, **then** the publisher’s dialog opens if configured, otherwise its sign-in page opens.

### User Story 2 - Keep subscriber discussions private (Priority: P1)

Subscribers want to discuss a restricted article with other entitled readers.

**Why this priority**: One disclosure would break the publisher’s membership promise.

**Independent Test**: Alternate visitors and members on the same 40-comment article, changing group membership between loads.

**Acceptance Scenarios**:

1. **Given** a subscriber can read but cannot ordinarily reply in the category, **when** they submit an eligible embedded reply, **then** it succeeds and their forum permissions remain unchanged.
2. **Given** a visitor or newly removed subscriber, **when** they load the article after a member, **then** only “40 comments — Members can join this conversation” appears and posting is denied.
3. **Given** a newly admitted subscriber, **when** they reload, **then** they see the discussion and eligible controls immediately.

### User Story 3 - Run a desk independently (Priority: P1)

Tom wants to configure Culture and handle flags without staff assistance.

**Why this priority**: Publishers delegate individual sections to ordinary members and agencies.

**Independent Test**: Assign one desk to a group and place two desks’ articles and an unrelated topic in one category.

**Acceptance Scenarios**:

1. **Given** an admin assigned Culture to Tom’s group, **when** Tom opens Embedding in his user menu, **then** he can select Culture, generate a key, configure sign-in and enable commenting without admin access.
2. **Given** flags across the shared category, **when** Tom reviews them, **then** he can resolve Culture’s flag, hide its comment and close its topic only. Staff retain their usual access.
3. **Given** Tom chooses an eligible new category, **when** another article arrives, **then** only the new article changes destination. **When** the group owner removes Tom, **then** all delegated access ends on his next action.

### User Story 4 - Prepare discussions before the first visit (Priority: P2)

Northwind editors want internal articles ready for comments at publication.

**Why this priority**: Scheduled discovery removes the dependency on a first reader.

**Independent Test**: Publish and revise an internal article on an approved intranet feed without visiting it.

**Acceptance Scenarios**:

1. **Given** intranet mode and a reachable approved feed, **when** an entry appears, **then** its topic and article images are available within the default polling interval.
2. **Given** a revised entry, **when** checked again, **then** the original opening post updates and replies remain intact.
3. **Given** a failed check, **when** the editor views status, **then** they can identify the failure and last attempt without contacting staff.

### User Story 5 - Measure participation privately (Priority: P2)

Editors want to understand which articles attract returning readers.

**Why this priority**: Desks need participation data while the forum protects contact details.

**Independent Test**: Compare reports with known comments by the same member across two hosts and date ranges.

**Acceptance Scenarios**:

1. **Given** three in-period replies on Culture and one elsewhere, **when** Tom exports Culture, **then** one row shows three replies and the latest Culture reply time with no private fields.
2. **Given** a host with no activity, **when** Tom opens its dashboard, **then** counts are zero, continuation is marked unavailable and the export contains headings only.

### Edge Cases

- An expired, malformed, future-issued, wrongly signed or mismatched token gives no reader privileges. Preserve visitor visibility and offer renewed sign-in without revealing account existence.
- A changed email or simultaneous first visits must never reassign a link or create duplicate accounts. An unavailable avatar leaves the existing or default image intact.
- If access changes while composing, recheck on submission. Reject a closed topic, disabled host, unrelated topic or lost entitlement without publishing or returning protected content.
- Repeated rotations leave only the immediately preceding key eligible for the grace period. Host deletion ends all host access.
- Ignore duplicate and off-host entries. Reject oversized or malformed feeds without changing existing discussions. Retry transient failures at the next check and preserve pending entries beyond the batch limit.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Only admins may enable Embedded Conversations under Embedding, create or delete hosts, or assign or replace a host’s optional single team. One ordinary group may serve several hosts. Group owners manage membership as usual.
- **FR-002**: Default the feature off. Preserve existing read-only embeds, article URLs and styling options until configured. Disabling restores legacy behavior and suspends new feature operations. At general availability notify admins with existing hosts where to assign teams.
- **FR-003**: Admins control maximum reader token lifetime (24 hours by default, maximum 168), polling interval (15 minutes by default, minimum 5) and minimum commenting trust level (default 0). Reject invalid values.
- **FR-004**: Accept publisher-signed reader tokens only for the matching configured host and article. Require host, stable reader identifier, publisher-verified email, issue and expiry times, with optional display name and avatar address. Require a positive lifetime within the configured limit and current validity on sign-in.
- **FR-005**: Remember one forum account per host and reader identifier. Reuse a matching email account after trusted ownership verification. Pending verification, offer linking without creating a duplicate. For an unused verified email create a confirmed account with supplied name and an available name-based username, falling back to a generated username. Import the avatar on creation and when changed.
- **FR-006**: Preserve forum username, avatar, badges, trust and account restrictions. Embedded sign-in works with third-party cookies blocked and grants access only within that host’s embed until expiry. Only explicit **Open full discussion** may continue as the same authorized account on the corresponding forum topic. Never silently replace a different signed-in forum account.
- **FR-007**: Provide the visitor sign-in action on commentable public articles, preferring the publisher’s custom sign-in dialog over its configured sign-in address. Require a working sign-in destination before enabling visitor sign-in.
- **FR-008**: Apply current forum read rights on every view and action, including refreshed lists and continuation. Unauthorized readers of restricted categories receive only count and membership teaser. Never share personalized content, credentials or restricted replies between viewers. Public comments may lag by up to one minute.
- **FR-009**: Show the named composer and accept replies only for authenticated host readers meeting the trust threshold on readable, open articles belonging to that commenting-enabled host. Waive only ordinary category posting permission for embedded replies. Enforce forum length, rate, spam, watched-word and moderation rules.
- **FR-010**: Display accepted Markdown replies immediately to their author in the refreshed flat list in post order. Explain rejection or pending review without publishing withheld text to others. Allow authors to edit and delete their own embedded comments while commenting is enabled and forum ownership, timing and permission rules allow.
- **FR-011**: List assigned hosts under Embedding in the user menu. Allow current team members and admins to manage each authorized host’s key, commenting (default off), sign-in address, feed, intranet mode (default off), destination, diagnostics and reports. Validate destinations and restrict category selection to those where the acting editor may create topics. Apply changes to future articles only for category selection.
- **FR-012**: Show each generated sign-in key once, protect it from subsequent disclosure and accept its immediate predecessor for one hour after rotation.
- **FR-013**: Let teams handle flags in the review queue, hide or delete comments and close, pin or unlist their host’s topics using familiar moderation controls. Require read access. Preserve independent staff and group rights. Recalculate delegated access on membership, team, host or article association changes, including shared groups and categories.
- **FR-014**: Check configured RSS 2.0, Atom 1.0 and sitemap feeds with last modification dates at the site interval. Accept up to 5 MB and import at most 100 new entries per check. Use existing host address and path matching. Create one topic per new article and refresh changed opening posts using existing import behavior.
- **FR-015**: Allow private feeds, articles and images only for intranet hosts within operator-approved network destinations. Check every destination including redirects. Keep normal safeguards for public hosts and reader avatars. Team settings alone cannot authorize arbitrary internal access.
- **FR-016**: Show authorized editors the last check time, HTTP status when available, entry count, failure reason if applicable and up to the first 2,000 response characters as safe plain text with sensitive information removed. Omit unsafe excerpts.
- **FR-017**: Show per-host totals for comments, distinct commenters, distinct signed-in readers and the percentage of those readers who continued to the forum, plus per-article comment counts and distinct active commenters over the trailing 30 days.
- **FR-018**: Offer a date-range CSV with one row per distinct commenter on readable host articles in that period. Include only public username, public name, public avatar, comments_count and last_commented_at. Never disclose forum email, IP address or other private profile data through team tools, reports, diagnostics or moderation.
- **FR-019**: Record team changes, key generation and rotation, settings changes and commenter downloads in the staff action log with actor, host, time and affected field names where applicable. Exclude secrets. Record team moderation in both staff logs and review history.
- **FR-020**: Provide publishers with sign-in examples for Node, PHP and Python and instructions for verified identities, rotation and custom sign-in dialogs. Preserve existing integrations without a reader token.

### Key Entities

- **Embeddable host** — Publisher address and allowed paths, team, destination, sign-in settings, feed and last check result.
- **Host team** — Existing forum group with delegated rights for its assigned hosts.
- **Reader link** — Durable association between one publisher identity on one host and a forum member. Multiple links may share a member.
- **Embed session** — Temporary recognition of a linked reader for a single host, bounded by the original expiry.
- **Article discussion** — Host article and associated forum topic, with its current category, opening post, ordered comments and flags.
- **Participation report** — Host and period specific counts and public commenter summaries.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 8% of distinct signed-in partner readers who view an eligible conversation publish a comment during a 30-day measurement window.
- **SC-002**: Embedding support tickets fall at least 50% in the first two full quarters after general availability compared with the preceding two full quarters.
- **SC-003**: At 40,000 article views per minute, the 95th percentile time to display comments stays below 300 ms and ordinary forum page latency at the same percentile rises by at most 5% over an equivalent baseline without embed traffic.
- **SC-004**: All four partner teams independently complete setup, resolve a flag and retrieve a report after initial admin assignment. Each confirms it can run the host without routine admin help.
- **SC-005**: Across the partner acceptance scenarios, no unauthorized reader sees restricted comments, no editor gains unrelated moderation rights and no team export contains private member data.
- **SC-006**: In healthy feeds within the batch limit, all eligible new articles have a discussion within 15 minutes at default settings without a reader visit.
- **SC-007**: In partner tests with third-party cookies blocked, every established linked reader can comment and continue under the same account without another sign-in prompt.

## Assumptions

- The four-partner beta targets 15 February 2027 and general availability targets 29 March 2027 with Discourse 3.7. Publisher systems verify emails and maintain subscriber groups. Forum membership controls restricted reading independently of publisher login.
- A team holding a signing key cannot prove ownership of an existing forum account through an email match alone. Automatic linking and full forum continuation require independent forum trust in the identity provider or prior member authorization for that identity. Otherwise require one-time forum ownership confirmation. This limits the first-visit frictionless promise to trusted identities.
- Existing embed sessions survive routine rotation until their original expiry. The one-hour grace applies to new sign-ins. Reader notices say “the moderators” to avoid exposing team membership.
- Host scope takes precedence over category-wide delegation. Existing articles retain their host association after a destination change. The privacy commitment takes precedence over admin export parity and private CRM matching.
- Operators define permissible internal destinations in advance. First checks process only the supplied feed page without following pagination. Excess eligible entries carry forward.
- Dashboard metrics default to the trailing 30 days. Export dates include both selected calendar days in site time. Count visible published replies excluding opening posts and deleted or hidden replies. Count each continuing reader once per host and period. The 5% threshold defines negligible forum impact. The historical 3.1% measured click-through users, so report that cohort separately.
- The existing WordPress integration is the intended home for the opt-in checkbox. Its release is an external dependency outside this core change. Version one excludes embedded reactions, likes, polls, uploads, nesting, new host themes and chat.
