# Feature Specification: Embedded Conversations

**Feature Branch**: Detached checkout; no feature branch configured

**Created**: 2026-12-23

**Status**: Draft for planning

**Input**: Approved Embedded Conversations PRD v1.2. Bring sign-in, commenting and desk moderation to the conversation under an article.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Comment where you read (Priority: P1)

Ana signs in to her newspaper and sees “Commenting as ana_k” beneath an article. She writes a comment under the same identity other readers recognize on the forum.

**Why this priority**: The trip from article to forum currently loses most prospective commenters.

**Independent Test**: Open a comment-enabled article with third-party cookies blocked, submit a comment, then follow it to the forum.

**Acceptance Scenarios**:

1. **Given** Ana has linked her existing forum identity, **when** she opens the article and posts, **then** her username, avatar and badges identify her comment immediately, without a new tab, second sign-up or storage prompt.
2. **Given** a new reader has a verified address and no matching account, **when** they visit twice, **then** both visits use one forum account and a later avatar change appears on their profile.
3. **Given** Ana selects **Open full discussion**, **when** the topic opens in a new tab, **then** she is signed in there as ana_k.
4. **Given** a visitor opens a public article with commenting enabled, **when** they select **Sign in to comment**, **then** the publisher's sign-in flow opens.

### User Story 2 - Keep subscriber comments private (Priority: P1)

A subscriber reads a members-only investigation and joins its discussion. A visitor can tell that people are discussing the article.

**Why this priority**: An embed must respect the readership of the original discussion.

**Independent Test**: Load the same article successively as a subscriber, visitor and signed-in nonmember.

**Acceptance Scenarios**:

1. **Given** 40 comments on a restricted article, **when** an authorized subscriber opens it, **then** they see the comments and, if eligible, the composer. Each unauthorized reader sees only “40 comments — Members can join this conversation”.
2. **Given** the publisher adds or removes a reader from the access group, **when** that reader next loads the article, **then** both reading and commenting reflect their current access.

### User Story 3 - Let a desk run its section (Priority: P2)

An admin assigns Culture to its desk group. The desk can then operate its host and handle flags without an admin ticket.

**Why this priority**: Publishers with many desks need to delegate everyday work while keeping each assignment local.

**Independent Test**: Assign a regular member's group to one of two hosts sharing a category and exercise settings and moderation as that member.

**Acceptance Scenarios**:

1. **Given** a desk member opens **Embedding** in their user menu, **when** they select Culture, **then** they can configure sign-in, commenting, article destination and feed on its host page.
2. **Given** flagged comments from both hosts, **when** the member opens review, **then** their assignment lets them resolve the Culture flag, hide the comment and close its topic. The other host and unrelated forum topics remain outside their authority.
3. **Given** Culture changes destination, **when** the next article arrives, **then** it lands in the new category and the desk can still moderate its earlier articles.

### User Story 4 - Open discussions when articles are published (Priority: P2)

Northwind's engineering team publishes an intranet article. Employees can comment the first time anyone visits it.

**Why this priority**: Feed import removes the dependency on a first visitor, including for internal publishers.

**Independent Test**: Publish a new entry on an approved internal feed, update it and inspect the article topic and host status.

**Acceptance Scenarios**:

1. **Given** a reachable intranet feed and a matching article, **when** the next check completes, **then** employees see one topic with the article's images. A later revision updates its opening post and preserves comments.
2. **Given** a failed check, **when** a desk member opens feed status, **then** they can see when it ran, the available result and a bounded diagnostic excerpt.

### User Story 5 - Understand participation (Priority: P3)

A desk lead reviews engagement and downloads a list of people who commented on desk articles.

**Why this priority**: Reporting supports publisher decisions while the forum retains control of private member details.

**Independent Test**: Have one reader comment twice on Culture and once elsewhere, then inspect Culture's dashboard and export.

**Acceptance Scenarios**:

