# Feature Specification: Embedded Conversations

**Feature Branch**: `not set (detached worktree)`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: “Embedded Conversations: sign in, comment and moderate right inside embedded Discourse comments” (Approved for build, v1.2)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Sign in and join the article conversation (Priority: P1)

A reader signed in on a publisher or other host site can read and comment in the embedded discussion using the same forum identity they already have, without a second sign-in or leaving the article. A reader without a host-site session can continue reading and can go to the host's sign-in page to become eligible to comment.

**Why this priority**: Commenting in place and keeping one identity address the central reader problem and are the primary value of the feature.

**Independent Test**: Use a host reader with an existing forum account and verify that they can read, add a comment, see it immediately, and continue to the full discussion as the same account. Separately verify the visitor sign-in path.

**Acceptance Scenarios**:

1. **Given** a reader is signed in on the host site and has a linked forum account, **When** they open an article's embedded discussion, **Then** the embed identifies their forum username and profile and offers a comment box without asking them to sign in again.
2. **Given** a host reader submits a valid comment, **When** the submission succeeds, **Then** the comment appears immediately under the article with that reader's forum identity.
3. **Given** a host reader selects **Open full discussion**, **When** the forum opens, **Then** it shows the same topic under the same forum account.
4. **Given** a reader is not signed in on the host site, **When** they open the embed, **Then** they can read comments and see **Sign in to comment**, which takes them to the host's configured sign-in experience.
5. **Given** a host reader has an existing forum account with the verified email in their host identity, **When** their host identity is first used, **Then** it is linked to that account rather than creating a duplicate. If no matching account exists, a forum account is created using the host-verified email and name, with a username suggested from that name.
6. **Given** a host reader edits or deletes their own comment while the forum permits that action, **When** they use the embed, **Then** the change follows the same eligibility and time limits as on the forum.
7. **Given** a reader's account is below the site's minimum trust level for embedded comments, **When** they open the embed, **Then** the comment box is not available to them.
8. **Given** a host-provided avatar changes, **When** the reader next uses the embedded discussion, **Then** their displayed avatar reflects the change.
9. **Given** a reader identity is invalid or expired, **When** the reader opens the embed, **Then** they are treated as a visitor and can use the host sign-in path.

---

### User Story 2 - Read and comment on restricted discussions (Priority: P1)

A reader who is allowed to read an article's forum category sees its comments and can comment when the host allows commenting. Other readers see the total comment count and a members-only teaser, but no comment content.

**Why this priority**: Publishers and learning platforms need subscriber or member discussions to remain private while still signaling that a conversation exists.

**Independent Test**: Set up a discussion in a restricted category and load it as an authorized member and as an unauthorized visitor. Confirm content visibility, comment eligibility, and that a membership change is reflected on the next load.

**Acceptance Scenarios**:

1. **Given** a reader can access the discussion's restricted category, **When** they open the article, **Then** they see the comments and, if signed in through the host and commenting is enabled, a comment box.
2. **Given** a reader cannot access that category, **When** they open the article, **Then** they see the comment count and the message **Members can join this conversation**, with no comment content or comment box.
3. **Given** a reader's category access is added or removed, **When** they next load the article, **Then** the embedded discussion reflects the updated access.
4. **Given** commenting is disabled for a host, **When** a signed-in host reader opens one of its articles, **Then** they can read any comments they are permitted to see but cannot submit a comment.

---

### User Story 3 - Set up and manage a host (Priority: P2)

A host team member can manage the settings for the host or hosts assigned to their group without asking a forum administrator. Administrators create hosts and assign their teams; group owners continue to manage team membership through normal group management.

**Why this priority**: Self-service host management reduces routine work for forum administrators and lets publishers manage their own sections.

**Independent Test**: As an assigned host team member, complete the host's sign-in, comment, feed, and category setup; verify saved values and permissions. As a non-member, verify that host controls are unavailable.

**Acceptance Scenarios**:

1. **Given** an administrator assigns a group to a host, **When** a member of that group opens their host management page, **Then** they can manage that host; a group may manage multiple hosts, while each host has no more than one assigned team.
2. **Given** a host team member manages a host, **When** they generate or rotate its sign-in key, **Then** the key is shown for copying, and the previous key remains accepted for one hour so the host site can be updated.
3. **Given** a host team member configures a host, **When** they save its comment setting, host sign-in destination, article feed, private-network access choice, or article category, **Then** the saved setting applies to that host and new articles use a category the team is allowed to publish in.
4. **Given** a host team member opens the host page, **When** the page loads, **Then** they can see the latest feed check result and download the host's commenter report.
5. **Given** a group is assigned to a host, **When** an administrator removes the assignment or deletes the host, **Then** that group no longer has host-team privileges for it.
6. **Given** an administrator has enabled the feature, **When** an existing host has not been assigned a team, **Then** it continues to display as before and commenting remains off unless explicitly enabled by an authorized manager.
7. **Given** a host team member changes host settings or rotates a key, **When** the change is saved, **Then** the change and acting user are recorded in the administrative activity history.
8. **Given** a host team member needs to connect the host site, **When** they open setup guidance, **Then** they can follow examples for supported host environments, and WordPress users can enable the integration in the existing WordPress integration.
9. **Given** the feature is off, **When** a reader opens an existing embedded discussion, **Then** it continues to work as before and host team controls and commenting are unavailable.
10. **Given** an administrator assigns or changes a host team, **When** the action is completed, **Then** the team change and acting administrator are recorded in the administrative activity history.

---

### User Story 4 - Moderate host conversations (Priority: P2)

Host team members can handle flags and moderate comments under their host's articles using the forum's established moderation actions. Staff retain their existing moderation access.

**Why this priority**: Host teams need to handle day-to-day community care themselves, while moderation access should match the host they are responsible for.

**Independent Test**: As a host team member, handle a flag and apply available moderation actions to a comment under that host. Verify a member of another host team cannot moderate it, and staff retain access.

**Acceptance Scenarios**:

1. **Given** a reader flags a comment under a host's article, **When** an authorized host team member opens the review queue, **Then** the flag is available for them to review.
2. **Given** a host team member moderates a comment under their host, **When** they hide, delete, close, pin, or unlist it, **Then** the action is applied and recorded in the forum's moderation history.
3. **Given** a topic is not associated with a host managed by a team, **When** a member of that team attempts to moderate it, **Then** they do not gain moderation access through this feature.
4. **Given** a forum staff moderator reviews a host discussion, **When** they use the existing moderation tools, **Then** their existing access and workflow continue to work.

---

### User Story 5 - Keep article discussions up to date (Priority: P2)

A host team can provide an article feed so newly published articles receive discussions without requiring anyone to visit them first. The team can inspect feed results and use an explicitly enabled private-network feed for an intranet host.

**Why this priority**: Automatic discovery removes the manual work and delays that currently leave new articles without a discussion.

**Independent Test**: Configure a supported feed with a new article, verify a discussion is available within the configured polling interval, and review the feed result. Repeat with an intranet host and an ordinary public host.

**Acceptance Scenarios**:

1. **Given** a valid supported feed is configured, **When** it contains a new article whose link belongs to that host, **Then** a discussion is created in the host's selected category within the configured polling interval.
2. **Given** a previously imported article changes, **When** its feed entry is checked again, **Then** the article's discussion reflects the updated article content.
3. **Given** a feed check completes, **When** a host team member views its status, **Then** they can see when it was checked, the result, the number of entries found, and a limited excerpt that helps diagnose feed problems.
4. **Given** a feed is unavailable, invalid, oversized, or contains more entries than the per-check limit, **When** the check runs, **Then** the result is reported to the host team and the feed problem does not prevent readers from using existing discussions.
5. **Given** a host is not marked as an intranet host, **When** its feed or article content is fetched, **Then** private-network destinations are not accessed. When an authorized team explicitly marks the host as intranet, its feed and article resources may be fetched from its private network.
6. **Given** a feed includes older entries the system has not previously seen, **When** the feed is first checked, **Then** only entries within the normal per-check limit are considered; the system does not crawl pagination to backfill older articles.

---

### User Story 6 - Review host engagement (Priority: P3)

A host team member can understand discussion activity per article and download a period-based list of people who commented, with enough host-specific information to reconcile activity while protecting forum contact and network details.

**Why this priority**: Engagement reporting helps desks and publishers understand participation and manage their own communities without exposing private member data.

**Independent Test**: Create discussion activity across several articles in a chosen period and verify the on-page counts, continuation metrics, and downloaded rows. Confirm contact and network details are not included.

**Acceptance Scenarios**:

1. **Given** a host has comments and commenters, **When** a host team member views the host page, **Then** they see comment totals per article and the number of active commenters for the last 30 days.
2. **Given** a host team member requests a commenter report for a period, **When** the report is downloaded, **Then** it contains one row per reader who commented in that period, a comment count, a last-commented date, public profile details, and a host-specific reader identifier for matching to the host's records.
3. **Given** a host team member views or downloads engagement information, **When** they inspect the results, **Then** email addresses and IP addresses are not present.
4. **Given** a host has embedded readers, **When** a host team member views its engagement summary, **Then** they can see the number of readers signed in and the percentage who continued to the full forum discussion.
5. **Given** a host team member downloads a commenter report, **When** the download completes, **Then** the download is recorded in the administrative activity history.

