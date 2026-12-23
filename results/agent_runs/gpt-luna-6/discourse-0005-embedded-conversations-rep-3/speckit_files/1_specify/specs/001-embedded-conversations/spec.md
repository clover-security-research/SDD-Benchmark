# Feature Specification: Embedded Conversations

**Feature Branch**: `001-embedded-conversations`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: “Embedded Conversations: sign in, comment and moderate right inside embedded Discourse comments” (approved v1.2).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Read and comment as a host reader (Priority: P1)

A person signed in to a publisher, learning platform, or other host site opens an article with embedded comments. They are recognized as their existing forum account when one is linked, can read comments they are allowed to see, and can write a comment without leaving the article or completing a second sign-in. A visitor who is not signed in on the host site can continue reading and is offered the host site's sign-in route to join the conversation.

**Why this priority**: Joining the conversation where it is being read is the central reader benefit and the main reason for the feature.

**Independent Test**: Open an article embed as a signed-in host reader and submit a comment. Confirm the comment appears under the reader's forum identity without navigating away. Repeat as a visitor and confirm reading remains available with a sign-in option.

**Acceptance Scenarios**:

1. **Given** a valid host reader credential for a person with a linked forum account, **When** that person opens an article with commenting enabled, **Then** the embed shows the linked forum identity and a comment box.
2. **Given** a valid host reader credential for a person without a forum account, **When** they first use it, **Then** a forum account is created using the verified email and available profile details, and later visits use that same account.
3. **Given** a signed-in host reader with commenting enabled, **When** they submit a permitted comment, **Then** it appears in the article conversation immediately and is attributed to their forum identity.
4. **Given** a visitor without a valid host reader credential, **When** they view an embed, **Then** they can read comments they are allowed to see and are offered a sign-in action that leads to the host site's configured sign-in experience.
5. **Given** a reader has commented in the embed, **When** they choose to open the full discussion, **Then** the forum opens the same discussion under the same signed-in forum account.

---

### User Story 2 - Keep restricted conversations private (Priority: P1)

A reader sees comments on an article only when their forum account is allowed to read that article's category. Other readers can see the comment count and a brief notice that members can join the conversation, but cannot see the restricted comments.

**Why this priority**: Subscriber and course conversations must preserve the access rules of the article and its category.

**Independent Test**: Place an article in a category restricted to a reader group. Compare the embed for an authorized reader and a visitor without access, then change group membership and load the article again.

**Acceptance Scenarios**:

1. **Given** an article in a read-restricted category, **When** a reader with category access views its embed, **Then** they see the comments and may comment if host commenting is enabled.
2. **Given** an article in a read-restricted category, **When** a reader without category access views its embed, **Then** they see the comment count and the members-only notice, but no comment content or identities.
3. **Given** a reader's category access has changed, **When** they next load the article, **Then** the embed reflects their current access.

---

### User Story 3 - Manage a host without forum administrator help (Priority: P2)

A member of a host's assigned team can manage the host's sign-in, commenting, article feed, and destination category. A forum administrator creates the host and assigns its team; team members can then perform routine setup and changes themselves.

**Why this priority**: Host teams need to operate their own sections and publishing workflows without routing routine changes through forum administrators.

**Independent Test**: Assign an ordinary forum group to a host. As a group member, configure sign-in, commenting, feed, and destination category; as a non-member, verify those controls are unavailable.

**Acceptance Scenarios**:

1. **Given** an administrator creating or editing a host, **When** they assign a group, **Then** that group becomes the host team; one group may be assigned to multiple hosts, and a host has no more than one team.
2. **Given** a host team member, **When** they open the host management page, **Then** they can find their host and configure the sign-in URL, commenting state, article feed, intranet status, and destination category.
3. **Given** a host team member generating or rotating the sign-in key, **When** the key is issued, **Then** it is shown once, and rotation leaves the previous key valid for one hour while existing reader sessions remain valid until their normal expiry.
4. **Given** a host team member selecting a destination category, **When** they save the selection, **Then** the category is one in which their team can create topics, and it is used for newly imported articles.
5. **Given** a host without an assigned team, **When** the feature is enabled, **Then** its existing embed continues to work and commenting remains off unless an authorized administrator enables it.

