# Feature Specification: Embedded Conversations

**Feature Branch**: `001-embedded-conversations`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD — Embedded Conversations: sign in, comment and moderate right inside embedded Discourse comments (v1.2, approved for build). Readers signed in on a host site comment under articles without a cookie prompt; each embeddable host gets a host team that runs and moderates its own host; members-only articles keep members-only comments."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A host-site reader comments under an article (Priority: P1)

A reader who is signed in on a host site (a newspaper, a company blog, a course platform) opens an article. The host's page hands the embed a short-lived signed proof of who the reader is. The embed shows the comments and a comment box labelled with the reader's forum username. The reader writes a comment and sees it appear straight away, with no new tab, no second sign-up and no browser cookie prompt. If the reader's email already belongs to a forum account, the comment appears under that account (same username, avatar, badges, trust level). Otherwise an account is created for them.

**Why this priority**: This is the core of the feature and the most-requested embedding capability. Without it nothing else delivers value.

**Independent Test**: Enable the feature, give one embeddable host a sign-in key and turn commenting on. Load an article page with a valid reader proof for a reader who already has a forum account. Post a comment and confirm it shows immediately under that account. Repeat with a reader who has no account and confirm one is created and reused on the next visit.

**Acceptance Scenarios**:

1. **Given** commenting is on for the host and Ana's proof carries the email of her existing forum account `ana_k`, **When** she opens an article, **Then** she sees the comments and a comment box reading "Commenting as ana_k".
2. **Given** Ana is shown the comment box, **When** she submits a comment, **Then** it appears in the list at once under `ana_k`, with her avatar and badge, and no second account exists for her.
3. **Given** a reader has never been seen on this host and no forum account has their email, **When** their proof is first used, **Then** an account is created with their name, their email (treated as confirmed) and a username suggested from their name, and later visits with the same host reader id use that same account.
4. **Given** a reader has already been linked, **When** their proof later carries a different email, **Then** they still resolve to the same linked account.
5. **Given** a proof carries an avatar image address, **When** the account is created or the address changes, **Then** the account's avatar is updated from it.
6. **Given** a reader has the comment box, **When** they click **Open full discussion**, **Then** the topic opens on the forum in a new tab and they are already signed in as the same account.
7. **Given** a comment would exceed the post length or rate limits for the reader's trust level, or is caught by spam or watched-word checks, **When** they submit it, **Then** it is rejected with a clear message, exactly as on the forum, and the reader's text is kept in the box.
8. **Given** a reader posted a comment, **When** they edit or delete it within the window the forum allows for their trust level, **Then** the change succeeds; outside that window it is refused.

---

### User Story 2 - Members-only articles keep members-only comments (Priority: P1)

An article whose topic lives in a read-restricted category shows its comments only to readers whose forum account can read that category. Everyone else sees only the comment count and a "Members can join this conversation" teaser. Access changes take effect the next time a reader loads an article.

**Why this priority**: Without it, the feature would leak subscriber-only conversation to the public and could not be released. It is a release gate for Meridian and Fieldnote.

**Independent Test**: Place an article topic in a category readable by one group. Load it as a member of that group, as a signed-in host reader outside the group, and as a visitor. Confirm only the first sees comments. Then add and remove the reader from the group and reload.

**Acceptance Scenarios**:

1. **Given** the topic is in a category readable only by `meridian_subscribers` and has 40 comments, **When** Ana (a member) loads it, **Then** she sees the 40 comments and the comment box.
2. **Given** the same topic, **When** a visitor or a host reader outside the group loads it, **Then** they see "40 comments — Members can join this conversation" and no comment text, authors, or avatars.
3. **Given** a reader is added to the group, **When** they next load an article, **Then** they see the comments; **When** they are removed and load again, **Then** they no longer do.
4. **Given** restricted comments were just viewed by a member, **When** a non-member loads the same article moments later, **Then** the non-member still sees only the teaser (restricted content is never served to someone else from a shared copy).
5. **Given** a host reader cannot read the article's category, **When** they try to post a comment to it directly, **Then** the request is refused.

---

### User Story 3 - A host team sets up and runs its own host (Priority: P2)

An admin creates an embeddable host as today and names a host team (an ordinary group). Members of that team see the host under **Embedding** in their user menu and, on the host page, generate or rotate the sign-in key (shown once; the previous key stays valid for one hour after rotation), turn commenting on or off, set the sign-in address for the **Sign in to comment** button, set the article feed address, and choose the category where new articles land. They never need a forum admin after setup.

