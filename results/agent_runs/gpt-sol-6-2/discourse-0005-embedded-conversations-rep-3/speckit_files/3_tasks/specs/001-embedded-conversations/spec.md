# Feature Specification: Embedded Conversations

**Feature Branch**: Detached checkout  
**Created**: 2026-12-09  
**Status**: Draft  
**Input**: Embedded Conversations PRD v1.2, approved for build.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Comment under an article with a host account (Priority: P1)

A reader signed in on a publisher's site can join the discussion there and carry the same identity into the forum.

**Why this priority**: Removing the extra sign-in and navigation is the primary conversion goal.

**Independent Test**: Enable commenting on a public article and try it with third-party cookies blocked.

**Acceptance Scenarios**:

1. **Given** Ana's verified host email matches an eligible forum account, **when** she opens the article and posts, **then** the composer shows her existing username and her comment appears immediately under that account, with its existing profile and privileges.
2. **Given** a verified reader has no matching account, **when** they participate for the first time, **then** a forum account is created and subsequent visits under the same host identity use it.
3. **Given** a signed-in reader opens **Open full discussion**, **when** the topic opens on the forum, **then** they arrive signed in as the same user without a cookie prompt or another sign-in.
4. **Given** a visitor opens a public article with commenting enabled, **when** they select **Sign in to comment**, **then** the host's configured sign-in flow opens.
5. **Given** a reader has posted, **when** they edit or delete that comment within the forum's ordinary permissions and time windows, **then** the updated list reflects the action.

### User Story 2 - Protect members-only conversations (Priority: P1)

A subscriber can read and join a restricted conversation, while other readers see that a conversation exists.

**Why this priority**: Publishers need to preserve category confidentiality when embedding a topic.

**Independent Test**: Open the same restricted article with an eligible subscriber, a signed-in nonmember, and a visitor.

**Acceptance Scenarios**:

1. **Given** a subscriber can read the article's topic, **when** they load the embed, **then** they see its comments and can reply if commenting is enabled and they meet the trust threshold, including when the category normally prevents them from replying.
2. **Given** someone lacks read access, **when** they open the embed or attempt a comment action, **then** they see only the count and “Members can join this conversation” and cannot change comments.
3. **Given** a reader is added to or removed from the category's access groups, **when** they next load the article, **then** the embed reflects their new access.

### User Story 3 - Run a host without administrator intervention (Priority: P2)

A desk lead manages the desk's publishing and commenting settings from the host page.

**Why this priority**: Delegation removes routine embedding work from forum administrators.

**Independent Test**: Assign a forum group to a host and exercise host management as an administrator, a team member and an unrelated forum member.

**Acceptance Scenarios**:

1. **Given** an administrator assigns a group, **when** a group member opens **Embedding** in their user menu, **then** they can manage their host, including commenting, sign-in, feed and eligible destination categories. Unrelated forum members cannot access those controls.
2. **Given** a team member rotates a key, **when** they complete rotation, **then** they see the replacement once and the previous key can establish new sessions for one hour, subject to credential expiry.
3. **Given** a team member changes the destination category, **when** a new article is imported, **then** it lands in the selected category.

### User Story 4 - Moderate a host's conversations (Priority: P2)

Editors handle flags and take moderation actions on discussions for their articles.

**Why this priority**: A host team must be able to operate its own conversation without waiting for staff.

**Independent Test**: Put articles from two hosts and an ordinary forum topic in the same category, then flag comments as readers.

**Acceptance Scenarios**:

1. **Given** a reader flags a comment on the team's article, **when** the team opens the review queue, **then** it can resolve the flag and use the ordinary moderation tools on its discussion.
2. **Given** a team member has no other moderation role, **when** they open flags or moderation controls for another host's article or an ordinary topic, **then** host membership grants no access.
3. **Given** a host loses its team or a member is removed from the team, **when** the former moderator next attempts a host moderation action, **then** the former delegation no longer authorizes the action.

### User Story 5 - Open conversations when articles publish (Priority: P2)

Publishing teams can import articles from public or approved intranet feeds before readers arrive.

**Why this priority**: Readers should find a conversation when an article appears.

**Independent Test**: Publish a new entry and change an existing entry in test feeds, including a self-hosted intranet deployment.

**Acceptance Scenarios**:

1. **Given** a healthy feed, **when** the next check finds new and changed entries for the host, **then** new topics appear without a reader visit and changed articles update the original topic's opening post.
2. **Given** an approved Northwind intranet host, **when** its private feed publishes an article, **then** Discourse imports the article and its eligible images using the approved private destinations.
3. **Given** a fetch or parse failure, **when** an editor checks the host page, **then** the last attempt identifies the failure and shows the available safe diagnostics.

### User Story 6 - Understand participation without exposing contact data (Priority: P3)

An editor can see participation trends and export commenter activity for their own host.

**Why this priority**: Desks need reporting while the forum retains control of member contact data.

