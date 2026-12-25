# Feature Specification: Embedded Conversations

**Feature Branch**: Detached checkout  
**Created**: 2026-12-23  
**Status**: Draft  
**Input**: Approved PRD v1.2, “Embedded Conversations”

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Comment where you read (Priority: P1)

Ana opens a Culture article while signed in to the newspaper. Under the replies she sees “Commenting as ana_k”, recognizes her forum avatar, and joins the discussion.

**Why this priority**: Leaving the article to find the topic again is the main barrier to posting.

**Independent Test**: With third-party cookies blocked, open a public article with commenting enabled and publish a reply under an existing linked identity.

**Acceptance Scenarios**:

1. **Given** Ana's host identity is linked to her forum account, **when** she submits a Markdown comment, **then** she sees it immediately in post order with her forum username, avatar and badges.
2. **Given** Ana chooses **Open full discussion**, **when** the topic opens in a new tab, **then** she is signed in as ana_k without a second login or cookie prompt.
3. **Given** a first-time reader with a verified email unknown to the forum, **when** they visit twice, **then** both visits use the same newly created account. A visitor without a reader identity can read public comments and use **Sign in to comment**.

### User Story 2 - Read a members-only conversation (Priority: P1)

A subscriber reads an investigation and its discussion under the same membership rules used on the forum.

**Why this priority**: A single disclosure would break the publisher's promise to subscribers.

**Independent Test**: Load the same restricted article successively as a member, a visitor and a signed-in nonmember.

**Acceptance Scenarios**:

1. **Given** a discussion with 40 visible replies, **when** an eligible subscriber opens it, **then** they can read the replies and comment. Each unauthorized reader sees only “40 comments — Members can join this conversation”.
2. **Given** a reader gains or loses membership, **when** they next load the article, **then** the new access takes effect even if another reader just viewed it.

### User Story 3 - Run a desk's host (Priority: P2)

An admin assigns the Culture desk group. The desk lead can then set up the host and move future articles to Arts & Culture.

**Why this priority**: One assignment lets each desk handle recurring publishing chores itself.

**Independent Test**: Give an ordinary forum member membership in one host team and exercise the controls on its host page.

**Acceptance Scenarios**:

1. **Given** the group owns two hosts, **when** a member opens **Embedding** in the user menu, **then** both hosts appear and the member can configure each. Removing the member withdraws both grants.
2. **Given** the desk changes the destination category, **when** the next article is imported, **then** it lands in the new category and earlier topics retain their category.

### User Story 4 - Moderate and report on a desk (Priority: P2)

A desk editor handles a flag, closes the discussion overnight, and reviews participation without help from forum staff.

**Why this priority**: Delegated moderation and reporting are conditions of publisher adoption.

**Independent Test**: Put articles from two hosts and an ordinary forum topic in one category, then sign in as an editor for just one host.

**Acceptance Scenarios**:

1. **Given** flags on all three topics, **when** the editor opens the review queue, **then** their host role grants access only to their article's flag. Hiding its comment and closing the topic appear in moderation history.
2. **Given** one reader commented twice within the selected period and once outside it, **when** the editor exports the list, **then** one row counts the two qualifying comments and shows the latest qualifying time. Contact and network details are absent.

### User Story 5 - Open discussions as articles appear (Priority: P2)

Northwind employees can comment on an intranet engineering post as soon as its discussion is imported, even if nobody has visited the article yet.

**Why this priority**: Both public publishers and the self-hosted partner need predictable publication and a way to diagnose missing articles.

**Independent Test**: Publish an entry in a configured internal feed, leave the article unvisited, and inspect its discussion and the host's feed status after the next check.

**Acceptance Scenarios**:

1. **Given** an authorized intranet host, **when** a new entry and its article image are available internally, **then** the next scheduled check imports the matching article with its image.
2. **Given** an imported entry changes, **when** the feed is checked again, **then** its existing opening post updates and replies remain attached. If a later check fails, the desk can see when and why.

### Edge Cases