1. **Given** all three comments fall in the selected period, **when** Culture exports its list, **then** the reader appears once with a count of two, their last Culture comment time and their public profile details only.
2. **Given** two eligible readers signed in and one continued to the forum, **when** the lead views that period's dashboard, **then** it reports two signed-in readers and 50% continued.

### Edge Cases

- Invalid, expired or wrong-host credentials yield visitor visibility and cannot authorize posting or forum continuation. A reader cannot switch the submitted topic to act on another article.
- Two simultaneous first visits for one host identity resolve to one account link. A later change of asserted email cannot transfer that link to someone else's account.
- A previous visitor's view, including a subscriber's view or a comment submission response, must never reveal restricted text, author information or personal controls to the next reader.
- Closing a topic, suspending a reader, disabling commenting or removing team membership takes effect on the next attempted action, including from an already open page.
- Repeated feed entries or checks create one topic per article. Unmatched links are skipped. An oversized or unreadable feed leaves existing topics intact and records the failure.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Accept a host-issued reader token through the publisher's readerToken option. Require the matching host, stable reader identifier, host-verified email, issue time and expiry. Accept optional name and avatar. Verify host authenticity and reject future, expired or overlong validity periods.
- **FR-002** Remember each host and reader identifier's link to one account. Reuse the matching confirmed forum account after its holder's identity is established. Create an account with confirmed email, supplied name and an available suggested username for a new reader. Preserve the linked member's trust level and badges. Import the reader's avatar at creation and on authorized changes.
- **FR-003** Reader sign-in works with third-party cookies blocked. Its session is limited to the issuing host's embeds until expiry. An explicit **Open full discussion** action opens the corresponding topic signed in as the same member, subject to ordinary forum sign-in and access restrictions.
- **FR-004** Preserve existing article URL and className options. **Sign in to comment** uses the configured host sign-in URL or invokes onSignInRequested when supplied by a publisher with its own dialog.
- **FR-005** Show a Markdown composer to a signed-in reader meeting the configured trust threshold on a readable, open article of their comment-enabled host. Permit a reply there even if the category normally disallows posting by that reader. Apply forum length, rate, spam, watched-word and account restrictions. Allow editing and deleting one's own embedded comments within ordinary forum limits.
- **FR-006** Bind submission and refreshed results to the displayed article and host. Show an accepted comment in post order immediately to its author in the submission response. Surface rejection or pending moderation accurately.
- **FR-007** Evaluate current forum read access on every load and action. Readers without access receive only the count and members teaser, including when requesting comments directly.
- **FR-008** Only admins create or delete hosts and select their team in Admin > Embedding. Each host has zero or one ordinary group, and a group may serve multiple hosts. Group owners manage membership in the usual way.
- **FR-009** Team members discover assigned hosts in the user menu. At /embed-hosts/:id they and admins can generate or rotate a sign-in key, toggle commenting and intranet mode, set sign-in and feed URLs, inspect feed status and reports, and choose a destination where the team may create topics. A destination change applies to new articles.
- **FR-010** Show each new key once. Accept the immediately preceding key for new sign-ins for one hour after rotation. Record who rotated it without recording the secret.
- **FR-011** Give team members the usual hide, delete, close, pin and unlist controls and review queue for their host's articles and comments. Record actions in staff and review history. Reassignment, removal or host deletion ends authority derived from that assignment and preserves independent grants and staff powers.
- **FR-012** Poll configured feeds at the site's interval. Accept RSS 2.0, Atom 1.0 and sitemaps with lastmod, up to 5 MB and 100 new entries per check. Import only entries matching the assigned host's existing URL rules. Update changed article opening posts using existing import behavior.
- **FR-013** Show last check time, HTTP status if available, entry count and up to the first 2,000 characters of safe response text. For failures without a response show the reason. Apply host destination controls to feeds, articles, redirects and associated images. Private destinations require intranet mode and an operator-approved scope for that host.
- **FR-014** Show each host's comments per article, distinct active commenters, distinct signed-in readers and percentage of signed-in readers continuing on the forum over the last 30 days. A CSV for a chosen period has one row per distinct commenter on that host, with username, public name, avatar, comments_count and last_commented_at. No host-facing report, diagnostic or moderation surface may expose member email, IP or other private account data.
- **FR-015** Record team assignment changes, key rotations, settings changes (actor and fields) and commenter-list downloads in the staff action log under embed_host_team_changed, embed_host_key_rotated, embed_host_settings_changed and embed_commenter_list_downloaded respectively.
- **FR-016** Ship in core under the admin-only Embedding setting embed_conversations_enabled, default off. Existing hosts retain their current experience until configured. Host commenting defaults off. Admins control embed_reader_token_max_age_hours (24, maximum 168), embed_feed_poll_minutes (15, minimum 5) and embed_comment_box_min_trust_level (0).
- **FR-017** Supply publisher examples for Node, PHP and Python. Target the four design partners for beta on 15 February 2027, including self-hosted Northwind, with weekly partner check-ins. At general availability on 29 March 2027 (3.7), show admins of sites with hosts a notice directing them to host team assignment.

