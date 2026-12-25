# Feature Specification: Embedded Conversations

**Feature Branch**: `001-embedded-conversations`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD — Embedded Conversations v1.2: sign in, comment and moderate right inside embedded Discourse comments. Readers signed in on a host site are signed in to the embed and comment under the article; each embeddable host gets a host team that sets up, runs and moderates its own host; members-only articles keep members-only comments. Ships in core behind `embed_conversations_enabled` (off by default), area Embedding."

References such as "PRD FR-7" point to the PRD's own numbering. Where this specification departs from the PRD, the departure and its reason are listed under [Decisions that differ from the PRD](#decisions-that-differ-from-the-prd).

## Terms

- **Host**: one embeddable host entry, created by an admin. It is identified by the entry, not only its host name, because several entries can share a host name with different allowed paths.
- **Host's articles**: topics that were created from an article address belonging to that host. Other topics in the same category are not the host's articles.
- **Visitor**: someone reading without a valid reader token.
- **Host reader**: someone the host site has signed in to the embed with a reader token.
- **Host team**: the group an admin named to run a host. Most members are not staff.
- **Sign-in key**: the secret a host site uses to sign reader tokens. Everyone on the host team can generate one, so holding it proves only "acting for this host".
- **Account confirmation**: the reader proving to the forum that they own an account, by signing in on the forum in the usual way or by following a link the forum emails to the account's address.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Comment under the article (Priority: P1)

Ana is signed in on her newspaper's site. She opens an article, sees the comments and a comment box saying who she is commenting as, and posts without a new tab, a second sign-up or a cookie prompt.

**Why this priority**: This is the core value of the feature and the most requested change (G1). The rest builds on it.

**Independent Test**: With one host that has a key and commenting on, load an article with a valid token for a reader new to the forum, post a comment, and see it in the embed and in the forum topic.

**Acceptance Scenarios**:

1. **Given** a host with commenting on and a reader with no forum account, **When** they open an article with a valid reader token, **Then** an account is created, and the comment box shows "Commenting as **username**".
2. **Given** a signed-in host reader, **When** they submit a valid comment, **Then** the refreshed list includes it immediately and it appears in the forum topic under the same account.
3. **Given** a category where the reader can read but not post on the forum, **When** they comment on one of the host's articles there, **Then** the comment is accepted.
4. **Given** a comment request naming a topic that is not one of the token host's articles, **When** it is submitted, **Then** it is refused, nothing is posted, and nothing about that topic is revealed.
5. **Given** an expired, altered, unsigned or wrong-host token, **When** the embed loads, **Then** the reader is treated as a visitor.
6. **Given** a visitor and a host with a sign-in URL, **When** they choose **Sign in to comment**, **Then** they go to the host's sign-in page, or the host page's own sign-in handler runs if it supplied one.
7. **Given** a reader's own embedded comment within the forum's normal edit window, **When** they edit or delete it in the embed, **Then** the change applies in both places.

---

### User Story 2 - One identity with an existing forum account (Priority: P1)

Ana already has a forum account with the same email. She confirms once that it is hers, and from then on her embedded comments appear under it, with her avatar, badges and trust level. **Open full discussion** takes her to the topic on the forum.

**Why this priority**: Partners require that existing members do not get a second account (G2). Linking is also the point at which a mistake would let one person act as another, so it must ship together with commenting.

**Independent Test**: Create a member, present a token with that member's email, and check that no comment or session is possible as that member until they confirm, and that no second account is ever created.

**Acceptance Scenarios**:

1. **Given** a member whose email matches a token and no existing link, **When** the embed loads, **Then** it asks the reader to confirm the account, no second account is created, and nothing can be posted as the member yet.
2. **Given** that prompt, **When** the member completes account confirmation, **Then** the link is remembered and later visits from that host go straight to the comment box.
3. **Given** a host team member who signs a token carrying an admin's or another member's email, **When** they use it, **Then** they gain no access to that account, and at most the owner receives a confirmation email.
4. **Given** a reader whose browser is signed in to the forum as the linked account, **When** they choose **Open full discussion**, **Then** the topic opens with them signed in and no further step.
5. **Given** a reader whose browser is not signed in to the forum, **When** they choose **Open full discussion**, **Then** they complete account confirmation once and arrive on the topic signed in as the same account.
6. **Given** a browser signed in to the forum as a different account, **When** they choose **Open full discussion**, **Then** the existing session is not replaced without the reader's explicit choice.