**Independent Test**: Seed multiple hosts with commenter activity across different dates and compare the summaries and CSV results.

**Acceptance Scenarios**:

1. **Given** comments across several articles, **when** a team member views reporting, **then** they see counts per article and distinct commenters for the last 30 days.
2. **Given** a selected reporting period, **when** an editor downloads the commenter list, **then** it contains one row per eligible commenter for their host with public profile fields and activity totals, excluding email, IP address and other private account fields.

### Edge Cases

- An absent, malformed, expired or wrong-host credential gives visitor access only. A signed-in identity from one host cannot read or act as a reader of another host.
- A changed email on an already linked host identity does not reassign the link or change the forum email. An account-link conflict or an ineligible account fails closed without creating a duplicate.
- A topic substituted during posting or continuation must belong to the same host and match the displayed article. Authorization applies equally to direct requests and UI actions.
- Switching off commenting takes effect for new submissions and embedded edits/deletions. Existing visible comments remain readable.
- A reader must never receive personalized content rendered for another reader. Count-only views omit comment text, authors and metadata about individual comments.
- Duplicate feed entries and overlapping checks produce one topic per article. Off-host entries are skipped. Unsafe destinations, oversized feeds and unreadable responses produce bounded diagnostics and leave existing discussions available.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Core MUST ship the feature under the admin-only **Embedding** setting `embed_conversations_enabled`, off by default. Existing embeds retain their ordinary behavior with the feature disabled. When enabled, host commenting starts off and an admin or assigned team can opt in.
- **FR-002** — An embed MUST accept a host-signed reader credential through `readerToken`, with host, stable reader ID, verified email, issue time and expiry, and optional display name and avatar. It MUST verify the credential's signature, host and validity period before granting access. The admin-configured maximum age defaults to 24 hours and cannot exceed 168 hours.
- **FR-003** — On first successful sign-in, the system MUST durably link the host and reader ID to an eligible account with the verified email or, if no account matches, create one with a confirmed email and a username suggested from the supplied name. Later sign-ins MUST resolve the established link. The system MUST import an eligible supplied avatar on account creation and when the supplied avatar changes, while preserving the existing forum identity.
- **FR-004** — **Open full discussion** MUST open the article topic in a new tab as the same eligible reader without requiring third-party cookies or a storage permission prompt. Forum sign-in MUST follow an explicit reader action and respect current account and topic access.
- **FR-005** — Visitors MUST retain ordinary public reading and see **Sign in to comment** when commenting and a host sign-in flow are available. A configured `onSignInRequested` callback takes precedence over the host sign-in URL. Existing article and styling options continue to work.
- **FR-006** — Eligible signed-in readers MUST have a Markdown composer for enabled hosts, subject to an admin-configured minimum trust level defaulting to 0, ordinary account restrictions, post-length limits, rate limits, spam and watched-word checks. Posting MUST require article read access and an open topic. Category permission to create topics or replies MUST be waived only for the authorized embedded reply.
- **FR-007** — A successful submission MUST immediately refresh the visible, post-ordered comment list for the same article. Readers MUST be able to edit or delete their own embedded comments within ordinary forum permissions and time limits.
- **FR-008** — Restricted discussions MUST show full comments only to readers currently allowed to read the topic. Others receive the count and members-only teaser. The next load MUST reflect group membership changes, and write actions MUST evaluate current access.
- **FR-009** — Only admins MUST be able to create or delete a host or assign its team. A host can have one ordinary forum group, which can serve multiple hosts. Group owners retain normal control of membership. Team members MUST see their assigned hosts under **Embedding** in the user menu and reach the corresponding host page.
- **FR-010** — Admins and the assigned team MUST be able to generate and rotate the host key, enable commenting, set sign-in and feed URLs, and select the destination for future articles. Team category choices MUST be limited to categories where the acting member can create topics. New keys MUST be disclosed once, with the immediate predecessor accepted for new sessions for one hour.
- **FR-011** — Team members MUST be able to review and resolve flags, and hide, delete, close, pin or unlist as applicable, within discussions belonging to their assigned host. Ordinary staff rights continue to apply. Changes in team ownership MUST update delegated access without granting rights over unrelated discussions or removing independent moderation privileges.
- **FR-012** — The system MUST check configured RSS 2.0, Atom 1.0 and sitemap feeds with last-modified dates at the admin-configured interval, default 15 minutes and minimum 5. Each check MUST accept at most 5 MB and import at most 100 new matching entries. New matching articles get topics and changed articles update their opening posts using existing import behavior.
- **FR-013** — The host page MUST display the last feed check time, available HTTP status, entry count and up to the first 2,000 characters of safe diagnostic content, with clear failure status and private or secret content redacted or omitted.
- **FR-014** — Self-hosted admins MUST be able to approve private destinations for a host. Its team can then enable **Intranet host** and configure its feed within those approved destinations. Feed, article and image retrieval MUST stay within the authorized network scope on each request, including redirects. Public hosts retain ordinary public-destination controls.
- **FR-015** — The host page MUST show comments per article and distinct active commenters over the last 30 days. Host metrics MUST track comments, commenters, readers signed in and the share of signed-in readers who continued to the forum.
- **FR-016** — Admins and the assigned team MUST be able to export their host's commenters for a selected period, with one CSV row per commenter containing username, public display name, public avatar, `comments_count` and `last_commented_at`. Delegated views, reports and downloads MUST exclude member email, IP addresses and other private account fields.
- **FR-017** — The staff action log MUST identify the actor and host for team changes, key rotation, settings changes and CSV downloads. Settings entries MUST identify changed fields without disclosing keys. Delegated moderation MUST be attributed in the staff action log and review history.
- **FR-018** — Beta targets the four design partners on 15 February 2027, including Northwind's self-hosted deployment, with weekly partner calls. GA targets Discourse 3.7 on 29 March 2027 and MUST include an admin notice about host teams on sites with existing embeddable hosts.
- **FR-019** — Publisher documentation MUST include reader sign-in examples for Node, PHP and Python and describe credential expiry, rotation and sign-in behavior with third-party cookies blocked.