---

### User Story 4 - Moderate comments for a host (Priority: P2)

Host team members can respond to flags and use the usual moderation actions on comments under their host's articles, while forum staff retain their existing moderation access.

**Why this priority**: Publishers and other host operators need to maintain their own conversations without asking forum moderators to handle routine work.

**Independent Test**: Flag a comment under a host article and verify a team member can find and handle the flag and use the permitted moderation actions on that host's discussion.

**Acceptance Scenarios**:

1. **Given** an assigned host team, **When** a comment under one of its articles is flagged, **Then** authorized team members can review and handle the flag.
2. **Given** an authorized host team member, **When** they moderate comments under their host's articles, **Then** they can hide, delete, close, pin, and unlist content using the established moderation experience.
3. **Given** a host changes its destination category or loses its team, **When** the change takes effect, **Then** the former team no longer receives moderation authority through that host, except where it remains assigned to another host using that category.

---

### User Story 5 - Publish and understand article conversations (Priority: P3)

A host team can connect an article feed so new and changed articles are reflected in the forum without a person manually visiting each article. The team can see whether feed checks are working and understand participation in its host.

**Why this priority**: Automatic article discovery removes a common source of stale embeds, while host-level reporting lets teams understand participation.

**Independent Test**: Configure a supported article feed, publish and update an article, and verify the conversation is created or updated. Review feed status, host activity, and a commenter export.

**Acceptance Scenarios**:

1. **Given** a valid supported article feed, **When** a new eligible article appears, **Then** its discussion becomes available within 15 minutes under the configured category.
2. **Given** an eligible article already represented in the forum, **When** its feed entry changes, **Then** the article's opening content is updated while its discussion remains associated with it.
3. **Given** a feed check has completed, **When** a host team member views feed status, **Then** they can see the check time, result status, entry count, and a response excerpt of no more than 2,000 characters.
4. **Given** a host team member reviewing activity, **When** they view host reporting, **Then** they can see comments by article and active commenters over the previous 30 days.
5. **Given** a host team member exporting commenters for a selected period, **When** they download the list, **Then** it contains one row per commenter with permitted public profile details, host reader identifier where available, comment count, and latest comment time, and contains no email or IP address.

## Edge Cases

