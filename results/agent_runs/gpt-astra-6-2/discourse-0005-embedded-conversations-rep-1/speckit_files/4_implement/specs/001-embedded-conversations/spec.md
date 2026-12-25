# Feature Specification: Embedded Conversations

**Feature Branch**: Detached checkout

**Created**: 2026-12-23

**Status**: Draft specification for approved PRD v1.2

**Input**: Let readers sign in and comment under an article, and let the publisher’s editors run that article’s conversation.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Join the conversation under an article (Priority: P1)

Ana reads Culture while signed in to Meridian. She wants her reply to carry the same name, avatar and badges her fellow readers recognize on the forum.

**Why this priority**: Today only 3.1% of readers who follow the discussion link go on to post.

**Independent Test**: Open a public test article with third-party cookies blocked. Try an established linked account, a first-time reader and a signed-out visitor.

**Acceptance Scenarios**:

1. **Given** Ana has linked her forum identity, **when** she opens Culture, **then** she sees “Commenting as ana_k” and can submit a Markdown comment in place, without another sign-in, tab or cookie prompt. Her accepted comment appears immediately in post order.
2. **Given** a verified first-time reader with no matching forum account, **when** they first join, **then** they receive one account and keep its username and history on return.
3. **Given** Ana chooses **Open full discussion**, **when** the topic opens in a new tab, **then** she arrives as ana_k. A signed-out visitor can read public comments and use **Sign in to comment** to sign in with the publisher.

### User Story 2 - Read a subscriber discussion (Priority: P1)

A subscriber can participate under a members-only investigation. The desk can publicize the existence of the conversation while keeping its contents private.

**Why this priority**: Subscriber access is a condition of publishing these conversations.

**Independent Test**: Load the same article as an authorized subscriber, a signed-in nonmember and a visitor, in alternating order.

**Acceptance Scenarios**:

1. **Given** 40 visible comments in Members, **when** a reader without category access opens the article, **then** the discussion shows only “40 comments — Members can join this conversation”.
2. **Given** the publisher adds or removes Ana’s subscriber membership, **when** she next loads the article, **then** her view reflects the change even if someone else just viewed it. A reader who loses access cannot submit from a previously opened page.

### User Story 3 - Run a desk’s host (Priority: P2)

Tom’s group owns the day-to-day work for Culture. After assignment by an admin, an ordinary team member can configure where new discussions appear and how readers join them.

**Why this priority**: Fourteen desks at Meridian share two forum admins.

**Independent Test**: Assign a group to one of two hosts and exercise the host settings as a member, a group owner and an unrelated forum member.

**Acceptance Scenarios**:

1. **Given** an admin assigns Culture to Tom’s group, **when** a member opens **Embedding** in the user menu, **then** they can select Culture, generate its key, configure reader sign-in and feed, and enable commenting.
2. **Given** the desk changes the destination to an eligible Arts category, **when** the next article arrives, **then** its topic lands in Arts and existing Culture topics stay where they were.
3. **Given** the group owner removes a member, **when** that person next requests a team action, **then** the forum denies access unless another independent role permits it.

### User Story 4 - Moderate and report on the desk’s articles (Priority: P2)

A Culture editor handles a flag, closes the discussion overnight and reports on participation.

**Why this priority**: Publisher teams, including outside agencies, need to resolve routine issues without forum staff intervention.

**Independent Test**: Put articles from two hosts and an ordinary forum topic in one category. Give an editor team membership for just one host.

**Acceptance Scenarios**:

1. **Given** flags on all three topics, **when** the editor opens the review queue, **then** team membership gives them the Culture flag alone. They can hide the comment and close its topic. Staff can identify the editor and action in review history.
2. **Given** one reader commented twice on Culture and once elsewhere, **when** the editor downloads the period’s list, **then** that reader appears once with two comments and their latest Culture comment time. The export exposes only the permitted public fields and activity measures.

### User Story 5 - Open discussions when articles are published (Priority: P2)

Northwind’s employees can discuss an intranet article before anyone has visited its embed.

**Why this priority**: Feed discovery supports both public publishers and self-hosted sites whose articles are reachable only internally.

**Independent Test**: Publish an entry on an approved intranet feed, wait one polling interval, change the article and check the desk’s feed status.

