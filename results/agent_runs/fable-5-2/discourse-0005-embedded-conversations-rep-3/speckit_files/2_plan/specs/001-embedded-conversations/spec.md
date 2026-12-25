# Feature Specification: Embedded Conversations

**Feature Branch**: `001-embedded-conversations`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD — Embedded Conversations: sign in, comment and moderate right inside embedded Discourse comments (v1.2, approved for build). Readers signed in on a host site comment under the article without leaving it; each embeddable host gets a host team that sets up, runs and moderates its own host; members-only articles keep members-only comments."

## Overview

Embedded comments are read-only today: to join in, a reader must leave the article, open the forum, sign up or sign in, and find the topic again. Only 3.1% of readers who click through go on to post. Embedded Conversations turns the embed into the place where the conversation happens:

- A reader who is signed in on the host site (a newspaper, a company blog, a course platform) is recognised in the embed and comments right under the article.
- Each embeddable host gets a **host team** that runs the host without forum admins: sign-in key, article feed, category, commenting switch, and moderation of the comments under its articles.
- Articles in a restricted category keep their comments restricted to readers who can read that category.

The whole feature is off by default and is switched on per site by an admin.

### Personas

| Persona | Who | What they do |
|---|---|---|
| Visitor | Anyone reading an article, not signed in on the host site | Reads embedded comments as today |
| Host reader | A reader signed in on the host site | Is recognised in the embed, reads and comments |
| Forum member | Someone with a forum account, who may also be a host reader | Same as a host reader; continues on the forum with **Open full discussion** |
| Host team member | A member of the group an admin named as a host's team; usually not staff | Manages the host on the host page; moderates comments under the host's articles |
| Admin | Site admin | Creates hosts, names each host's team, sets the boundaries a team works within |

### Trust boundaries this specification relies on

The PRD delegates a lot to host teams, who are ordinary forum members and may be an outside agency. The requirements below are written so that this delegation holds the following lines, and several PRD details were tightened to keep them (each is recorded under Assumptions):

- A host's sign-in key lets the host vouch for **its own readers on its own articles**. It is not a way to act as an arbitrary forum account, to reach other hosts' articles, or to reach the rest of the forum.
- A host team administers **its own host and its own articles' comments**. It cannot widen its own reach (more categories, more moderation scope, more network access, more member data) by changing its own settings.
- Content that only some readers may see is never delivered to anyone else, including through shared caches.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Host reader comments under the article (Priority: P1)

Ana is signed in on a publisher's site and opens an article. The embed recognises her from the reader token the publisher's page passed in, shows the comments and a comment box labelled "Commenting as **ana_k**". She writes a comment in Markdown, submits it, and sees it in the list at once. She never leaves the article, never sees a cookie prompt and never signs up a second time. Later she edits a typo and, later still, deletes a comment she regrets.

**Why this priority**: This is the core of the feature (goal G1) and the most requested embedding change. Everything else supports it.

**Independent Test**: Configure one host with a sign-in key and commenting on, load an article page with a valid reader token for a new reader, post a comment, and confirm it appears in the embed and on the forum topic under the reader's account.

**Acceptance Scenarios**:

1. **Given** a host with commenting on and a reader with a valid reader token who has never used the embed, **When** the embed loads, **Then** a forum account is created for the reader, the reader is linked to it, and the comment box shows "Commenting as" with the account's username.
2. **Given** a signed-in host reader, **When** they submit a comment, **Then** the comment is published under their account on the article's topic and appears in the embed's comment list immediately, without a page reload.
3. **Given** a signed-in host reader whose account is not in the groups allowed to create posts in the article's category, **When** they comment on an article they are able to read, **Then** the comment is accepted.
4. **Given** a host with commenting off, **When** a signed-in host reader loads the embed, **Then** no comment box is shown and any attempt to submit a comment is refused.
5. **Given** a reader token signed for host A, **When** it is used to comment on a topic that is not one of host A's articles (another host's article, an ordinary forum topic, a personal message), **Then** the comment is refused and nothing is posted.
6. **Given** a signed-in host reader, **When** they edit or delete one of their own comments within the period the forum allows, **Then** the change is applied; **When** they try to edit or delete someone else's comment, **Then** it is refused.
7. **Given** a reader who exceeds the rate limits or post length limits of their trust level, or whose comment is caught by spam or watched-word checks, **When** they submit, **Then** the outcome is the same as it would be for that account posting on the forum (rejected, or held for review) and the reader is told what happened.
8. **Given** a token that is expired, has a lifetime longer than the site allows, is signed with an unknown key, or names a host that does not exist, **When** it is presented, **Then** the reader is treated as a visitor and no account is created or linked.
9. **Given** a visitor with no reader token on a host with commenting on, **When** the embed loads, **Then** the comments are shown as today with a **Sign in to comment** button that takes them to the host's sign-in page (or invokes the page's own sign-in handler when the page supplied one).