- Expired, future-issued, overlong, malformed or wrong-host credentials confer visitor access only. Concurrent first visits produce one link and one account.
- A change in the email attached to a known host reader cannot silently switch their linked forum identity. A reader below the trust threshold can still read an authorized discussion.
- Closing a topic, removing read access or disabling commenting while a composer is open prevents submission. A mismatched article or host cannot receive the comment.
- Hosts sharing a category retain independent teams, feeds, flags and reports. Deleting or reassigning a host withdraws its delegated grants while preserving independent staff or group permissions.
- An invalid feed, oversize response, unavailable image or disallowed destination produces bounded diagnostics. Retrying an import cannot duplicate a topic or erase replies.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** A publisher can supply a reader token with the existing article URL and styling options. Accept a host-signed assertion only for its matching host, with a stable reader ID, host-verified email, issue time and expiry. Name and avatar are optional. Enforce the configured maximum lifetime.
- **FR-002** Remember each host and reader ID as a pair. On first use, match the verified email to an existing account subject to the identity assurance assumption below. Otherwise create an account with confirmed email, supplied name and an available suggested username. Retain the account's identity, badges and trust level across visits. Import the supplied avatar on creation and when it changes.
- **FR-003** Reader sign-in and commenting must work with third-party cookies blocked and without a storage prompt. Embed sign-in alone grants access only within the matching embed. An explicit **Open full discussion** action takes the linked reader to the same topic under their regular forum account and normal forum permissions.
- **FR-004** Visitors can read public comments. On a comment-enabled public article, **Sign in to comment** uses the host's configured sign-in page or its custom sign-in dialog when supplied.
- **FR-005** Show the identified reader a Markdown composer only on an eligible topic of their enabled host when they can read it and meet the configured trust threshold. Category topic/reply creation restrictions alone must not prevent embedded replies. Enforce account restrictions, closed-topic rules, trust-level length and rate limits, spam checks and watched-word policy.
- **FR-006** Bind submissions to the displayed article and host. On success refresh the ordered replies immediately for the author. Allow editing and deletion of one's own embedded comments within the same eligibility windows and ownership rules as the forum while host commenting is enabled.
- **FR-007** Evaluate current forum read access on every load and protected action. For unauthorized readers of restricted articles disclose only the visible reply count and membership teaser. A previously served page must never reveal another reader's identity, composer or protected content.
- **FR-008** Only admins create or delete hosts, assign or clear their single ordinary team group, and change site settings. One group can serve multiple hosts. Group owners manage membership through the usual group controls.
- **FR-009** Admins and current team members can use the host page at /embed-hosts/:id. Members find their assigned hosts through **Embedding**. They can toggle commenting, select a category where their team may create topics, configure sign-in and feed URLs, select **Intranet host**, inspect feed status, view reports and export commenters.
- **FR-010** Authorized managers can generate or rotate a host's sign-in key. Reveal each new key once. Accept the immediately preceding key for new sign-ins for one hour after rotation, subject to token expiry.
- **FR-011** Team members can hide or delete comments, close, pin or unlist their host's article topics and resolve flags on those comments in the review queue. Restrict each grant to articles owned by that host, including when a team, host or destination category changes. Staff retain ordinary moderation powers.
- **FR-012** Check configured RSS 2.0, Atom 1.0 and sitemap feeds (with lastmod) at the site interval. Accept feeds up to 5 MB and process at most 100 new entries per check. Import only links matching that host's existing article URL rules. New entries create topics before first view, changed entries update the first post, and unchanged entries create no work visible to readers.
- **FR-013** Show each host's latest feed check time, HTTP status when available, entry count and a safe excerpt of up to the first 2,000 characters. Indicate a connection or parsing failure even when there is no status or count. Omit private data and credentials from diagnostics.
- **FR-014** On approved intranet destinations, enabling **Intranet host** permits private feed, article and image retrieval. Limit all retrievals, including redirects, to authorized destinations and retain transport verification. Public hosts get ordinary public-network checks.
- **FR-015** Show comments per article and distinct active commenters for the past 30 days. The host dashboard also shows comment totals, distinct commenters, signed-in readers and the percentage of signed-in readers who continued to the forum for that period.
- **FR-016** Provide a period-selectable CSV with one row per distinct forum reader who commented on that host during the period. Include public username, display name, avatar, comments_count and last_commented_at. Scope every field and aggregate to the host and period where applicable. Exclude emails, IP addresses and other private account fields from every team-facing surface.
- **FR-017** Record team changes, key generation/rotation, changed host settings (field names), and commenter-list downloads in the staff action log with actor, time and host. Record team moderation in the staff log and review history. Never record secret values.
- **FR-018** Ship in core under the admin Embedding area. Default embed_conversations_enabled to off, embed_reader_token_max_age_hours to 24 (maximum 168), embed_feed_poll_minutes to 15 (minimum 5) and embed_comment_box_min_trust_level to 0. Existing hosts retain their read-only experience until assigned a team and explicitly enabled. Turning the site feature off restores the existing embed experience.
- **FR-019** Supply publisher sign-in examples for Node, PHP and Python and support a WordPress “Sign readers in to comments” option through the integration described below. At general availability show admins of sites with embeddable hosts a notice pointing to team assignment.