---

### User Story 3 - Members-only articles keep members-only comments (Priority: P1)

A subscriber reads and joins the comments on a subscriber-only article. Everyone else sees only how many comments there are and an invitation to members.

**Why this priority**: Showing restricted comments to the wrong person is a confidentiality failure (G4), so commenting cannot ship without this.

**Independent Test**: Load the same restricted article as a member, a non-member and a visitor, in every order and within one minute, and compare what each receives.

**Acceptance Scenarios**:

1. **Given** an article in a restricted category with 40 comments, **When** a reader who can read the category opens it, **Then** they see the comments and, if commenting is on, the comment box.
2. **Given** the same article, **When** a visitor or a reader without access opens it, **Then** they see "40 comments — Members can join this conversation" and no comment text, author or article title from the forum.
3. **Given** a member has just loaded the comments, **When** a visitor requests the same address within the caching period, **Then** the visitor still gets only the teaser.
4. **Given** a reader removed from the category's groups, **When** they next load the article or submit a comment, **Then** they see the teaser and the comment is refused.

---

### User Story 4 - A host team sets up its own host (Priority: P2)

An admin names a desk's group as the host team. The desk lead opens **Embedding** in the user menu, generates a sign-in key, turns on commenting, and sets the sign-in URL, feed and category.

**Why this priority**: It removes the admin bottleneck (G3). An admin can do the same setup for the first partners, so it follows the P1 stories.

**Independent Test**: As a non-staff team member, complete setup from the user menu; as a non-member, fail to see or change anything on the same host.

**Acceptance Scenarios**:

1. **Given** an admin editing a host, **When** they name an eligible group as its team, **Then** members of that group see the host under **Embedding**.
2. **Given** a team member on the host page, **When** they generate a key, **Then** it is shown once and cannot be retrieved afterwards by anyone.
3. **Given** a routine rotation, **When** the new key is generated, **Then** tokens signed with the previous key are accepted for one more hour and then refused.
4. **Given** a key that may have leaked, **When** a team member or admin chooses to revoke immediately, **Then** the previous key and all the host's embed sessions stop working at once.
5. **Given** a team member choosing a category, **When** they pick one the team cannot create topics in, **Then** the change is refused even if submitted outside the page.
6. **Given** a member of one host's team, **When** they try to open or change another host, **Then** they are refused.
7. **Given** a member removed from the group, **When** they next act on the host page or moderate, **Then** they are refused.

---

### User Story 5 - The host team moderates its comments (Priority: P2)

A reader flags a comment under a Culture article. The desk sees the flag, hides the comment and closes the topic for the night, without a forum moderator.

**Why this priority**: Commenting at scale needs moderation by the people closest to it. Staff can moderate during early beta.

**Independent Test**: Flag one comment on a host's article and one on an ordinary topic in the same category; the team can see and handle only the first.

**Acceptance Scenarios**:

1. **Given** a flagged comment on a host's article, **When** a team member opens the review queue, **Then** they can see and resolve the flag.
2. **Given** a host's article, **When** a team member moderates it, **Then** they can hide and delete comments, and close, pin and unlist the topic.
3. **Given** a topic in the same category that is not the host's article, **When** a team member views it, **Then** they have no moderation powers there.
4. **Given** the host's category changes, **When** a team member opens an earlier article, **Then** they can still moderate it, and have gained nothing over other topics in the new category.
5. **Given** a host is deleted or loses its team, **When** a former team member tries to moderate its articles, **Then** they are refused, and any moderation rights they hold for other reasons are unchanged.

---

### User Story 6 - Articles are open for comments when published (Priority: P2)

A team sets its feed. New articles get topics without anyone visiting first, and the host page explains what happened when the feed fails.