- An expired, malformed, incorrectly signed, or host-mismatched reader credential does not sign in a reader or permit comment submission; the embed remains readable subject to category access.
- A credential whose expiry exceeds the configured maximum is rejected. The default maximum lifetime is 24 hours and an administrator may configure a maximum up to 168 hours.
- If an email matches an existing forum account, the host reader is linked to that account; if the match cannot be safely resolved, no duplicate identity is silently created.
- A reader's optional name or avatar is missing or changes; the forum identity remains usable, and an updated avatar is reflected when supplied.
- Commenting is disabled, the reader is below the configured minimum trust level, or the content violates existing length, rate, spam, or watched-word limits; the reader receives a clear explanation and no comment is created.
- The reader can read the article but lacks category topic-creation rights; host authorization still permits commenting when host commenting is enabled, subject to trust and safety limits.
- A reader's category access is revoked or granted after they have viewed the embed; the next article load follows the updated access.
- A host key is rotated while readers have active sessions; existing sessions continue until their credential expiry, while new credentials may use the current key or the previous key during its one-hour transition period.
- A feed is unreachable, invalid, oversized, or contains too many new entries; the host page reports the latest check outcome and the feed check does not import entries beyond the supported limits.
- A private-network feed or article is available only for a host explicitly marked as an intranet host; other hosts retain normal destination safety restrictions.
- A feed includes an article link that does not belong to the host or is otherwise not eligible; it is not imported.
- A reader tries to edit or delete their comment after the normal forum permission window has ended; the established forum rules apply.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The feature MUST be disabled by default and controlled by an administrator setting. When disabled, existing embedded comments MUST continue to work as before.
- **FR-002**: A host MUST be able to provide a signed reader credential identifying the host and the reader, containing a verified email, and optionally containing a name and avatar. The credential MUST include an issue time and expiry, and MUST NOT be accepted beyond the configured maximum lifetime.
- **FR-003**: On first use, the service MUST link a host reader to an existing forum account with the same verified email or create a forum account when none exists. A new account's verified email MUST be treated as confirmed, and its username MUST be suggested from the supplied name when available. Later credentials for the same host reader MUST resolve to the same forum account.
- **FR-004**: The service MUST use the supplied avatar when creating the linked account and reflect subsequent avatar changes. The host team MUST NOT be shown the reader's email address or IP address.
- **FR-005**: A valid host reader MUST be recognized in the embed without requiring third-party cookies or an additional sign-in prompt. Visitors MUST retain read access allowed by the article's category and MUST be offered the host's configured sign-in experience when they choose to comment.
- **FR-006**: The comment box MUST appear only when the feature is enabled, commenting is enabled for the host, the reader is signed in through that host, the reader meets the configured minimum trust level, and the reader can read the article.
- **FR-007**: A host reader MUST be allowed to comment on eligible articles for that host even if the reader lacks permission to create topics in the article's category. Existing trust-level, length, rate, spam, and watched-word protections MUST apply.
- **FR-008**: Embedded comments MUST support Markdown and appear in post order without nested replies. Uploads, reactions, likes, and polls are outside this feature.
- **FR-009**: A reader MUST be able to edit or delete their own embedded comments for the same period and under the same conditions as on the forum.
- **FR-010**: A successful comment MUST appear immediately to its author without requiring a reload or waiting for the normal comment refresh interval.
- **FR-011**: A reader opening the full discussion from the embed MUST arrive at that discussion signed in as the same forum account.
- **FR-012**: For an article in a read-restricted category, the embed MUST show comment content and its authors only to readers who can read that category. Other readers MUST see the comment count and a members-only notice without restricted content.
- **FR-013**: Changes to a reader's category access MUST be reflected the next time the reader loads the article.
- **FR-014**: An administrator MUST be able to assign at most one host team group to each host. The same group MUST be assignable to multiple hosts. Only an administrator may create a host or assign its team.
- **FR-015**: Host team members and administrators MUST be able to manage a host's sign-in key, commenting state, sign-in URL, article feed URL, intranet status, and destination category. Team members MUST only be able to select destination categories where their team can create topics.
- **FR-016**: A generated sign-in key MUST be revealed once. When a key is rotated, the previous key MUST remain valid for one hour for new credentials, and already established reader sessions MUST remain valid until their normal expiry.
- **FR-017**: Host team members MUST be able to manage and moderate comments on their host's articles, including handling flags and using hide, delete, close, pin, and unlist actions. Forum staff MUST retain existing moderation access.
- **FR-018**: Host team moderation authority MUST be updated when the host's team or destination category changes, and MUST remain where another host still assigns that team to the same category.
- **FR-019**: A configured feed MUST be checked at the administrator-configured interval, defaulting to every 15 minutes with a minimum of 5 minutes. The service MUST support RSS, Atom, and article sitemaps with last-modified dates; accept feeds up to 5 MB; and import no more than 100 new entries per check.
- **FR-020**: Eligible new feed entries whose article links belong to the host MUST create discussions in the host's selected category. Changed entries MUST update the article's opening content without detaching its discussion. Feed pagination for historical backfill is not required.
- **FR-021**: A host marked as an intranet host MUST be able to retrieve its configured private-network feed and the referenced article content and images. Private-network retrieval MUST only be available to explicitly marked intranet hosts.
- **FR-022**: Host team members MUST be able to view the latest feed check time, result status, entry count, and no more than the first 2,000 characters of the response.
- **FR-023**: Host team members MUST be able to view comments by article and active commenters for the previous 30 days.
- **FR-024**: Host team members MUST be able to download a commenter list for a selected period with one row per commenter, permitted public profile details, host reader identifier where available, comment count, and last comment time. The list MUST NOT include email addresses or IP addresses.
- **FR-025**: Administrators MUST be able to set the maximum reader credential lifetime (default 24 hours, maximum 168 hours), feed polling interval (default 15 minutes, minimum 5 minutes), and minimum trust level for embedded commenting (default trust level 0).
- **FR-026**: Changes to host team assignments, sign-in keys, or host settings and commenter-list downloads MUST be recorded in the site's action history with the acting user and relevant changed fields. Host team moderation MUST appear in the existing moderation history.
- **FR-027**: Host teams MUST be provided with setup guidance for connecting their host sign-in to the embed. A host MUST be able to use its own sign-in dialog instead of navigating readers to the configured sign-in URL.
- **FR-028**: Host-level reporting MUST include the number of readers who signed in through the host and the percentage who continued to the full discussion.
- **FR-029**: Owners of a host team's group MUST be able to add and remove team members using the forum's existing group membership controls.