### Key Entities *(include if feature involves data)*

- **Embeddable host** — Article URL scope, destination category, optional team, commenting and sign-in settings, signing credentials, feed settings and last check.
- **Host team** — A forum group delegated management and moderation for its assigned hosts.
- **Reader link and embed session** — A durable association between a host reader ID and a forum account, and temporary access confined to that host's embed.
- **Embedded article discussion** — A host article and its forum topic, category, comments and moderation history.
- **Host participation report** — Per-article counts, per-host readership and continuation metrics, and period-scoped commenter activity.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least 8% of eligible signed-in readers who load a commenting-enabled embed on partner sites post a comment, measured as distinct commenters divided by distinct eligible readers over the beta reporting period. The PRD's 3.1% click-to-post baseline covers a different cohort.
- **SC-002** — Embedding support ticket volume falls at least 50% in the first full quarter after GA versus the last full quarter before beta.
- **SC-003** — The comment page renders in under 300 ms at p95 at the partner peak of 40,000 article views per minute. Public anonymous traffic at that peak causes at most one full render per minute per unchanged article in steady state.
- **SC-004** — Each beta partner completes an end-to-end reader sign-in, comment and forum continuation test with third-party cookies blocked, using one account without a second sign-up or storage prompt.
- **SC-005** — Each beta partner's designated editor can configure and rotate a key, enable commenting, set a feed, select an eligible category, resolve a flag and export a commenter list without routine admin intervention after host setup and any required intranet approval.
- **SC-006** — Every restricted-access and cross-host scenario in this spec passes, with zero unauthorized comment disclosures or writes and zero private member email or IP fields in delegated views or exports.
- **SC-007** — With the default interval, a reachable, eligible new entry within the per-check limit is picked up at the next scheduled check, within 15 minutes of publication to the feed, without a reader visit.

## Assumptions

- **Key rotation** — Previously established embed sessions can run to their original expiry. After the one-hour grace period, old credentials cannot establish new sessions. Account eligibility and topic access continue to apply.
- **Moderation notices** — Reader-facing notices attribute decisions to “the moderators.” Staff records retain the acting member.
- **Feed pagination** — V1 processes the configured feed document. Pagination and historical backfill are deferred. For entries without a usable change date, a detectable change to the entry can trigger refresh.
- **WordPress** — Core ships the PHP example. Package the optional checkbox in the existing WP Discourse plugin in coordination with its maintainers as a companion release. Plugin implementation is outside this repository and does not gate Core.
- **Identity trust** — Admins delegate key management only to groups they trust to assert verified subscriber identities. Accounts with staff or administrative privileges require prior linking through a verified forum sign-in before a host-issued credential can identify them. Existing account protections still apply. Missing names fall back to a username suggestion derived from the verified email, without disclosing the email to the host team. Invalid or unavailable avatars use normal profile fallbacks.
- **Read and reply rules** — Read access takes precedence over the reply exception. Use of the host reply exception does not authorize new forum topics. Existing category access and subscriber group synchronization remain the publisher's responsibility.
- **Host ownership** — The host associated with an imported article defines delegated moderation and report scope. A destination change applies to future imports, while existing articles remain with their current topics and retain host delegation. Ordinary category moderation alone would grant broader access than this scope allows.
- **Intranet access** — Northwind's flow assumes the forum operator has approved the required private feed, article and image destinations. A team toggle by itself does not authorize private-network access.
- **Reporting privacy** — The public-fields export takes precedence over parity with the admin export and email-based CRM matching. Existing admins keep their separate admin export. Date ranges use site time and default to the last 30 days. Count-only restricted teasers disclose the visible reply count by product design.
- **Release scope** — V1 excludes reactions, likes, polls, uploads, nested replies, additional theming beyond the existing class option, and chat embeds. Forum-only interactions remain available in the full discussion.