**Why this priority**: It resolves a recurring source of tickets, but articles still get topics on first visit without it.

**Independent Test**: Publish an entry in a test feed and see its topic appear within one checking interval; break the feed and see why on the host page.

**Acceptance Scenarios**:

1. **Given** a working feed, **When** a new entry whose link belongs to the host appears, **Then** a topic is created in the host's category within one checking interval.
2. **Given** an entry whose link, or final address after redirects, does not belong to the host, **When** the feed is checked, **Then** it is skipped.
3. **Given** a changed entry, **When** the feed is checked, **Then** the existing topic's first post is updated and no duplicate is created.
4. **Given** a failing feed, **When** a team member opens the host page, **Then** they see the time, HTTP status, entry count and the first 2,000 characters of the response as plain text.

---

### User Story 7 - An intranet blog (Priority: P3)

Northwind's forum and engineering blog are both inside its private network. An admin approves the blog's internal address once; the blog's team then marks the host as intranet and manages its feed.

**Why this priority**: Required by one design partner; other hosts do not depend on it.

**Independent Test**: With one approved internal address, import from it successfully and confirm that every other internal address stays unreachable.

**Acceptance Scenarios**:

1. **Given** an internal address approved by an admin, **When** the team ticks **Intranet host** and sets a feed on it, **Then** new posts and their images are imported within one checking interval.
2. **Given** an address that is not approved, **When** a team member ticks **Intranet host** or sets a feed there, **Then** the page explains that an admin must approve it, and no request is made to it.
3. **Given** an approved feed that redirects to an unapproved internal address, **When** it is checked, **Then** the redirect is not followed and nothing from that address appears in the feed status.

---

### User Story 8 - Host reporting (Priority: P3)

A desk sees how its conversations are doing and downloads a commenter list it can match with its subscriber system.

**Why this priority**: Useful for judging success, but not needed for the conversation itself.

**Independent Test**: Post comments from several readers, then compare the host page and the downloaded list with the known activity.

**Acceptance Scenarios**:

1. **Given** recent comments, **When** a team member opens the host page, **Then** they see comments per article and active commenters for the last 30 days.
2. **Given** a chosen period, **When** a team member downloads the commenter list, **Then** it has one row per commenter with only the columns in FR-046, and no email or IP address.
3. **Given** a commenter who did not come through this host's sign-in, **When** they appear in the list, **Then** their host reader id is blank.

### Edge Cases

- **Topic closed, archived, deleted or converted to a message**: no comment is accepted, even though category posting permission is not required.
- **Suspended, silenced or not-yet-approved account**: the reader can read what the account may read, but cannot comment; the embed says commenting is unavailable.
- **Forum closed to new accounts, invitation-only, or the email is blocked**: no account is created; the reader sees the visitor view with an explanation.
- **Email changes in a later token**: the reader stays linked to the same account and the account's email is not changed.
- **Linked account deleted**: the link goes with it; the next token is treated as a first visit.
- **Several devices or simultaneous first visits**: exactly one account and one link result.
- **Matching account is staged, inactive or never confirmed**: it is treated as an existing account and needs confirmation.
- **Unconfirmed reader at a second host**: the email now matches an existing account, so confirmation is required there too.
- **Same person on two hosts**: links are per host; one host's token is never valid for another.
- **Two host entries share a host name**: the token is accepted only for the entry whose key signed it, and only for that entry's articles.
- **Article address not yet imported**: the embed shows today's loading state, then the comment box once the topic exists.
- **Feed too large, malformed, slow or hostile**: the check stops within its limits, reports the error and does not delay other hosts.
- **More than 100 new entries**: the first 100 are handled and the rest wait for later checks.
- **Team group deleted**: the host has no team; admins keep control, and the host page says so to them.
- **Feature switched off**: tokens, embed sessions, team pages, team moderation and feed checks stop; embeds return to today's read-only behaviour. Existing comments and accounts remain.

## Requirements *(mandatory)*

### Functional Requirements

#### Reader sign-in