---

### User Story 2 - One identity for existing forum members (Priority: P1)

Ana already has a forum account with the same email address the publisher holds for her. She must appear in the embed as that account, with her username, avatar, badges and trust level, and must not get a second account. Because the publisher's key is held by a host team rather than by the forum, the forum asks Ana once to confirm that the publisher's reader and her forum account are the same person before letting the publisher's tokens act as her. After that she is recognised every time. From the embed she clicks **Open full discussion** and arrives on the forum topic already signed in as `ana_k`.

**Why this priority**: Goal G2, and a hard requirement from design partners ("learners already on the forum must not end up with a second account"). It is also the scenario where a mistake would let someone holding a host key act as another person's forum account, so it must be right from the first release.

**Independent Test**: Create a forum account, present a reader token carrying that account's email, complete the one-time confirmation as the account owner, and verify that comments from the embed appear under the existing account and that no second account exists.

**Acceptance Scenarios**:

1. **Given** a forum account with email E and a first-time reader token for email E, **When** the embed loads, **Then** no new account is created, the reader is not yet able to act as the existing account, and the embed tells the reader that a one-time confirmation is needed and how to complete it.
2. **Given** a pending link, **When** the owner of the forum account confirms it (by proving control of the account), **Then** the reader is linked to that account and from then on comments from the embed appear under it with its existing username, avatar, badges and trust level.
3. **Given** a pending link, **When** nobody confirms it, **Then** the reader token never gains the ability to comment as, read as, or sign in as the existing account, and the pending link expires.
4. **Given** a linked reader, **When** a later token for the same reader carries a different email address, **Then** the reader stays linked to the same account and the account's email address is not changed.
5. **Given** a linked reader on a regular account, **When** they click **Open full discussion**, **Then** the forum topic opens in a new tab and they are signed in as their linked account.
6. **Given** a linked reader whose account is an admin or moderator, or has two-factor sign-in turned on, **When** they click **Open full discussion**, **Then** the topic opens but they are not signed in by the embed; they sign in on the forum in the normal way.
7. **Given** a browser already signed in to the forum as a different account, **When** **Open full discussion** is used, **Then** the existing forum session is left as it is.
8. **Given** a linked account that is suspended, deactivated or silenced, **When** its reader token is presented, **Then** the reader cannot comment and cannot be signed in to the forum through the embed.

---

### User Story 3 - Members-only articles keep members-only comments (Priority: P1)

A publisher puts a subscriber-only investigation in a category that only the subscribers group can read. A subscriber sees the 40 comments and the comment box. A visitor, or a signed-in reader who is not a subscriber, sees "40 comments — Members can join this conversation" and nothing else.

**Why this priority**: Goal G4. Shipping reader sign-in without this would either hide restricted articles' comments from everybody or leak them to everybody.

**Independent Test**: Place an article's topic in a read-restricted category, load the embed as a reader in the permitted group, as a reader outside it, and as a visitor, and compare what each sees — including immediately after another reader has loaded the same article.

**Acceptance Scenarios**:

1. **Given** an article whose topic is in a read-restricted category, **When** a reader whose linked account can read the category loads the embed, **Then** they see the comments and (if commenting is on) the comment box.
2. **Given** the same article, **When** a visitor or a reader whose account cannot read the category loads the embed, **Then** they see only the comment count and the teaser; no comment text, author names or avatars are delivered to their browser.
3. **Given** a permitted reader has just loaded the article, **When** a visitor loads the same article moments later, **Then** the visitor still receives only the count and teaser (nothing rendered for one reader is reused for another).
4. **Given** a reader who cannot read the category, **When** they attempt to post a comment to that article's topic directly, **Then** it is refused.
5. **Given** a reader who is removed from the category's groups, **When** they next load an article in that category, **Then** they see only the teaser; a reader who is added sees the comments on their next load.
6. **Given** comments that the reader's account could not see on the forum (hidden, deleted, staff-only), **When** the reader loads the embed, **Then** those comments are not shown.

---

### User Story 4 - A host team sets up and runs its own host (Priority: P2)

Tom leads the Culture desk. An admin has named the `culture-desk` group as the team of the Culture host. Tom opens **Embedding** in his user menu, picks his host, and on the host page generates a sign-in key, copies it into the publisher's CMS, turns commenting on, sets the sign-in address, and sets the section's article feed. When the section is relaunched he picks the new category for new articles from the categories the admin made available to his host.

**Why this priority**: Goal G3. Without it the reader features work only if admins do all the set-up, which is the bottleneck the PRD sets out to remove. It follows P1 because an admin can configure the same settings in the meantime.

**Independent Test**: As a non-staff member of a host's team group, open the host page, generate a key, change each setting, and confirm each change takes effect and is logged; as a non-member, confirm the page and its actions are unavailable.

**Acceptance Scenarios**:

1. **Given** an admin editing a host, **When** they name a group as the host's team, **Then** members of that group see the host under **Embedding** in their user menu and the change is recorded in the staff action log.
2. **Given** a host team member, **When** they generate a sign-in key, **Then** the key is displayed once, cannot be displayed again afterwards, and the action is logged without the key's value.
3. **Given** a host with a key, **When** a team member rotates it, **Then** tokens signed with the previous key are accepted for one more hour and then refused.
4. **Given** a host team member, **When** they turn commenting on or off, set the sign-in address, or set the feed address, **Then** the change takes effect and is logged with the fields that changed.
5. **Given** a host team member choosing a category, **When** the list is shown, **Then** it contains only categories that an admin has made available to that host and in which the member may create topics; choosing any other category is refused.
6. **Given** a forum member who is not on a host's team and is not an admin, **When** they try to view or change that host's page (including a member of a different host's team), **Then** it is refused and reveals nothing about the host's configuration.
7. **Given** a host team member, **When** they try to change the host's address, its team, its intranet marking or the categories available to it, **Then** it is refused; those remain admin-only.
8. **Given** a member removed from the team group, **When** they next try to use the host page or moderate the host's comments, **Then** they no longer can.
9. **Given** the feature is switched off for the site, **When** anyone uses the host page, reader sign-in, commenting or feed checking, **Then** none of them are available and existing embeds behave exactly as before the feature.

---

### User Story 5 - A host team moderates the comments under its articles (Priority: P2)

A reader flags a comment under a Culture article. The flag appears in the review queue for Culture desk members, who hide the comment and close the article's topic for the night. Forum moderators do not need to act.

**Why this priority**: Requested by design partners as part of "desks own their corner"; depends on host teams existing (Story 4).

**Independent Test**: Flag a comment on a host's article and confirm that team members can see and resolve the flag and use the moderation tools on that article's topic, and cannot do so on a topic that is not one of their host's articles.

**Acceptance Scenarios**:

1. **Given** a flagged comment on one of the host's articles, **When** a host team member opens the review queue, **Then** they see the flag and can resolve it.
2. **Given** one of the host's article topics, **When** a team member hides or deletes a comment, or closes, pins or unlists the topic, **Then** the action succeeds and is recorded as moderation actions are today.
3. **Given** a topic that is not one of the host's articles (including ordinary topics in the same category and another host's articles), **When** a team member attempts any moderation action or looks for its flags, **Then** they have no more ability than any ordinary member.
4. **Given** a team member using any moderation or review screen, **When** they view a commenter, **Then** they see only the commenter's public profile; email and IP addresses are never shown.
5. **Given** a host whose category is changed, **When** the team looks at articles created before the change, **Then** it can still moderate them.
6. **Given** a host that is deleted or loses its team, **When** a former team member tries to moderate its articles, **Then** they no longer can.

---

### User Story 6 - New articles open for comments as soon as they are published (Priority: P3)

A host team sets its section's RSS feed on the host page. Within the polling interval after an article is published, its topic exists, so the first reader to arrive can comment. When the feed is not picked up, the team sees on the host page when the last check ran, what the outcome was and the beginning of what the feed returned, and fixes it without filing a ticket.

**Why this priority**: Addresses a real but smaller ticket category; commenting works without it because topics are still created on first visit as today.

**Independent Test**: Set a feed for a host, publish an entry, wait one polling interval, and confirm a topic exists for it and the host page shows the last check's result.

**Acceptance Scenarios**:

1. **Given** a host with a feed set, **When** a new entry whose link belongs to the host appears in the feed, **Then** a topic is created for it within one polling interval in the host's category.
2. **Given** a feed entry whose link does not belong to the host, **When** the feed is checked, **Then** no topic is created for it.
3. **Given** an entry that has changed since it was imported, **When** the feed is checked, **Then** the topic's first post is updated as the existing article import does.
4. **Given** a completed feed check, **When** a team member opens the host page, **Then** they see the time of the check, the response status, the number of entries and the first 2,000 characters of the response, displayed as plain text.
5. **Given** a team member entering a feed address, **When** the address is not on the host's own site, **Then** it is refused.
6. **Given** a feed address (or a redirect from it) that leads to an internal or otherwise non-public network address for a host not marked as an intranet host, **When** the feed is checked, **Then** nothing is fetched from that address, the check is recorded as failed, and no content from it is shown.
7. **Given** a feed larger than 5 MB or with more than 100 new entries, **When** it is checked, **Then** an oversized feed is rejected and at most 100 new entries are imported in that check.

---

### User Story 7 - Intranet hosts (Priority: P3)

A company runs its forum inside its private network. Its engineering blog is only reachable on that network. An admin marks the blog's host as an **Intranet host**; the host team sets the blog's feed. New posts get topics within the polling interval and employees comment with their intranet sign-in.

**Why this priority**: Needed by one design partner and only meaningful on self-hosted sites; it widens what the forum will fetch, so it is deliberately gated.