**Why this priority**: It removes the admin bottleneck (Meridian's 14 desks and two admins) but depends on the commenting story to be worth anything.

**Independent Test**: As admin, create a host and name a group as team. As a non-staff team member, open the host page, generate a key, enable commenting, change the category. Confirm a non-member cannot see or use the page, and that the changes take effect.

**Acceptance Scenarios**:

1. **Given** Tom is a member of the team group for `culture.meridianpress.example`, **When** he opens the user menu, **Then** an **Embedding** entry lists that host and links to its host page.
2. **Given** Tom is on the host page, **When** he generates a sign-in key, **Then** the key is displayed once and cannot be viewed again afterwards.
3. **Given** a key already exists, **When** Tom rotates it, **Then** the new key works immediately and tokens signed with the old key keep working for exactly one hour, then stop.
4. **Given** Tom turns **Commenting** on and sets a sign-in address, **When** a visitor loads an article of that host, **Then** a **Sign in to comment** button sends them to that address (or calls the host page's own sign-in callback when one is supplied).
5. **Given** Tom picks a new category, **When** the next article is imported, **Then** it lands in the new category; he can only pick from categories his team can create topics in.
6. **Given** someone is not in the team and not an admin, **When** they open the host page, **Then** access is denied and the host is not listed for them.
7. **Given** a group owner adds or removes a person from the team group, **When** that person next opens the user menu, **Then** their access to the host page matches their membership.
8. **Given** a team member or admin changes host settings, rotates the key, or an admin changes the team, **When** the change is saved, **Then** an entry is written to the staff action log naming who changed which fields (never the key value).
9. **Given** an admin creates or edits a host, **When** they pick the team, **Then** a host has at most one team, and one group may be team of several hosts.

---

### User Story 4 - A host team moderates the comments under its articles (Priority: P2)

Members of a host team can hide, delete, close, pin and unlist topics and comments under their host's articles, and handle flags on them in the review queue, without involving forum moderators.

**Why this priority**: Part of "hosts run themselves"; needed before desks accept public commenting at volume.

**Independent Test**: Flag a comment on an article of the host; confirm the flag appears in the team members' review queue and that a team member can hide the comment and close the topic. Move the host to another category and confirm moderation rights follow. Confirm team members get no rights on unrelated categories.

**Acceptance Scenarios**:

1. **Given** a reader flags a comment under a Culture article, **When** a Culture desk member opens the review queue, **Then** the flag is there and they can resolve it, hide the comment and close the topic.
2. **Given** the host's category is changed, **When** the change is saved, **Then** the team's moderation rights move to the new category and are removed from the old one.
3. **Given** a host is deleted or loses its team, **When** the change is saved, **Then** the team's moderation rights over that category are removed unless another host with the same team still uses that category.
4. **Given** the team had been made moderators of a category by an admin independently of this feature, **When** the host's category changes or the host is removed, **Then** that independent grant is left in place.
5. **Given** a team member moderates, **When** they act, **Then** the action appears in the staff action log and review history like any category moderator's action.

---

### User Story 5 - Articles get topics automatically from a feed (Priority: P2)

A host team sets an article feed (RSS, Atom or sitemap). Discourse checks it on a schedule and creates a topic for each new article whose link belongs to the host, so comments are open the moment an article is published; changed entries update the topic's first post. The host page shows when the feed was last checked, the status, the number of entries and the first 2,000 characters of the response, so the team can diagnose problems alone.

**Why this priority**: Fixes "new articles don't appear until someone visits" (33 tickets) and is the main ask for Northwind.

**Independent Test**: Point a host at a feed with three new entries and one entry on a different domain. Wait for the next check. Confirm three topics exist in the host's category, the foreign entry is ignored, and the host page shows the status. Modify one entry and confirm its topic updates.

**Acceptance Scenarios**:

1. **Given** a feed with new entries on the host's domain, **When** the next check runs, **Then** topics are created in the host's category and comments are open.
2. **Given** a feed entry whose link does not belong to the host, **When** the check runs, **Then** it is ignored.
3. **Given** a feed that returns an error or is unparseable, **When** the check runs, **Then** the host page shows the time, status, zero or partial entry count and the first 2,000 characters of the response.
4. **Given** a feed larger than 5 MB or with more than 100 new entries, **When** the check runs, **Then** oversized feeds are rejected with a visible status and at most 100 new entries are imported per check, the rest following in later checks.
5. **Given** an Intranet host (see Story 6), **When** its feed and articles live on a private network, **Then** the check and import succeed.
6. **Given** no feed address is set, **When** the scheduler runs, **Then** the host is not checked.

---

### User Story 6 - Intranet hosts (Priority: P3)

A self-hosted forum inside a company network embeds an internal blog that is not reachable from the internet. Such a host can be marked **Intranet host** so feed checks and article imports can reach private addresses.

**Why this priority**: Required for the Northwind beta but narrow in audience, and it widens what the server may reach, so it must be tightly controlled.

**Independent Test**: With a host that resolves to a private address, confirm feed checks fail while the host is not marked Intranet, and succeed once an admin marks it. Confirm a non-admin team member cannot turn the flag on.

**Acceptance Scenarios**:

1. **Given** a host resolving to a private address and not marked Intranet, **When** a feed check runs, **Then** it is refused with a visible status.
2. **Given** an admin marks the host Intranet, **When** the next check runs, **Then** the feed and articles are fetched from the private network.
3. **Given** a host team member who is not an admin, **When** they view the host page, **Then** they can see the flag's state but cannot change it.
4. **Given** an Intranet host, **When** a reader's avatar address or any other address not belonging to the host is fetched, **Then** the normal protections apply and the private network is not reachable through it.

---

### User Story 7 - Host reporting and commenter list (Priority: P3)

The host page shows comments per article and active commenters for the last 30 days. Team members download a commenter list as CSV for a chosen period, so desks can match commenters to their subscriber records. The list contains public profile information and the host's own reader id, never email or IP addresses.

**Why this priority**: Valuable to desks but not needed to launch commenting.

**Independent Test**: With a host that has comments from several readers, open the host page, check the counts, then download the list and confirm its columns and rows.

**Acceptance Scenarios**:

1. **Given** comments exist on the host's articles, **When** a team member opens the host page, **Then** comments per article and the active-commenter count for the last 30 days are shown.
2. **Given** a chosen period, **When** a team member downloads the commenter list, **Then** it has one row per reader who commented on the host's articles in that period, with username, name, avatar address, the host's own reader id, `comments_count` and `last_commented_at`.
3. **Given** any download or any report view, **When** the file or page is inspected, **Then** it contains no email address, no IP address and no other private member data.
4. **Given** a download happens, **When** it completes, **Then** a staff action log entry records who downloaded it.
5. **Given** a commenter has no host reader link (commented on the forum directly), **When** the list is built, **Then** only comments on the host's articles count, and a blank reader id is shown if they have none.

---

### Edge Cases

- **Invalid proof**: bad signature, unknown host, host claim not matching the host the embed belongs to, expired, missing required fields, `exp` more than the allowed lifetime after `iat`, or issued in the future. The reader is treated as a visitor (read-only, **Sign in to comment** shown) and no account is created or touched. Nothing about why is revealed to the page beyond "not signed in".
- **Host without a key, with the feature off, or with commenting off**: proofs are ignored; no comment box is shown; posting is refused.
- **Feature switched off site-wide**: the embed behaves exactly as today, including existing hosts.
- **Rotated key**: old-key proofs work for one hour then fail; existing embed sessions run to their expiry.
- **Existing account with the proof's email is staff, or is suspended/silenced/deactivated**: staff accounts are never linked or signed in through a host proof (the reader remains a visitor). Suspended accounts cannot comment. Silenced accounts cannot comment.
- **Unverified email on an existing account**: not linked automatically; the reader is treated as a visitor.
- **Account creation refused by site rules** (blocked or non-allowed email domain, invalid name): the reader is treated as a visitor and the host team can see nothing about the reader's email.
- **Proof email collides with two readers on the same host**: the link is per host reader id; a second reader id with an already-linked email is refused rather than merged.
- **Comment on a topic not belonging to the host**, or one that does not exist, or one in a category the reader cannot read: refused, with no information about the topic's existence.
- **Closed, archived or deleted topic**: no comment box; posting refused, as on the forum.
- **Trust level below `embed_comment_box_min_trust_level`**: comment box hidden and posting refused.
- **Reader's token expires while the page is open**: the next action asks the host page for a fresh proof or falls back to **Sign in to comment**; typed text is not lost.
- **Reader opens full discussion without an active session**: refused; no forum session is created.
- **Feed edge cases**: redirects to unauthorised destinations, entries without a link, duplicates of an existing topic, an unreachable host, slow responses. Each ends in a visible status and never blocks other hosts' checks.
- **Several hosts share one team and one category**: removing one host must not remove moderation rights still needed by another.
- **Group deleted or team removed while a host remains**: host keeps working for readers; no team members exist; admins still manage it.
- **A single-page application that cannot reload the embed**: supplies its own sign-in callback instead of the sign-in address.
- **Very popular front page article**: all signed-out and unrestricted readers see the same page without per-reader work (see SC-006).

## Requirements *(mandatory)*

### Functional Requirements

**Reader sign-in**

- **FR-001**: A host site MUST be able to sign a reader in to the embed by supplying a signed reader proof, which the host creates with its sign-in key and which names the host, the reader's id on the host, the reader's verified email, and issue and expiry times; display name and avatar address are optional.
- **FR-002**: The system MUST accept a proof only if its signature verifies against the host's current key (or the previous key while still valid), it names the host the embed belongs to, it has not expired, it was not issued in the future, and its lifetime does not exceed the admin-configured maximum (default 24 hours, at most 168).
- **FR-003**: The first time a reader id from a host is seen, the system MUST link it to a forum account and remember the link: to the existing account with the proof's email if there is one, otherwise to a newly created account using the proof's name, the proof's email (treated as confirmed) and a username suggested from the name.
- **FR-004**: Once linked, the reader id MUST resolve to the same account regardless of later changes to the email or name in the proof, so a reader never ends up with two accounts and a changed email cannot redirect the link.
- **FR-005**: The system MUST NOT link or sign in a reader to a staff (admin or moderator) account, or to an account whose email is not verified, and MUST apply normal account-creation rules (blocked or allowed email domains, name and username validation) when creating accounts.
- **FR-006**: The system MUST set the account's avatar from the proof's avatar address when the account is created and whenever the address changes, fetching it with the same safeguards as any user-supplied address.
- **FR-007**: **Open full discussion** MUST open the topic on the forum with the reader signed in as the same account, without relying on cookies inside the embed. It MUST require a valid reader proof, and MUST NOT be possible for readers who could not otherwise be signed in under FR-005.
- **FR-008**: A reader's embed sign-in MUST be recognised only by the embed's own endpoints; it MUST NOT by itself create a forum login or set a forum cookie. Only the explicit continue action creates a forum login.
- **FR-009**: Readers without a valid proof MUST see the embed as visitors do today, plus a **Sign in to comment** button that goes to the host's sign-in address, or calls the host page's sign-in callback when one is provided. If neither exists, no button is shown.
- **FR-010**: The embed script MUST accept the reader proof, the embed address, the existing class name option and the sign-in callback as its options; the existing options MUST behave as today.

**Comments**

- **FR-011**: When the feature and commenting are on for the host and the reader is signed in and meets `embed_comment_box_min_trust_level`, the system MUST show a comment box under the comments naming the account the reader is commenting as.
- **FR-012**: Comments MUST use Markdown and be subject to the same length limits, rate limits, spam checks and watched-word rules as forum posts for the reader's trust level, and MUST be refused for suspended or silenced accounts.
- **FR-013**: A signed-in host reader MUST be able to comment on any article topic of a host with commenting on, even if the reader's forum groups do not permit creating posts in that category, **provided** the reader can read that category (FR-018) and the topic is open.
- **FR-014**: A comment MUST be accepted only for a topic that was imported for that same host. The comment box submits the comment together with the topic the embed is showing; any other topic MUST be refused.
- **FR-015**: After posting, the reader MUST see the updated comment list at once, including their new comment, without waiting for any cached copy to refresh and without reloading.
- **FR-016**: Readers MUST be able to edit and delete their own embedded comments for as long as the forum allows for their trust level.
- **FR-017**: Reactions, likes, polls, uploads, threaded replies and chat are not part of the embed; the comment list is shown in post order.

**Members-only articles**

- **FR-018**: For an article topic in a read-restricted category, the system MUST show comment text, authors and avatars only to readers whose linked forum account can read the category; everyone else MUST see only the comment count and the "Members can join this conversation" teaser.
- **FR-019**: Changes to a reader's category access (added to or removed from groups) MUST be reflected the next time that reader loads an article.
- **FR-020**: Comment lists for restricted topics MUST NOT be served from any copy shared between readers with different access; unrestricted topics MAY be shared.

**Host teams and the host page**

- **FR-021**: In admin, an admin MUST be able to name one group as the host team of each embeddable host, or none. One group may be the team of many hosts.
- **FR-022**: Host team members and admins MUST see their hosts under **Embedding** in the user menu, and open a host page for each. Everyone else MUST be denied the page and its data.
- **FR-023**: On the host page, team members MUST be able to: generate or rotate the sign-in key (shown once only; the previous key remains valid for 1 hour after rotation); turn commenting on or off; set the sign-in address; set the article feed address; choose the article category; view feed status; view reporting; download the commenter list.
- **FR-024**: The **Intranet host** setting MUST be changeable only by admins; team members see its state. (See Assumptions.)
- **FR-025**: The category a team member can choose MUST be limited to categories the team can create topics in. The page MUST state that choosing a category gives the team moderation rights over every topic in it.
- **FR-026**: Existing hosts MUST keep working unchanged until an admin names a team. Commenting is off until a team member or admin turns it on.
- **FR-027**: The system MUST NOT expose the sign-in key after its one-time display, in any page, response, log or export, and MUST store it so that a database copy alone does not reveal it.

**Moderation**

- **FR-028**: Naming or changing a host team, or changing its category, MUST give the team category-moderator rights over the host's category and remove them from the old category, exactly as an admin granting category moderation would. Team members MUST get the review queue, flags, and hide, delete, close, pin and unlist actions for topics in that category.
- **FR-029**: When a host is deleted or loses its team, the team's moderation rights over the category MUST be removed unless another host with the same team still uses that category, or an admin granted them separately.
- **FR-030**: Host team moderation MUST show in the staff action log and review history like other category moderators' actions. Notices shown to readers MUST say "the moderators" and not name the team.

**Article feed**

- **FR-031**: For each host with a feed address, the system MUST check the feed at the interval set by `embed_feed_poll_minutes` (default 15, minimum 5) and create topics for new entries whose link belongs to the host, and update the first post of topics for changed entries.
- **FR-032**: Feeds MUST be accepted as RSS 2.0, Atom 1.0 or sitemap (with last-modified dates), up to 5 MB, with at most 100 new entries imported per check. Older-page backfill is not done.
- **FR-033**: After every check the host page MUST show the check time, HTTP status, entry count, and the first 2,000 characters of the response.
- **FR-034**: Feed checks and article imports MUST follow the same safeguards against reaching internal addresses as other server-side fetches, including at each redirect, except for hosts marked Intranet, which may reach private networks for the feed and articles (including images) of that host only.
- **FR-035**: A failing feed or host MUST NOT delay or fail the checks of other hosts.

**Reporting and privacy**

- **FR-036**: The host page MUST show comments per article and active commenters over the last 30 days.
- **FR-037**: Team members MUST be able to download a commenter list for a chosen period: one row per reader who commented on the host's articles, with username, name, avatar address, the host's own reader id, `comments_count` and `last_commented_at`.
- **FR-038**: Host teams MUST never receive any member's email address or IP address through the host page, the list, reports, review items shown to them, or any other feature path introduced here. The commenter list therefore does not include the admin user list's email, IP or other private columns.
- **FR-039**: The system MUST record in the staff action log: host team changes (admin), key rotation or generation, setting changes with the changed fields (team member or admin), and commenter list downloads.
- **FR-040**: An admin MUST be able to switch the whole feature off with `embed_conversations_enabled` (default off); while off, all of the above behaves as it does today. Admins also control the maximum reader proof age, feed polling interval and the minimum trust level for the comment box.
- **FR-041**: Sites with embeddable hosts MUST show admins a notice about the host team setting when the feature becomes generally available.
- **FR-042**: A per-host summary of comments, commenters, readers signed in and the percentage who continued on the forum MUST be available to admins and host teams.

### Key Entities *(include if feature involves data)*

- **Embeddable host**: An existing site address allowed to embed topics. Gains: host team, current and previous sign-in key with previous-key expiry, commenting on/off, sign-in address, feed address, Intranet flag, and last feed check details (time, status, entries, 2,000-character excerpt).
- **Host team**: An ordinary group attached to a host (at most one per host; a group may serve many hosts). Its members run the host and, through the host's category, moderate it.
- **Reader proof**: A short-lived signed statement from a host site identifying one of its readers (host, reader id, verified email, optional name and avatar address, issue and expiry times).
- **Reader link**: The remembered association between a host and a host reader id and a forum account; unique per host and reader id.
- **Embed sign-in session**: A temporary recognition of a reader by the embed's endpoints for the life of their proof; not a forum login.
- **Host category**: The category new articles for a host land in; moderated by the host team.
- **Commenter list / host report**: Aggregates of comments and commenters per host, built from public profile data and the host's reader ids only.
- **Staff action log entries**: Records for team changes, key rotation, setting changes and list downloads.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A host-site reader can go from opening an article to seeing their own posted comment in a single page, with no extra tab, no second sign-up and no browser permission prompt, in at least 99% of attempts with a valid proof across Safari, Firefox and Chrome with default privacy settings.
- **SC-002**: On partner sites, the share of readers who comment rises from 3.1% to at least 8%.
- **SC-003**: Zero readers who already have a forum account end up with a second account in beta acceptance testing, and zero comments from restricted articles are shown to readers who cannot read the category (verified by adversarial test passes before beta and GA).
- **SC-004**: A host team member who is not staff can complete setup (key, commenting, sign-in address, feed, category) and moderate a flagged comment without any forum admin action; in beta, admin tickets for these tasks from partners drop to zero.
- **SC-005**: Embedding-tagged support tickets fall by 50% within two quarters of general availability.
- **SC-006**: A comment page renders in under 300 ms for 95% of requests, including peak load of 40,000 views per minute on one article, without a noticeable rise in forum load for other users.
- **SC-007**: New articles in a feed have an open topic within the polling interval plus 2 minutes in 99% of checks on healthy feeds.
- **SC-008**: In review of every host-team-visible page, download and message, 0 email or IP addresses appear.
- **SC-009**: After a reader's group membership changes, 100% of their next article loads reflect it.
- **SC-010**: A host team can diagnose a broken feed from the host page alone in at least 90% of partner feed incidents.

## Assumptions

- **Resolved open questions (PRD §13)**: (1) Rotating a key does not end existing embed sessions; they run to expiry. (2) Notices to readers say "the moderators", not the team name. (3) The feed does not follow pagination links to backfill older articles in v1. (4) Where the token snippet ships for WordPress is outside this feature; this specification covers the forum side and the published token documentation only.
- **Intranet flag is admin-only (changes PRD Flow E / FR-13)**: letting non-staff team members enable access to private networks would let them make the server fetch internal addresses, so only admins can turn it on; teams can see it. The Northwind team asks their admin once during setup. Flow E is otherwise unchanged. The feed excerpt is shown as plain text only.
- **Account linking is restricted (hardens PRD FR-2)**: because a host controls what email a proof carries, linking by email to staff accounts or unverified accounts is refused, links are by reader id once made, and account-creation rules still apply. Without this a host team could sign in as any member. Linking to ordinary members' accounts by email follows the PRD, since one identity (G2) is a stated goal.
- **Commenter list excludes email and IP (resolves a conflict between PRD G5 and FR-19)**: G5 and the DPO condition prevail. "Same columns as the admin user list export" is read as the public-profile columns only; the host's own reader id is added so desks can match commenters to their CRM.
- **Commenting permission**: host readers bypass the forum's category posting permission (FR-013), but not visibility, topic state, suspension, silencing, rate limits or content checks.
- **Topic belongs to host**: "imported for that host" means the topic was created from an article address that the host owns; manually created topics in the host's category are not commentable from the embed.
- **Caching**: signed-out and unrestricted page views are shared for up to one minute as today; pages for restricted topics and for readers are per-reader or not shared. Details are left to planning.
- **Editing and deleting own comments** happens in the embed within the forum's time windows; anything beyond that is done on the forum.
- **Reader proof format**: a standard signed token using the host's key with HMAC SHA-256; the claim names are given in FR-001. Sample code for Node, PHP and Python is documentation deliverables.
- **Scope**: v1 excludes reactions, likes, polls, uploads, nested replies, per-host themes and chat embeds. No existing API-framework change is expected; if one proves necessary it needs the framework owner's approval first.
- **Team members are ordinary members**: the host page checks membership each time, and removing someone from the team group removes access immediately.
- **Beta and rollout**: beta on 15 Feb 2027 with the four design partners (hosted, plus Northwind self-hosted); general availability on 29 Mar 2027 in the 3.7 release, behind `embed_conversations_enabled`.