- **FR-001**: The embed script MUST accept a reader token from the host page. A token carries the host, the host's reader id, an email, an issue time and an expiry, and optionally a name and avatar address.
- **FR-002**: The system MUST accept a token only if it is signed in the published format with the current key (or previous key within its grace hour) of the host it names, is within its validity period, has a lifetime no longer than `embed_reader_token_max_age_hours` (default 24, maximum 168), and is used on that host's own articles. Anything else MUST be treated as no token.
- **FR-003**: The system MUST remember the link between a host's reader id and a forum account. Once linked, the reader id determines the account and the token's email is not used to choose another.
- **FR-004**: When no link exists and no account has the token's email, the system MUST create an account from the token's name and email, link it, and let the reader comment without a further step. The comment box MUST tell the reader, before their first comment, that an account was created and that the host can see their host reader id alongside their username. Existing forum rules on registration, approval, blocked emails and usernames MUST apply.
- **FR-005**: When no link exists and an account already has the token's email, the system MUST require account confirmation before linking. Until then it MUST NOT show the account's details, create a second account, or allow any action as that account. This applies to every account, including staff.
- **FR-006**: The confirmation page MUST name the host, explain that the host will be able to sign the reader in to its embedded comments as this account and see their host reader id alongside their username, and let the reader decline. It MUST let the reader approve this host only (the default) or all of the forum's embeddable hosts.
- **FR-007**: Confirmation links MUST be single-use and expire within one hour. The system MUST send no more than 3 confirmation emails per account per day across all hosts.
- **FR-008**: An email supplied only by a host MUST be sufficient for commenting in the embed but MUST NOT count as proof of ownership elsewhere. In particular, it MUST NOT add the account to groups that admit members by email domain until the account's owner completes confirmation.
- **FR-009**: If someone proves ownership of a host-created account other than through that host's embed, the host's link MUST be suspended until they approve it under FR-006.
- **FR-010**: Members MUST be able to see and remove their host links in their account preferences. Removal MUST take effect immediately.
- **FR-011**: The avatar from the token MUST be used when an account is created and updated when it changes, but only for accounts created by that host's sign-in and only until the reader sets their own. A linked existing account's avatar, name, username and email MUST NOT be changed by a token.
- **FR-012**: An embed session MUST be usable only for reading, commenting, and editing or deleting the reader's own comments on that host's articles. It MUST NOT confer a forum login, staff or moderator powers, or access to private account information, whatever the account's role.
- **FR-013**: A reader token or embed session alone MUST NOT produce a full forum session. **Open full discussion** MUST open the topic directly when the browser is already signed in as the linked account, and otherwise require account confirmation once in that browser before landing on the topic. The forum's own sign-in protections, including two-factor authentication, MUST apply.
- **FR-014**: **Open full discussion** MUST NOT silently replace a session belonging to a different account.
- **FR-015**: Visitors MUST see the embed as today, plus a **Sign in to comment** button when commenting is on and the host has a sign-in URL or the page supplies its own sign-in handler. Sign-in URLs MUST be ordinary web addresses.
- **FR-016**: Reader sign-in MUST work with third-party cookies blocked and without a browser storage prompt.
- **FR-017**: Reader tokens and comments MUST pass between the host page and the embed only when each side has verified the other is the expected site. Tokens and keys MUST NOT appear in addresses or logs.

#### Comments

- **FR-018**: A comment box MUST appear for a signed-in host reader when commenting is on for the host, the account meets `embed_comment_box_min_trust_level` (default 0), the reader can read the article's category, and the topic is open. The same conditions MUST be enforced again when a comment is submitted.
- **FR-019**: The system MUST determine for itself that the comment's topic is an article of the token's host. A topic named by the browser MUST NOT be trusted.
- **FR-020**: Host readers MUST be able to comment without the category's reply or create permission. This is the only forum posting rule waived: account restrictions, topic state, slow mode, length, rate limits, watched words, spam checks and approval queues MUST all apply.
- **FR-021**: Comments MUST support Markdown. Uploads, reactions, polls and nested replies are not offered in the embed.
- **FR-022**: After a successful submission the embed MUST show the refreshed list, limited to what the reader may see. A comment held for approval MUST be reported to its author as pending. A failed submission MUST keep the reader's text and say why.
- **FR-023**: Readers MUST be able to edit and delete their own comments on the host's articles in the embed for as long as the forum would allow.

