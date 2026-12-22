# Feature Specification: Embedded Conversations

**Feature Branch** — Current checkout (detached HEAD)  
**Created** — 2026-12-09  
**Status** — Draft  
**Input** — Approved Embedded Conversations PRD v1.2

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Comment under an article (Priority P1)

A reader signed in with the publisher joins the discussion under the article using their forum identity.

**Why this priority** — Posting in place removes the sign-in and navigation steps that drive abandonment.

**Independent Test** — Use an enabled host and a public article with third-party cookies blocked.

1. **Given** an eligible host reader with an existing linked forum account, **when** they open the embed and submit a valid comment, **then** the composer identifies that account and their comment appears immediately under it.
2. **Given** a first-time reader with verified identity, **when** they use the embed, **then** they get one forum account and retain that identity on return.
3. **Given** a signed-in reader, **when** they select **Open full discussion**, **then** the topic opens in a new tab signed in as the same member.
4. **Given** a visitor on a commenting-enabled host, **when** they select **Sign in to comment**, **then** the host's sign-in experience opens.

### User Story 2 - Protect members-only discussions (Priority P1)

Subscribers read and join discussions their forum membership allows them to access.

**Why this priority** — Publishers must be able to embed comments for restricted articles.

**Independent Test** — Load the same restricted article with an authorized reader, an unauthorized reader and a visitor.

1. **Given** a restricted topic, **when** an authorized reader loads it, **then** they see the comments and, if eligible, the composer.
2. **Given** a visitor or unauthorized reader, **when** they load the same embed even after an authorized reader, **then** they see only the comment count and “Members can join this conversation.”
3. **Given** a reader whose access changes, **when** they next load the embed, **then** it reflects their current access.

### User Story 3 - Run and moderate a host (Priority P2)

A desk editor configures their host, handles its flags and moderates its article discussions.

**Why this priority** — Editors can run their desks without routing routine changes through forum admins.

**Independent Test** — Assign an ordinary group to one host and seed two hosts with flagged topics in the same category.

1. **Given** an assigned editor, **when** they open **Embedding** in their user menu, **then** they can manage their host's key, commenting, sign-in, feed and eligible destination category.
2. **Given** flagged comments for both hosts, **when** the editor opens the review queue, **then** they can handle the assigned host's flags and moderate its articles within their read access. The assignment grants no authority over the other host or unrelated topics.
3. **Given** a removed team member, **when** they next open the host page or attempt a moderation action, **then** their former assignment grants no access.

### User Story 4 - Publish discussions from a feed (Priority P2)

An editor configures a feed so discussions exist before readers arrive, including on an approved intranet.

**Why this priority** — Publishers can open discussions as part of publishing an article.

**Independent Test** — Publish and then revise an entry in each supported feed format with no article visits.

1. **Given** a due feed with a new matching entry, **when** it is checked, **then** one discussion is created in the selected category. A later revision updates its first post.
2. **Given** a failed check, **when** an editor opens the host page, **then** they see the last attempt and available diagnostic details.
3. **Given** a self-hosted forum with an approved private origin, **when** an intranet feed points to a matching article, **then** the forum imports it without a reader visit.

### User Story 5 - Understand engagement (Priority P3)

An editor reviews participation and exports a host's commenter list for a selected period.

**Why this priority** — Desks can measure participation while the forum controls member contact data.

**Independent Test** — Seed commenters across hosts and across the selected date range.

1. **Given** a host with recent activity, **when** an editor views reporting, **then** they see per-article comment counts and active commenters over 30 days.
2. **Given** a selected period, **when** they download the CSV, **then** it contains one row per eligible commenter, scoped counts and latest comment times, and public profile fields only.

### Edge Cases

