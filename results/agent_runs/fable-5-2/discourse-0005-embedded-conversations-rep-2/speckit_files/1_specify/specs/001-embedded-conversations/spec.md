# Feature Specification: Embedded Conversations

**Feature Branch**: `001-embedded-conversations`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD — Embedded Conversations: sign in, comment and moderate right inside embedded Discourse comments (v1.2, approved for build). Readers signed in on a host site are signed in to the embed and comment under the article; each embeddable host gets a host team that sets up, runs and moderates its own host; members-only articles keep members-only comments. Ships in core behind `embed_conversations_enabled` (off by default)."

## Overview

Embedded comments are read-only today: to join in, a reader must leave the article, open the forum, sign up or sign in, and find the topic again. Only 3.1% of those who click through go on to post.

Embedded Conversations turns the embed into the place where the conversation happens:

- A reader who is signed in on the host site (the newspaper, the company blog, the course platform) is recognised in the embed and comments right under the article.
- Each embeddable host has a **host team** — an ordinary forum group named by an admin — that runs the host without filing tickets with forum admins: its sign-in key, article feed, target category, commenting switch, and moderation of the comments under its articles.
- Comments on an article that lives in a read-restricted category are shown only to readers who can read that category.

Two properties frame every requirement below:

- **Host teams are not staff.** They are regular members, often from another organisation (an outside agency). Nothing a host team can do, or can make the forum do by holding a sign-in key, may give it more than its own host: not another member's account, not other parts of the forum, not the forum's private network, not members' contact data.
- **Readers' details stay with the forum.** Host teams see what readers wrote and their public profile. They never receive a member's email address or IP address.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A host reader comments under the article (Priority: P1)

Ana is signed in on the host site and opens an article. The host's page hands the embed a reader token signed for her. The embed shows the comments and a comment box labelled "Commenting as **ana_k**". She writes a comment and it appears at once, without a new tab, a second sign-up or a cookie prompt.

**Why this priority**: This is the core value of the feature (G1) and the most-requested embedding capability. Everything else builds on a reader being recognised in the embed.

**Independent Test**: With commenting on for a host that has a sign-in key, load an article page with a valid reader token for a reader new to the forum; an account is created, the comment box appears, and a submitted comment shows up in the embed and on the forum topic under that account.

**Acceptance Scenarios**:

1. **Given** a host with a sign-in key and commenting on, and a reader with no forum account, **When** the article loads with a valid reader token, **Then** a forum account is created for the reader, the reader is linked to it, and the comment box shows "Commenting as" with the new username.
2. **Given** a signed-in host reader, **When** they submit a comment, **Then** it appears in the embed immediately and in the forum topic under their account, and is subject to the post length, rate limits, spam and watched-word checks and approval queues that apply to that account on the forum.
3. **Given** a reader whose token has expired, has a bad signature, names another host, or has a lifetime longer than the configured maximum, **When** the article loads, **Then** the reader is treated as a visitor and no account or link is created.
4. **Given** a reader with a valid token for host A, **When** they try to submit a comment to a topic that is not an article of host A (another host's article, an ordinary forum topic, a private message, a topic in a staff-only category), **Then** the comment is rejected and nothing is posted.
5. **Given** a signed-in host reader, **When** commenting is off for the host, or the article's topic is closed, archived or deleted, or the reader's account is suspended, silenced or below the configured minimum trust level, **Then** no comment box is shown and any attempt to submit is rejected.
6. **Given** a visitor (no reader token), **When** the article loads on a host with commenting on, **Then** they see the comments as today plus a **Sign in to comment** button that leads to the host's sign-in page or invokes the page's own sign-in callback.
7. **Given** a reader's own comment in the embed, **When** they edit or delete it within the period the forum would allow, **Then** the change is applied; they can never edit or delete another person's comment.
8. **Given** the feature setting is off, **When** an article loads with a reader token, **Then** the embed behaves exactly as it does today and all new sign-in, commenting and host-page capabilities are unavailable.

---

### User Story 2 - An existing forum member keeps one identity (Priority: P1)

Ana already has a forum account under the same email she uses on the host site. She must end up commenting as that account — same username, avatar, badges and trust level — and never get a second account. Because the people holding the host's sign-in key are not forum staff, the forum must also be sure that it is really Ana, not just someone who can issue a token carrying her email address.

**Why this priority**: One identity (G2) is a design-partner condition ("learners who are already on the forum must not end up with a second account"). Linking a token to an existing account is also the point where the feature could hand a member's account — including an admin's — to whoever holds a host key, so it must be right from the first release.

**Independent Test**: Issue a reader token carrying the email of an existing member; the member is asked once to confirm the link, and after confirming comments as their existing account. Issue a token carrying an admin's email; the admin account is never signed in through it.

**Acceptance Scenarios**:

1. **Given** a forum account already exists with the token's email, **When** the reader's token is used for the first time, **Then** no second account is created, the reader is not yet signed in as that account, and the account's owner is asked to confirm the link once (a confirmation sent to the account's own email address, or confirmation while signed in on the forum).
2. **Given** the owner has confirmed the link, **When** the reader loads any article of that host with a valid token, **Then** they comment as their existing account with its username, avatar, badges and trust level, with no further confirmation.
3. **Given** a link has not been confirmed, **When** the reader loads an article, **Then** they can read as a visitor and see a short explanation of how to finish connecting their account; they cannot comment, read members-only comments or obtain a forum session as that account.
4. **Given** a token carrying the email of an admin or moderator account, **When** it is used, **Then** the staff account is never signed in to the embed or the forum through the token, and the reader is told to sign in on the forum directly.
5. **Given** a reader already linked to an account, **When** a later token for the same host reader carries a different email, name or avatar, **Then** the reader stays linked to the same account, and the account's email is not changed.
6. **Given** an account that existed before it was linked, **When** tokens carry a name or avatar, **Then** the member's own name and avatar on the forum are left as they are.
7. **Given** an account created from a reader token, **When** the token's avatar address changes, **Then** the account's avatar is updated from it; if the image cannot be fetched or is not an acceptable image, sign-in still succeeds and the previous avatar is kept.
8. **Given** an account created from a reader token, **When** it is created, **Then** it receives no privilege that the forum grants on the strength of a verified email address (automatic group membership by email domain, pending invitations, elevated roles tied to an address) until the reader has verified that address with the forum directly.