#### Members-only articles

- **FR-024**: Comments on an article in a restricted category MUST be shown only to readers whose linked account can currently read that category. Access MUST be checked on every load and every submission.
- **FR-025**: Everyone else MUST receive only the comment count and the teaser. The teaser MUST be given only for a host's articles; any other restricted topic MUST be refused as today.
- **FR-026**: Content produced for a signed-in reader MUST NOT be stored in or served from any cache shared with other people. The shared one-minute cache MUST hold only the visitor version.

#### Host teams

- **FR-027**: Admins MUST be able to name, change or clear one team per host; one group can be the team of several hosts. Only admins can create or delete hosts, change their address or allowed paths, or name teams.
- **FR-028**: A group MUST NOT be a host team if people can enter it without an owner's or admin's decision: automatic groups, groups open to self-joining, and groups that admit members by email domain. The same settings MUST be blocked on a group while it is a host team.
- **FR-029**: Team members MUST see their hosts under **Embedding** in the user menu, and only current team members and admins can view or change a host page. Every action MUST be checked against current membership.
- **FR-030**: Team members and admins MUST be able to generate and rotate the sign-in key, turn commenting on or off, and set the sign-in URL, feed URL, intranet option (subject to FR-041) and category.
- **FR-031**: Keys MUST be generated by the system, shown once, and stored so that they are not readable from the interface, exports or logs.
- **FR-032**: Routine rotation MUST keep the previous key valid for one hour. Sessions already established run until their own token expires, and only for the reader who established them. An immediate-revocation option MUST end the previous key and all the host's embed sessions at once.
- **FR-033**: When an admin changes or clears a team, the system MUST warn that former members may still hold the key and offer immediate revocation. Deleting a host MUST invalidate its keys, links and sessions.
- **FR-034**: The categories offered to a team MUST be those in which the team group itself can create topics; an individual member's wider rights MUST NOT extend the list. A category change MUST affect new articles only.

#### Host team moderation

- **FR-035**: Team members MUST be able to hide and delete comments, close, pin and unlist topics, and handle flags and comments awaiting approval in the review queue, on their host's articles.
- **FR-036**: These powers MUST apply only to the host's own articles that the member can read. They MUST NOT extend to other topics in the category, and choosing a category MUST NOT grant moderation over it.
- **FR-037**: These powers MUST follow team membership and the host: they continue for earlier articles when the category changes and end when the member leaves, the team changes or the host is deleted. Rights held through other roles MUST be unaffected.
- **FR-038**: No host team view, including the review queue, MUST show a member's email or IP address.

#### Article feed

- **FR-039**: When a feed is set, the system MUST check it every `embed_feed_poll_minutes` (default 15, minimum 5), accepting RSS 2.0, Atom 1.0 and sitemaps up to 5 MB, with at most 100 new entries per check. New entries MUST create topics and changed entries MUST update the first post, only when both the link and the final article address belong to the host.
- **FR-040**: The host page MUST show the last check's time, HTTP status, entry count and first 2,000 characters of the response, always as plain text.
- **FR-041**: The system MUST NOT contact private or internal network addresses on behalf of a host, except exact addresses an admin or the site operator has approved, and only for a host marked **Intranet host**. A host team cannot approve addresses. Approval MUST NOT be possible for addresses that refer to the forum server itself or to cloud infrastructure services.
- **FR-042**: The protection in FR-041 MUST cover feeds, articles, article images and avatars, and every redirect. Marking a host as intranet MUST NOT weaken any other check, such as certificate verification, size or time limits.
- **FR-043**: One host's slow or failing feed MUST NOT delay checks for others.

#### Reporting and logging

