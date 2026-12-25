# Feature Specification: Community Links

**Feature Branch**: `001-community-links`

**Created**: 2026-12-25

**Status**: Draft

**Input**: PRD "Community Links: bridge categories between Discourse communities", v1.2, approved for build. Two Discourse sites are linked by their admins; category moderators then bridge a category on one site to a category on the other, so topics, replies, edits, files and moderation appear on both. Ships as the bundled plugin `discourse-community-links`, off by default. Beta 8 Feb 2027, GA 22 Mar 2027.

References such as "(PRD FR-5)" point to the source requirement. Where this spec deliberately differs from the PRD, the requirement is marked **[Changed]** and explained under [Changes from the PRD](#changes-from-the-prd).

**Terms used throughout**

- **Home site**: the site where a post, topic or person originates. The other site holds a **mirrored copy**.
- **Shared topic**: a topic that has been mirrored on a bridge, on either site.
- **Audience**: the set of people who can read a category. An audience is "at least as wide" as another when everyone in the second is also in the first.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link two communities (Priority: P1)

A site admin invites a partner community by entering its address and a display name, and receives a one-time link code. They pass it to the partner's admin, who pastes it, reviews who they are linking with, and confirms.

**Why this priority**: Nothing else works without a trusted link between the two sites.

**Independent Test**: With two sites, create an invitation on one and accept it on the other; both show the same active link and nothing is shared yet.

**Acceptance Scenarios**:

1. **Given** the feature is enabled on both sites, **When** Admin A invites site B and Admin B pastes the code, **Then** Admin B sees site A's title, logo and address before confirming, and after confirming both sites list the link as active.
2. **Given** a code that was already used, has expired after 7 days, or was cancelled, **When** someone submits it, **Then** it is refused and no link is created.
3. **Given** an invitation for site B, **When** a different site submits the code, **Then** it is refused.
4. **Given** the site already has its maximum number of links, **When** an admin invites or accepts another, **Then** they are told the limit is reached.
5. **Given** a partner whose address or file hosts are on a private network, **When** an admin reviews the link, **Then** those hosts are listed separately and stay unreachable until the admin approves each one and the hosting operator permits its address range.
6. **Given** a moderator who is not an admin, **When** they try to open link management, **Then** access is denied.

---

### User Story 2 - Bridge a category (Priority: P1)

Someone who moderates a category proposes bridging it to a category on a linked site and picks a direction. The partner category's moderator reviews and accepts. Recent topics are copied and new activity flows from then on.

**Why this priority**: This is the choice that turns a link into shared conversation, and it must not need a site admin each time.

**Independent Test**: On an active link, propose and accept a bridge between two categories, then check that recent topics appear in the chosen direction.

**Acceptance Scenarios**:

1. **Given** an active link, **When** a bridge manager opens their category's Community links tab, **Then** they can choose a link, one of the partner's offered categories, and Two-way (default), Receive only or Send only.
2. **Given** a proposal, **When** the partner's bridge manager views it, **Then** they see the direction, who can read the category on each site, which subcategories are included, and what partner moderators will be able to do, before accepting or declining.
3. **Given** a proposal that has not been accepted, **When** anyone posts in either category, **Then** nothing crosses.
4. **Given** a bridge is accepted, **When** it becomes active, **Then** the 30 most recent eligible topics and their posts appear with original dates and without notifying anyone.
5. **Given** a bridged category, **When** a subcategory readable by at least the same audience is created, **Then** it is shared automatically without action by an admin.
6. **Given** a bridged category, **When** a subcategory with a narrower audience exists or is created, **Then** none of its content or its name is shared unless a bridge manager who can read it explicitly includes it.
7. **Given** a person who does not moderate the category, including a partner moderator, **When** they try to propose, accept, pause or remove a bridge, **Then** they are refused.
8. **Given** an active bridge, **When** a bridge manager pauses it, **Then** nothing is sent or applied; **When** it resumes within 7 days, **Then** waiting changes are applied in order.

---

### User Story 3 - Hold one conversation across both sites (Priority: P1)

Members post, reply and edit on their own site as usual. People on the partner site see the same conversation with each author shown by their home identity.

**Why this priority**: This is the core value of the feature.

**Independent Test**: On a two-way bridge, start a topic on one site, reply from the other and edit the first post; both sites show the same content and correct authors.

**Acceptance Scenarios**:

1. **Given** a two-way bridge, **When** Maya opens a topic on the public site, **Then** it appears on the employee site within seconds under her name with a "via Northwind Community" badge.
2. **Given** that topic, **When** Arjun replies on the employee site, **Then** the reply appears in Maya's topic, attributed to Arjun, and Maya receives her normal reply notification.
3. **Given** a shared post, **When** its author edits it on their home site, **Then** the edit appears on the other site.
4. **Given** a shared topic, **When** a moderator moves it to a category outside the bridge with at least as wide an audience, **Then** replies continue to flow both ways.
5. **Given** a shared topic, **When** a moderator moves it to a category with a narrower audience, or turns it into a personal message, **Then** sharing stops from that moment, no later content crosses in either direction, and the partner's copy shows that the conversation is no longer shared.
6. **Given** a whisper, a hidden post, a post awaiting approval or a small-action post, **When** it exists in a shared topic, **Then** it is never sent and its existence is not revealed.
7. **Given** a delivery naming one of our topics that was never shared on that bridge, **When** it arrives, **Then** it is refused and that topic is unchanged.
8. **Given** a member composing in a bridged category, **When** the composer opens, **Then** they can see which community their post will be shared with.

---

### User Story 4 - End the partnership immediately (Priority: P1)

Either site admin removes the link. Sharing stops at once in both directions while existing copies remain readable.

**Why this priority**: Admins will not link sites unless they can reliably stop sharing.

**Independent Test**: Queue activity on both sides, remove the link on one, and confirm that nothing queued or new crosses afterwards.

**Acceptance Scenarios**:

1. **Given** an active link, **When** either admin removes it, **Then** the removing site stops sending and accepting at once, including anything already queued or received but not yet applied.
2. **Given** a removed link, **When** the partner sends a change stated to have been written before the removal, **Then** it is refused.
3. **Given** a removed link, **When** the partner receives the notice or next tries to send, **Then** it also marks the link removed and stops.
4. **Given** a formerly shared topic, **When** a member opens it, **Then** existing posts and files still work, local members can continue locally, and a notice gives the partner's name and the date sharing ended.
5. **Given** a partner moderator, **When** the link or bridge ends, **Then** every power they held through it ends at the same moment.

---

### User Story 5 - Files come across (Priority: P2)

Images and attachments in shared posts are copied to the receiving site, so they work without access to the partner's network.

**Why this priority**: Northwind named attachments as essential; conversations without them are of limited use.

**Independent Test**: Share a post with an image and an attachment, take the sending site offline, and open both on the receiving site.

**Acceptance Scenarios**:

1. **Given** a shared post with files within the size limit and allowed types, **When** it arrives, **Then** the files are served from the receiving site and keep working if the partner goes away.
2. **Given** files in a category with a restricted audience, **When** they are copied, **Then** on each site only people who can read the post can open them, and they are never made public in order to transfer them.
3. **Given** a file that is too large, disallowed, or unavailable, **When** the post arrives, **Then** the post still appears with a plain link in place of the file, and the failure is recorded.
4. **Given** a partner that starts listing a new internal file host, **When** its details are refreshed, **Then** nothing is fetched from that host until an admin approves it.
5. **Given** an approved host that redirects to an unapproved or private address, **When** a file is fetched, **Then** the fetch is stopped.

---

### User Story 6 - Moderate from either side (Priority: P2)

People who moderate one side of a bridge keep shared conversations clean on both, without needing a second account.

**Why this priority**: Without it, moderation drifts apart, which is one of the main problems reported today.

**Independent Test**: Close, unlist and delete shared content on one site and resolve a flag there; confirm the result on the other.

**Acceptance Scenarios**:

1. **Given** a two-way bridge that allows partner moderation, **When** Priya closes a shared topic on her site, **Then** it closes on the other site and the action is logged there as hers, from the partner.
2. **Given** a flag on a shared post, **When** it is raised on one site, **Then** a review item appears on both without identifying who flagged it to the other site.
3. **Given** a flag open on both sites, **When** a moderator resolves it on one, **Then** it is resolved on both, and any penalty on a person's account applies only on the site where it was chosen.
4. **Given** a partner moderator, **When** they try to act on a topic in the category that was never shared, **Then** they have no more power than an ordinary member.
5. **Given** a partner moderator who loses that role at home, **When** the change is made, **Then** their powers on our site end without them having to post again.
6. **Given** a bridge manager who turned partner moderation off, **When** a partner moderator acts on content that started on our site, **Then** our copy is unaffected.

---

### User Story 7 - Be one person on both sites (Priority: P2)

A member with accounts on both linked sites connects them once. From then on, what they post on one appears as their own account on the other.

**Why this priority**: It is Lumen's main request, but conversations work without it through shadow accounts.

**Independent Test**: Connect a member's two accounts, post on one site, and confirm that the other shows the post as their own account there.

**Acceptance Scenarios**:

1. **Given** a member signed in on both sites, **When** they choose to connect their accounts and confirm on both, **Then** later mirrored posts belong to their local account and their earlier shadow posts on that link are transferred to it.
2. **Given** a partner site that claims an author is one of our members, **When** that member has not connected their account, **Then** the post belongs to a shadow account and never to the member.
3. **Given** a connected member who is suspended or silenced on our site, **When** they post on the partner site, **Then** the post is not created on ours.
4. **Given** a connected member, **When** they disconnect, **Then** later posts use a shadow account and existing posts stay theirs.
5. **Given** any delivery, **When** its contents are inspected, **Then** it contains no email address or value derived from one.

---

### User Story 8 - Keep links healthy (Priority: P3)

Admins check whether links work, investigate failures and rotate secrets.

**Why this priority**: Needed to run the feature over time, not to deliver first value.

**Independent Test**: Cause delivery failures and rotate a secret; confirm the activity page and continued delivery.

**Acceptance Scenarios**:

1. **Given** links in different states, **When** an admin opens Community links, **Then** each shows partner title, address, status, number of bridges and last successful delivery each way.
2. **Given** failed deliveries, **When** an admin opens Activity, **Then** they see daily volumes, failure reasons and typical delay, without secrets, post text or responses from internal hosts.
3. **Given** a routine rotation, **When** deliveries signed with the previous secret arrive within 24 hours, **Then** they are accepted; afterwards they are refused.
4. **Given** a suspected leak, **When** an admin revokes the secret immediately, **Then** the previous secret is refused at once.

### Edge Cases

- **Partner offline**: changes are retried for up to 7 days, then recorded as failed and visible in Activity. Each change is checked again when it is sent, so content since deleted, hidden, moved or restricted is not sent.
- **Out-of-order arrival**: changes to a topic apply in the order made. A reply whose parent has not arrived waits for up to 5 minutes, then is recorded as failed.
- **Repeated or replayed delivery**: applied at most once, however late the repeat arrives.
- **Echo**: applying a partner's change never sends that change back.
- **Differing post numbers**: whispers and small-action posts make numbering differ between sites; replies and quotes still point at the same post.
- **Simultaneous replies**: replies written on both sites within the delivery delay may appear in a different order.
- **Topic closed while a reply is in transit**: a reply written before the closure reached its author's site is still added; the topic remains closed.
- **Bridged category's audience is narrowed later**: the bridge pauses until a local bridge manager reviews and confirms it.
- **Overlapping bridges**: a category cannot be bridged if it, a parent or a subcategory is already covered by another bridge.
- **Subcategory name matches a more restricted local subcategory, or nesting is too deep**: the topic is filed in the nearest suitable parent within the mirrored category.
- **Username already taken**: a numeric suffix is added to the shadow username.
- **Mentions**: `@maya` refers to Maya's account from the home site, not an unrelated local person with that name; if there is no counterpart it is plain text.
- **Posts split into or merged with another topic**: the resulting topic follows the same audience rule as a moved topic.
- **Author deleted or anonymized at home**: their shadow account is anonymized while the link is active; content permanently erased at home is erased from the copy.
- **Partner changes address or site identity**: a refresh does not accept this; the sites must be linked again.
- **Feature switched off on one site**: that site sends and applies nothing; the partner sees failures and retries as if it were offline.
- **Category group moderation switched off later**: only site admins remain bridge managers, and partner moderators cannot act directly on our site.

## Requirements *(mandatory)*

### Functional Requirements

#### Linking

- **FR-001**: The feature MUST be off by default. While it is off, a site MUST NOT send, accept or fetch anything for it. Enabling it MUST require category group moderation, and the admin MUST be prompted to turn that on.
- **FR-002**: Only site admins MUST be able to invite, accept, cancel, remove or rotate links, approve hosts, and view activity.
- **FR-003**: An invitation MUST produce a link code that is shown once, usable once, valid for 7 days, impractical to guess, and usable only by the site address it was issued for. (PRD FR-1)
- **FR-004**: The accepting admin MUST see and confirm the partner's title, logo and address before the link is created. Each admin MUST choose or confirm a short link handle that is unique on their site.
- **FR-005**: A site MUST verify proof of a valid code before it stores anything about, or makes any request to, a site attempting to link.
- **FR-006**: Pending and active links together MUST NOT exceed `community_links_max_links` (default 10). Two sites MUST NOT have more than one active link with each other.
- **FR-007**: The link secret MUST never be displayed or logged, MUST be protected at rest, and MUST never be sent in readable form.
- **FR-008**: Admins MUST be able to rotate a secret without partner action, with the previous secret accepted for 24 hours, and MUST be able to revoke the previous secret immediately. (PRD FR-3)
- **FR-009**: The link list MUST show partner title, address, status (pending, active, removed), number of bridges, and last successful delivery each way. (PRD FR-2)

#### Partner information and network reach

- **FR-010**: Each enabled site MUST publish only its protocol version, site identity, title, logo and address. File hosts and offered categories MUST be available only to a linked partner or a site proving a valid link code. **[Changed]**
- **FR-011**: Partner information MUST be refreshed daily for active links. New public file hosts MUST take effect automatically. A refresh MUST NOT change the partner's identity or address.
- **FR-012**: A host resolving to a private address MUST be contacted only if a local site admin approved that exact host for that link **and** its address is within ranges the hosting operator permitted for the site. No ranges are permitted by default. **[Changed]**
- **FR-013**: Loopback, link-local and cloud-metadata addresses, and addresses blocked by existing site configuration, MUST never be contacted through a link, whatever has been approved. **[Changed]**
- **FR-014**: The host and resolved address rules MUST apply to every connection made for a link, including each redirect, and at the time of connection.
- **FR-015**: Private-network permission MUST apply only to that link's own requests: partner information, deliveries, files, logos and avatars. It MUST NOT extend to link previews or any other feature, and MUST end when the link is removed.
- **FR-016**: Connections MUST be encrypted with the partner's certificate verified. Unencrypted connections MUST be allowed only to approved private-network hosts, with a warning shown at approval. **[Changed]**

#### Bridges

- **FR-017**: A bridge manager is a site admin or a member of one of the category's own moderation groups. Bridge managers MUST be able to propose, accept, decline, pause, resume and remove bridges only for categories they moderate, and this MUST NOT give them access to other category settings. Partner moderators MUST NOT count as bridge managers. (PRD FR-4)
- **FR-018**: The offered list MUST contain only categories readable by everyone on that site (every signed-in member where login is required), plus categories a bridge manager has explicitly offered. **[Changed]**
- **FR-019**: A bridge MUST become active only when a bridge manager on each side has agreed to the same categories and direction. Direction MUST be Two-way (default), Receive only or Send only, and each side MUST enforce it for both sending and receiving. Changing direction, or including more restricted content, MUST require agreement from both sides again.
- **FR-020**: Before agreeing, each bridge manager MUST see the audience on both sites, the included subcategories and the partner-moderation choice.
- **FR-021**: A bridge MUST cover the category and all current and future subcategories whose audience is at least as wide as the bridged category's. Subcategories with a narrower audience MUST be excluded, including their names, unless explicitly included by a bridge manager who can read them. **[Changed]**
- **FR-022**: Missing subcategories MUST be created on first use beneath the mirrored category with that category's permissions, to a maximum of 50 per bridge. A partner MUST NOT be able to create or place topics in categories outside the mirrored tree.
- **FR-023**: If the bridged category's audience becomes narrower than when the bridge was agreed, the bridge MUST pause until a local bridge manager confirms it.
- **FR-024**: A category MUST be covered by at most one bridge that is not removed, and a topic MUST be mirrored on at most one bridge. Content received from one partner MUST NOT be passed on to another. (PRD FR-7)
- **FR-025**: While a bridge is paused, nothing MUST be sent or applied. Changes wait on the sender for up to 7 days and are then dropped and recorded. (PRD FR-6)
- **FR-026**: On activation, the most recent `community_links_backfill_topics` topics (default 30, 0 disables) MUST be copied in the agreed direction(s), with original dates and no notifications. The proposer MUST be able to choose all topics (default) or open topics only. Unlisted topics MUST be excluded.
- **FR-027**: Members MUST be able to see, on a bridged category and before posting in it, that it is shared and with which community.

#### Mirroring

- **FR-028**: The following MUST be mirrored in the bridge's direction(s): new topics, replies, edits (title, text, category within the bridge, tags), topic status (closed, pinned, unlisted, archived), deletion and recovery, and moves out of and back into the bridge. (PRD FR-8)
- **FR-029**: Whispers, hidden posts, small-action posts, posts awaiting approval, personal messages, hidden revisions and restricted tags MUST never be sent. A shared post that later becomes hidden MUST be hidden on the other site until resolved.
- **FR-030**: Whether content may be sent MUST be decided by the rules in FR-021, FR-029 and FR-031, evaluated at the moment of sending and on every retry, and not by the broad access of the background process doing the sending.
- **FR-031**: A shared topic moved outside the bridge MUST keep mirroring only while its new category has an audience at least as wide as the bridged category's. Otherwise mirroring MUST stop in both directions and the partner's copy MUST show a notice that does not reveal the destination. Mirroring resumes if the topic returns; content written while it was restricted MUST NOT be sent. **[Changed]**
- **FR-032**: Every incoming change MUST be authenticated as coming from the linked partner, MUST be recent (within 7 days), and MUST be applied at most once. A site MUST refuse its own deliveries sent back to it.
- **FR-033**: An incoming change MUST apply only to a topic and post already shared on the bridge it names, or create a new topic or post that originates from that partner in that bridge. Our identifiers supplied by a partner MUST NOT by themselves give access to any topic, post or person. The link, bridge and direction MUST be checked both on receipt and when the change is applied. **[Changed]**
- **FR-034**: Edits to a post's text MUST be accepted only from its home site, or from the other site when made there by its own connected author. Local staff MAY edit a mirrored copy; the edit stays local, the post is marked as edited locally, and later partner edits to it MUST NOT overwrite it.
- **FR-035**: Mirrored posts MUST appear in normal topic lists, search, digests and notifications, subject to the permissions of the local category. (PRD FR-10)
- **FR-036**: Mirrored posts MUST NOT be subject to local trust-level limits, posting rate limits, slow mode, approval queue, minimum length or new-user link limits. All other protections MUST still apply, including suspension and silencing of the local account, maximum length, watched words that block or censor, group-mention permissions and file rules. (PRD FR-11, clarified)
- **FR-037**: Rendered content from a partner MUST never be accepted; text MUST be rendered and sanitized locally, and link previews generated locally under normal network rules. All other partner-supplied text (titles, names, category names, tags, community title) MUST be treated as untrusted. (PRD FR-13)
- **FR-038**: Replies MUST be added to the same conversation regardless of which site it began on, and changes to a topic MUST be applied in the order made. (PRD FR-12)
- **FR-039**: Failed deliveries MUST be retried with increasing delay from 1 minute to 6 hours for up to 7 days. A response that the bridge or link has ended MUST stop retries and mark it removed.
- **FR-040**: Incoming requests MUST be limited in size and rate per link, and linking attempts limited per source, so that one partner cannot degrade the site for its members or other links.

#### Identity

- **FR-041**: An unconnected remote author MUST be represented by one shadow account per link and remote person, named `<partner-username>.<link-handle>`, with the partner's display name and avatar. Its profile card MUST say "Member of <community>" and link to the partner profile. (PRD FR-14)
- **FR-042**: Shadow accounts MUST NOT be able to sign in, be claimed through sign-up or password reset, hold staff status or receive email or personal messages.
- **FR-043**: A mirrored post MUST be attributed to an existing local member only if that member has connected their accounts by proving control of both, signed in on each site. A partner's claim, including any email match, MUST NOT be sufficient. **[Changed]**
- **FR-044**: Email addresses, and any value derived from them, MUST NOT be sent to a partner. Author information MUST be limited to an identifier, username, avatar, whether they moderate that side of the bridge, and display name if the home site shows names publicly. **[Changed]**
- **FR-045**: Connecting MUST be offered to signed-in members on shared topics and in their preferences, and be completed once per link. Earlier shadow posts on that link MUST then move to the member's account.
- **FR-046**: Members MUST be able to disconnect on either site at any time, effective immediately. Removing the link MUST end all its connections.
- **FR-047**: Posts attributed to connected members MUST count toward their normal notifications, badges and statistics. Applying a mirrored change MUST NOT exercise any staff, group or moderation power the local account holds. If the member cannot read the local category, the shadow account MUST be used instead.
- **FR-048**: Every mirrored post MUST carry a "via <community>" badge, including those of connected members. (PRD FR-16)

#### Moderation

- **FR-049**: On a two-way bridge, closing, pinning, unlisting, deleting, recovering and moving shared content within the bridge MUST be mirrored both ways. On a one-way bridge, moderation flows only from sender to receiver and the receiver's own actions stay local. (PRD FR-19)
- **FR-050**: Each side MUST be able to choose whether partner moderators may act on content that started on its site (allowed by default, shown before agreeing). When off, partner actions MUST affect only content that started on the partner site.
- **FR-051**: Partner moderators' powers MUST be limited to closing, pinning, unlisting, deleting, recovering and moving within the bridge, and handling flags, on topics shared on that bridge. They MUST NOT gain access to unshared topics, other review items, whispers, category settings or bridge management. **[Changed]**
- **FR-052**: Partner moderators act from their own site without an account on ours. Those with a connected account MUST also be able to act directly on our site within FR-051, on topics they can already read.
- **FR-053**: Each bridge MUST have a system-managed group `<category-slug>-partner-mods`, visible only to staff and without owners, recording current partner moderators. Membership MUST NOT confer more than FR-051. **[Changed]**
- **FR-054**: Partner-moderator status MUST follow the partner's role changes promptly without requiring a new post, MUST lapse if the partner has not reconfirmed it for 48 hours, and MUST end immediately when the bridge pauses or ends. **[Changed]**
- **FR-055**: On a two-way bridge, flags on shared posts MUST create a review item on both sites, and resolving one MUST resolve the other. Only the flag category is shared: the flagger's identity and any written message MUST NOT be sent. Account penalties MUST stay local.
- **FR-056**: A partner MUST NOT be able to permanently erase content that started on our site; local moderators MUST be able to recover it.

#### Files

- **FR-057**: Files in shared posts up to `community_links_upload_max_size_mb` (default 25, maximum 100) MUST be copied to the receiving site and served from there. (PRD FR-20)
- **FR-058**: Files, avatars and logos MUST be fetched only from the partner's address and listed file hosts, under FR-012 to FR-016, and MUST pass the receiving site's normal file-type and safety checks. (PRD FR-21)
- **FR-059**: Restricted files MUST be made available to the linked partner only, only for posts shared on an active bridge, and only when the file's access is governed by that post. Copies MUST carry the access restrictions of the local category.
- **FR-060**: A partner MUST NOT obtain or attach an existing local file merely by stating its fingerprint or identifier.
- **FR-061**: When a file cannot be copied, the post MUST still be created with a plain, non-embedded link, and the failure recorded. Copying MUST be retried when a pending host is approved.

#### Ending, logging and metrics

- **FR-062**: When a link is removed, the removing site MUST immediately stop all sending, accepting, applying and fetching for it, including queued and received-but-unapplied changes. Changes arriving afterwards MUST be refused, whenever they claim to have been written. **[Changed]**
- **FR-063**: The removing site MUST send an authenticated removal notice, retried as in FR-039, as the only message allowed after removal. The partner MUST stop on receiving it or on being told the link has ended, whichever is first.
- **FR-064**: After a link or bridge ends, copies MUST remain, local members MAY continue locally, remote authors MUST be unable to post, and a notice MUST state the partner and end date.
- **FR-065**: Staff action logs MUST record: link invited, accepted, removed and secret rotated or revoked; private host approved; bridge proposed, accepted, declined, paused, resumed and removed; and moderation actions applied from a partner, naming the partner and remote person.
- **FR-066**: The activity page MUST show per link daily deliveries each way, failures with a safe reason, and median delay. Delivery records MUST be kept for 30 days and MUST NOT hold post text.
- **FR-067**: The system MUST report sites with an active link, bridges per link, mirrored posts per week, share of mirrored posts by connected members versus shadow accounts, and time to first reply on bridged versus other topics.

### Key Entities

- **Link**: a trusted relationship with one partner site: identity, title, address, file hosts, approved private hosts, handle, status, secret state and removal date.
- **Invitation**: a pending link's one-time code, intended partner address and expiry.
- **Bridge**: a pairing of one local and one partner category on a link: direction, status, agreed audience, explicitly included subcategories, partner-moderation choice, who proposed and accepted it.
- **Shared topic / shared post**: ties a local topic or post to its home site's original and to exactly one bridge, including whether sharing is active or stopped.
- **Remote author**: a person on the partner site, represented by a shadow account or a connected local member.
- **Account connection**: a member's confirmed, revocable statement that accounts on both sites are theirs.
- **Partner moderator**: a remote author's time-limited moderation role on one bridge, with when it was last confirmed.
- **Delivery**: one change sent or received: unique identity, kind, direction, status, attempts, failure reason and times.

## Success Criteria *(mandatory)*

### Measurable Outcomes

**Experience and reliability**

- **SC-001**: Two admins can link their sites in under 5 minutes of combined active time, and two bridge managers can bridge a category in under 3 minutes, without a site admin.
- **SC-002**: With both sites reachable and 20 changes per second arriving, 95% of text-only changes appear on the other site within 10 seconds and 99% within 60 seconds.
- **SC-003**: After a partner outage of up to 6 days, all eligible changes appear within 12 hours of recovery, with no duplicates.
- **SC-004**: In a comparison of 100 shared topics after activity settles, 100% have the same eligible posts, text and open/closed state on both sites, apart from recorded local edits and failures.
- **SC-005**: 99% of allowed files within the size limit open on the receiving site while the partner is offline.
- **SC-006**: A member with accounts on both sites can connect them in under 1 minute.

**Trust and safety**

- **SC-007**: In testing, no content from an unshared, more restricted or excluded place reaches the partner through posting, moving, permission changes, retries or backfill.
- **SC-008**: In testing with a deliberately hostile partner site, no change affects a topic not shared with it, no post is attributed to an unconnected member, and no unapproved internal address is contacted.
- **SC-009**: From the moment an admin confirms removal, zero further changes are sent from or applied on that site; a reachable partner stops within 1 minute.
- **SC-010**: A partner moderator who loses the role at home loses all powers on the other site within 5 minutes when both sites are reachable, and within 48 hours otherwise.

**Adoption, 90 days after general availability**

- **SC-011**: At least 150 sites have an active link.
- **SC-012**: At least 30% of replies in Northwind's bridged categories come from the other site.
- **SC-013**: Support tickets tagged `cross-post` are down 50% from the Q3 2026 level.

## Assumptions

### Changes from the PRD

These resolve contradictions or unsafe outcomes in the PRD. Nobody was available to confirm them, so the PM, engineering lead and infrastructure reviewer should review them before planning is finalised.

| # | PRD | This spec | Reason |
|---|-----|-----------|--------|
| 1 | Posts are attributed to a local member whose email fingerprint matches, with "no extra steps" (G3, FR-15) | One-time connection confirmed on both sites; no email fingerprints sent (FR-043, FR-044) | A partner could otherwise post as any member, including an admin, whose email it knows. Email fingerprints are also easily reversed by guessing, exposing every author's address. **Cost**: Lumen's 1,900 dual members each confirm once. |
| 2 | Partner moderators join a full category moderation group on the partner's word; removed on their next post (FR-17, FR-18, §10) | Powers limited to shared topics; status reconfirmed and expiring (FR-051 to FR-054) | Full membership reaches unshared topics and the review queue and would make partner moderators bridge managers. A demoted moderator who never posts again would keep access. |
| 3 | All subcategories are shared, including future ones (FR-5) | Automatic only when the audience is at least as wide (FR-021) | A new private subcategory would otherwise be published to the partner. Castell's "no ticket per subcategory" need is still met for ordinary subcategories. |
| 4 | A shared topic keeps mirroring wherever it is moved (§5.3, §8) | Only while the new category's audience is at least as wide (FR-031) | Moving a topic to a staff area is a common way to make it private; its replies would keep being sent. |
| 5 | Any host the partner lists may be reached on private addresses, refreshed daily (§7.2) | Admin approves each private host; operator permits ranges; sensitive addresses never reachable (FR-012, FR-013) | The partner could otherwise direct our servers at any internal service, including on shared hosting infrastructure. **Cost**: Northwind's file host needs approval, and its VPN range must be permitted by hosting before beta. |
| 6 | Deliveries written before removal are accepted for 72 hours (§11) | Nothing accepted after removal (FR-062) | Contradicts G5, "nothing more crosses … from that moment", and relies on a time stated by the partner. **Cost**: last in-flight replies may be lost. |
| 7 | A reply may name any topic on our site by its number (§7.3, §8) | Only topics already shared on that bridge (FR-033) | Otherwise a partner could write to private topics and messages. |
| 8 | Public information lists file hosts and a category list (§7.2) | Available to linked partners only (FR-010, FR-018) | These would reveal internal host names and category names to anyone. |
| 9 | Plain HTTP accepted for files from any partner host (§9) | Only approved private-network hosts (FR-016) | Files could be read or altered in transit over the internet. |

### Open questions resolved

- **Badge customisation**: not in v1; the badge uses the community title.
- **Backfill of closed topics**: chosen per bridge, defaulting to all, which serves both Northwind and OpenGrid.
- **Shadow usernames**: `maya.nwc`, since the `@` form clashes with mentions.
- **Mirrored-topic counts on the category list**: not in v1.
- **One category to several partners**: not in v1, following PRD FR-7. OpenGrid's hub uses a separate category per project. This does not fully meet its wish for one release category discussed everywhere and should be raised with them before beta.

### Other assumptions

- Linked sites are semi-trusted: a partner is trusted for its own members' content and agreed moderation of shared topics, and for nothing else.
- Once content is copied, the partner controls its copy; removing a link or making a topic private does not recall it.
- Members' existing posts may be shared through backfill on the bridge manager's authority; customers are responsible for their own notices and agreements about sharing personal data.
- Tags unknown to the receiving site are created unless its tag rules forbid it; restricted tags are not applied.
- Interactive elements whose state is not mirrored, such as polls, are shown without interaction and link to the original.
- Numeric limits not in the PRD (50 subcategories, 48-hour reconfirmation, delivery percentiles) are initial values to validate in beta.
- Both sites run a compatible version of the plugin and keep reasonably accurate clocks.

### Out of scope for v1

Non-Discourse software; personal messages, chat and whole sites; likes, reactions, poll votes and solved status; merging accounts across sites; bridging tags; rings of more than two linked sites; relaying content between partners.

### Dependencies and constraints for planning

- Category group moderation must be available. Today only admins, and moderators where configured, can edit category settings, so the bridge tab needs its own access rule (FR-017).
- The existing "skip validation" path for creating posts also skips suspension checks, and the existing internal-host allowlist bypasses all address filtering; neither meets FR-036 or FR-012/FR-013 unaided.
- Network range permissions for hosted sites must be set by hosting operators, not site admins.
- The PRD's component design is planning input except where this spec differs: existing request-signing format, existing post, revision and staff-log mechanisms, inbound work at low priority, and partner endpoints under `/community-links/`.