---

### User Story 3 - Members-only articles keep members-only comments (Priority: P2)

A publisher puts subscriber-only articles in a category that only subscribers can read. A subscriber sees the comments and the comment box under such an article; everyone else sees only "40 comments — Members can join this conversation".

**Why this priority**: It unlocks subscriber content for publishers (G4), and a mistake here leaks restricted content to the public at front-page scale.

**Independent Test**: Load the same members-only article as a subscriber, as a signed-in reader who is not a subscriber, and as a visitor, alternating rapidly; only the subscriber ever sees comment content.

**Acceptance Scenarios**:

1. **Given** an article whose topic is in a read-restricted category, **When** a signed-in reader whose forum account can read that category loads it, **Then** they see the comments and, if commenting is on, the comment box.
2. **Given** the same article, **When** a visitor or a signed-in reader who cannot read the category loads it, **Then** they see only the comment count and the teaser — no comment text, authors, avatars or excerpts — and cannot submit a comment.
3. **Given** a subscriber has just loaded the article, **When** a visitor loads the same article within the following minute (or at any other time), **Then** the visitor still sees only the count and teaser; a response prepared for one reader is never served to another.
4. **Given** a reader is added to or removed from the category's groups, **When** they next load an article, **Then** what they see reflects their current access, even if their reader token and embed session were issued before the change.

---

### User Story 4 - A host team sets up and runs its host (Priority: P2)

Tom leads the Culture desk. The admin has named his group as the team for the Culture host. Tom opens **Embedding** in his user menu, picks his host, generates the sign-in key, copies it to the CMS, turns on commenting, sets the sign-in address and the article feed, and later picks a new category for new articles — all without a forum admin.

**Why this priority**: Self-service (G3) is what makes the feature workable for publishers with many hosts and two admins. It depends on stories 1–2 for its value.

**Independent Test**: As a non-staff member of a host's team, complete setup on the host page end to end; as a member of a different team, and as an ordinary member, confirm that the same host cannot be seen or changed.

**Acceptance Scenarios**:

1. **Given** an admin editing a host in Admin > Embedding, **When** they name a group as the host team, **Then** members of that group see the host under **Embedding** in their user menu; a host has at most one team and a group may be the team of several hosts.
2. **Given** a host team member on their host page, **When** they generate or rotate the sign-in key, **Then** the key is shown exactly once and can never be displayed again; after a rotation the previous key keeps working for one hour and then stops.
3. **Given** a host team member, **When** they turn commenting on or off, set the sign-in address, set the feed address or choose a category, **Then** the change takes effect and is recorded in the staff action log with the actor and the changed fields, never including a key.
4. **Given** a member who is not on the host's team and is not an admin, **When** they try to view or change that host by any route, including by guessing its identifier, **Then** they are refused in the same way as for a host that does not exist.
5. **Given** a host team member choosing a category, **When** the list is offered, **Then** it contains only categories in which the team is allowed to create topics, and a choice outside that list is rejected.
6. **Given** a member is removed from the team group, **When** they next use the host page or a team moderation tool, **Then** they are refused.
7. **Given** a host team member, **When** they look for the host's domain, its allowed paths, its team, or the **Intranet host** approval, **Then** these are shown read-only; only admins can change them.
8. **Given** a sign-in key is believed to be compromised, **When** a team member or admin chooses to revoke it, **Then** the key and any previous key stop working immediately and readers' embed sessions for that host end.