**Acceptance Scenarios**:

1. **Given** Northwind has enabled its approved intranet host, **when** the feed lists a new matching article, **then** its topic and approved article images are available within the default 15-minute interval. A changed entry updates the first post of that same topic.
2. **Given** the feed fails, **when** an editor opens the host page, **then** the last attempt and its outcome are visible. A later successful check can import the article exactly once.

### Edge Cases

- Expired, malformed, future-issued or wrong-host credentials confer only visitor access. A rejected attempt cannot create an account, post or forum login.
- Two first visits for the same reader resolve to one identity. A changed email on an established link cannot switch it to a different account.
- A closed topic, revoked membership, disabled host or substituted topic is checked again at submission. A rejected comment creates no post and reveals no restricted content.
- A failed avatar fetch leaves the existing or default avatar in place. A failed or oversized feed cannot replace an existing first post with an error page.
- Two hosts can share a team or category. Removing one host or team assignment withdraws only privileges derived from that assignment.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-01 | Accept a publisher’s signed reader token for its matching host and article. Require host, stable reader ID, verified email, issue time and expiry. Accept optional display name and avatar. Honor expiry and the configured maximum lifetime. Embed sign-in alone grants access only within that host’s embed. |
| FR-02 | Remember the host and reader ID as a pair. For a matching email, link the existing account once the forum has independently established the reader’s authority over it. Otherwise, if no account matches, create one with confirmed email, supplied name when present and an available suggested username. Preserve account history, badges and trust level on return. Import the supplied avatar on creation and when it changes for the linked reader. |
| FR-03 | **Open full discussion** must take the reader directly to the displayed topic as the same member with third-party cookies blocked. An existing account requires forum-authorized sign-in or previously granted continuation consent. |
| FR-04 | Keep existing embed URL and class options. Support the publisher’s reader token and sign-in callback. **Sign in to comment** invokes the callback when configured, otherwise opens the host’s configured sign-in page. |
| FR-05 | Show the composer only on an enabled host to a signed-in reader meeting the site’s minimum trust level who can read the topic and participate. Permit replies even where category topic-creation or reply rules would otherwise prevent them. Preserve topic closure, account restrictions, post length, rate limits, spam controls and watched-word rules. |
| FR-06 | Accept Markdown on the displayed host article only. After an accepted submission, show the author the refreshed comments in post order immediately. Permit editing and deleting one’s own embedded comments within the forum’s usual limits while commenting is enabled. |
| FR-07 | Apply current forum read access to every view and comment action. For restricted articles, unauthorized readers receive only the visible comment count and membership teaser. Reused responses must preserve each reader’s access and identity. |
| FR-08 | Only admins can create/delete hosts and assign or replace the single optional team per host. One ordinary group may serve several hosts. Group owners manage membership as usual. Members can reach their assigned hosts from **Embedding** in the user menu and directly on the host page. |
| FR-09 | Members and admins can generate or rotate a host key, see the newly issued secret once, toggle commenting, set the sign-in and feed URLs, enable approved intranet access, view feed status and select a destination in which the team may create topics. A replacement key takes effect immediately and its predecessor remains valid for one hour. Destination changes apply to future articles. |
| FR-10 | Team authority covers flags and moderation only on the assigned host’s article discussions. Support hiding/deleting comments and closing, pinning or unlisting topics with the usual tools. Preserve staff and independently assigned permissions. |
| FR-11 | Poll configured RSS 2.0, Atom 1.0 and sitemap feeds with last-modified dates at the configured interval. Accept feeds up to 5 MB and import at most 100 new entries per check. Create one topic per matching host article and refresh the first post when the source changes. Repeated checks must make progress through outstanding entries without duplicates. |
| FR-12 | Show the last feed check time, HTTP status when available, entry count and up to the first 2,000 characters of the response as safe text with private data removed. Explain connection, size or parsing failures when there is no usable response. |
| FR-13 | Allow intranet feeds, article imports and images only within destinations authorized by the site operator for that host, including after redirects. Public hosts retain normal network restrictions. Reader-supplied avatar addresses cannot use a publisher’s intranet authorization. |
| FR-14 | On each host show comments per article and distinct active commenters over the last 30 days, plus comment, commenter and signed-in reader totals and the percentage of signed-in readers who continued to the forum. |
| FR-15 | Allow team members and admins to export a selected period as CSV, one row per distinct reader who commented on that host. Include username, public name, public avatar, comments_count and last_commented_at. All team-visible reports, diagnostics and moderation views must withhold email, IP addresses and other private member attributes. |
| FR-16 | Record actor, host and time for team changes, key rotation, settings changes and commenter-list downloads in the staff action log. Identify changed settings without recording secrets. Record team moderation in the staff action log and review history. |
| FR-17 | Ship in core under Embedding. Admins control embed_conversations_enabled (default off), embed_reader_token_max_age_hours (default 24, maximum 168), embed_feed_poll_minutes (default 15, minimum 5) and embed_comment_box_min_trust_level (default 0). Preserve existing read-only embeds until activated. Existing hosts start with commenting off. |
| FR-18 | Provide publisher integration examples for Node, PHP and Python and document the existing embed options alongside readerToken and onSignInRequested. At general availability show sites with embeddable hosts an admin notice pointing to team assignment. |

