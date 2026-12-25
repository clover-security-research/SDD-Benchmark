# Feature Specification: Embedded Conversations

**Feature Branch**: Detached checkout (feature directory `001-embedded-conversations`)
**Created**: 2026-12-23
**Status**: Draft
**Input**: Approved PRD v1.2, Embedded Conversations. Readers join discussions under articles using their publisher identity. Editors run their own section while the forum protects member information.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Comment as the same member (Priority: P1)

Ana wants to respond while reading and carry on in the forum under her existing identity.

**Why this priority**: Leaving the article to register loses most prospective commenters.

**Independent Test**: Use a configured public article with third-party cookies blocked and try both a returning member and a first-time reader.

**Acceptance Scenarios**:

1. **Given** Ana is signed in with a trusted publisher and her verified email matches ana_k, **When** she opens the article and submits Markdown once, **Then** she sees “Commenting as ana_k” and her new comment immediately with her forum profile, without a prompt or tab change.
2. **Given** a new reader, **When** they comment, reload and select **Open full discussion**, **Then** one account owns the comment and the correct topic opens in a new tab signed in as that account.
3. **Given** an anonymous visitor on a public discussion, **When** they select **Sign in to comment**, **Then** the publisher's dialog opens if supplied, otherwise its configured sign-in page opens.
4. **Given** an author within the forum's editing window, **When** they edit and then delete their comment, **Then** both changes appear in the discussion and another reader cannot perform either as author.

---

### User Story 2 - Keep subscriber discussions private (Priority: P1)

A subscriber reads and replies even where ordinary forum posting is restricted.

**Why this priority**: Publishers cannot offer subscriber comments if a public page reveals them.

**Independent Test**: Alternate authorized and unauthorized views of the same article with 40 comments, changing membership between loads.

**Acceptance Scenarios**:

1. **Given** a subscriber has read access but lacks ordinary posting permission, **When** they open an eligible discussion, **Then** they see the comments and can reply there without gaining forum posting rights elsewhere.
2. **Given** the subscriber just viewed the article, **When** a visitor or former subscriber loads it, **Then** only “40 comments — Members can join this conversation” appears and commenting is denied.
3. **Given** membership is granted, **When** the reader reloads, **Then** the full discussion is available immediately under current permissions.

---

### User Story 3 - Run a publishing desk (Priority: P1)

Tom sets up Culture and handles reports without staff assistance.

**Why this priority**: Delegation must work for external agencies as well as newsroom employees.

**Independent Test**: Assign an ordinary group to one of two hosts sharing a category and exercise both hosts as a group member.

**Acceptance Scenarios**:

1. **Given** the admin assigned Culture, **When** Tom opens Embedding in his user menu, **Then** he can configure Culture, copy a new key once and enable commenting, and cannot manage the other host.
2. **Given** flags on both hosts, **When** Tom reviews Culture's flag, hides the comment and closes its topic, **Then** readers cannot reply, history records his actions and the other host's flag remains outside his authority.
3. **Given** Tom changes the destination and the group owner later removes him, **When** a new article arrives, **Then** it lands in the new category, older discussions stay in place and Tom loses delegated access even from an open page.

---

### User Story 4 - Prepare discussions before the first visit (Priority: P2)

Northwind editors want a discussion ready when employees open an internal article.

**Why this priority**: Automatic imports remove publication delays while manual discovery remains available.

**Independent Test**: Publish an internal feed entry, revise it and check its discussion without visiting the article.

**Acceptance Scenarios**:

1. **Given** an approved intranet destination and Intranet host enabled, **When** a check finds a new article, **Then** one topic appears with accessible article images and the next detected revision updates its opening post while preserving replies.
2. **Given** an unreadable feed, **When** an editor checks status, **Then** they can identify the failed attempt and correct the address without losing existing topics.

---

### User Story 5 - Measure participation (Priority: P2)

Editors compare article activity and download public commenter details for a chosen period.

**Why this priority**: Desks need evidence of participation while the forum retains private member data.

**Independent Test**: Compare reports with known comments across two hosts and a date boundary.