### Key Entities *(include if feature involves data)*

- **Embeddable host** — owns matched article URLs, their topic associations, destination category, sign-in settings, feed status and optional team.
- **Host team** — ordinary forum group whose current members manage assigned hosts. Host membership and category readership are independent.
- **Reader link** — stable association between a host's reader ID and one forum member. A time-limited embed session represents that reader on that host.
- **Article conversation** — forum topic associated with a host article. Its ordered comments have forum authors, visibility, moderation state and posting times.
- **Participation report** — host- and period-scoped totals and public commenter records. Audit events identify who exported a report or exercised a management grant.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At least 8% of unique signed-in readers viewing a comment-enabled article on partner sites post a comment during the beta measurement period. Report the historical 3.1% click-through-to-post baseline separately because its denominator differs.
- **SC-002** Embedding support ticket volume falls by at least 50% in the first two full quarters after GA versus the two quarters preceding beta.
- **SC-003** At 40,000 views per minute on a front-page article, p95 comment-page render time stays below 300 ms. Repeated anonymous views of the same public article require at most one shared page render per minute.
- **SC-004** In partner acceptance trials, readers with linked accounts can post and continue as the same forum member in all tested third-party-cookie-blocked browsers, with zero additional sign-ups or storage prompts.
- **SC-005** After assignment, each of the four partner teams can configure its host, diagnose a feed check, moderate a flag and download its scoped report without an admin performing those tasks. The shared-category and restricted-article trials expose zero unauthorized comments or private commenter fields.
- **SC-006** With a healthy feed at the default interval and within the per-check limit, a newly published Northwind article has a discussion within 15 minutes without an employee visiting first.

## Assumptions

- Host-verified email matching assumes forum-approved authority to assert that identity. Where a host lacks that authority, require forum-controlled proof of account ownership before linking an existing account. Preserve the one-step experience for established links and approved identities. Host team membership alone cannot establish this trust.
- Existing embed sessions survive routine key rotation until their original expiry. New sign-ins with the retired key stop at the end of the one-hour overlap. Account and topic access restrictions continue to apply throughout.
- Readers see “the moderators” on moderation notices. Staff can identify the actual moderator in the audit history. Delegation follows article ownership even when unrelated topics share a category.
- The publisher privacy commitment governs the requested admin-style export. The public columns in FR-016 are exhaustive. A desk can match a public username it already knows in its CRM.
- A self-hosted operator approves the intranet destinations once during installation or host onboarding. A desk can then activate its internal feed without tickets. This scopes Northwind's private access to its publishing systems.
- First-run import covers the supplied feed document only. Following pagination to backfill older articles is deferred. For a feed with more than 100 new entries, continue remaining eligible entries on later checks.
- Use the existing WP Discourse plugin for the checkbox and PHP example. Its release is a companion dependency outside this core checkout. Publishers supply verified identities and maintain subscriber groups through existing membership management.
- Measure beta conversion across the four design partners from 15 February 2027 to the planned GA on 29 March 2027 (Discourse 3.7). Review results weekly with Meridian Press, Northwind Robotics, Fieldnote Learning and Larkspur Studios. Count each reader once per host for participation rates.
- V1 keeps flat post order and existing class-based styling. Reactions, likes, polls, uploads, nested replies, additional per-host themes and chat embeds are outside scope.