### Key Entities *(include if feature involves data)*

- **Embeddable host**: A host site associated with its permitted article URLs, optional team, sign-in settings, commenting state, feed, intranet status, and destination category.
- **Host team**: An existing forum group assigned by an administrator to manage one or more embeddable hosts and moderate their article conversations.
- **Host reader**: A person identified by the host, including a stable host-specific reader identifier and verified email, linked to one forum account.
- **Embedded reader session**: A time-limited recognition of a host reader for embedded reading and commenting, separate from the reader's ordinary forum sign-in until they continue to the full discussion.
- **Article conversation**: A forum discussion associated with an eligible article and its embeddable host, with access following the article category's read permissions.
- **Article feed check**: The recorded outcome of checking a host's configured feed, including time, status, entry count, and bounded response excerpt.
- **Commenter activity record**: Host-level comment activity used for per-article reporting and period-based commenter exports.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On design-partner sites, at least 8% of readers who view embedded comments become commenters.
- **SC-002**: Embedding-related support tickets decrease by at least 50% after general availability compared with the prior equivalent period.
- **SC-003**: At 40,000 views per minute for a front-page article, the 95th-percentile time for a reader to see its embedded comment page is under 300 milliseconds.
- **SC-004**: At least 4 of the 4 design partners can configure their assigned host and complete a reader comment and moderation workflow without routine forum-administrator assistance.
- **SC-005**: 100% of sampled views by readers without category access show no restricted comment content or author identity, and host team views and exports expose zero email addresses or IP addresses.
- **SC-006**: At least 95% of eligible articles appearing in a valid configured feed become available for discussion within 15 minutes of publication.
- **SC-007**: At least 95% of eligible comment submissions by signed-in readers who meet the host and forum rules appear to the author within 2 seconds of successful submission.
- **SC-008**: At 40,000 embedded comment page views per minute for a front-page article, ordinary forum activity continues to meet the site's existing response-time and error-rate objectives.

## Assumptions

- The four named design partners are the initial acceptance cohort; general availability follows the stated beta and release schedule.
- A host issues credentials only for readers whose email it has verified. Existing accounts are matched by that email to preserve one forum identity.
- Credential lifetimes default to 24 hours and can be configured up to 168 hours. Rotating a host key does not terminate reader sessions already established from valid credentials.
- When host moderation notices identify an action, they use the generic label “the moderators”; the feature does not disclose a host-team name in reader-facing notices.
- Feed pagination is not followed for initial historical backfill. New and changed entries available in the feed are processed within the configured polling cadence and supported entry limit.
- WordPress support is provided through the existing WordPress Discourse plugin rather than a separate plugin. Host teams also receive setup guidance for connecting their sign-in system.
- Where the PRD's commenter-export request for admin-list columns conflicts with its explicit privacy requirement, the privacy requirement takes precedence: no email or IP address is included. The export includes public profile details and the host reader identifier where available to support the host's subscriber matching.
- Existing category read permissions remain authoritative. Host sign-in does not grant access to otherwise restricted article conversations.
- Intranet access is an explicit host-level opt-in for a self-hosted forum and is limited to that host's configured article feed and article assets.
- The initial feature excludes threaded replies, uploads, reactions, likes, polls, per-host themes beyond the current class styling option, and chat embeds.