---

### User Story 5 - A host team moderates the comments under its articles (Priority: P3)

A reader flags a comment under a Culture article. The flag appears in the review queue for the Culture desk, who hide the comment and close the topic for the night. Forum moderators need do nothing.

**Why this priority**: It removes a recurring load from forum staff, but the feature is already usable when staff moderate as they do today.

**Independent Test**: As a non-staff host team member, handle a flag on a comment under one of the host's articles; then try the same tools on a topic in the same category that is not one of the host's articles and confirm they are not available.

**Acceptance Scenarios**:

1. **Given** a flagged comment under one of a host's articles, **When** a host team member opens the review queue, **Then** they see the flag and can act on it.
2. **Given** a host's article topic, **When** a host team member uses hide, delete, close, pin or unlist, **Then** the action succeeds and is recorded in the staff action log and review history.
3. **Given** a topic that is not an article of one of the member's hosts — even one in the same category — **When** the member tries to moderate it or see its flags, **Then** they have no more ability than any other member with their forum permissions.
4. **Given** a host team member using any moderation or reporting view provided through this feature, **When** they look at a reader, **Then** they see the reader's public profile and never an email address or IP address.
5. **Given** a host is deleted, loses its team, or changes category, **When** the change is saved, **Then** the former team loses the moderation rights it held because of that host, moderation rights that staff granted independently are left untouched, and the team keeps moderating the host's earlier articles after a category change.

---

### User Story 6 - New articles open for comments as soon as they are published (Priority: P3)

The team sets the section's feed address. The forum checks it regularly and creates a topic for each new article, so comments are open before anyone visits. The host page shows what happened on the last check, so the team can fix a broken feed themselves. A company whose blog lives on its private network can use the feature once its admin has approved the host as an intranet host.

**Why this priority**: It addresses a real support burden, but articles still get their topic on first visit as today.

**Independent Test**: Set a feed for a host, publish an entry, and see a topic within one polling interval; set a feed address that points at an internal or unrelated address and see it refused with a clear status and no content shown.

**Acceptance Scenarios**:

1. **Given** a host with a feed address, **When** a new entry appears whose link belongs to the host, **Then** a topic is created in the host's category within one polling interval; entries whose links do not belong to the host are ignored.
2. **Given** an entry that has changed since it was imported, **When** the feed is next checked, **Then** the first post of that host's article topic is updated; a feed can never alter a topic that is not an article of its own host.
3. **Given** a feed check has run, **When** a team member opens the host page, **Then** they see the time, the status, the number of entries and the first 2,000 characters of the response, displayed as plain text.
4. **Given** a host that is not admin-approved as an intranet host, **When** its feed address, any redirect from it, an article link or an image in an article resolves to a private, loopback, link-local or otherwise internal address, **Then** the request is not made (or is abandoned), the check is recorded as blocked, and no part of any response is stored or shown.
5. **Given** a host team member, **When** they try to set a feed address that is not a web address on the host's own domain, **Then** it is rejected.
6. **Given** an admin has approved a host as an intranet host, **When** the feed is checked and articles are imported, **Then** the forum can reach that host's own domain on the private network, and still cannot be pointed at any other internal address.
7. **Given** a feed larger than 5 MB, one that does not respond in time, or one that is not valid RSS, Atom or sitemap content, **When** it is checked, **Then** the check stops, the status explains why, no topics are created, and the forum's other work is unaffected.

---

### User Story 7 - Continue on the forum already signed in (Priority: P3)

Ana clicks **Open full discussion**. The forum opens on the topic in a new tab and she is already signed in as `ana_k`, so she can like, react and reply in full.

**Why this priority**: A convenience on top of commenting; without it the reader can still open the topic and sign in normally.

**Independent Test**: As a signed-in host reader, click **Open full discussion** and arrive on the topic signed in as the same account; repeat for a staff account and an account with two-factor sign-in and arrive on the topic not signed in.

**Acceptance Scenarios**:

1. **Given** a signed-in host reader, **When** they click **Open full discussion**, **Then** the topic opens on the forum with them signed in as the same account.
2. **Given** the reader's account is staff, or has two-factor sign-in enabled, **When** they click **Open full discussion**, **Then** the topic opens and they are asked to sign in on the forum in the usual way.
3. **Given** the browser already has a forum session for a different account, **When** the reader clicks **Open full discussion**, **Then** the existing session is not silently replaced.
4. **Given** the hand-off has been used once, or more than a few minutes have passed, **When** the same hand-off is presented again, **Then** it is refused.
5. **Given** another website, **When** it tries to start the hand-off without the reader's click in the embed, **Then** no forum session is created or changed.