- **FR-044**: The host page MUST show comments per article and active commenters over the last 30 days, and totals for comments, commenters, readers signed in and the percentage who continued on the forum.
- **FR-045**: Team members and admins MUST be able to download the commenter list for a chosen period, covering only the host's articles.
- **FR-046**: The commenter list MUST contain only: username, name, avatar address, host reader id (for readers linked through this host), `comments_count` and `last_commented_at`. Values MUST be made safe to open in a spreadsheet.
- **FR-047**: The staff action log MUST record team changes, key generation, rotation and revocation, settings changes (with the changed fields but never key values), internal address approvals, and commenter list downloads, each with who acted. Host team moderation MUST appear in the staff action log and review history.
- **FR-048**: The system MUST limit the rate of token sign-ins, account creation and comment submissions per host, and record which host an account and an embedded comment came through, so staff can trace and stop misuse of a key.

#### Rollout

- **FR-049**: The feature MUST be off by default behind `embed_conversations_enabled`. With it off, or for a host with no team, key or commenting, existing embeds MUST behave as today.
- **FR-050**: At general availability, admins of sites with embeddable hosts MUST see a notice pointing to the host team setting.
- **FR-051**: Token-signing examples MUST be published for Node, PHP and Python, and MUST make clear that tokens are created on the host's server and that the key must never reach the browser.

### Permissions

| Action | Visitor | Host reader | Host team | Admin |
|---|---|---|---|---|
| Read comments, open category | Yes | Yes | Yes | Yes |
| Read comments, restricted category | Teaser | If their account can read it | If their account can read it | Yes, when signed in on the forum |
| Comment; edit and delete own | No | On that host's articles | As a host reader | As a host reader |
| Manage host settings and key; see reports | No | No | Own hosts | All |
| Moderate | No | No | Own hosts' articles | As today |
| Create or delete hosts, name teams, approve internal addresses, change settings | No | No | No | Yes |

### Key Entities

- **Host**: an embeddable host entry with its address, category, team, commenting state, sign-in URL, feed, intranet mark and last feed result.
- **Sign-in key**: a host's current secret and, briefly, its previous one.
- **Reader link**: connects one host's reader id to one forum account; records whether the owner confirmed it and whether the host created the account. Unique per host and reader id.
- **Embed session**: a temporary, host-limited recognition of a reader, ending no later than the token that began it.
- **Host's article**: the connection between a topic and the host its article address belongs to; the basis for commenting, moderation and reporting.
- **Approved internal address**: an exact internal address an admin or operator allows intranet hosts to use.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On partner sites, at least 8% of readers who start to join a conversation go on to comment, up from 3.1%.
- **SC-002**: A linked reader, or one new to the forum, can comment without leaving the article, with no prompt or extra sign-in, in current Safari, Firefox and Chrome.
- **SC-003**: An existing member confirms their account at most once per host, in under 2 minutes, and no reader ends up with a second account for the same email.
- **SC-004**: 95% of comment pages are ready in under 300 ms, including at 40,000 views per minute of a single article, and visitor traffic to it causes no more than about one fresh page preparation per minute for each page variant.
- **SC-005**: In testing across member, non-member and visitor, in any order, restricted comments are never shown to someone who cannot read the category.
- **SC-006**: In testing, someone holding a host's key and a member's email cannot comment as that member without their confirmation, and cannot open a forum session as them in any case.
- **SC-007**: A new host team completes setup (key, commenting, sign-in URL, feed, category) in under 10 minutes without an admin, once the host and team exist and any internal address is approved.
- **SC-008**: 95% of new feed entries are open for comments within one checking interval plus 2 minutes.
- **SC-009**: No host team page, queue or download contains a member's email or IP address supplied by the forum.
- **SC-010**: Support tickets tagged `embedding` fall by 50% within two quarters of general availability.

## Assumptions

### Decisions that differ from the PRD

These were made without the PM, engineering lead or partners available. Each keeps the PRD's goal and changes the mechanism where the PRD's own goals conflict or the current product would not behave as described. **D1, D2, D3 and D4 change what partners were told and should be reviewed with Sofia Lindqvist and Arjun Mehta before planning is final.**