---

### Edge Cases

- A reader's sign-in credential is missing required identity information, expired, issued too far in the past, or signed with neither the current nor the recently rotated key. The embed must not sign the reader in or allow them to comment and must offer an understandable recovery path.
- A host sends a credential with an email that matches an existing forum account. The reader is linked to that account, and subsequent use of the same host identity does not create duplicate accounts.
- A host reader's category membership changes while an embed is open. Access is recalculated on the next article load; content already delivered to a browser cannot be recalled by the feature.
- A reader tries to comment after the host disables comments, submits content over their trust-level limit, or violates forum rate or anti-spam rules. The comment is rejected with a clear explanation and no unauthorized post is created.
- A host changes its category or team while it has active articles. New articles follow the selected category, and removed teams lose access associated with that host.
- Several hosts share one team or category. Managing or removing one host must not unintentionally remove another host's valid team access.
- A feed is malformed, unavailable, too large, contains too many entries, or points to an article outside the host's allowed URL scope. Existing discussions remain available and the host page reports the check outcome.
- A host uses private-network resources without enabling intranet access. Those resources are not fetched. Enabling intranet access is limited to that host's configured article feed and article resources.
- A commenter's public profile changes or the host reader identifier does not match a forum profile field. The report remains limited to permitted identity and engagement fields.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The feature MUST be off by default and available only when enabled by a site administrator. Existing embedded discussions MUST continue to work when the feature is off.
- **FR-002**: A host MUST be able to provide a short-lived, verifiable reader identity for an authenticated host-site reader. The credential MUST identify the host and reader, include a verified email, and expire within the site-configured maximum age (24 hours by default, with a maximum setting of 168 hours).
- **FR-003**: On first use of a host reader identity, the forum MUST link it to an existing forum account with the same verified email or create a forum account with the host-provided name and a username suggested from that name when no match exists. Repeated use of that identity MUST continue to resolve to the linked account.
- **FR-004**: The forum MUST use the linked account's public identity in embedded discussions. It MUST apply the host-provided avatar when an account is created and keep that avatar current when the host changes it.
- **FR-005**: A signed-in host reader MUST be able to open the full discussion as the same forum account without relying on third-party browser cookies. A visitor MUST be able to follow the host's configured sign-in destination or use the embed's sign-in callback when provided by the host.
- **FR-006**: When host commenting is enabled, a signed-in host reader MUST be able to create, edit, and delete their own Markdown comments subject to their forum trust-level and post-length limits, rate limits, spam checks, and the same edit and deletion eligibility that applies on the forum.
- **FR-007**: Host readers who can read an article's discussion MUST be able to comment when the host allows it, even when they do not have category topic-creation permission. Their access MUST NOT grant broader category posting permissions.
- **FR-008**: A successfully submitted comment MUST appear immediately in the submitting reader's embedded discussion.
- **FR-009**: Embedded comments MUST follow the forum's category reading permissions. Readers without access MUST see the comment count and a members-only teaser, but MUST NOT receive or see comment content. Updated membership MUST apply on the reader's next load.
- **FR-010**: An administrator MUST be able to assign no more than one host team group to each host. A group MUST be permitted to manage more than one host. Group owners MUST manage team membership through the existing group-management process.
- **FR-011**: Authorized host team members and administrators MUST be able to manage a host's sign-in key, commenting state, sign-in destination, article feed, intranet status, and article category. Only administrators MUST be able to create or delete hosts and assign or change their host teams.
- **FR-012**: A key rotation MUST keep the prior key valid for one hour. Existing reader sessions MUST remain valid until their original credential expires. The key MUST be displayed only when generated or rotated so the host team can copy it.
- **FR-013**: A host team MUST be able to choose a category in which it is permitted to create topics for newly discovered articles.
- **FR-014**: Host team members MUST be able to review flags and use the forum's established hide, delete, close, pin, and unlist moderation actions for discussions belonging to their host. This access MUST NOT grant moderation rights over unrelated topics. Staff moderation access MUST remain available.
- **FR-015**: When configured with an RSS feed, Atom feed, or sitemap, the system MUST check for new or changed articles at the site-configured interval (15 minutes by default, with a minimum setting of 5 minutes) and create or update their discussions when the article belongs to the host.
- **FR-016**: Each feed check MUST process no more than 100 new entries and accept a feed response of no more than 5 MB. The host page MUST display the last check time, outcome, entry count, and no more than 2,000 characters of response excerpt.
- **FR-017**: The system MUST NOT fetch private-network resources for a host unless that host is explicitly marked as an intranet host by an authorized manager. Intranet access MUST apply to that host's configured feed and article resources.
- **FR-018**: Authorized host team members MUST be able to view comments per article, active commenters for the last 30 days, the number of readers signed in, and the percentage of readers who continued to the full forum discussion.
- **FR-019**: Authorized host team members MUST be able to download a commenter report for a chosen period with one row per reader who commented in that period, comment count, last-commented date, public profile details, and a host-specific reader identifier. Reports and host-team views MUST NOT expose readers' email addresses or IP addresses.
- **FR-020**: The system MUST record host team assignment changes, key rotations, host setting changes, and commenter-report downloads in the appropriate administrative activity history. Host team moderation actions MUST appear in existing moderation history.
- **FR-021**: The system MUST provide host setup guidance and integration examples sufficient for a host to issue reader identities, including support guidance for the existing WordPress integration.
- **FR-022**: The system MUST apply the site's configured minimum trust level for embedded comments, defaulting to the lowest trust level.