---

### User Story 8 - A host team sees how its host is doing (Priority: P4)

The team sees comments per article and active commenters for the last 30 days on the host page, and downloads a commenter list to match against its subscriber records.

**Why this priority**: Useful for desks, not needed for commenting or moderation to work.

**Independent Test**: With comments from several readers on a host's articles, open the host page and download the list; verify the counts, and that no file column or page element contains an email or IP address.

**Acceptance Scenarios**:

1. **Given** a host with comments in the last 30 days, **When** a team member opens the host page, **Then** they see comments per article and the number of active commenters.
2. **Given** a team member downloads the commenter list for a period, **When** the file is opened, **Then** it has one row per person who commented on the host's articles in that period, with their username, display name, the host's own reader identifier where the person is linked to this host, the number of comments and the time of the last comment.
3. **Given** any commenter list, **When** its contents are inspected, **Then** it contains no email address, IP address or other non-public account detail, for any member.
4. **Given** a download, **When** it completes, **Then** it is recorded in the staff action log with the actor, the host and the period.

---

### Edge Cases

- **Two tabs, first visit**: two requests arrive at once for a reader new to the forum — exactly one account and one link result.
- **Same email, second host**: a reader linked through host A arrives with a token from host B carrying the same email — host B's link needs the account owner's confirmation like any other link to an existing account, including when the account was originally created through host A.
- **Token names a host that has no key, or a key that has been revoked**: treated as a visitor.
- **Token issued in the future, or without issue or expiry times**: rejected.
- **Reader's account is suspended, silenced, deactivated, anonymised or awaiting approval**: the reader reads as a visitor and cannot comment or obtain a forum session; the effect is immediate even mid-session.
- **Account deleted, anonymised or merged**: its reader links are removed or follow the merge, and the reader starts afresh on the next visit.
- **Host deleted**: its key, links and sessions stop working; its article topics and comments remain on the forum.
- **Token email is blocked by the forum's sign-up rules** (blocked address or domain): no account is created and the reader sees a neutral message.
- **Name in the token is empty, very long, or contains markup**: a valid username is still suggested and the name is always displayed as text.
- **Team group becomes freely joinable or is deleted**: the host is left without an effective team until an admin resolves it; nobody gains team rights by joining on their own.
- **Category chosen by the team is later deleted or the team loses create permission there**: the host page shows the problem and new articles are not imported until a valid category is chosen.
- **Team changes the category from members-only to public (or back)**: only new articles are affected; existing article topics stay where they are and keep their visibility.
- **Sign-in address is not a plain web address**: rejected when saved; the button never runs script or opens anything else.
- **Embed loaded on a page that does not belong to the host**: the reader token is not accepted there and the comment box is not offered.
- **Feed lists thousands of new entries**: at most 100 are imported per check; the rest follow on later checks.
- **Feed answers with an error page**: the status and excerpt show it; a failing feed does not delay other hosts' feeds.
- **Commenter list contains a name beginning with a spreadsheet formula character**: the value is exported so that it is not run as a formula.
- **Comment contains an upload or other non-goal content**: not accepted from the embed.

## Requirements *(mandatory)*

### Functional Requirements

#### Availability and configuration

- **FR-001**: The whole feature MUST be controlled by an admin-only setting `embed_conversations_enabled`, off by default. While it is off, embedded comments MUST behave exactly as today and every new capability (reader sign-in, commenting, host pages, feed checks, hand-off) MUST be unavailable.
- **FR-002**: Admins MUST be able to configure: maximum reader token lifetime (`embed_reader_token_max_age_hours`, default 24, maximum 168), feed polling interval (`embed_feed_poll_minutes`, default 15, minimum 5) and the minimum trust level for the comment box (`embed_comment_box_min_trust_level`, default 0). Only admins can change these.
- **FR-003**: Existing embeddable hosts MUST keep working unchanged until an admin names a team; commenting MUST be off for every host until a team member or admin turns it on.
- **FR-004**: When the feature becomes generally available, admins of sites that have embeddable hosts MUST see a notice pointing to the host team option.

#### Reader sign-in