**Independent Test**: On a site where intranet hosts are permitted, have an admin mark a host as intranet, set a feed on the host's private address, and confirm topics are created; confirm a team member cannot set the marking and that fetches to other private addresses are still refused.

**Acceptance Scenarios**:

1. **Given** a site whose operator permits intranet hosts, **When** an admin marks a host as an intranet host, **Then** feed checks, article imports and image fetches for that host can reach the host's own site on the private network.
2. **Given** an intranet host, **When** its feed, an article or an image points (directly or by redirect) to any site other than the host's own, **Then** the normal protections against reaching non-public addresses apply.
3. **Given** a host team member who is not an admin, **When** they try to turn the intranet marking on, **Then** it is refused.
4. **Given** a site whose operator has not permitted intranet hosts, **When** an admin tries to mark a host as intranet, **Then** the option is unavailable.

---

### User Story 8 - Host reporting (Priority: P3)

A desk lead looks at the host page to see how many comments each article received and how many readers commented in the last 30 days, and downloads the commenter list to match commenters against the desk's subscriber records.

**Why this priority**: Useful for adoption and for the product's own success metrics, but nothing else depends on it.

**Independent Test**: With comments on several of a host's articles, open the host page and download the commenter list; verify the figures and that the file contains only permitted fields.

**Acceptance Scenarios**:

1. **Given** a host with comments in the last 30 days, **When** a team member opens the host page, **Then** they see comments per article and the number of active commenters for that period.
2. **Given** a team member, **When** they download the commenter list for a period, **Then** they receive one row per reader who commented on that host's articles in the period, containing only: username, display name, the reader's id on the host site (where the reader is linked to this host), number of comments, and time of last comment.
3. **Given** any commenter list, **When** it is inspected, **Then** it contains no email addresses, no IP addresses and no other non-public account details, and no commenters from other hosts' articles.
4. **Given** a download, **When** it completes, **Then** it is recorded in the staff action log with who downloaded it and for which host.

---

### Edge Cases