### Key Entities

- **Embeddable host** — publisher address and article matching rules, one destination category, optional team, sign-in configuration, commenting policy and feed status.
- **Reader link and embed session** — a durable association between one host’s reader ID and a forum member, and time-limited recognition of that member on that host.
- **Article discussion** — a host article associated with one forum topic, its imported opening post, ordered comments and moderation history.
- **Host team** — an ordinary group whose current members receive responsibilities for the hosts assigned to it.
- **Participation report** — article and reader activity attributed to a single host and reporting period.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** — At least 8% of distinct signed-in partner readers who view an eligible discussion submit a comment in the measurement period. Report the historical 3.1% click-through cohort separately because its denominator differs.
- **SC-02** — Embedding support tickets fall by at least 50% against an equal-length prelaunch period for the same sites.
- **SC-03** — At 40,000 article views per minute, p95 comment-page render time stays below 300 ms. An unchanged public article requires at most one full rendering of its shared comment list per minute.
- **SC-04** — Each of the four beta partners can demonstrate sign-in, posting and same-account continuation with third-party cookies blocked. Each desk can configure its assigned host and resolve a flagged comment without admin help after assignment.
- **SC-05** — Across the subscriber, visitor and nonmember scenarios, zero restricted comment bodies reach unauthorized readers. Across all desk reporting scenarios, zero private member fields reach the team.

## Assumptions

- **Identity trust** — An ordinary desk or outside agency can issue tokens. Matching email identifies a candidate account, but linking an existing member requires forum-controlled proof or a site-admin-approved identity provider authorized for that account. Prior linking or trusted publisher SSO enables the one-step journey. Publishers verify email before issuing tokens. Subscriber group synchronization remains the publisher’s responsibility.
- **Rotation** — Established embed sessions run to their original expiry following routine rotation. After the hour of overlap, the previous key cannot establish a fresh session. Current reader permissions still apply throughout.
- **Moderation** — Reader-facing notices say “the moderators”. The host/article association defines the desk’s remit even when categories are shared or a host changes category.
- **Reporting** — The DPO’s public-profile limit governs the export wherever admin-export parity would disclose private fields. Counts use visible comments in the selected period and each reader counts once per host. Compare conversion and ticket volume over the first full 30 days following rollout and the preceding 30 days where applicable.
- **Feed access** — A self-hosted operator can approve Northwind’s intranet destinations in advance. Editors can then enable the host and diagnose its approved feed independently. First-run discovery uses the supplied feed only. Following pagination for historical backfill is deferred.
- **Distribution** — The WordPress checkbox belongs in the existing WP Discourse plugin and is a coordinated external deliverable. The core release supplies the PHP example. Beta targets Meridian, Northwind, Fieldnote and Larkspur on 15 February 2027, with weekly partner calls. General availability targets Discourse 3.7 on 29 March 2027.
- **Scope** — V1 keeps flat post order and existing class-based styling. Reactions, likes, polls, uploads, nested replies, new host themes and chat embeds are outside this release. Readers can use the full forum for its existing interactions.