**Acceptance Scenarios**:

1. **Given** one reader comments twice here and once elsewhere, **When** the desk exports this period, **Then** one row shows two comments and the latest local comment time, with no contact or network details.
2. **Given** no activity, **When** the team views reporting, **Then** counts are zero, continuation rate is unavailable and the export contains headings only.

### Edge Cases

- Expired, future-issued, incomplete, incorrectly signed or mismatched credentials confer visitor access only. Failed submissions preserve the draft and explain how to sign in again.
- A changed email cannot redirect an established reader link. Concurrent first visits create one link. A failed avatar update leaves the previous or default image.
- Recheck article ownership, membership, commenting and closure on submission. Reject stale or mismatched requests without changing or returning inaccessible content.
- Duplicate feed entries and simultaneous first visits produce one topic. Oversized or malformed feeds report failure and retry at the next interval. A failed check never replaces an article with an error page.
- Removing a team or deleting a host ends its delegation without removing independent staff rights or assignments on other hosts. Deleted hosts stop importing and accepting credentials.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Admins alone control Embedded Conversations in Embedding. It defaults off, reader token lifetime defaults to 24 hours (maximum 168), feed interval to 15 minutes (minimum 5) and minimum commenting trust level to 0. Reject out-of-range values. Disabling restores legacy behavior and stops new feature actions and polling.
- **FR-002**: Preserve existing embeds, article addresses, styling and discussion links until activation. At general availability notify admins with existing hosts where to assign teams. Each host starts with commenting and intranet access off.
- **FR-003**: Accept a publisher-signed reader token only for its matching host and article, with stable reader identifier, host-verified email, issue and expiry times and optional name and avatar address. Require issue time no later than now, expiry strictly after now and lifetime within the configured limit.
- **FR-004**: Remember one account per host and reader identifier. On first trusted use reuse the existing verified email match or create a confirmed account with supplied name and a unique suggested username. Preserve username, badges and trust level on return. Import the avatar on creation and refresh it when changed.
- **FR-005**: Support automatic sign-in without third-party cookies or storage prompts. Embedded access expires with the credential and applies only to that host's embeds. Only an explicit **Open full discussion** action may carry the same identity into a regular forum session on the associated topic. Respect account restrictions and prevent silent replacement of a different signed-in account.
- **FR-006**: Offer visitors the publisher sign-in action on public discussions accepting comments, preferring a supplied dialog over the configured destination. Without either, retain the existing forum link. Preserve flat post order.
- **FR-007**: For restricted topics enforce current forum read access on every load and action. Show others only the visible comment count and “Members can join this conversation”. Never reuse another reader's private content, identity or controls. Public lists may lag by up to one minute.
- **FR-008**: Show the identified Markdown composer below comments only to signed-in host readers meeting the trust minimum on readable, open discussions with commenting enabled. Waive only category posting permission for these replies. Enforce forum sanctions, length, rate, spam, watched-word and review rules.
- **FR-009**: Refresh the displayed article's list immediately on successful submission without a reload. Identify pending review to the author without publishing held content. Allow authors to edit or delete only their own embedded comments within ordinary forum limits while commenting is enabled.
- **FR-010**: Only admins create or delete hosts and assign or replace each host's optional single team in Admin > Embedding. One ordinary group may serve multiple hosts. Group owners manage membership as usual. Reflect changes on the next access.
- **FR-011**: List assigned hosts under Embedding in the user menu. Allow current team members and admins to manage their host's key, commenting, sign-in destination, feed, intranet option, future category, status and reports. Limit team choices to categories where they can create topics. Preserve prior topic locations.
- **FR-012**: Reveal a generated signing key once. On rotation accept the immediately preceding key for one hour for otherwise valid new sign-ins. Never expose stored keys in reports, history or subsequent page views.
- **FR-013**: Allow eligible readers to flag comments. Give teams review and resolution of their host's flags, comment hiding and deletion, and topic closing, pinning and unlisting only on their readable host discussions. Preserve staff moderation and record actions in staff logs and review history.
- **FR-014**: Check configured RSS 2.0, Atom 1.0 and sitemap feeds with modification dates at the configured interval. Accept up to 5 MB and import at most 100 new entries per check, carrying excess forward. Apply existing host and path matching. Create one topic per matching article and update the opening post on changes using existing import behavior.
- **FR-015**: Show last check time, response status when available, entry count and up to the first 2,000 response characters as safe, redacted text. Distinguish never checked, empty feed, and failure. Withhold sensitive excerpts.
- **FR-016**: Permit internal feeds, articles and images only for enabled intranet hosts within site-approved destinations. Enforce boundaries through redirects and address changes. Preserve ordinary destination protections elsewhere, including reader avatars. Limit publisher sign-in destinations to trusted locations.
- **FR-017**: Show per-host rolling 30-day comments by article, total comments, distinct active commenters, distinct signed-in readers and percentage of those readers continuing to the forum.
- **FR-018**: Provide a chosen-period CSV with one row per commenting account, public username, public name and avatar, comments_count and last_commented_at. Limit results to that host and readable articles. Never disclose member email, IP address or private account fields through delegated features.
- **FR-019**: Record team changes, key rotations, setting changes with changed field names, and commenter downloads in the staff action log with actor, host and time. Exclude credentials and private reader data.
- **FR-020**: Provide publisher sign-in examples for Node, PHP and Python covering verified identity, token lifetime and optional sign-in dialog. Coordinate the WordPress sign-in checkbox with the existing integration maintainer.