- **Token names one host, page belongs to another**: a token for host A presented on an article of host B is ignored; the reader is a visitor there.
- **Tampered or unusual tokens**: tokens that are unsigned, signed by a different method than the specified one, missing a required claim, issued in the future, or valid for longer than the site allows are refused; repeated failures from one source are throttled.
- **Email in the token belongs to a staff member**: handled like any existing account — nothing happens without the account owner's confirmation, and even after confirmation the embed never signs a staff account in to the forum.
- **Two readers of one host present the same email**: the second reader is not silently attached to the first reader's account; attaching a further reader to an account requires the account owner's confirmation.
- **The same person reads two hosts**: each host's reader links to the same forum account (after confirmation for the second host, since the account already exists).
- **Email in the token is not acceptable to the site** (blocked address or domain, or outside the site's allowed domains): no account is created; the reader stays a visitor and is told commenting is unavailable for their account.
- **Site requires approval of new accounts or is invite-only**: accounts created by reader sign-in follow the site's approval rules; until approved the reader can read as a visitor but not comment.
- **A host's email claim would unlock privileges** (for example a group that auto-admits an email domain): an address vouched for only by a host does not unlock them; the owner must verify the address with the forum first.
- **Reader's comment is held for review**: the reader is told it is awaiting approval; it is not shown to others until approved.
- **Topic is closed, archived or deleted**: no comment box; submissions refused.
- **Topic for the article does not exist yet**: the embed behaves as today (the topic is created by the existing import); the comment box appears once it exists.
- **Key rotated during a reader's visit**: readers signed in with a token from the previous key stay signed in until that token expires (PRD open question 1). A separate **revoke** action ends acceptance of the old key and all of the host's reader sessions at once, for use when a key is believed to be exposed.
- **Host deleted or team removed**: the host's keys stop working, its readers' embed sessions end, the team loses the host page and moderation of its articles; readers' forum accounts and their comments remain.
- **Team group becomes unsuitable** (deleted): the host has no team until an admin names another.
- **Reader's forum account is deleted, merged or anonymised**: the reader's link follows the forum's existing handling for that account (removed, or moved to the surviving account on merge).
- **Avatar address is unreachable, not an image, too large, or not a public address**: the avatar is skipped and sign-in still succeeds.
- **Sign-in address set by the team is not an ordinary web address**: it is refused when saved.
- **Feed returns an error, times out, or is not a recognised format**: the check is recorded with its outcome; previously imported articles are untouched; the next check proceeds on schedule.
- **Category made available to a host is later deleted or withdrawn by an admin**: new articles fall back to the site's default embedding behaviour until a valid category is chosen; the team is shown that its category is no longer valid.
- **Site-wide browser cookies unavailable in the embed**: reading and commenting work regardless, since the embed never depends on them.

## Requirements *(mandatory)*

### Functional Requirements

#### Feature switch and compatibility

- **FR-001**: The feature MUST be controlled by a site-wide switch that is off by default and that only admins can change. While it is off, reader sign-in, embedded commenting, host pages, host team moderation and feed checking MUST all be unavailable and embedded comments MUST behave exactly as before.
- **FR-002**: Existing embeddable hosts MUST keep working unchanged after the feature is switched on until an admin names a team or a sign-in key is generated; commenting MUST be off for every host until a host team member or admin turns it on.
- **FR-003**: Admins MUST be able to configure: the maximum reader token lifetime (default 24 hours, at most 168), the feed polling interval (default 15 minutes, at least 5), and the minimum trust level required to use the comment box (default 0).

#### Reader sign-in

- **FR-004**: A host site MUST be able to sign a reader in to the embed by passing a reader token to the embed script. A token MUST be accepted only if it is signed with that host's current sign-in key (or its previous key during the rotation grace period) using the one specified signing method, carries the host, reader id, email, issue time and expiry, is not expired, was not issued in the future, and has a lifetime no longer than the configured maximum.
- **FR-005**: A reader token MUST be honoured only for the host it names and only on that host's own articles. It MUST NOT grant anything on other hosts' articles or on any other forum content.
- **FR-006**: A reader whose token is absent or not accepted MUST be treated as a visitor; a refused token MUST NOT create, link or alter any account. Repeated invalid tokens MUST be rate limited.
- **FR-007**: The first time an accepted token is seen for a reader (host + reader id) whose email matches no forum account, the system MUST create a forum account using the token's name and email and a username suggested from the name, link the reader to it, and remember the link. Account creation MUST respect the site's rules on blocked and allowed email addresses and on approval of new accounts, and MUST be rate limited per host.
- **FR-008**: An account created this way MUST be usable for embedded commenting without an email confirmation step. However, an email address vouched for only by a host MUST NOT by itself confer forum privileges that depend on a verified address (such as automatic group membership by email domain) until the owner verifies it with the forum.
- **FR-009**: When the token's email matches an existing forum account, the system MUST NOT create a second account and MUST NOT let the token act as the existing account until the owner of that account has confirmed the link once, by proving control of the account. Pending links MUST expire if not confirmed. Once confirmed, the reader MUST be recognised as that account on every later visit without further steps.
- **FR-010**: Once a reader is linked, the link MUST determine the account regardless of later changes to the token's email; reader sign-in MUST NOT change an account's email address. A reader id MUST be linked to at most one account per host.
- **FR-011**: The reader's name and avatar from the token MUST be applied to accounts created by reader sign-in, when the account is created and when the avatar address changes. They MUST NOT overwrite the profile of an account that existed before it was linked. Avatar images MUST be fetched with the forum's normal safeguards for remote images (public addresses only except as allowed for intranet hosts, size and type limits); a failed avatar MUST NOT block sign-in.
- **FR-012**: Being signed in to the embed MUST NOT by itself sign the reader's browser in to the forum, and MUST only be honoured by the embedded-comment functions. Every action taken as a reader MUST be backed by a currently valid proof of the reader's sign-in; knowing a host and reader id MUST NOT be sufficient. The embed MUST NOT act on a browser's existing forum sign-in.
- **FR-013**: Changes to an account's standing (suspended, deactivated, silenced, deleted, link removed) MUST take effect in the embed on the reader's next action, not at token expiry.
- **FR-014**: Readers who are not signed in on the host site MUST see a **Sign in to comment** button when commenting is on for the host. It MUST lead to the host's configured sign-in address or, where the host page registered its own sign-in handler, invoke that instead.
- **FR-015**: The embed MUST accept instructions and reader tokens only from the page of the host it is embedded in, and MUST send reader tokens only to the forum.

#### Continuing on the forum

- **FR-016**: **Open full discussion** MUST open the article's topic on the forum in a new tab. For a linked reader on an eligible account, the reader MUST arrive signed in as that account without relying on cookies being available inside the embed.
- **FR-017**: The hand-over from embed to forum sign-in MUST be single-use, MUST expire within one minute, MUST only lead to the article's topic on the forum, and MUST NOT be replayable by anyone who later observes it.
- **FR-018**: The embed MUST NOT sign in to the forum any account that is an admin or moderator, that has two-factor sign-in turned on, or that is suspended, deactivated or awaiting approval. Those readers arrive on the topic signed out and sign in normally. The hand-over MUST NOT replace an existing forum session belonging to a different account.

#### Comments

- **FR-019**: When commenting is on for the host, the reader is signed in, meets the configured minimum trust level, and can read the article's topic, a comment box MUST appear under the comments showing which account they are commenting as.
- **FR-020**: A signed-in host reader MUST be able to comment on any article of their host that they are able to read, even when their account is not in the groups allowed to create posts in the article's category. This exemption MUST cover only the category's posting permission; all other conditions that would stop the account from replying on the forum (topic closed, archived or deleted; account silenced or suspended; account awaiting approval) MUST still apply.
- **FR-021**: A comment MUST be accepted only for a topic that is an article of the host named in the reader's token. The topic named in a submission MUST be checked against that host on the server; the submission MUST NOT be trusted to identify an eligible topic.
- **FR-022**: Comments MUST be written in Markdown and MUST be subject to the post length limits, rate limits, new-account restrictions, review/approval queues, and spam and watched-word checks that apply to the reader's account for any post.
- **FR-023**: A reader's new comment MUST appear in the embed immediately after submission without waiting for any cached copy of the comment list to refresh. Comments held for review MUST be reported to the reader as awaiting approval.
- **FR-024**: A reader MUST be able to edit and delete their own embedded comments from the embed for as long as the forum would allow that account to, and MUST NOT be able to edit or delete anyone else's.
- **FR-025**: Reactions, likes, polls, uploads and nested replies MUST NOT be offered in the embed.

#### Members-only articles

- **FR-026**: For an article whose topic is in a read-restricted category, comment content (text, authors, avatars) MUST be delivered only to readers whose linked forum account can read that category. Everyone else MUST receive only the comment count and the "Members can join this conversation" teaser.
- **FR-027**: Within any comment list, a reader MUST see only the comments their account could see on the forum.
- **FR-028**: Read access MUST be evaluated each time a reader loads an article, so that being added to or removed from the category's groups takes effect on the next load.
- **FR-029**: Anything rendered for a particular reader, or containing restricted content, MUST NOT be stored in or served from any cache shared between readers. Only the view every visitor is entitled to may be shared.

#### Host teams and the host page

- **FR-030**: An admin MUST be able to name one group as the team of each embeddable host, and to remove it. A host has at most one team; a group may be the team of several hosts. Automatically managed groups (such as trust-level groups) MUST NOT be eligible. Only admins can create or delete hosts, change a host's address, or name its team.
- **FR-031**: An admin MUST be able to set, per host, which categories the host team may choose for new articles.
- **FR-032**: Members of a host's team MUST see that host under **Embedding** in their user menu and MUST be able to open its host page. The host page and every action on it MUST be available only to current members of that host's team and to admins; all others MUST be refused without disclosure of the host's settings.
- **FR-033**: On the host page, a team member MUST be able to generate the host's sign-in key and to rotate it. A key MUST be shown exactly once at creation, MUST NOT be retrievable afterwards by anyone, MUST be stored protected, and MUST NOT appear in logs or exports. After rotation the previous key MUST remain valid for one hour and then stop being accepted.
- **FR-034**: A team member or admin MUST be able to revoke a host's keys immediately, which ends acceptance of the current and previous keys and ends all of that host's reader sessions.
- **FR-035**: On the host page, a team member MUST be able to turn commenting on or off, set the sign-in address (ordinary web addresses only), and set the article feed address (which MUST be on the host's own site).
- **FR-036**: On the host page, a team member MUST be able to choose the category for new articles from the categories that an admin made available to the host and in which that member may create topics. Changing the category MUST affect only articles imported afterwards.
- **FR-037**: Team members MUST NOT be able to change anything about a host other than the items in FR-033 to FR-036; in particular not its address, its team, its intranet marking or its available categories.
- **FR-038**: Team membership MUST be managed by the group's owners with the forum's existing group management. Gaining or losing membership MUST take effect immediately for the host page and for moderation.

#### Host team moderation

- **FR-039**: Host team members MUST be able to moderate the comments under their host's articles with the forum's usual tools (hide, delete, close, pin, unlist) and to see and resolve flags on those comments in the review queue.
- **FR-040**: A host team's moderation abilities MUST be limited to topics that are articles of its host. Being on a host team MUST NOT grant moderation over other topics in the same category, other hosts' articles, or anything else on the forum, and a team MUST NOT be able to widen its moderation reach through any setting it controls.
- **FR-041**: The team MUST retain moderation of its host's existing articles when the host's category changes, and MUST lose all host-derived moderation when the host is deleted or the team is removed from it.
- **FR-042**: Moderation actions by host team members MUST be recorded in the staff action log and review history in the same way as other moderators' actions.

#### Reader privacy

- **FR-043**: Host team members MUST be able to see what readers wrote and their public profile (username, display name, avatar). No screen, download, notification or other output made available to a person by virtue of host team membership MUST reveal a member's email address, IP address or other non-public account details.

#### Article feed

- **FR-044**: When a host has a feed set, the system MUST check it at the configured polling interval and create topics for new entries whose link belongs to the host, in the host's category, using the existing article import. Entries that do not belong to the host MUST be ignored. Changed entries MUST update the topic's first post as the existing import does.
- **FR-045**: Supported feed formats are RSS 2.0, Atom 1.0 and sitemaps with last-modified dates. Feeds larger than 5 MB MUST be rejected; at most 100 new entries MUST be imported per check. Feed content MUST be treated as untrusted input.
- **FR-046**: The host page MUST show the result of the last feed check: time, response status, number of entries, and the first 2,000 characters of the response, displayed as inert plain text.
- **FR-047**: Feed checks, article imports and image fetches MUST only contact public network addresses, with the check applied to every redirect as well as the first address, except as FR-048 allows. Content from a refused address MUST never be stored or shown.
- **FR-048**: An admin MUST be able to mark a host as an **Intranet host**, where the site's operator has permitted intranet hosts at all. For such a host, feed checks, article imports and image fetches MAY reach the host's own site on a private network; they MUST NOT reach any other non-public address. Host team members MUST NOT be able to set or clear this marking.

#### Reporting and logging

- **FR-049**: The host page MUST show, for the last 30 days, comments per article and the number of active commenters, and per-host totals for comments, commenters, readers signed in and the share of signed-in readers who continued to the forum. These figures MUST be aggregates only.
- **FR-050**: Team members MUST be able to download a commenter list for their host and a chosen period: one row per reader who commented on that host's articles in the period, with username, display name, the reader's id on the host site (when linked to this host), comment count and time of last comment — and nothing else.
- **FR-051**: The staff action log MUST record: host team changed (by admin), sign-in key generated, rotated or revoked, host settings changed (with the names of the changed fields, never key values), and commenter list downloaded — each with the acting person and the host.
- **FR-052**: At general availability, admins of sites that have embeddable hosts MUST see a notice pointing them to the host team setting.

### Key Entities

- **Embeddable host**: An external site (or section) whose articles show embedded comments. Existing entity, extended with: its team, its sign-in keys (current and, during rotation, previous with an end time), whether commenting is on, sign-in address, feed address, intranet marking, the categories its team may choose from, its chosen category, and the outcome of its last feed check.
- **Host team**: An ordinary forum group named by an admin as responsible for one or more hosts. Membership is managed by the group's owners.
- **Reader token**: A short-lived signed statement from a host that a particular reader (reader id, email, optional name and avatar address) is signed in on that host. Valid only for that host.
- **Reader link**: The remembered association between a host's reader (host + reader id) and one forum account. Either confirmed, or pending the account owner's confirmation when the account already existed.
- **Embed session**: The temporary state of a reader being signed in to one host's embeds, lasting at most as long as the token that established it. Not a forum sign-in.
- **Article topic**: The forum topic created for an article of a host. The unit that determines where a reader may comment and what a host team may moderate.
- **Comment**: A reply on an article topic; an ordinary forum post attributed to the reader's account.
- **Feed check result**: Time, status, entry count and response excerpt of a host's most recent feed check.
- **Commenter list**: A per-host, per-period export of commenters limited to public profile fields, the host's own reader id, and comment statistics.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On design-partner sites, at least 8% of signed-in host readers who view the comments go on to comment (baseline: 3.1% of readers who clicked through to the forum).
- **SC-002**: A signed-in host reader can post their first comment from the article page in a single submission, with no new tab, no sign-up form and no browser cookie prompt.
- **SC-003**: 100% of readers whose host email matches an existing forum account end up with exactly one forum account after using the embed.
- **SC-004**: In testing of every reader, visitor and cache combination, comment content from a read-restricted category is delivered to zero readers who cannot read that category.
- **SC-005**: A reader token from one host can be used to post, read restricted content or sign in on zero topics outside that host's articles.
- **SC-006**: No forum account can be acted as, or signed in to, through a reader token without that account having been created by reader sign-in or its owner having confirmed the link; zero staff accounts can be signed in to the forum through the embed.
- **SC-007**: A host team can complete host set-up (key, commenting, sign-in address, feed, category) in under 10 minutes with no admin involvement after the team has been named.
- **SC-008**: Support tickets tagged for embedding fall by 50% within two quarters of general availability.
- **SC-009**: 95% of comment page loads complete in under 300 ms, and an article receiving 40,000 views per minute causes the publicly visible comment page to be generated no more than about once per minute.
- **SC-010**: A newly published article in a host's feed is open for comments within one polling interval (15 minutes by default) in at least 99% of cases where the feed is reachable.
- **SC-011**: Zero outputs available to host team members (screens, downloads, notifications) contain a member's email or IP address.
- **SC-012**: A host team member can take zero moderation actions on topics that are not their host's articles, and cannot cause the forum to retrieve or display content from non-public network addresses.

## Assumptions

### Decisions where this specification tightens or departs from the PRD

Nobody was available to consult, so these were decided here. Each one resolves a place where a PRD detail, taken literally, conflicts with a PRD goal or would hand a host team (non-staff, possibly an outside agency) more reach than the PRD intends. Product and the embedding maintainer should review them before planning.

- **Linking to an existing account needs the owner's one-time confirmation (FR-009; PRD FR-2 links by email immediately).** Host teams generate their own keys and can therefore issue a token carrying any email address. Immediate linking would let anyone holding a host key comment as — and, through **Open full discussion**, sign in to the forum as — any member, including admins. The one-time confirmation keeps G2 (no second account) at the cost of one extra step, once, for existing members. The exact confirmation mechanism (for example a message to the account's address, or signing in on the forum once) is left to planning.
- **The embed never signs staff or two-factor accounts in to the forum (FR-018; PRD §7.3 signs in any linked account).** A host-issued token must not be able to stand in for a second factor or yield a staff session.
- **The forum hand-over is single-use and short-lived (FR-017), and does not depend on a cookie set inside the embed (FR-016).** PRD §7.3 sets the session cookie from within the embed, which the PRD's own background says browsers block; planning must pick a mechanism that works in a top-level tab.
- **Comments are confined to the token's host's articles, verified on the server (FR-005, FR-021; PRD §7.3 accepts a submitted topic id and bypasses posting permission checks).** Otherwise any valid reader token could post into any topic on the forum. The permission bypass is narrowed to exactly what PRD FR-7 asks for — the category's posting permission — and readers must still be able to read the topic (FR-020), consistent with Flow B where non-subscribers see no comment box.
- **Reader-specific and restricted views are never shared-cached (FR-029; PRD §7.2 keeps a one-minute shared cache on the comment page while rendering it per reader).** Taken literally that would serve one reader's members-only view to visitors. The one-minute shared cache stays for the public view, which is what carries front-page load (G6, SC-009).
- **Host team moderation is scoped to the host's articles (FR-040; PRD §7.4 makes the team moderators of the host's whole category).** Combined with the team choosing its own category, the PRD mechanism would let a team make itself moderator of any category it can post in, and would give desks sharing a category power over each other's articles. PRD §10 itself states the scope as "comments under the host's articles". This likely means the "no new moderation code" expectation in §7.4 does not hold; planning should size that.
- **Admins decide which categories a team may choose from (FR-031, FR-036; PRD FR-13 allows any category the team can create topics in).** Keeps Flow C (the desk switches category itself) while leaving the boundary with the admin.
- **The commenter list has no email, IP or other private columns (FR-050; PRD FR-19 asks for the admin user-export columns, which include email and IP addresses).** That conflicts directly with G5, which the PRD calls a condition of the beta. CRM matching is served instead by including the host's own reader id for each linked commenter.
- **Only admins can mark a host as an intranet host, the operator must permit it, and it reaches only the host's own site (FR-048; PRD FR-13/Flow E let the team tick it and §7.5 turns address checks off entirely for that host).** With team-set feed addresses and the response excerpt shown on the host page, the PRD version would let a non-staff member read from any internal address the forum server can reach. Flow E still works: the admin ticks the box once, the team sets the feed.
- **Feed addresses must be on the host's own site (FR-035) and feed excerpts are shown as inert text (FR-046).** Same reasoning; also matches the purpose of the feed.
- **A host-vouched email does not unlock email-based privileges (FR-008; PRD FR-2 treats it as confirmed).** The account is fully usable for commenting, which is all the PRD needs.
- **Token name and avatar do not overwrite a pre-existing account's profile (FR-011).** G2 says existing members appear with their own avatar; PRD FR-3 is read as applying to accounts created by reader sign-in.
- **Immediate key revocation added (FR-034).** PRD open question 1 is resolved as the PRD leans — rotation leaves signed-in readers signed in until their token expires — and revocation covers the case of an exposed key.