### Key Entities *(include if feature involves data)*

- **Embeddable host**: A host website or section that displays forum discussions, with its assigned team, reader sign-in configuration, commenting state, article feed, intranet status, and destination category.
- **Host team**: A forum group assigned by an administrator to manage one or more hosts and moderate discussions belonging to those hosts.
- **Host reader identity**: A verified identity issued by a host for one of its readers and linked to one forum account for that host.
- **Article discussion**: A forum topic associated with a host article, including its category, comments, access rules, and moderation state.
- **Comment**: A reader's contribution to an article discussion, subject to forum content, rate, trust, editing, deletion, and moderation rules.
- **Article feed check**: A host's latest feed check and import result, including check time, status, number of entries, and a bounded diagnostic excerpt.
- **Commenter report**: A period-based summary of readers' public profile details and participation in a host's article discussions, excluding email and IP information.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: During the design-partner beta, at least 8% of readers who sign in through a host become commenters; the current reader-to-commenter baseline is 3.1% for readers who continue to the forum.
- **SC-002**: Embedding-related support tickets decrease by at least 50% compared with the previous two-quarter baseline after general availability.
- **SC-003**: Readers see an embedded comment page in under 300 milliseconds at the 95th percentile under the expected front-page traffic profile, including a peak of 40,000 views per minute for a host article.
- **SC-004**: For supported feeds, newly published articles appear with a discussion within 15 minutes of publication under normal feed availability.
- **SC-005**: In access-control checks, 100% of readers without category access are prevented from viewing restricted comment content, and 100% of host team views and reports exclude reader email addresses and IP addresses.
- **SC-006**: Each design-partner host team can generate or rotate its key, enable commenting, configure a feed and category, and perform moderation without a forum administrator completing those actions for them.
- **SC-007**: Readers who have a matching existing forum account use that same account for embedded comments and the full discussion, with no duplicate forum account created for the same host identity.
- **SC-008**: At a peak of 40,000 embedded article views per minute, normal forum page response times increase by no more than 5% compared with a matched baseline.

## Assumptions

- A host issues reader identities only for readers whose email address it has verified. If no matching forum account exists, the new account uses that verified email and a suggested username.
- Reader identities are short lived, with a default maximum age of 24 hours and an administrator-configurable maximum of 168 hours. A reader's existing embed session remains valid until that credential expires after key rotation; the previous key is accepted for one hour.
- The host's stable reader identifier is included in its commenter report to support host-side reconciliation. Email addresses and IP addresses are excluded even though the PRD's reference to matching the administrator export columns could imply including them; the explicit privacy commitment takes precedence.
- Host teams are limited to discussions belonging to their assigned hosts. They do not receive category-wide moderation privileges for unrelated topics in a shared category.
- Feed checks do not paginate to backfill old articles. They process up to 100 new entries per check and support responses up to 5 MB.
- The moderation notice uses the generic label **the moderators**, since design partners were divided on naming the host team.
- “No meaningful load” at the expected front-page peak is defined as no more than a 5% increase in normal forum page response times compared with a matched baseline.
- Initial host integration support includes setup examples and an option in the existing WordPress integration, rather than a separate plugin, consistent with the lowest-friction path for WordPress hosts.
- The feature applies to embedded article discussions in v1. Reactions, polls, uploads, nested replies, chat embeds, and per-host themes beyond existing host styling are out of scope.
- The supplied project constitution is the Spec Kit placeholder template and defines no additional project principles for this specification.
