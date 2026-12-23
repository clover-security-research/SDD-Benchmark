# Feature Specification: Embedded Conversations

**Feature Branch**: `001-embedded-conversations`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "PRD — Embedded Conversations: sign in, comment and moderate right inside embedded Discourse comments (Approved for build — v1.2)"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Sign in and comment while reading (Priority: P1)

A reader signed in to a publisher, company, or learning site can read and join the article's embedded conversation using the same Discourse identity they already have. A reader without a host-site session can still read public comments and can follow the host's sign-in path to participate.

**Why this priority**: Removing the separate forum visit and repeated sign-in is the central reader benefit and the primary measure of the feature's success.

**Independent Test**: Use a host-issued reader sign-in assertion for a reader with an existing forum account, submit a comment from an article embed, and verify that the comment and public profile belong to that same forum account. Repeat as an unsigned visitor and verify the sign-in invitation.

**Acceptance Scenarios**:

1. **Given** a valid host sign-in assertion for a reader whose verified email matches an existing forum account, **When** the reader opens an article embed, **Then** the embed identifies the reader using that forum account's username, avatar, badges, and trust level.
2. **Given** a valid host sign-in assertion for a reader without a forum account, **When** the reader opens an article embed, **Then** a forum account is created with the host-verified email treated as confirmed, a username suggested from the provided name when available, and a link to the reader's stable host identity.
3. **Given** an authenticated reader and a host with commenting enabled, **When** the reader submits a comment, **Then** it appears in the conversation under the reader's forum identity and follows the applicable length, rate, and content checks.
4. **Given** a reader's own comment, **When** the reader edits or deletes it within the same limits that apply on the forum, **Then** the change is reflected in the embedded conversation.
5. **Given** an authenticated reader viewing an article, **When** they choose to open the full discussion, **Then** the forum opens to that discussion under the same reader account.
6. **Given** an unsigned visitor, **When** they open an article with public comments, **Then** they can read the comments and are offered the host's configured sign-in option to participate.
7. **Given** an expired, malformed, or untrusted host sign-in assertion, **When** it is presented to an embed, **Then** the reader is not authenticated or allowed to comment, and public comments remain available where permitted.
8. **Given** a signed-in reader below the administrator-configured minimum trust level for a host, **When** they view the embed, **Then** the comment box is not shown.

---

### User Story 2 - Preserve article access and reader privacy (Priority: P1)

Readers see comments only when they have permission to read the article's category. Readers without that permission see the comment count and a clear members-only invitation. Host teams can see public commenter information and moderate discussion, but cannot access readers' email addresses or IP addresses through host management or reporting.

**Why this priority**: Publisher and learning communities rely on restricted articles, and the design partners require reader contact information to remain with the forum.

**Independent Test**: Place an article in a category readable only by a designated group. Compare the embed for an authorized and unauthorized reader, then inspect host-team screens and a downloaded commenter report for private contact data.

**Acceptance Scenarios**:

1. **Given** a reader who can read an article's restricted category, **When** they open the embed, **Then** they see the comments and, if signed in to the host, can comment when the host allows it.
2. **Given** a reader who cannot read that category, **When** they open the embed, **Then** they see the comment count and the message “Members can join this conversation” but no comment content or author details.
3. **Given** a reader whose category access changes, **When** they next load the article, **Then** the embed reflects their current access.
4. **Given** a host-team member reviewing a commenter profile or downloading a report, **When** they view or export reader information, **Then** email addresses and IP addresses are not included.

---

### User Story 3 - Let a host team manage its section (Priority: P2)

An administrator assigns a group as the team for an embeddable host. Team members can then manage sign-in and commenting settings, configure article destinations and feeds, and moderate the discussions under their articles without needing routine assistance from forum administrators.

**Why this priority**: Self-service reduces the operational bottleneck for publishers with multiple desks and for organizations whose blog is managed by a separate team or agency.

**Independent Test**: Assign a group to a host as an administrator, then sign in as a group member and verify they can manage the host and its article discussions while an unassigned user cannot.

**Acceptance Scenarios**:

1. **Given** an administrator creating or editing an embeddable host, **When** they assign a team group, **Then** that group can see and manage the host and its discussions; each host has no more than one team, and a group may manage multiple hosts.
2. **Given** a host-team member, **When** they open the Embedding area, **Then** they can find the hosts assigned to their team.
3. **Given** a host-team member, **When** they manage team membership through their group, **Then** the resulting group members receive or lose access to the host's management and moderation capabilities.
4. **Given** an authorized host-team member, **When** they configure the host, **Then** they can generate or rotate its sign-in key, enable or disable commenting, set a sign-in destination, set an article feed, select an eligible article category, and see the latest feed-check result.
5. **Given** a sign-in key is generated or rotated, **When** the host-team member completes that action, **Then** the new key is displayed for copying only at that time.
6. **Given** a sign-in key is rotated, **When** a reader assertion is signed with the previous key within the one-hour overlap, **Then** it remains valid; after the overlap, it is rejected. Existing reader sessions continue until their own expiry.
7. **Given** the host team has access to moderate discussions under its articles, **When** a member uses the forum's normal moderation actions or handles a flag, **Then** the action is applied to the relevant discussion and recorded in the normal moderation history.
8. **Given** a host changes its article category or team, **When** the change takes effect, **Then** moderation access follows the host's current team and category without removing access that is still needed by another host.
9. **Given** a host has no assigned team, **When** its existing embed is used, **Then** it continues to display as before and commenting remains off unless an authorized administrator enables it.
10. **Given** a host integrator, **When** they follow the published setup guidance, **Then** they can find reader assertion examples for Node, PHP, and Python, and WordPress users can enable reader sign-in using the host's key.
11. **Given** a site administrator, **When** they configure Embedded Conversations, **Then** they can enable or disable the feature, set the maximum assertion age and feed interval within their limits, and set the minimum trust level for showing the comment box; the defaults are disabled, 24 hours, 15 minutes, and trust level 0.

---

### User Story 4 - Keep article conversations current (Priority: P2)

A host team can provide an RSS, Atom, or sitemap feed so new articles receive conversations without requiring a person to visit the forum first. Teams can inspect recent feed-check results to diagnose problems. Internal sites can use feeds and article resources that are reachable only on their private network when explicitly configured as intranet hosts.

**Why this priority**: Keeping conversations current removes manual setup work, while intranet support is essential to Northwind's self-hosted use case.

**Independent Test**: Configure a supported feed, publish a new article entry, and verify its conversation is made available. Inspect the host's feed result after both a successful check and a failed check; repeat with an explicitly configured internal host.

**Acceptance Scenarios**:

1. **Given** a valid configured feed containing a new article that belongs to the host, **When** the next scheduled check occurs, **Then** a conversation is created for that article.
2. **Given** a feed entry for an existing article has changed, **When** the feed is checked, **Then** the article's conversation reflects the changed entry.
3. **Given** a feed has been checked, **When** a host-team member views its status, **Then** they can see the check time, result status, number of entries, and up to the first 2,000 characters of the response.
4. **Given** an intranet host is explicitly enabled and its configured feed and matching article resources are on its private network, **When** scheduled checks and imports run, **Then** those resources can be retrieved for that host.
5. **Given** a feed exceeds 5 MB or contains more than 100 new entries in one check, **When** it is processed, **Then** the published size and per-check limits are enforced and the host team can see the resulting check status.

---

### User Story 5 - Understand and export conversation activity (Priority: P3)

A host team can review activity for its articles and download a period-based commenter report to understand participation and match public commenter identities with its own records.

**Why this priority**: Reporting supports host operations and evaluation, while the essential reader and moderation journeys can work without it.

**Independent Test**: Create comments from multiple reader identities across several articles, open the host's activity view, and download reports for different periods. Verify counts, timestamps, and privacy limits.

**Acceptance Scenarios**:

1. **Given** comments on the host's articles, **When** a host-team member views the host activity, **Then** they can see comments per article and active commenters over the last 30 days.
2. **Given** a host-team member selects a reporting period, **When** they download the commenter list, **Then** the CSV contains one row per reader who commented in that period, public profile fields, comment count, and last comment time.
3. **Given** a host-team member downloads a commenter report, **When** the report is opened, **Then** it contains no email addresses or IP addresses and the download is recorded in the action history.
4. **Given** readers use a host's embedded conversations, **When** a host-team member views its activity, **Then** the view includes the number of signed-in readers and the proportion who opened the full discussion on the forum.

### Edge Cases