### PRD open questions

- **Q1 (rotation and sessions)**: sessions run to token expiry on rotation; see above.
- **Q2 (name on moderation notices)**: notices to readers say "the moderators", as today; showing the team's name is deferred.
- **Q3 (feed pagination/backfill)**: not in v1; only entries present in the feed at each check are considered.
- **Q4 (WordPress packaging)**: out of scope for this repository; this specification covers the forum side and the embed script only. Published token snippets (Node, PHP, Python) are documentation deliverables tracked separately.

### Other assumptions

- All members of a team group (not only its owners) may use the host page, as the PRD states.
- The reader token format and claims are as defined in PRD §9.1, and the embed script options as in §9.2; these are external contracts with host sites and are taken as given.
- The minimum trust level setting applies to the linked forum account; at the default (0) every signed-in reader qualifies.
- Topics for articles continue to be authored and created as the existing embedding feature does; this feature does not change who owns the first post.
- Readers who cannot read a restricted article's topic see the comment count; disclosing the count (but nothing else) to everyone is an intended product decision (G4).
- Per-host dashboard figures are aggregates; no per-reader activity is exposed beyond the commenter list.
- Beta and GA dates, partner programme and success-metric tracking are run by product; the specification only requires that the measurements in the success criteria can be taken.
- No git branch was created for this feature in this step; `001-embedded-conversations` names the specification directory.