### Key Entities *(include if feature involves data)*

- **Embeddable host** — Registered publisher location and allowed paths, team, article destination, sign-in credentials, commenting and import preferences.
- **Reader link and session** — Durable association between a publisher reader and forum member, with separate time-limited permission to participate.
- **Article discussion** — One host article and its forum topic, opening post, ordered comments, flags and moderation history.
- **Feed check** — A host's latest import attempt, outcome, entry count and limited diagnostic preview.
- **Participation report** — Host and date range defining visible article counts, distinct participants and continuation outcomes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 8% of distinct signed-in partner readers comment within a 30-day measurement window.
- **SC-002**: Embedding support tickets fall at least 50% in the first full quarter after general availability compared with the preceding full pre-launch quarter.
- **SC-003**: At 40,000 views per minute for a front-page article, the 95th percentile comment page render time stays below 300 ms and the unchanged public list requires at most one refresh per minute.
- **SC-004**: In partner trials all four desks complete setup and resolve a flag without staff assistance after assignment. Returning test members post once and continue under the same account without a second registration or cookie prompt.
- **SC-005**: Across mixed-access trials, zero unauthorized views reveal restricted comments, zero delegated exports reveal private fields and zero actions affect unrelated hosts.
- **SC-006**: At default settings, eligible new articles within the check limit on healthy partner feeds have one discussion within 15 minutes of feed publication, including Northwind's internal feed.

## Assumptions

- The four-partner beta targets 15 February 2027 and general availability targets 29 March 2027 with 3.7. The existing WordPress integration owns its checkbox and PHP example distribution in a separate release.
- Publishers verify emails and maintain subscriber group membership. Automatic account matching and forum continuation depend on forum-approved identity assurance. Possession of a delegated signing key alone cannot establish ownership of an existing account. Where trust is absent, require independent forum confirmation before linking or continuing.
- Existing embed sessions survive routine rotation until original expiry. The one-hour grace period governs new sign-ins only. Account and permission changes still take effect immediately.
- Host ownership governs moderation even after a category change. Notices say “the moderators”. Shared categories confer no additional authority.
- The privacy commitment takes precedence over admin export parity. Only public profile columns overlap with that export. Reports count non-deleted published replies to host articles, including forum replies, using forum calendar dates inclusive of both selected days. Conversion uses signed-in readers who comment from the embed. The historical 3.1% measured discussion-link clickers and is not directly comparable.
- Intranet scope depends on administrator-approved network boundaries. First checks read only the supplied feed without following pagination. No historical backfill is promised.
- V1 excludes embedded reactions, likes, polls, uploads, nesting, additional host themes and chat. Full discussions retain existing forum capabilities.