| # | PRD says | This specification | Why |
|---|---|---|---|
| D1 | Link automatically to any account with the token's email (FR-2) | One-time confirmation by the account's owner (FR-005 to FR-007) | Any host team member can generate a key and sign a token with any email. Automatic linking would let an outside agency act as any member, including an admin. Members keep one account; the cost is one step, once. |
| D2 | A token is exchanged for a full forum session (FR-4, §7.3) | The forum itself confirms the reader once per browser (FR-013) | Otherwise key holders could open readers' accounts, including messages, email and IP history, contrary to G5. The proposed exchange inside the iframe also depends on the third-party cookies that Safari and Firefox block. |
| D3 | Host team ticks **Intranet host** and address checks are switched off (FR-17, §7.5) | An admin or operator first approves the exact address (FR-041, FR-042) | With checks off, any team could point a feed at internal services and read 2,000 characters of the reply on the host page, which is most serious on shared hosting. Switching off the first check would also not work alone, as a second check still refuses private addresses at connection time. The product already has a list of allowed internal hosts. |
| D4 | Commenter list has the admin user export's columns (FR-19) | Six columns, no contact data (FR-046) | That export includes primary and secondary emails and IP address, contrary to G5 and the DPO's beta condition. The host's own reader id still lets desks match subscribers. |
| D5 | Team becomes a moderation group of the host's category (§7.4) | Powers cover only the host's articles (FR-035 to FR-037) | Teams choose their category, so choosing one would make them moderators of everything in it. They would also lose earlier articles on a category change. Category moderation is off by default as well. |
| D6 | Reader versions use the existing shared page cache (§7.2) | Only the visitor version is shared (FR-026) | That cache does not distinguish readers by token, so a member's view of restricted comments could be served to visitors. |
| D7 | Comment goes to the topic the browser names, with permission checks skipped (§7.3) | Topic is verified and only the category posting permission is waived (FR-019, FR-020) | Otherwise a reader could post to, and receive the contents of, any topic, including private ones. |
| D8 | Host readers can comment on any article (FR-7) | They must be able to read it (FR-018) | "Members can join this conversation" and G4 imply that non-members cannot. |
| D9 | Avatar follows the token whenever it changes (FR-3) | Only for host-created accounts, until the reader sets their own (FR-011) | G2 promises existing members the same avatar everywhere. |
| D10 | Host-supplied email is treated as confirmed (FR-2) | Sufficient for embedded commenting only (FR-008, FR-009) | Otherwise a key holder could enter groups that admit by email domain, or prepare an account in someone else's name. |

### PRD open questions

- **Rotation and sessions**: existing sessions run to expiry, as the PRD leans, with a separate immediate revocation for leaks (FR-032).
- **Name on moderation notices**: "the moderators". It avoids exposing team structure while partners are split.
- **Feed backfill through pagination**: not in v1.
- **WordPress packaging**: outside this repository; this feature supplies the token format and PHP example only.

### Other assumptions

- The PRD's token table says 24 hours at most while the setting allows 168; the setting governs.
- Host-created accounts begin at the forum's default trust level and follow its normal rules.
- "Active commenters" means distinct accounts with at least one visible comment in the period. SC-001 uses the PRD's 3.1% baseline; its exact denominator must be fixed before beta.
- Hosts verify their readers' emails and keep keys on their servers. Someone holding a key can still comment as a reader who has approved that host; this remaining risk is accepted and is limited by host-only sessions, removal of links, revocation and logging.
- Because existing accounts need confirmation, a key holder can learn that an email has a forum account. This is accepted, and slowed by the per-host limits.
- Sharing the host's own reader id beside a username is assumed acceptable to partners' data protection officers because the reader is told (FR-004, FR-006); Meridian's DPO should confirm before beta.
- Whoever controls a host site controls the content imported from it, as today.
- Embedded comments use today's display order, page limit and `className` option. The full-app embed mode is unchanged.

### Dependencies

- Existing embedded comments and article import, groups, category permissions, review queue, staff action log and account email delivery.
- Host sites must be able to sign tokens on their own server. The WP Discourse plugin change is delivered separately.
- Northwind's admin must approve the blog's internal address, and any separate internal image address, before Story 7 can be used.

### Out of scope

- Reactions, likes, polls, uploads and nested replies in the embed; new per-host themes; chat embeds; feed backfill.