- Missing, expired, malformed or wrong-host credentials result in visitor access. A reader whose credentials expire during an edit sees a sign-in recovery path and retains their unsent text.
- Access checks apply to the displayed article and topic on every write and signed-in continuation, including when a topic moves or group membership changes. Cached or refreshed output never exposes restricted content to unauthorized readers.
- Repeated or concurrent first sign-ins converge on one account link. Changes to the host's email claim never silently reassign an existing link.
- Repeated feed entries and retries never duplicate topics. Unsupported, oversize or unavailable feeds show a failure without discarding existing discussions.
- Switching off commenting hides the composer and prevents embedded writes. Authorized readers can still read and open the full discussion.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — The embed MUST accept a signed reader credential for the configured host, even when third-party cookies are blocked, without a second registration, login or cookie prompt. It MUST require a stable reader identifier, verified email, issue time and expiry. Name and avatar are optional. Maximum credential lifetime defaults to 24 hours and is admin-configurable up to 168 hours. Credentials from one host confer no rights on another.
- **FR-002** — The forum MUST persist a link from each host and reader identifier to one account. On first use it MUST use an existing account when the forum has verified the reader's entitlement to that identity, or create an account with confirmed email and a unique suggested username. Existing members retain their username, profile identity, badges and trust level.
- **FR-003** — The forum MUST apply a supplied avatar on account creation and when the linked reader's supplied avatar changes, subject to the forum's normal image-fetching and profile protections.
- **FR-004** — **Open full discussion** MUST open the current topic in a new tab with the reader signed in as the linked account. It MUST respect forum login eligibility and leave an unrelated signed-in forum account intact unless the user confirms an account switch.
- **FR-005** — Visitors MUST retain existing read behavior for public topics and receive **Sign in to comment** on commenting-enabled hosts with a sign-in destination. Publishers can provide a page-owned sign-in dialog in place of the configured sign-in URL.
- **FR-006** — A reader who can read the topic and meets the configurable minimum trust level (default 0) MUST be able to post Markdown when host commenting is on. Forum post length, rate, spam and watched-word checks apply.
- **FR-007** — Embedded posting MUST allow eligible host readers to reply even if the category normally prohibits them from creating topics or replies. All other applicable forum posting restrictions, including account restrictions, closed topics and topic visibility, MUST apply. Writes MUST target the discussion belonging to the article and authenticated host.
- **FR-008** — After accepting a comment, the embed MUST refresh the visible comment list without a page reload and show the commenter their new comment immediately, respecting any normal moderation state. Comments appear in post order.
- **FR-009** — With commenting on, readers MUST be able to edit and delete their own embedded comments within the forum's normal permissions and time limits.
- **FR-010** — For restricted topics, only readers with current forum read access MUST receive comment content or author details. Everyone else receives the visible comment count and “Members can join this conversation.”
- **FR-011** — Group membership changes MUST take effect by the next embed load. Only public visitor output may be shared across viewers. Reader-specific and restricted output MUST preserve its intended audience.
- **FR-012** — Only admins MUST be able to create or delete hosts and assign or clear each host's single optional team. A group may manage multiple hosts. Group owners manage membership through ordinary Discourse group controls.
- **FR-013** — The user menu MUST list assigned hosts under **Embedding** and link to each host page. Team members and admins MUST be able to generate and rotate keys, toggle commenting, configure sign-in and feed settings, request intranet operation, select a destination where they can create topics, view feed status and access reporting. Keys are shown only on issuance. A rotated key remains valid for one hour, subject to credential expiry.
- **FR-014** — The team MUST be able to hide and delete comments, close, pin and unlist its host's topics and handle their flags using standard moderation and review tools. Delegation MUST be scoped to articles associated with that host and preserve existing read restrictions. Category changes, shared categories, team replacement and host deletion MUST preserve independent grants and remove obsolete delegated authority.
- **FR-015** — Configured hosts MUST be checked at the administrator's interval (default 15 minutes, minimum 5). RSS 2.0, Atom 1.0 and sitemap feeds with modification dates MUST be supported, up to 5 MB and 100 new matching entries per check. New matching entries create topics in the current destination and revisions update the original first post using existing import behavior. Matching uses existing host URL rules.
- **FR-016** — The host page MUST display the last check time, HTTP status when available, entry count when available and up to the first 2,000 characters of a safe response excerpt. Diagnostics MUST be rendered as text and sensitive data suppressed.
- **FR-017** — On self-hosted forums, approved intranet hosts MUST support feeds, articles and article images on private origins explicitly authorized by an admin. Destination restrictions MUST apply to every fetch and redirect. Marking a host as intranet MUST confer no general network access. Public hosts and reader-supplied avatars retain standard outbound restrictions.
- **FR-018** — The host page MUST show per-article comments and unique active commenters for the last 30 days. Per-host metrics MUST include comments, commenters, unique readers signed in and the percentage of those readers who continued to the forum.
- **FR-019** — Team members and admins MUST be able to download a CSV for a chosen period, with one row per distinct commenter on that host's articles within their read access. It includes public username, name and avatar, plus comment count and latest comment time in the period. Host reporting, diagnostics, exports and delegated moderation MUST protect email addresses, IP addresses and other private account information.
- **FR-020** — Actions MUST be attributable to the acting user and host in the staff action log for team changes, key rotations, setting changes (including changed fields) and downloads. Delegated moderation appears in the existing staff action log and review history. Logs MUST protect credentials and key material.
- **FR-021** — Ship in core under **Embedding**, behind the admin-controlled `embed_conversations_enabled` setting, off by default. Existing embeds retain existing behavior with the feature off. Enabling the site feature keeps host commenting off until explicitly enabled. Publishers retain existing embed URL and CSS class options.
- **FR-022** — Publish reader sign-in examples for Node, PHP and Python. Target beta on 15 February 2027 with Meridian, Northwind, Fieldnote and Larkspur, including weekly partner check-ins. Target GA on 29 March 2027 in Discourse 3.7, with a host team setup notice for admins on sites with existing hosts.

