# Feature Specification: Community Links

**Feature Branch**: `001-community-links`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Community Links: bridge categories between Discourse communities (approved for build, v1.2; PM Elena Marsh, engineering lead Kwame Asante). Two Discourse sites are linked by their admins; the people who run a category can then bridge it to a category on the partner site, so that topics, replies, edits and moderation appear on both sites within seconds, with authors shown as who they are on their home community. Bundled plugin, off by default. Beta 8 Feb 2027, GA 22 Mar 2027 (3.7)."

**Terms used below**

- **Link**: the relationship between two sites, set up by their admins. **Partner**: the other site on a link.
- **Bridge**: a pairing of one local category and one partner category on a link. **Bridged tree**: the bridged category plus its included subcategories (FR-018, FR-019).
- **Origin site**: the site where a topic or post was first written. **Mirrored**: present on both sites through a bridge.
- **Audience**: everyone who can read a category. A category is **open** when every member of its site can read it, and **restricted** otherwise.

Where this specification deliberately differs from the PRD, the change and its reason are listed under [Departures from the PRD](#departures-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link two communities (Priority: P1)

An admin invites a partner community and receives a one-time link code, which they pass to the partner's admin. That admin pastes the code, checks who they are linking with, and confirms. The two sites are now linked, but nothing is shared yet.

**Why this priority**: Every other capability depends on a trusted link between the two sites.

**Independent Test**: Link two test sites with a code. Both show the link as active and no content has crossed.

**Acceptance Scenarios**:

1. **Given** Community Links is enabled on both sites, **When** Admin A invites a community by base URL and display name, **Then** a link code is shown once, the link is listed as pending, and the code expires after 7 days.
2. **Given** a valid code, **When** Admin B pastes it, **Then** Admin B sees the partner's title, logo and base URL and must confirm before the link becomes active on both sites.
3. **Given** a code that is used, expired, or presented by a site other than the invited base URL, **When** someone tries to accept it, **Then** no link is created and the reason is explained without exposing any secret.
4. **Given** the partner is on a private network, **When** the admin sets up the link, **Then** they are told which host and private address range would be contacted, and nothing there is contacted until they approve it.
5. **Given** a user who is not a site admin, **When** they try to invite, accept, remove or rotate a link, **Then** the action is refused.

---

### User Story 2 - Bridge a category by mutual choice (Priority: P1)

A bridge manager opens their category's settings, picks a link, a partner category and a direction, and proposes a bridge. A bridge manager for the partner category accepts, and recent topics are copied across in the chosen direction.

**Why this priority**: This is the consent step. It is what makes "bridged by choice" true.

**Independent Test**: Propose and accept a bridge between two categories. Recent topics appear only in the chosen direction, and nothing appears before acceptance.

**Acceptance Scenarios**:

1. **Given** an active link, **When** a bridge manager proposes a bridge for a category they moderate, **Then** a bridge manager for the partner category sees the proposal, including its direction, both categories' audiences and what partner moderators will be able to do.
2. **Given** a proposed bridge, **When** it has not been accepted by both sides, **Then** no content is sent or applied.
3. **Given** a two-way bridge is accepted, **When** the initial copy completes, **Then** up to 30 of each side's most recent eligible topics appear on the other with their original dates, and nobody is notified about them.
4. **Given** a restricted category, **When** a bridge that would send its content is proposed or accepted, **Then** it cannot become active until an admin of that category's site has approved sharing that category.
5. **Given** a bridged category with a subcategory that has a narrower audience, **When** topics are posted in that subcategory, **Then** they are not shared unless that subcategory was explicitly included.
6. **Given** an active bridge, **When** a new subcategory with the same audience is created and a topic is posted in it, **Then** the partner shows the topic in a matching subcategory without anyone changing settings.

---

### User Story 3 - One conversation on both sites (Priority: P1)

Maya opens a topic on the public site. Arjun answers from the employee site, where he already works. Maya is notified as usual. Her later edits appear on both sites, and the conversation carries on when a moderator refiles the topic.

**Why this priority**: This is the core value of the feature and the main request from every design partner.

**Independent Test**: On a two-way bridge, create a topic, reply from the other site, edit, and move the topic. Compare both copies.

**Acceptance Scenarios**:

1. **Given** an active two-way bridge, **When** Maya posts a topic, **Then** it appears on the partner within seconds, attributed to Maya with a badge naming her community.
2. **Given** that mirrored topic, **When** Arjun replies on the employee site, **Then** the reply is added to Maya's original topic and she gets her normal reply notification.
3. **Given** a mirrored post, **When** its author edits it, **Then** both copies show the new content.
4. **Given** a mirrored topic, **When** it is moved to a category outside the bridged tree that everyone in the bridged category's audience can read, **Then** replies continue to cross in both directions.
5. **Given** a mirrored topic, **When** it is moved to a category with a narrower audience or converted to a personal message, **Then** nothing written from then on crosses in either direction, and both sites show that the topic is no longer shared without naming its new location.
6. **Given** a partner refers to a local topic that was never mirrored on that bridge, **When** its delivery is received, **Then** it is rejected and the local topic is unchanged.
7. **Given** a whisper, hidden post or small-action post in a mirrored topic, **When** activity is mirrored, **Then** no part of it is sent.

---

### User Story 4 - Stop sharing immediately (Priority: P1)

Either admin removes a link. From that moment nothing crosses. Existing copies remain, with a notice saying the conversation was shared and until when.

**Why this priority**: Communities will only link if they can reliably leave.

**Independent Test**: Remove a link while deliveries are queued on both sides. Nothing further is applied on the removing site and the notices appear.

**Acceptance Scenarios**:

1. **Given** an active link with queued and in-progress deliveries, **When** an admin removes the link, **Then** no further content is sent or applied on that site, whatever time the partner says it was queued.
2. **Given** a removed link, **When** the partner receives the removal notice, **Then** it stops too and shows the same notice on mirrored topics.
3. **Given** the partner is unreachable, **When** an admin removes the link, **Then** removal still takes effect immediately on the removing site.
4. **Given** a removed link, **When** a former partner moderator tries to act on a local topic using partner moderation rights, **Then** the action is refused.

---

### User Story 5 - Copies that stand on their own (Priority: P2)

Engineers on a private-network site answer customers with screenshots and attachments. The public site stores its own copies, so customers can open them and they keep working if the partner goes away.

**Why this priority**: Broken attachments are a leading complaint and Northwind's primary ask, but text conversations are already useful without them.

**Independent Test**: Mirror a post with an image and an attachment from a private-network site, take that site offline, and open both files on the receiving site.

**Acceptance Scenarios**:

1. **Given** a mirrored post with an image and an attachment within limits, **When** it is applied, **Then** both are served from the receiving site.
2. **Given** an approved private storage host, **When** files are mirrored from it, **Then** they are imported without any site-wide network setting being changed.
3. **Given** the partner announces a new storage host, **When** that host has a public address, **Then** imports continue without re-linking; **When** it resolves to a private address, **Then** nothing is fetched from it until a local admin approves it.
4. **Given** a file that is too large, of a type not allowed locally, or on an unannounced host, **When** the post is applied, **Then** the text still appears, the file is shown as a plain link rather than embedded, and the reason is recorded.

---

### User Story 6 - Moderation travels (Priority: P2)

Priya moderates the employee side of a bridge. She closes a mirrored topic and it closes on the public site. A flag on a mirrored post appears for moderators on both sites, and whoever handles it first resolves it for both.

**Why this priority**: Without it, moderators must clean up the same conversation twice, but sharing itself can be demonstrated first.

**Independent Test**: On a two-way bridge, close, delete, recover and flag mirrored content from each side. Then attempt the same on content that is not mirrored.

**Acceptance Scenarios**:

1. **Given** a two-way bridge, **When** a partner moderator closes, pins, unlists, deletes, recovers or moves (within the bridged tree) mirrored content, **Then** the same change appears on the other site, recorded against that moderator and their community.
2. **Given** a topic in the bridged category that is not mirrored, **When** a partner moderator tries to moderate it, **Then** the action is refused.
3. **Given** a flag on a mirrored post, **When** a moderator on either site resolves it, **Then** the matching review item on the other site is resolved too.
4. **Given** someone stops moderating the partner side, **When** that change is made, **Then** they lose their partner moderation rights here without needing to post again.
5. **Given** a partner moderator, **When** they try to propose, accept, change, pause or remove a bridge here on the strength of that role, **Then** the action is refused.
6. **Given** a one-way bridge, **When** a moderator on the receiving side acts on their copy, **Then** the sending site's original is unchanged.

---

### User Story 7 - One person, one identity (Priority: P2)

Someone with accounts on both sister sites connects them once. From then on, what they write on either site appears as theirs on the other.

**Why this priority**: It is the main ask for sister communities such as Lumen. Authors who do not connect are still shown correctly as remote authors.

**Independent Test**: Connect two accounts with the same email and post on one site. The post belongs to the local account on the other. Repeat without confirming, and it belongs to a remote author.

**Acceptance Scenarios**:

1. **Given** a member with accounts on both sites under the same confirmed primary email, **When** they confirm the connection once on each site while signed in, **Then** later mirrored posts belong to their local account and earlier ones are moved to it.
2. **Given** a partner claims that a remote author is one of our members, **When** that member has not confirmed on our site, **Then** the post is attributed to a remote author, never to the member.
3. **Given** a connection request for an email with no local account, or whose owner has not confirmed, **When** the requesting site asks, **Then** it cannot tell which of the two is the case.
4. **Given** a connected member who is an admin locally, **When** the partner sends an action in their name, **Then** it succeeds only if the bridge itself allows it. Their admin rights are never used.
5. **Given** a connected member, **When** they disconnect on either site, **Then** new mirrored posts are attributed to a remote author.

---

### User Story 8 - Operate and troubleshoot links (Priority: P3)

Bridge managers pause a bridge during an incident and resume it later. Admins check link health, see failures and rotate the link secret.

**Why this priority**: Needed for dependable operation, but not for the first shared conversation.

**Independent Test**: Pause and resume a bridge, cause a delivery failure, rotate the secret, and check the activity page and staff log.

**Acceptance Scenarios**:

1. **Given** a paused bridge, **When** members keep posting, **Then** nothing is sent or applied, and changes from the last 7 days are delivered in order on resume.
2. **Given** a failing partner, **When** an admin opens the activity page, **Then** they see deliveries per day in each direction, failures with a reason, and median delay.
3. **Given** a routine secret rotation, **When** deliveries signed with the previous secret arrive within 24 hours, **Then** they are accepted; after that they are refused.
4. **Given** a suspected leak, **When** an admin chooses to revoke the previous secret immediately, **Then** it stops working at once.

### Edge Cases

**Linking and bridging**

- Two sites try to link twice, a site tries to link with itself, or a partner claims an identity already used by another link: refused.
- A partner's base URL or site identity changes after linking: the link stops exchanging content until a local admin confirms the change.
- A category that is already bridged, or is an ancestor or descendant of a bridged category, is proposed for another bridge: refused.
- An open bridged category becomes restricted: sending stops until an admin approves sharing it.
- A bridged category is deleted: its bridge is removed.
- The initial copy is still running when new activity happens: new activity is neither lost nor duplicated.

**Mirroring**

- The same delivery arrives twice, or an old one is replayed: it has no second effect.
- A reply arrives before the post it answers: it waits for the parent. If the parent never arrives within 5 minutes, the reply is added to the topic without the reply relationship.
- People on both sites reply in the same moment: both replies appear on both sites, although their order may differ (FR-030).
- A reply was written before its author's site learned that the topic was closed: it is still added.
- Posts are split or merged into a topic that is not shared: they stop being shared, and the partner's copies of those posts are removed.
- A post is hidden, deleted or moved between being queued and being sent: its current state decides, so its content is not sent.
- A topic received from one partner is moved into a category bridged with another partner: it is not passed on.
- A partner username maps to a local name that already exists: a different unused name is chosen. The existing account is never reused.
- Received text mentions `@maya`: it refers to the partner's Maya, never to an unrelated local user of that name.

**Safety and abuse**

- A partner's storage host name starts resolving to a different private address, or redirects to one: the fetch is refused.
- A partner sends far more than the expected volume: it is asked to slow down, and other links and normal site use are unaffected.
- A remote author has been suspended or silenced locally: their mirrored posts are not applied while that lasts.
- A partner is compromised: the damage is limited to mirrored content on its own bridges, is attributable, and is recoverable by local staff.

## Requirements *(mandatory)*

### Functional Requirements

#### Linking

- **FR-001**: The feature MUST be off by default. Turning it off MUST stop all sending, receiving and link endpoints immediately without deleting links, bridges or mirrored content.
- **FR-002**: Enabling the feature MUST require category group moderation to be enabled, and MUST prompt the admin to turn it on if it is off.
- **FR-003**: Only site admins MUST be able to invite, accept, remove and rotate links, approve private hosts, and approve sharing of restricted categories.
- **FR-004**: Site admins MUST be able to hold up to a configurable number of links that are pending or active (default 10).
- **FR-005**: A link code MUST be unguessable, shown once, single-use, valid for 7 days, cancellable by the inviting admin, and usable only by the site at the invited base URL. Attempts to use codes MUST be rate limited.
- **FR-006**: The accepting admin MUST see the partner's title, logo and base URL and explicitly confirm before a link becomes active.
- **FR-007**: The shared secret MUST be established without either it or the link code being sent between the sites in readable form. It MUST be stored encrypted and never shown or logged.
- **FR-008**: The link list MUST show, per link: partner title, base URL, status (pending, active, removed), number of bridges, and last successful delivery in each direction.
- **FR-009**: Site admins MUST be able to rotate a link's secret. After a routine rotation the previous secret MUST be accepted for at most 24 hours. Admins MUST also be able to revoke the previous secret immediately; exchange then stops until both admins have re-established trust with a new code.
- **FR-010**: Each site MUST publish a link manifest containing only its protocol version, site identity, title, base URL, logo, upload hosts and the location of its offered categories. It MUST NOT reveal category names or other content.
- **FR-011**: Partner manifests MUST be refreshed daily. A changed title, logo or publicly addressed upload host takes effect automatically. A changed base URL or site identity MUST NOT take effect until a local admin confirms it.

#### Bridges

- **FR-012**: Bridge managers MUST be able to propose, accept, pause, resume and remove bridges, only for categories they moderate. Site admins may do so for any category. Partner moderation rights MUST NOT make anyone a bridge manager.
- **FR-013**: The categories a site offers MUST be disclosed only to active link partners that prove their identity, and MUST include only open categories and restricted categories an admin has approved for sharing with that partner.
- **FR-014**: A bridge MUST become active only when a bridge manager on each side has accepted the same categories and direction. Neither site may record acceptance on the other's behalf.
- **FR-015**: Bridge managers MUST choose a direction: two-way (default), receive only or send only. Each site MUST enforce the direction itself for both sending and receiving. Widening the direction later MUST require acceptance by both sides; narrowing takes effect immediately.
- **FR-016**: Before proposing or accepting, bridge managers MUST be shown each category's audience, the direction, and what partner moderators will be able to do.
- **FR-017**: Content from a restricted category MUST NOT be sent until a site admin has approved sharing that category with that partner. This also applies if the category becomes restricted after the bridge is active.
- **FR-018**: A bridge MUST cover the category and its subcategories, including ones created later, when everyone in the bridged category's audience can also read the subcategory.
- **FR-019**: A subcategory with a narrower audience MUST be excluded by default. It may be included only by a site admin, or by a bridge manager who also moderates that subcategory once a site admin has approved it under FR-017.
- **FR-020**: Missing matching subcategories MUST be created on first use with the same permissions as the local bridged category, up to 100 per bridge. Where the local site cannot create one, the topic MUST be filed in the nearest available parent in the bridged tree.
- **FR-021**: A category MUST belong to at most one bridge that has not been removed, counting its ancestors and descendants, and each topic MUST be mirrored on at most one bridge.
- **FR-022**: While a bridge is paused by either side, nothing MUST be sent or applied on it, including deliveries already received. Changes MUST be held by the sender for up to 7 days and delivered in order on resume. Changes older than that are dropped and reported on the activity page.
- **FR-023**: On acceptance, each sending side MUST copy its most recent topics with all their eligible posts (configurable, default 30, 0 disables). Bridge managers MUST be able to choose whether closed topics are included (default: open topics only). Copied content MUST keep its original dates and MUST NOT trigger notifications or emails.

#### What is mirrored

- **FR-024**: In the bridge's direction(s), the system MUST mirror new topics, replies, edits (title, content, tags, category within the bridged tree), topic status (closed, pinned, unlisted, archived), and post deletions and recoveries.
- **FR-025**: Whispers, hidden posts, small-action posts, personal messages and chat MUST never be sent. If a hidden post becomes visible again, its current version MUST be sent.
- **FR-026**: Whether something may be sent MUST be decided from its state and audience at the moment of sending, not when it was queued, and MUST NOT rely on the elevated access of the background process doing the sending.
- **FR-027**: A mirrored topic moved outside the bridged tree MUST keep being mirrored on its original bridge only while everyone in the bridged category's audience can read its new location. Otherwise, or if it becomes a personal message, sharing MUST stop in both directions and both sites MUST show that it is no longer shared, without revealing where it went.
- **FR-028**: If such a topic returns to the bridged tree, sharing MUST resume for new activity. Posts written while it was not shared MUST NOT be sent.
- **FR-029**: Deletion of already shared content MUST still be sent after a topic stops being shared, while the link is active. Such a notice MUST carry no content. Posts split or merged into a topic that is not shared MUST be treated as deleted on the partner's copy.
- **FR-030**: A mirrored topic MUST contain the same shared posts on both sites with the same reply relationships. When both sites are reachable, posts written more than one minute apart MUST appear in the same order. Post references MUST NOT depend on both sites numbering posts alike.
- **FR-031**: Replies MUST be added to the original topic on its origin site, and to the mirrored copy on the partner, wherever that topic now lives subject to FR-027.
- **FR-032**: The origin site MUST be authoritative for the text of its posts. A content edit from the other site MUST be accepted only when made by the post's own author through a confirmed connection (FR-044). Title and tag edits MUST be accepted only from the topic's origin site or from its author on the same terms.
- **FR-033**: Changes received from a partner MUST NOT be sent back to it as new changes, nor passed on to any other partner.
- **FR-034**: Mirrored posts MUST appear in normal topic lists, search, digests and notifications, and carry the permissions of the local category they are in.
- **FR-035**: Mirrored posts MUST NOT be held or refused by local trust-level limits, posting rate limits, slow mode, approval queue, minimum length or new-user link limits. This exemption applies only to content accepted through an active bridge. Local maximum content size, file rules, and suspensions or silences of the author MUST still apply.
- **FR-036**: Only source text MUST be accepted from a partner, never rendered output. The receiving site MUST render it with its own safety rules and generate its own link previews.
- **FR-037**: In received text, individual mentions and quotes MUST resolve to the matching remote author or connected member and mirrored post. Those that cannot be resolved MUST appear as plain text and notify nobody. Group and everyone-style mentions MUST notify nobody.
- **FR-038**: Received tags MUST be applied as ordinary tags. Tags that are restricted or staff-only locally MUST be skipped.

#### Trusting deliveries

- **FR-039**: Every delivery MUST be authenticated as coming from the partner on that link and unaltered before any of its content is used. Unknown links and failed authentication MUST be indistinguishable to the sender.
- **FR-040**: A delivery MUST be applied only if its link and bridge are active, the bridge allows that direction, and every topic and post it refers to is either already mirrored on that same bridge or is new content being filed in that bridge's tree. A reference to any other local topic or post MUST be rejected even when the delivery is authentic. These checks MUST be made again at the moment of applying.
- **FR-041**: Partners MUST only be able to use their own site identity or ours as the origin of content, and only consistently with what is already recorded.
- **FR-042**: Repeated deliveries MUST have no additional effect. Duplicates are tracked per link for 30 days, and deliveries dated more than 14 days ago or more than 5 minutes in the future MUST be refused.
- **FR-043**: Changes to the same topic MUST be applied in the order they were made. Failed deliveries MUST be retried with increasing delay for up to 7 days. If the partner says the bridge or link has ended, the sender MUST stop at once and mark it as removed.

#### Identity

- **FR-044**: A mirrored post MUST be attributed to a local member only when that member has confirmed the connection on this site while signed in, and the owner of the partner account has done the same there. A partner's claim alone, including any claim about an email address, MUST never be enough.
- **FR-045**: Members MUST be able to start a connection from their preferences and from a prompt in bridged categories. It MUST take one confirmation on each site, and both accounts MUST be active with the same confirmed primary email.
- **FR-046**: Deliveries MUST NOT contain email addresses or any value derived from them. To set up a connection, a value derived from the email, specific to that link, MAY be sent only for the member who asked. It MUST NOT be kept after the request ends (at most 7 days).
- **FR-047**: A connection request MUST NOT reveal whether an account exists until its owner has confirmed. Requests MUST be rate limited per member and per link.
- **FR-048**: On connection, earlier mirrored posts by that remote author on that link MUST move to the member's account. New posts MUST give the member normal notifications, badges and statistics.
- **FR-049**: Members MUST be able to disconnect at any time from either site, which affects new posts only. While a connected member is suspended, silenced or deactivated locally, mirrored posts MUST NOT be created in their name.
- **FR-050**: Every other remote author MUST have one local shadow account per link and partner account, showing the partner display name and avatar and a username made of the partner username and the link's short name (for example `maya.nwc`).
- **FR-051**: Shadow accounts MUST have no email address, MUST NOT be able to sign in, reset a password, receive email or join groups other than the partner moderators group, and MUST NOT be claimable through sign-up or single sign-on. An existing local account MUST never be turned into or reused as a shadow account.
- **FR-052**: Mirrored posts by remote authors and connected members MUST show a "via [partner title]" badge. A remote author's profile card MUST show "Member of [partner title]" with a link to their profile. All partner-supplied links MUST point to the partner's confirmed base URL.
- **FR-053**: When an author is anonymised or deleted on their home site, the partner MUST be told while the link is active and MUST anonymise the matching shadow account. Connected members' local accounts are unaffected.

#### Moderation

- **FR-054**: Each bridge that receives content MUST have a partner moderators group named after the category (`<category-slug>-partner-mods`), visible to staff only and without owners. Its membership MUST be managed only by the system.
- **FR-055**: Membership MUST follow who moderates the partner side. Changes MUST be sent when they happen, not only when the person next posts, and reconciled daily. All memberships MUST end when the bridge or link is removed, and have no effect while the bridge is paused.
- **FR-056**: On two-way bridges, partner moderators MUST be able, from either site, to close, pin, unlist, archive, delete, recover and move (within the bridged tree) mirrored topics and posts, and handle flags on mirrored posts.
- **FR-057**: Partner moderation rights MUST be limited to FR-056 on content mirrored on that bridge and currently in its tree. They MUST NOT give access to other topics, whispers, other review items, member details, user sanctions, permanent deletion, category settings or bridge management, and MUST NOT let someone read a category they could not otherwise read.
- **FR-058**: An action received from a partner MUST be authorised only by what the bridge allows for its actor: being the author of that content, a current partner moderator, or the origin site changing its own content. Any other rights held by the matching local account MUST be ignored.
- **FR-059**: Pins received from a partner MUST apply within the category only, never site-wide. Partner deletions MUST be recoverable by local staff.
- **FR-060**: On two-way bridges, a flag on a mirrored post MUST create a review item on both sites, and resolving it on either MUST resolve it on the other. The partner MUST receive the reason for the flag but not the flagger's identity or private message. A partner's flag MUST NOT count toward automatic hiding or change local members' flag statistics.
- **FR-061**: On one-way bridges, moderation and flags on the receiving side MUST stay on the receiving side.

#### Files and network access

- **FR-062**: Images and attachments in mirrored posts MUST be copied to the receiving site and the post changed to use the local copy, up to a configurable size (default 25 MB, maximum 100 MB). Local file type and content safety rules MUST apply.
- **FR-063**: The sending site MUST make files in a mirrored post retrievable by that partner even when its uploads are access-controlled, without making them public or giving access to other files.
- **FR-064**: A received post MUST NOT be able to reveal or attach an existing local file that was not imported for that post, whatever file identifiers or checksums the partner supplies.
- **FR-065**: Everything fetched because of a link, including manifests, categories, files, avatars and logos, MUST come only from the partner's confirmed base host or its announced upload hosts. Every redirect MUST meet the same rules as the first address.
- **FR-066**: Link traffic, including deliveries, MUST NOT reach private or internal addresses by default. A site admin MUST be able to approve, per link, a specific host together with the private address range it may resolve to. The partner's manifest MUST NOT be able to grant or widen this. A new private host MUST wait for approval, and admins MUST be notified.
- **FR-067**: Loopback, link-local and cloud metadata addresses, and any address blocked by the site or hosting operator, MUST never be reachable through a link, even with admin approval. Hosting operators MUST be able to disable or restrict private host approval for the sites they host.
- **FR-068**: Encrypted connections with valid certificates MUST be required, except that unencrypted access MAY be allowed for an approved private host when the admin explicitly chooses it.
- **FR-069**: If a file cannot be imported, the post MUST still be applied, with a plain link in place of the embedded file and the failure recorded. Temporary failures MUST be retried. Errors shown to users or admins MUST NOT include content returned by the contacted host.

#### Ending a link

- **FR-070**: When a link is removed by either side, the removing site MUST immediately stop sending, accepting and applying content, including queued and in-progress deliveries, and mark all bridges on the link removed. There is no grace period. The only message sent afterwards is the signed removal notice.
- **FR-071**: The partner MUST stop in the same way as soon as it receives the removal notice or is told that the link has ended.
- **FR-072**: After removal, mirrored topics and imported files MUST remain. Local members may continue under local rules, remote authors can no longer post, and each topic MUST show "This conversation was shared with [partner title] until [date]".
- **FR-073**: The link secret and private host approvals MUST be destroyed once the removal notice is delivered or its 7-day retry period ends. Private host approvals MUST be usable only for that notice in the meantime.

#### Oversight

- **FR-074**: The staff action log MUST record links invited, accepted, removed and rotated; bridges proposed, accepted, paused, resumed, removed or changed in direction; private host approvals; and approvals to share restricted categories.
- **FR-075**: Site admins MUST have an activity page showing, per link, deliveries in each direction per day, failures with a reason, dropped changes and median delay. Delivery records are kept for 30 days and MUST NOT contain secrets or post content.
- **FR-076**: Inbound volume MUST be limited per link. Above the limit the sender MUST be told to retry later, without losing changes and without affecting other links or normal site use.
- **FR-077**: The system MUST make these product measures available: sites with an active link, bridges per link, mirrored posts per week, share of mirrored posts by connected members, and time to first reply on bridged and other topics.
- **FR-078**: All new screens and notices MUST be translatable and usable by keyboard and screen reader.

### Key Entities *(include if feature involves data)*

- **Link**: A relationship with one partner site. Has the partner's identity, title, base URL, announced upload hosts, short name, protected secret(s), status, and who created and ended it and when.
- **Private host approval**: An admin's permission for one link to reach one named host within a stated private address range. Records who approved it, when, and whether unencrypted access is allowed.
- **Bridge**: A pairing of a local and a partner category on a link. Has a direction, status, each side's acceptance, the closed-topic choice, explicitly included subcategories and a partner moderators group.
- **Restricted sharing approval**: An admin's permission to share one restricted category with one partner.
- **Mirrored topic / mirrored post**: Ties a local topic or post to its bridge and its identity on its origin site, and records whether it is currently shared.
- **Remote author**: A partner account known on a link, represented locally by a shadow account or a connected member.
- **Account connection**: The confirmed relationship between a member's accounts on two linked sites, with each side's confirmation and any disconnection.
- **Delivery**: One change sent or received on a link, with its type, times, status, attempts and failure reason.
- **Mirrored review item**: Ties the review items for the same flagged post on both sites so they resolve together.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Two admins who have exchanged a code can link their sites in under 5 minutes, and a bridge manager can propose a bridge in under 2 minutes.
- **SC-002**: With both sites healthy, 95% of text posts appear on the partner within 10 seconds and 99% within 60 seconds, at up to 20 changes per second per site.
- **SC-003**: After a day of normal two-way activity, 100% of mirrored topics sampled hold the same shared posts, content and open/closed state on both sites.
- **SC-004**: In acceptance testing, no content from whispers, hidden posts, personal messages, unapproved restricted categories or unmirrored topics ever reaches a partner.
- **SC-005**: In acceptance testing with a deliberately hostile partner site, no attempt to post as an unconfirmed member, change unmirrored content, use a member's local privileges, or reach an unapproved internal address succeeds.
- **SC-006**: From the moment an admin confirms link removal, zero further changes are sent or applied on that site.
- **SC-007**: 99% of files within limits on reachable, permitted hosts are imported and still open when the partner is offline.
- **SC-008**: A member can connect their accounts in under 1 minute with one confirmation on each site.
- **SC-009**: 90 days after GA, at least 150 sites have an active link.
- **SC-010**: 90 days after GA, at least 30% of replies in Northwind's bridged categories come from the other site.
- **SC-011**: 90 days after GA, `cross-post` support tickets are down 50% from the Q3 2026 level.

## Assumptions

### Departures from the PRD

Nobody was available to decide these. Each is the smallest change found that keeps the PRD's goals, and each should be confirmed by the PM and engineering lead before planning is finalised.

1. **Email matching needs confirmation (PRD FR-15, G3, §7.3).** The PRD posts as a local member whenever the partner sends a matching email hash. Anyone running a partner site could then post as any member whose email they know, including an admin. Plain email hashes also let partners identify pseudonymous members by testing known addresses. Members therefore confirm once on each site, and email-derived values leave deliveries (FR-044 to FR-047). *Cost*: one click per site instead of "no extra steps". The author's `email_sha256` field and the stored email hash column are not needed.
2. **Unlinking has no grace period (PRD §11 against G5).** The PRD accepts already queued deliveries for 72 hours after removal, judged by a time the partner supplies. That contradicts "nothing more crosses from that moment", so G5 wins (FR-070). *Cost*: the last queued replies may not cross.
3. **Moved topics keep crossing only if the new location is as widely readable (PRD §5.3, §8 against G2).** Following a topic anywhere would send private staff discussion to the partner. The PRD's Archive example still works when Archive is as open as Robot arms (FR-027).
4. **Narrower subcategories are not automatic (PRD FR-5).** Subcategories with the same audience still come along automatically, as OpenGrid and Castell asked (FR-018, FR-019).
5. **Restricted categories need one admin approval (PRD §4, §10).** Category moderators cannot normally widen who reads a restricted category. Open categories, the common case, still need no admin (FR-017).
6. **Private network access is approved locally, never by the partner's manifest (PRD §7.2).** Otherwise a partner could direct our site to any internal system by editing its manifest. Public hosts still update automatically (FR-066, FR-067). *Cost*: an admin approves each private host once, such as Northwind's file store.
7. **Partner moderators act on mirrored content only (PRD FR-17, §10).** Normal category moderation covers every topic in the category, hidden and deleted posts and the review queue, and under the PRD's definition would also make partner moderators bridge managers. The narrower persona description in PRD §4 is followed (FR-012, FR-057).
8. **Partner references are limited to the bridge (PRD §7.3).** The PRD resolves a reference to one of our topics by its id alone, which would let a partner write to any topic on our site (FR-040).
9. **Failed files become plain links (PRD §9).** The PRD keeps the original address in place, which would leave embedded files depending on the partner (FR-069).
10. **Unencrypted access is limited to approved private hosts (PRD §9)** rather than any partner host (FR-068).

### Open questions resolved

- **Badge customisation**: not in v1. The badge uses the partner's title.
- **Closed topics in the initial copy**: a per-bridge choice for each sending side, open topics only by default. This serves both Northwind and OpenGrid.
- **Shadow usernames**: the dotted form (`maya.nwc`), because `@` conflicts with mentions.
- **Mirrored-topic counts on the category list**: not in v1.

### Other assumptions

- "From Partner" and "via Partner" in the PRD describe the same badge. "Via" is used everywhere.
- Where the PRD says "same posts in the same order", near-simultaneous replies may differ in order, because renumbering existing posts would break links (FR-030).
- The limits not given in the PRD (100 subcategories per bridge, 14-day delivery age, 5-minute clock tolerance, 5-minute parent wait, 7-day connection request) are starting values that planning may adjust with a reason.
- A site must trust its partner with whatever it shares. The audience shown for a partner category is what the partner reports, and what it does with received content cannot be enforced technically.
- After a link ends, neither site can remove or update copies held by the other.
- Site admins sign off private host approvals for their own network. For hosted sites, the hosting operator's restrictions take precedence, and the hosting reviewer (Rafael Lindqvist) should confirm the hosted default before beta.

### Constraints carried over for planning

These are fixed by the PRD and matter for compatibility between sites and for admins. They are not further product requirements.

- Ships as the bundled plugin `plugins/discourse-community-links`, with settings `community_links_enabled` (off), `community_links_max_links` (10), `community_links_upload_max_size_mb` (25, maximum 100) and `community_links_backfill_topics` (30).
- Partner-facing addresses are `/community-links/manifest.json`, `/community-links/categories.json`, `/community-links/handshake` and `/community-links/inbox`. Deliveries are JSON, signed with HMAC-SHA256 in the style of existing webhooks, under protocol version 1.
- Existing post creation, revision, deletion, topic status, staff logging and outbound request protections are reused. The PRD's component and data model sections remain the starting point, except where the departures above change them.

### Dependencies

- Both sites run a version that includes the plugin and have it enabled. Category group moderation is enabled on both.
- Private-network partners provide the network route, such as Northwind's site-to-site VPN. This feature does not create one.
- Design partners Northwind, OpenGrid and Castell are available for beta on 8 Feb 2027.

### Out of scope for v1

- Linking with non-Discourse software.
- Mirroring personal messages, chat, whole sites, likes, reactions, poll votes or solved status.
- Bridging by tag, and relaying content among more than two sites.
- Merging accounts across sites. Connecting accounts affects attribution only and does not sign anyone in.