- **FR-005**: A host site MUST be able to sign a reader in by passing a reader token to the embed. The token carries the host, the reader's identifier on the host site, the reader's email, optionally a display name and avatar address, and issue and expiry times, and is signed with the host's sign-in key.
- **FR-006**: The system MUST accept a reader token only if all of the following hold: it is signed, with the one supported signing method, by the current key of the host it names (or that host's previous key during the rotation grace period); it carries all required claims; it has not expired; its issue time is not in the future; and its lifetime is no longer than the configured maximum. Unsigned tokens and tokens using any other signing method MUST be rejected.
- **FR-007**: A reader token MUST be honoured only for the host it names: only on pages of that host and only for that host's articles. A key for one host MUST NOT let anyone sign in, read or comment on another host's articles or anywhere else on the forum.
- **FR-008**: An invalid token MUST result in the visitor experience, with no account, link or session created. Repeated invalid attempts MUST be rate limited.
- **FR-009**: On first use of a valid token whose email matches no forum account, the system MUST create an account with the token's name and email and a username suggested from the name, link the host's reader (host + reader identifier) to it, and remember the link. Concurrent first uses MUST produce one account and one link.
- **FR-010**: Account creation from a reader token MUST respect the forum's rules about which email addresses may hold accounts and MUST be rate limited per host, with unusual volumes visible to admins.
- **FR-011**: An account created from a reader token MAY treat the email as confirmed for the purpose of using the account, but MUST NOT receive any privilege the forum grants on the basis of a verified email address until the reader has verified the address with the forum directly.
- **FR-012**: On first use of a valid token whose email matches an existing forum account, the system MUST NOT create a second account and MUST NOT sign the reader in as that account until the account's owner has confirmed the link once, by a means that proves control of the account. Until then the reader has the visitor experience plus an explanation.
- **FR-013**: Admin and moderator accounts MUST NOT be signed in to the embed or the forum through a reader token under any circumstances.
- **FR-014**: Once linked, a host reader MUST stay linked to the same account regardless of later changes to the token's email, name or avatar. A token MUST NOT change an account's email address.
- **FR-015**: For accounts created from a reader token, the avatar MUST be taken from the token's avatar address at creation and when it changes. For accounts that existed before linking, tokens MUST NOT overwrite the member's name or avatar. Avatar retrieval MUST be subject to the outbound request protections in FR-047, MUST accept only images within the forum's normal avatar limits, and MUST NOT block sign-in when it fails.
- **FR-016**: A signed-in reader's standing MUST be evaluated on every request: suspension, silencing, deactivation, removal of the link, revocation of the key, or deletion of the host takes effect immediately, regardless of token or session lifetime.
- **FR-017**: A reader's embed session MUST last no longer than the token it came from, MUST be usable only within the embed for that host, and MUST NOT be obtainable or usable by knowing a reader's identifier alone. It is not a forum sign-in.
- **FR-018**: Reader tokens and sign-in keys MUST NOT appear in page addresses, logs, the staff action log, error messages or any response other than the one-time display of a new key.
- **FR-019**: Readers who are not signed in on the host site MUST see the embed as visitors do today, with a **Sign in to comment** button when commenting is on. The button MUST lead to the host's configured sign-in address, or call the page's own sign-in callback when the page provides one.
- **FR-020**: The embed and the host page MUST exchange messages only with each other: the embed MUST ignore messages from any page other than the host page that contains it, and MUST NOT send reader data to any other page.

#### Commenting

- **FR-021**: When commenting is on for the host, the reader is signed in and meets the minimum trust level, and the article's topic accepts replies, a comment box MUST appear under the comments, showing which account the reader is commenting as.
- **FR-022**: A signed-in host reader MUST be able to comment on that host's articles without belonging to the groups that may create posts in the article's category. This is the only forum permission the feature sets aside.
- **FR-023**: A comment MUST be accepted only when all of the following hold, checked by the forum for every submission regardless of what the embed displays: the topic is an article of the host named in the reader's token; commenting is on for that host; the reader can read the topic; the topic is open and not archived or deleted; the reader's account is in good standing and meets the minimum trust level.
- **FR-024**: Embedded comments MUST use the same formatting, content safety rules, post length limits, rate limits, spam and watched-word checks and approval queues as posts made by that account on the forum.
- **FR-025**: A reader's new comment MUST appear to them immediately after submission. The comment list returned to a reader MUST contain only what that reader may see.
- **FR-026**: A reader MUST be able to edit or delete their own embedded comments for as long as they could on the forum, and MUST NOT be able to edit or delete anyone else's.
- **FR-027**: Uploads, reactions, likes, polls and nested replies MUST NOT be offered in the embed in this release.

#### Members-only articles

- **FR-028**: For an article whose topic is in a read-restricted category, comment content MUST be shown only to signed-in readers whose forum account can read that category. Everyone else MUST see only the comment count and the "Members can join this conversation" teaser, with no comment text, author names, avatars or excerpts.
- **FR-029**: Changes to a reader's group membership MUST take effect the next time they load an article.
- **FR-030**: Any response that depends on who the reader is — restricted comments, the "Commenting as" label, the result of submitting a comment — MUST never be stored in or served from a cache shared between readers, by the forum or by anything between the forum and the reader. Only content that an anonymous visitor may see may be shared in this way.

#### Host teams and the host page

- **FR-031**: In Admin > Embedding, an admin MUST be able to name one group as the host team of each embeddable host, and to remove it. A group may be the team of several hosts. Only admins can create or delete hosts, change a host's domain or allowed paths, or name its team.
- **FR-032**: A group MUST be eligible as a host team only if it is not an automatic group and cannot be joined freely by members on their own. If a team group later stops meeting this condition, its members MUST NOT hold team rights until an admin resolves it.
- **FR-033**: Members of the team's group manage team membership as for any group: group owners add and remove members. Team rights MUST follow current membership at the time of each action.
- **FR-034**: Host team members MUST see their hosts — and only their hosts — under **Embedding** in the user menu, each leading to that host's page.
- **FR-035**: Every view and action on a host page MUST be allowed only for current members of that host's team and for admins. For anyone else a host MUST be indistinguishable from one that does not exist.
- **FR-036**: On the host page, a team member or admin MUST be able to generate or rotate the sign-in key. A new key MUST be shown once and MUST NOT be retrievable afterwards. Keys MUST be stored so that they are protected at rest. After rotation the previous key MUST remain valid for one hour and no longer.
- **FR-037**: A team member or admin MUST be able to revoke a host's keys immediately, which ends the grace period and all of that host's reader sessions. Ordinary rotation MUST leave existing reader sessions running until they expire.
- **FR-038**: A team member or admin MUST be able to turn commenting on or off for the host.
- **FR-039**: A team member or admin MUST be able to set the host's sign-in address. Only ordinary web addresses MUST be accepted.
- **FR-040**: A team member or admin MUST be able to choose the category that new articles go into, only from categories in which the team's group is permitted to create topics and which the acting member can see. Changing the category affects new articles only.
- **FR-041**: Choosing a category, or any other host page action, MUST NOT give the team any permission over content that is not an article of its own hosts.

#### Host team moderation

- **FR-042**: Host team members MUST be able to moderate the comments under their hosts' articles with the forum's existing tools — hide, delete, close, pin within the category, unlist — and to see and handle flags on those comments in the review queue.
- **FR-043**: A host team's moderation abilities MUST cover only topics that are articles of that team's hosts. They MUST NOT extend to other topics, including other topics in the same category, nor to actions against a member's account (suspending, silencing, deleting, or viewing private details).
- **FR-044**: Moderation rights that exist because of a host MUST be withdrawn when the host is deleted, loses its team, or the member leaves the team. Withdrawal MUST NOT remove moderation rights that were granted independently of this feature.
- **FR-045**: Moderation notices shown to readers MUST refer to "the moderators" and not name the host team.

#### Article feed and import

- **FR-046**: A team member or admin MUST be able to set an article feed address (RSS 2.0, Atom 1.0 or a sitemap with last-modified dates) for the host. The address MUST be a web address on the host's own domain.
- **FR-047**: Every request the forum makes because of this feature — feed checks, redirects followed from them, article imports, images in articles, reader avatars — MUST be refused when the destination is a private, loopback, link-local or otherwise internal address, checked at every redirect step and at the time of connection. Host teams MUST NOT be able to switch this protection off.
- **FR-048**: Only an admin MUST be able to mark a host as an **Intranet host**. For such a host, feed checks and article imports MAY reach that host's own admin-approved domain on the private network, and nothing else internal. Host teams see the setting read-only.
- **FR-049**: When a feed is set, the system MUST check it at the configured interval and create topics in the host's category for new entries whose link belongs to the host under the existing host-matching rules. Other entries MUST be ignored.
- **FR-050**: Changed entries MUST update the first post of the corresponding article topic as the existing article import does. A feed MUST NOT create or change anything other than article topics of its own host.
- **FR-051**: Feed handling MUST be bounded: at most 5 MB per feed enforced while reading, a time limit per check, at most 100 new entries per check, safe parsing of untrusted content, and isolation so that one host's feed cannot delay or break others. Pagination links MUST NOT be followed in this release.
- **FR-052**: The host page MUST show the result of the last feed check: time, status, number of entries and the first 2,000 characters of the response, shown as plain text. An excerpt MUST be stored and shown only for a response that came from the host's own domain; for a blocked or redirected-away request only the status is shown.

#### Reporting

- **FR-053**: The host page MUST show comments per article and active commenters for the last 30 days, and the per-host figures for readers signed in and the share who continued on the forum, as totals only.
- **FR-054**: Team members and admins MUST be able to download a commenter list for their host and a chosen period: one row per person who commented on the host's articles, with username, display name (where the forum shows names publicly), the host's own reader identifier when the person is linked through this host, number of comments, and time of last comment.
- **FR-055**: No host page, report, download or team moderation view MUST reveal a member's email address, IP address or any other non-public account detail. The commenter list MUST NOT reuse the admin user export's columns.
- **FR-056**: Values in the commenter list MUST be written so that they cannot run as spreadsheet formulas.

#### Continue on the forum

- **FR-057**: **Open full discussion** MUST open the article's topic on the forum in a new tab. For an eligible signed-in reader, they MUST arrive signed in as the same account.
- **FR-058**: The hand-off to a forum session MUST: happen only as a result of the reader's own action in the embed; be usable once and only for a few minutes; create a session only in the browser where the reader clicked; and not silently replace an existing forum session for a different account.
- **FR-059**: The hand-off MUST NOT be available for staff accounts, for accounts with two-factor sign-in enabled, or for accounts that are not in good standing; those readers open the topic and sign in normally.

#### Audit

- **FR-060**: The staff action log MUST record: team named, changed or removed (admin); key generated, rotated or revoked; host settings changed, with the fields changed; intranet approval changed; commenter list downloaded. Entries name the actor and host and never contain a key or token.
- **FR-061**: Moderation by host teams MUST appear in the staff action log and review history in the same way as other moderators' actions.

### Key Entities *(include if feature involves data)*

- **Embeddable host**: An existing entity — a site or section whose articles may embed comments. Gains: an optional host team; a current sign-in key and, briefly after rotation, a previous one with its expiry; a commenting switch; a sign-in address; a feed address; an admin-controlled intranet approval; the result of the last feed check (time, status, entry count, excerpt). Keeps its category, now also editable by the team.
- **Host team**: An ordinary forum group named by an admin for one or more hosts. Membership is managed by the group's owners.
- **Reader token**: A short-lived signed statement from a host that a given reader (host + identifier, email, optional name and avatar) is signed in on the host site.
- **Reader link**: The remembered association between one host's reader identifier and one forum account, with whether the owner has confirmed it. Unique per host and reader identifier.
- **Embed session**: A temporary record that a host's reader is signed in to the embed, lasting no longer than the token.
- **Article topic**: The forum topic that holds an article and its comments, tied to the article's address and therefore to its host. Defines the scope of commenting and of team moderation.
- **Embedded comment**: An ordinary forum post made from the embed.
- **Feed check result**: The outcome of the most recent feed check for a host.
- **Commenter list**: A per-host, per-period export of public commenter details and counts.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On design-partner sites, at least 8% of signed-in readers who open the comments go on to comment (baseline 3.1%).
- **SC-002**: A signed-in host reader can post their first comment under an article in one step from the article page — no new tab, no sign-up form and no browser permission prompt — in under 30 seconds.
- **SC-003**: 100% of readers whose host email matches an existing forum account end up with exactly one forum account.
- **SC-004**: 95% of comment page loads complete in under 300 ms, and an article receiving 40,000 views per minute causes no measurable slowdown for forum users.
- **SC-005**: In testing that covers visitors, non-member readers and members loading members-only articles in any order and at any rate, comment content is shown to a reader without access in 0 cases.
- **SC-006**: In a review of every host page, report, download and team moderation view, a member's email address or IP address is exposed to a host team in 0 cases.
- **SC-007**: In testing, possession of a host's sign-in key gives access to another member's existing account without that member's confirmation, or to any staff account, in 0 cases.
- **SC-008**: In testing, a host team member is able to make the forum retrieve or reveal content from an internal address that an admin has not approved in 0 cases.
- **SC-009**: A host team can complete setup of its host (key, commenting, sign-in address, feed, category) in under 10 minutes with no admin involvement after the admin has created the host and named the team.
- **SC-010**: New articles in a working feed have a topic open for comments within one polling interval (15 minutes by default) of publication in at least 99% of cases.
- **SC-011**: Support tickets tagged `embedding` fall by 50% within two quarters of general availability.
- **SC-012**: At least 90% of flags on comments under a host's articles are handled by the host team without forum staff involvement on partner sites.

## Assumptions

### Decisions where this specification departs from, or tightens, the PRD

Nobody was available to answer questions, so each of these was decided here. Each one is a place where the PRD's wording, taken literally, conflicts with one of its own goals (G3, G4, G5) or would let a non-staff host team reach beyond its host. They should be confirmed with the PM, eng lead and embedding maintainer before planning is finalised.

- **Linking to an existing account needs the owner's one-time confirmation (FR-012).** PRD FR-2 links a reader to any account with the token's email automatically. Host keys are held by non-staff teams, including outside agencies, so automatic linking would let anyone with a key act as any member simply by putting that member's email in a token, and — through **Open full discussion** — receive a full forum session as them. One identity (G2) is kept; the cost is one confirmation the first time for readers who already have an account. Readers new to the forum are unaffected.
- **Staff accounts are never signed in by a reader token (FR-013), and the forum hand-off is not offered for accounts with two-factor sign-in (FR-059).** Otherwise a host key would be equivalent to admin access and would bypass a member's second factor.
- **Host-asserted email does not carry email-based privileges (FR-011).** The PRD treats the token's email as confirmed. That is kept for using the account, but not for privileges tied to a verified address, since the address was verified by the host, not the forum.
- **Comments are accepted only on the token's host's own articles, and only where the reader can read (FR-007, FR-023).** PRD §7.3 has the embed submit a topic identifier and creates the post with all permission checks set aside. Read literally, a reader could post into any topic on the forum. Only the category's "who may create posts" rule is set aside (PRD FR-7); everything else still applies. PRD FR-7's "any article of a host" is read together with FR-10: a reader who cannot read a members-only article cannot comment on it.
- **Reader-specific responses are never served from the shared one-minute cache (FR-030).** PRD §7.2 keeps the anonymous cache on the comment page while also rendering it per reader. Taken together those would show a subscriber's view of members-only comments to visitors. The shared cache is kept for what visitors may see, which is what carries front-page load (G6); the performance target in SC-004 still applies.
- **Team moderation is scoped to the host's articles, not the whole category (FR-041, FR-043, FR-044).** PRD §7.4 makes the team a moderator of the host's entire category, and PRD FR-13 lets the team choose that category from any it can post in. Together those would let a team make itself moderator of any such category, including general discussion areas. The planning step must choose a mechanism that meets the narrower scope; making the team a moderator of a whole category is acceptable only where an admin has decided that for the category themselves. Removal of rights must not undo moderation that staff set up separately.
- **Intranet host is an admin approval, not a team tick box (FR-047, FR-048).** PRD FR-13/FR-17 let the team switch off the forum's checks on internal addresses, and PRD FR-16 shows the team the start of the response. On a hosted or shared forum that would let a non-staff member read from the forum operator's internal network. Northwind's flow still works: its admin approves the host once. This adds one item to the short list of things a team needs an admin for (G3).
- **Feed address must be on the host's own domain, and excerpts are shown only for responses from that domain (FR-046, FR-052).** The PRD places no limit on the feed address.
- **The commenter list contains public profile fields and the host's own reader identifier, not the admin user export's columns (FR-054, FR-055).** PRD FR-19 asks for the admin export columns, which include email and IP addresses and so contradict G5 and the condition set by Meridian's data protection officer. The host's own reader identifier lets desks match commenters to their subscriber records without the forum disclosing contact data.
- **Pre-existing accounts keep their own name and avatar (FR-015).** PRD FR-3 updates the avatar from the token for every reader; for a member who already had a forum profile that would let a host overwrite it, against G2.
- **Immediate key revocation is added alongside rotation (FR-037).** The one-hour grace period and sessions running to expiry suit routine rotation, but not a leaked key.
- **Only groups that members cannot join on their own may be host teams (FR-032).** Otherwise anyone could give themselves team rights.

### PRD open questions, as decided here

- **Rotation and sessions**: ordinary rotation lets existing reader sessions run to expiry (the PRD's leaning); revocation ends them.
- **Moderation notices**: readers see "the moderators", not the team's name.
- **Feed pagination**: not followed in this release; older articles get their topic on first visit as today.
- **WordPress plugin**: out of scope for this repository. Sample code for issuing reader tokens is a documentation deliverable tracked separately.

### Other assumptions

- Token lifetime is governed by `embed_reader_token_max_age_hours`; the "≤ 24 h" in the PRD's token table is that setting's default.
- Hosts issue reader tokens only for readers whose email they have verified, and are responsible for telling their readers that commenting creates or uses a forum account.
- On forums that require approval of new accounts, accounts created from reader tokens wait for approval before they can comment. Enabling the feature is taken as the admin's decision to admit host readers on forums that are otherwise invite-only.
- Feed-created topics are authored and formatted as the existing article import does today; the host-matching rules for article addresses are the existing ones.
- Changing a host's category never moves existing article topics.
- The embed keeps displaying comments in post order; per-host theming stays limited to the existing class name option.
- The per-host dashboard figures are totals and need no per-reader tracking beyond what the forum already records.
- Setting names and the host page address (`/embed-hosts/:id`) are named here because they are user-facing; how the requirements are met is left to planning.
- Dates: beta with the four design partners on 15 Feb 2027, general availability on 29 Mar 2027.