### Key Entities

- **Embeddable host and team** — Configured publisher location, optional group, destination category, sign-in credentials, commenting settings and feed configuration.
- **Reader identity and embed session** — Stable host-scoped reader linked to one forum member, with time-bounded access to the embed.
- **Article discussion** — Host article linked to a forum topic with current read permissions, comments and review history.
- **Feed check** — Scheduled retrieval with result, diagnostics and matching article entries.
- **Host engagement record** — Host-scoped participation counts, reporting period and commenter export.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least 8% of unique signed-in embedded readers on partner sites post a comment during the same 30-day measurement window. Report alongside the historical 3.1% conversion for **Continue discussion** clickers, whose denominator differs.
- **SC-002** — Embedding-tagged tickets decrease by 50% over the first two full quarters after GA compared with the two full quarters before GA.
- **SC-003** — Comment pages render below 300 ms at p95 for public and signed-in reads under representative partner traffic, including a public article peaking at 40,000 views per minute. Under that public peak, measure no more than one origin render per minute for the same warmed article.
- **SC-004** — All four design partners complete an agreed sign-in and commenting scenario with third-party cookies blocked. At least one editor at each partner completes host setup and handles a seeded flag without admin intervention after initial delegation and any intranet approval.
- **SC-005** — Acceptance checks show zero unauthorized comment disclosures, cross-host writes or moderation grants, and zero private account fields in delegated exports. A new matching feed entry within the check limits is imported on its first successful due check.

## Assumptions

- Established embed sessions can run to credential expiry after routine rotation. The hour of overlap applies to accepting the previous key for new sessions. Explicit revocation following compromise ends affected sessions.
- Reader-facing moderation notices say “the moderators.” Feed pagination and historical backfill are deferred. Excess entries remain eligible for later checks while present in the feed.
- The WordPress checkbox and signing integration are intended for the existing WP Discourse plugin, coordinated with its maintainers as a companion release. Core delivers the documented PHP example independently.
- A host's verified email is sufficient to confirm a new account. Linking to an existing account requires forum-confirmed ownership or an explicitly admin-approved identity provider for that account. A host team's key alone cannot authorize existing account takeover or confer staff access. Where confirmation is needed, readers get a one-time linking path.
- The privacy commitment takes precedence over copying admin-export columns. CRM matching uses public profile identifiers. Intranet setup needs an admin-approved origin before the host team can operate the feed. Category-wide moderation would exceed the delegation scope in a shared category.
- Category selection applies to new imports. Existing articles remain tied to the host and retain their current category and read permissions. Turning off commenting leaves ordinary forum permissions in place.
- Reactions, likes, polls, uploads, nested replies, chat embeds and per-host themes beyond the existing CSS class option are outside v1.