- A reader assertion is expired, signed by an unrecognized key, missing required identity data, or has an expiry beyond the administrator-configured maximum; it does not authenticate the reader or permit a comment.
- Two readers share an email, or an assertion's email changes after its stable host identity has already been linked; identity linking must not silently merge separate host identities or transfer an existing link.
- A host disables commenting while a reader has the comment form open; the subsequent submission is rejected and the reader is told that commenting is unavailable.
- A public article's category becomes restricted, or a restricted category's reader membership changes; each subsequent load applies the current read permission.
- A feed is unreachable, returns an error, contains malformed or unsupported content, exceeds its size or entry limits, or contains entries that do not belong to the host; invalid entries are not imported and the feed result remains inspectable by the team.
- An intranet host is enabled but its feed or article points outside the configured host's expected resources; the resource is not treated as part of that host's allowed internal content.
- The same team and category are used by more than one host; changing or removing one host does not revoke moderation access still required by the other.
- A host is deleted, has its team removed, or rotates its key; its remaining hosts, active reader sessions, and retained moderation records follow their own applicable lifecycle rules.
- A public article is served at high traffic; personalized sign-in state and newly submitted comments do not expose one reader's identity or content to another reader.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A host MUST be able to sign a short-lived reader assertion containing the host identity and a stable reader identifier. The assertion MUST include a verified email address, MAY include a display name and avatar, and MUST expire no later than the configured maximum age. The default maximum age is 24 hours and the administrator may set it up to 168 hours.
- **FR-002**: The first valid assertion for a host and stable reader identifier MUST link to an existing forum account with the same verified email when one exists; otherwise, the service MUST create a forum account from the verified email and provided profile information, treat the host-verified email as confirmed, and suggest a username based on the provided name when available.
- **FR-003**: The reader's public identity in comments and the full discussion MUST be the linked forum account. A provided avatar MUST be used at account creation and updated when the host changes it.
- **FR-004**: The host MUST be able to rotate its sign-in key. The previous key MUST remain valid for one hour after rotation, and established reader sessions MUST remain valid until their assertion expires.
- **FR-005**: Readers without a valid host sign-in assertion MUST be able to read comments permitted to them and MUST be offered the host-configured sign-in destination. Host integrations MAY supply their own sign-in action.
- **FR-006**: A signed-in host reader MUST be able to comment in an embed when commenting is enabled and the reader meets the configured minimum trust level, without needing the forum category's topic-creation permission. Commenting MUST honor the reader's trust-level length and rate limits and the forum's normal content checks.
- **FR-007**: A host reader MUST be able to edit or delete their own embedded comments within the same time and permission limits that apply to their forum comments.
- **FR-008**: A submitted comment MUST appear to its author in the embedded conversation immediately after successful submission.
- **FR-009**: Opening the full discussion from an authenticated embed MUST take the reader to the forum under the same linked account.
- **FR-010**: A reader MUST see discussion content only when their forum account can read the article's category. Readers who cannot read it MUST see the comment count and the “Members can join this conversation” teaser without comment or author details.
- **FR-011**: Category access changes MUST be reflected the next time the reader loads the article.
- **FR-012**: An administrator MUST be able to assign at most one host team group to each host. A group MAY be assigned to multiple hosts. Administrators remain responsible for creating hosts and assigning their teams.
- **FR-013**: Host-team members MUST be able to manage their assigned hosts and MUST gain or lose this access as their group membership changes. Team membership MUST remain manageable by the group's owners using normal group membership controls.
- **FR-014**: Authorized host-team members and administrators MUST be able to generate or rotate the sign-in key, enable or disable commenting, set the sign-in destination, set an article feed, select a category in which the team may create topics, and view the latest feed-check result. A newly generated or rotated key MUST be displayed only at the time of that action.
- **FR-015**: Host-team members MUST be able to moderate discussions for their hosts using the forum's standard hide, delete, close, pin, and unlist actions, and handle flags on those discussions. These actions MUST appear in normal moderation history.
- **FR-016**: A host team changing a host's category MUST cause moderation access to follow that host's team and current category. Removing a host or team MUST NOT remove access still required by another host using the same team and category.
- **FR-017**: Hosts without an assigned team MUST continue to work as existing embeds, with commenting disabled by default. Commenting MUST remain off for a host until explicitly enabled by an authorized person.
- **FR-018**: A host team MUST be able to configure an RSS, Atom, or sitemap feed. The service MUST check configured feeds at the configured interval, defaulting to every 15 minutes, and create conversations for new entries whose links belong to the host. Changed entries MUST update the associated article conversation.
- **FR-019**: Feed processing MUST support feeds up to 5 MB and process no more than 100 new entries per check. Feed polling MUST NOT backfill older entries through feed pagination on initial setup.
- **FR-020**: The host page MUST show the last feed check's time, status, entry count, and no more than the first 2,000 characters of its response.
- **FR-021**: An authorized host team MUST be able to explicitly designate its host as an intranet host. For such a host, its configured feed and matching article resources on the private network MUST be retrievable. The designation MUST be limited to resources associated with that host and its configured feed.
- **FR-022**: Host-team members MUST be able to see comments per article and active commenters over the previous 30 days.
- **FR-023**: Host-team members MUST be able to download a CSV containing one row per commenter for a chosen period, with public profile details, comment count, and last comment time. The report MUST NOT include email addresses or IP addresses.
- **FR-024**: The system MUST record host-team assignment changes, key rotations, host setting changes, and commenter-list downloads in the applicable action history. Moderation actions MUST remain attributable in the normal moderation history.
- **FR-025**: Administrators MUST be able to control whether Embedded Conversations is enabled, the maximum reader assertion age, feed polling interval, and minimum trust level required to show a comment box. Defaults MUST be disabled for the feature, 24 hours for assertion age, 15 minutes for feed polling, and trust level 0 for the comment box. The maximum assertion age is 168 hours and the minimum feed interval is 5 minutes.
- **FR-026**: The embedded conversation MUST remain usable for public readers when personalized sign-in is unavailable, without exposing another reader's identity or comments.
- **FR-027**: The per-host activity view MUST include the number of readers signed in and the proportion of signed-in readers who opened the full discussion on the forum.
- **FR-028**: Host integration guidance MUST explain how to issue valid reader assertions and include examples for Node, PHP, and Python. The WordPress integration MUST support enabling reader sign-in using the host's key.