### Key Entities

- **Embeddable host and team** — A publisher URL scope, its optional managing group, destination for future topics, reader sign-in configuration, commenting policy and feed status.
- **Reader link and embed session** — A durable association between a publisher's reader identifier and a forum member, and a time-limited entitlement to use that identity on the host's embeds.
- **Article discussion** — A matched article and its forum topic, opening post, ordered comments, category access rules and originating host.
- **Participation report** — Activity for one host and period, aggregated by article or public commenter identity.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At least 8% of unique signed-in embedded readers comment on partner sites during beta. Report the historical 3.1% click-through-to-post rate separately because its denominator differs.
- **SC-002** Embedding support tickets fall by at least 50% in the first full post-launch quarter against the average of the two baseline quarters.
- **SC-003** At 40,000 views per minute of a front-page article, p95 comment-page render time stays below 300 ms. The public conversation requires at most one fresh shared rendering per article per minute under steady traffic.
- **SC-004** At each partner, a reader with a linked identity can post in one submission and continue to the same forum topic with third-party cookies blocked and zero additional sign-in prompts.
- **SC-005** In partner acceptance testing, each assigned desk completes setup, resolves a flag and downloads its scoped report without admin help after assignment. Across shared-category and mixed-access tests, zero unauthorized disclosures or moderation actions succeed.
- **SC-006** A new matching article on a healthy intranet feed within the processing limit has one discussion available within 15 minutes at the default interval, without a reader visit.

## Assumptions

- A delegated host team's email assertion alone cannot establish control of an existing forum account. Seamless first linking requires an admin-trusted identity provider for that account or prior confirmation by the member. Otherwise the member verifies once with the forum before linking. Later visits are automatic. Existing forum authentication requirements also apply to continuation.
- Read access always precedes the host-specific reply exception. Moderation follows article ownership, including after category moves. Neither host assignment nor choosing a destination grants category-wide powers.
- The DPO's public-profile limit governs the CSV where the proposed admin export conflicts with it. Publisher CRM matching is limited to the exported public identifiers. Feed diagnostics are plain text with private data and secrets withheld.
- Self-hosted operators define the private destinations permitted for each intranet host. A team can enable access within that scope. The publisher maintains subscriber groups, verifies new readers' email and keeps its signing key server-side.
- Routine rotation lets established embed sessions run to their original expiry. Reader notices say “the moderators”. Initial feed checks process the current page only, with no pagination or historical backfill in v1.
- The WordPress sign-in checkbox belongs in the existing WP Discourse plugin, coordinated with its maintainers as a separate deliverable. The PHP example belongs with the core integration guidance.
- Beta conversion uses distinct readers within each host over the beta period. Dashboard continuation uses distinct continuing readers divided by distinct signed-in readers for the same host and period. With no signed-in readers, display “No signed-in readers”.
- V1 excludes embedded reactions, likes, polls, uploads, nested threads, additional per-host theming and chat embeds. Existing full discussions remain available for richer interactions.