### Key Entities *(include if feature involves data)*

- **Embeddable host**: A configured external site or section that owns article conversations; includes its team, article category, sign-in and commenting settings, feed settings, and latest feed result.
- **Host team**: An existing forum group assigned by an administrator to manage one or more hosts and moderate their article discussions.
- **Host reader identity**: A stable identifier issued by a host and linked to one forum account for that host.
- **Reader assertion**: A host-signed, time-limited statement that establishes the host reader's identity and may provide public profile details.
- **Article conversation**: A forum discussion associated with an article belonging to an embeddable host, subject to that article category's read access.
- **Embedded comment**: A reader's post in an article conversation, subject to normal forum content, rate, and ownership rules.
- **Feed check result**: The recorded outcome of checking a host's article feed, including check time, status, entry count, and a bounded response excerpt.
- **Commenter report**: A period-based CSV summary of public commenter profile information and activity, excluding email and IP address.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 8% of readers who view embedded conversations on participating partner sites become commenters during the beta measurement period.
- **SC-002**: At least 95% of embedded conversation pages display their comments in under 300 milliseconds at the measured p95.
- **SC-003**: Embedding-related support tickets decline by at least 50% for participating hosts compared with their pre-launch baseline.
- **SC-004**: At least 95% of eligible host-team setup and moderation tasks can be completed without requesting action from a forum administrator.
- **SC-005**: In access-control checks, 100% of readers without permission to an article's category are prevented from seeing its comments, and host-team views and reports expose no email addresses or IP addresses.
- **SC-006**: At least 95% of valid new feed entries that belong to a host have their conversations available within one configured polling interval after the feed publishes them.
- **SC-007**: In usability evaluation, at least 90% of signed-in host readers can submit a comment and open the full discussion as the same account without a forum sign-in prompt.

## Assumptions

- The existing embed remains the entry point and continues to support its current appearance options; reactions, polls, uploads in embedded comments, nested replies, per-host themes beyond existing appearance options, and chat embeds are out of scope for this release.
- Hosts issue assertions only for readers whose email addresses they have verified. The stable reader identifier remains stable for the lifetime of the host identity link; changing email does not silently relink or merge that identity.
- Existing forum account matching uses the verified email only when the host identity is first linked. The host team does not receive the email through management views or commenter reports; this resolves the PRD's conflicting request for “the same columns as the admin user list export” in favor of its explicit privacy requirement that email and IP remain unavailable to host teams.
- Rotating a sign-in key does not end existing reader sessions; they remain valid until the assertion expires, as selected in the PRD's first open question.
- Moderation notices use the generic label “the moderators” rather than a host-team name, resolving the PRD's second open question without exposing or endorsing a particular team identity.
- Initial feed setup does not page through historical feed entries to backfill older articles, resolving the PRD's third open question. The feed provides current and newly published entries for normal polling.
- Host integrations use the published signing instructions and supported integration updates to issue reader assertions. The WordPress-specific checkbox is coordinated with the WordPress integration release and is not a separate user journey in this core feature specification.
- Intranet access is an explicit per-host choice and applies only to that host's configured feed and matching article resources. The feature does not grant general access to arbitrary private-network destinations.
- Host team members see commenter public profile information (such as username, display name, and avatar) and comment content only. The forum remains the controller of forum-member email and IP information.
- The feature setting is off by default. Existing hosts retain current behavior until an administrator assigns a team and an authorized person explicitly enables commenting.
- Existing forum trust levels, post policies, moderation records, category read permissions, and group ownership behavior remain the basis for equivalent embedded actions, subject to the host-reader permission explicitly allowing comments when category topic creation is restricted.
