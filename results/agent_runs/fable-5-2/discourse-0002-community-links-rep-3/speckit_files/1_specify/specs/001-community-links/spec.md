# Feature Specification: Community Links

**Feature Branch**: `001-community-links`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Community Links: bridge categories between Discourse communities (v1.2, approved for build). Two Discourse sites are linked by their admins; the people who run a category can then bridge it to a category on the partner site so that topics, replies, edits and moderation appear on both sites, with authors shown as who they are on their home community. Ships as a bundled plugin, off by default."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link two communities (Priority: P1)

A site admin invites a partner community by entering its address and a display name, and receives a link code that is shown once and is valid for 7 days. They pass the code to the partner's admin out of band. The partner admin pastes the code, is shown the inviting community's title, logo and address, and confirms. Both sites now show the link as active.

**Why this priority**: Nothing else in the feature can happen without a link, and the link is the trust decision everything else rests on.

**Independent Test**: With two sites that have the feature enabled, an admin on one creates an invitation and an admin on the other accepts it; both link lists show the partner as active. No category is shared yet.

**Acceptance Scenarios**:

1. **Given** the feature is enabled on both sites, **When** Admin A creates an invitation for site B, **Then** a link code is displayed exactly once and the link is listed as pending.
2. **Given** a valid, unused code, **When** Admin B pastes it and confirms the partner details shown, **Then** both sites list the link as active and neither site ever displays the shared link secret.
3. **Given** a code that has already been used, is older than 7 days, or is presented by a site other than the one Admin A invited, **When** it is used, **Then** no link is created and the invitation on site A is unchanged.
4. **Given** a site already has the maximum number of links, **When** an admin tries to invite or accept another, **Then** the action is refused with an explanation.
5. **Given** a signed-in user who is not a site admin, **When** they try to invite, accept, remove or rotate, **Then** the action is refused.

---

### User Story 2 - Bridge a category (Priority: P1)

A bridge manager (someone in one of the category's moderation groups, or a site admin) opens the category's settings, picks an active link, picks one of the categories the partner offers, and chooses a direction: two-way (default), receive only or send only. The partner-side bridge manager for the chosen category sees the proposal and accepts. Recent topics are then backfilled and new activity is mirrored.

**Why this priority**: Bridging is the choice that decides what content crosses between two organisations; it is the core of "bridged by choice".

**Independent Test**: On two linked sites, propose a bridge from one category and accept it on the other; the 30 most recent eligible topics appear on the receiving side(s).

**Acceptance Scenarios**:

1. **Given** an active link, **When** a bridge manager proposes a bridge for a category they moderate, **Then** the partner's bridge manager for the target category sees the proposal, and nothing is mirrored until they accept.
2. **Given** a user who does not moderate the category and is not a site admin, **When** they try to propose, accept, pause or remove a bridge for it, **Then** the action is refused.
3. **Given** a proposal is being made or accepted, **When** the bridge manager confirms, **Then** they have first been shown the partner community, the partner category and the direction, and that content sent will be visible to whoever the partner lets into that category.
4. **Given** an accepted two-way bridge, **When** acceptance completes, **Then** each side receives the other's 30 most recent eligible topics with all their eligible posts.
5. **Given** a bridged category with one subcategory whose access matches the parent and one that is more restricted, **When** topics are posted in both, **Then** only the first subcategory's topics are mirrored.
6. **Given** a category that already has an active bridge (itself or through a parent), **When** someone proposes another bridge for it, **Then** the proposal is refused.

---

### User Story 3 - One conversation in two places (Priority: P1)

Maya opens a topic in a bridged category on the public community. Within seconds it appears on the employee site under her partner-site identity with a "from Northwind Community" badge. Arjun replies on the employee site; his reply appears in Maya's topic on the public site and Maya gets her usual notification. Maya edits her first post and the edit shows on both sites.

**Why this priority**: This is the value the feature exists to deliver.

**Independent Test**: On a two-way bridge, create a topic on one site, reply on the other, and edit the first post; both sites show the same posts in the same order with the same text.

**Acceptance Scenarios**:

1. **Given** an active two-way bridge, **When** a member creates a topic in the bridged category, **Then** the topic appears on the partner site in the matching category, attributed to the author's partner-site identity and marked as coming from the partner.
2. **Given** a mirrored topic, **When** someone replies on either site, **Then** the reply is appended to the same conversation on the other site and normal notifications are raised there.
3. **Given** a mirrored post, **When** its author edits it on the site where it was written, **Then** the edit appears on the other site.
4. **Given** a topic in a bridged category, **When** a whisper, a hidden post or a small-action post is added, **Then** it is not sent to the partner.
5. **Given** a receive-only bridge, **When** a local member posts in the category, **Then** nothing is sent to the partner.
6. **Given** a mirrored topic that is moved to a category whose access is no more restricted than the bridged category, **When** people keep replying on either site, **Then** replies continue to cross.
7. **Given** a mirrored topic that is moved to a more restricted category or converted to a personal message, **When** further posts are made, **Then** nothing more from that topic is sent or accepted until it is moved back.
8. **Given** an active bridge, **When** the partner sends a change that refers to a local topic or post that was never shared on that bridge, **Then** the change is rejected and the local content is untouched.

---

### User Story 4 - Attachments come across (Priority: P2)

An engineer attaches a trace image to a reply. On the partner site the reply shows the image from the partner site's own storage, so it keeps working if the original site moves storage, sits on a private network, or goes away.

**Why this priority**: Without it, copies silently break — one of the four problems named by design partners — but conversations still work with text alone.

**Independent Test**: Mirror a post with an image and a file attachment, then make the originating site unreachable; the image and attachment still load on the receiving site.

**Acceptance Scenarios**:

1. **Given** a mirrored post with an image within the size limit, **When** it arrives, **Then** the receiving site stores its own copy and the post displays that copy.
2. **Given** an attachment larger than the limit, of a file type the receiving site does not allow, or whose content does not match what the sender described, **When** the post arrives, **Then** the post is still mirrored, the file is not stored, the original link is kept, and the failure is recorded for admins.
3. **Given** a mirrored post that names a file on a host that is neither the partner's own address nor one of its accepted upload hosts, **When** it arrives, **Then** the file is not fetched.
4. **Given** a partner that announces an upload host which resolves to a private network address, **When** no local admin has approved that host for the link, **Then** nothing is fetched from it.
5. **Given** an approved host, **When** a download is redirected to a host that is not accepted for the link, **Then** the download is abandoned.

---

### User Story 5 - One person, one identity (Priority: P2)

Remote authors appear under a clearly labelled partner identity ("maya.nwc", "Member of Northwind Community"). A person who has accounts on both communities is asked once, on their own site, whether the partner account is theirs; after they confirm, their mirrored posts appear as their own account and count towards their notifications, badges and stats.

**Why this priority**: Attribution must work from day one (shadow identities), and the account match is a major ask from sister communities, but conversations work without the match.

**Independent Test**: Mirror posts from a person who exists on both sites; confirm the prompt appears for the local account, that posts are under the partner identity before confirmation and under the local account after.

**Acceptance Scenarios**:

1. **Given** a remote author seen for the first time, **When** their post is mirrored, **Then** a partner identity is created for them that cannot sign in, has no email address, and is labelled with the partner community.
2. **Given** a remote author whose verified email corresponds to an active local account, **When** their post is mirrored, **Then** the post appears under the partner identity and the local account holder is asked once to confirm the partner account is theirs.
3. **Given** the local account holder confirms, **When** that remote author's posts are mirrored (including those already received), **Then** they are attributed to the local account and carry the "via partner" badge.
4. **Given** the local account holder declines or never answers, **When** further posts arrive, **Then** they remain under the partner identity and the prompt is not repeated after a decline.
5. **Given** a partner that claims a remote author corresponds to a local account, **When** the local account holder has not confirmed, **Then** no content is ever published under the local account.

---

### User Story 6 - Moderation travels (Priority: P2)

Priya moderates the partner's side of a bridge. She closes a mirrored topic on her own site and it is closed on the other site too. A flag raised on a mirrored post appears in both sites' review queues, and handling it on one side settles it on the other.

**Why this priority**: Prevents moderation drift (spam that lives on in the copy), but depends on mirroring being in place.

**Independent Test**: Close, pin, unlist and delete a mirrored topic on one site and observe the same state on the other; flag a mirrored post and resolve it from the other site.

**Acceptance Scenarios**:

1. **Given** a mirrored topic, **When** someone who moderates the bridged category on one site closes, pins, unlists, archives, deletes or recovers it, **Then** the same change is applied on the other site and recorded there with the partner moderator named.
2. **Given** a mirrored post, **When** it is flagged on one site, **Then** a review item appears on both sites, without disclosing who raised the flag to the other site.
3. **Given** a review item open on both sites, **When** it is handled on one, **Then** it is settled on the other, and only the outcome for the post is applied there — no account-level penalty.
4. **Given** a partner that says an author is a moderator, **When** that author's moderation action arrives for a topic that is not mirrored on that bridge, **Then** it is rejected.
5. **Given** a partner that says a person who also has a local account is a moderator, **When** deliveries arrive, **Then** that local account gains no local moderation powers unless a local site admin grants them.

---

### User Story 7 - Pause, unlink and rotate (Priority: P2)

A bridge manager pauses a bridge during an incident and resumes it later. A site admin removes a link: all its bridges stop at once in both directions, mirrored topics stay in place with a "This conversation was shared with … until 3 Mar 2027" notice, and the partner site shows the same notice. An admin can also rotate a link's secret.

**Why this priority**: The ability to stop sharing instantly is the safety valve for the whole feature.

**Independent Test**: Remove a link on one site, then post on both; nothing crosses, and both sites show the notice on previously mirrored topics.

**Acceptance Scenarios**:

1. **Given** an active link, **When** either admin removes it, **Then** from that moment nothing from the partner is applied locally and nothing more is sent, other than the notice that the link was removed.
2. **Given** a removed link, **When** the partner sends changes, including ones it says were queued before the removal, **Then** they are not applied.
3. **Given** a paused bridge, **When** activity happens on either side, **Then** nothing is sent or applied; on resume within 7 days the held changes are delivered, except for content that has since been deleted, hidden or moved out of scope.
4. **Given** a secret rotation, **When** the partner sends changes during the following 24 hours with the previous secret, **Then** they are accepted; after 24 hours they are refused.
5. **Given** an admin who suspects the secret is compromised, **When** they rotate with immediate effect, **Then** the previous secret is refused straight away.
6. **Given** a removed bridge or link, **When** it ends, **Then** the bridge's partner-moderator group no longer moderates the category.

---

### User Story 8 - Oversight for admins (Priority: P3)

A site admin opens the Community links area and sees every link with its partner, address, status, number of bridges and last successful delivery each way, plus an activity page showing deliveries per day, failures with their reason, and typical delivery delay. Admin actions on links and bridges are in the staff action log.

**Why this priority**: Needed to operate and support the feature, but not to deliver its core value.

**Independent Test**: Perform link and bridge actions and cause a delivery failure; the list, the activity page and the staff action log reflect them.

**Acceptance Scenarios**:

1. **Given** links in various states, **When** an admin opens the link list, **Then** each shows partner title, address, status, bridge count and last successful delivery in each direction.
2. **Given** failed deliveries or failed attachment imports, **When** an admin opens the activity page, **Then** the failures and reasons are listed; the reasons are never disclosed to the partner site.
3. **Given** any link or bridge is invited, accepted, proposed, paused, removed or has its secret rotated, **When** the action completes, **Then** a staff action log entry records who did it.

---

### Edge Cases

- A change arrives before the post it replies to: it is held and retried for a short period, then recorded as failed.
- The same change is delivered twice, or an old captured change is re-sent later: it is applied at most once, and changes older than the delivery window are refused.
- The partner is unreachable: changes are retried with increasing delay for up to 7 days, then recorded as failed and dropped.
- The partner reports that a bridge no longer exists: the local bridge is marked removed.
- A partner's daily details refresh reports a different site identity or address: the change is ignored and the admin is alerted; title, logo and public upload hosts are updated.
- A partner asks for a topic to be filed in a subcategory that cannot be created (nesting limit, name clash, cap reached): the topic is filed in the bridged category itself.
- A remote author's username collides with an existing local username or is not valid locally: a distinct, still clearly labelled partner identity name is generated.
- A local group already exists with the name the partner-moderator group would take: a new, distinct group is created; an existing group is never reused.
- A mirrored post is hidden, deleted or turned into a whisper after it was sent: the partner's copy is removed.
- An author's account is deleted or anonymised on their home site: the partner site is told and anonymises the partner identity.
- A local moderator silences or suspends a partner identity: that remote author's later posts are not published locally.
- The feature is switched off while links exist: nothing is sent or applied; links and mirrored content remain and resume if it is switched on again.
- A post is written in anonymous mode: it is sent under the anonymous identity with no account-matching information.
- A two-way bridge sees the same topic status changed on both sites at nearly the same time: the later change wins on both.

## Requirements *(mandatory)*

Numbers in brackets (e.g. "PRD FR-4") trace each requirement to the PRD.

### Functional Requirements

#### Linking

- **FR-001**: Only site admins MUST be able to invite, accept, remove a link or rotate its secret. [PRD FR-1, §10]
- **FR-002**: A site MUST allow at most a configurable number of links (default 10), at most one link per partner site, and never a link to itself. [PRD FR-1]
- **FR-003**: An invitation MUST produce a link code that is displayed once, is unguessable, works once, and expires after 7 days. The site MUST NOT keep the code in a form from which it can be read back. [PRD FR-1]
- **FR-004**: An invitation MUST be bound to the partner address the inviting admin entered. The inviting site MUST complete a link only with a site that proves knowledge of the code, and MUST confirm that site's identity by contacting the address the admin entered — never an address supplied by the caller. No outbound contact may be triggered by a caller that has not proven knowledge of a valid code.
- **FR-005**: The accepting admin MUST be shown the partner's title, logo and address and confirm before the link is created. [PRD §5.1]
- **FR-006**: Both sites MUST end the exchange holding a shared link secret that is never displayed, logged or sent to browsers, is protected at rest, and cannot be worked out by someone who later learns only the link code. [PRD FR-1]
- **FR-007**: Linking and secret rotation MUST take place only over an encrypted connection to a partner whose identity is verified; failed attempts to use codes MUST be limited so codes cannot be guessed.
- **FR-008**: Admins MUST be able to rotate a link's secret. By default the previous secret is accepted for 24 hours; the admin MUST also be able to rotate with immediate effect. [PRD FR-3]
- **FR-009**: Each link MUST have a short handle, unique on the site, used to label the partner's authors (e.g. "nwc"). [PRD FR-14]
- **FR-010**: Each site with the feature enabled MUST publish basic details for prospective partners (title, address, logo, where it serves uploads from). These MUST contain nothing that is not already public about the site. [PRD §7.2]
- **FR-011**: Partner details MUST be refreshed daily. A refresh MAY update the partner's title, logo and upload hosts; it MUST NOT change the partner's identity or address, and an attempt to do so MUST be ignored and brought to the admin's attention. [PRD §7.2]

#### Reaching partner sites safely

- **FR-012**: The site MUST contact, on behalf of a link, only the partner's address as entered by the admin and the upload hosts accepted for that link. [PRD FR-21]
- **FR-013**: Hosts that resolve to public addresses and are announced by the partner as upload hosts MUST be accepted automatically, up to a fixed cap per link. [PRD §7.2]
- **FR-014**: A host that resolves to a private network address MUST be reachable for a link only after a local site admin has explicitly approved that host for that link. A partner's own announcement MUST NEVER be sufficient. Newly announced private hosts MUST wait as "needs approval" and be shown to the admin. [PRD §7.2, changed — see Assumptions]
- **FR-015**: The site operator MUST have a control, not editable by site admins, that decides whether private-network partners are permitted at all; it MUST be off unless the operator turns it on.
- **FR-016**: Addresses that refer to the site's own machine or to infrastructure-reserved ranges (loopback, link-local including cloud instance metadata, unspecified, multicast) MUST never be reachable through a link, whatever has been approved.
- **FR-017**: Every address check MUST apply to the address actually connected to, and to every step of a redirect; a redirect to a host not accepted for the link MUST end the fetch.
- **FR-018**: Approval of a private host MUST apply only to that link's own fetches (partner details, offered categories, deliveries, uploads, avatars). It MUST NOT affect link previews or any other fetching the site does.
- **FR-019**: Deliveries, partner details and offered-category lists MUST travel over encrypted, verified connections. Unencrypted connections MAY be used only to download uploads from admin-approved private hosts, and only when the downloaded content is verified against the description in the authenticated delivery. [PRD §9]

#### Bridges

- **FR-020**: Bridge managers — members of a category's moderation groups who can see the category, and site admins — MUST be able to propose, accept, pause, resume and remove bridges for that category, and choose the direction. [PRD FR-4, FR-6, §10]
- **FR-021**: A bridge MUST become active only when a bridge manager on each side has accepted it. [PRD FR-4]
- **FR-022**: A site MUST offer a linked partner the names of the categories that all of its members can see, plus any restricted category that one of its own bridge managers has chosen to offer to that partner. The list MUST be available only to linked partners, and proposals for categories not offered MUST be refused. [PRD §5.2]
- **FR-023**: Before proposing or accepting, the bridge manager MUST be shown the partner community, partner category and direction, and a plain statement that content sent will be visible according to the partner's rules for that category. [PRD G2]
- **FR-024**: A bridge MUST cover the category and those of its subcategories — including ones created later — whose read access is not more restricted than the bridged category's. A more restricted subcategory MUST be covered only after a site admin explicitly includes it. [PRD FR-5, changed — see Assumptions]
- **FR-025**: On the receiving side, topics MUST be filed in a subcategory matching the sender's, created on first use with the same access as the receiving bridged category, never more open. Names MUST be validated, and the number created per bridge MUST be capped; when one cannot be created the topic is filed in the bridged category. [PRD FR-5]
- **FR-026**: A category MUST be covered by at most one non-removed bridge, counting coverage through a parent; each topic MUST be mirrored on at most one bridge; content received over one bridge MUST never be sent on over another. [PRD FR-7]
- **FR-027**: When a bridge becomes active, each side MUST send, in the permitted direction(s), its most recent eligible topics with their eligible posts, up to a configurable number (default 30; 0 turns this off). [PRD §5.2, §11]
- **FR-028**: Site admins MUST be notified when a bridge becomes active on their site and MUST be able to pause or remove any bridge.

#### What is sent

- **FR-029**: In the permitted direction(s), the site MUST send: new topics; replies; edits to title, text, tags and category within the bridged tree; closed, pinned, unlisted and archived status changes; post deletions and recoveries; and moves out of and back into the bridged tree. [PRD FR-8]
- **FR-030**: The site MUST NEVER send whispers, hidden posts, deleted posts, small-action posts, personal messages, or anything from a category or subcategory the bridge does not cover. [PRD FR-9]
- **FR-031**: Eligibility MUST be decided from the state of the content at the moment it is actually sent, not when the change happened; content that has since been deleted, hidden, made a whisper or moved out of scope MUST NOT be sent, including after a pause or a retry.
- **FR-032**: When content that was sent later becomes ineligible, the partner MUST be told to remove its copy.
- **FR-033**: A mirrored topic that is moved outside the bridged tree MUST keep being mirrored only while its new location is no more restricted than the bridged category. If it is moved somewhere more restricted or made a personal message, mirroring of that topic MUST stop in both directions until it returns, and the person moving it MUST be told which applies. [PRD §5.3, changed — see Assumptions]
- **FR-034**: Author details sent MUST be limited to what is public on the home site (username, display name where shown, avatar), a per-link identifier, whether they moderate the sending side of the bridge, and — only for regular accounts with a verified email — an account-matching value. That value MUST be specific to the link so that it is meaningless to anyone else and cannot be compared across links; email addresses and plain, unkeyed derivatives of them MUST never be sent. [PRD §7.3, changed — see Assumptions]
- **FR-035**: Changes MUST be delivered within seconds under normal conditions, retried with increasing delay for up to 7 days when the partner is unreachable, and held for up to 7 days while a bridge is paused. [PRD FR-6, §7.3]
- **FR-036**: A site MUST let a partner download an upload only when that upload belongs to a post currently mirrored to that partner, including when uploads are access-protected. [PRD FR-20]

#### What is accepted

- **FR-037**: An incoming change MUST be applied only if all of the following hold: it is proven to come from the linked partner; the link is active; the bridge it names belongs to that link, is active, and permits that direction; it has not been applied before; and it is not older than the delivery window nor dated in the future. Everything else MUST be refused without effect. [PRD §7.3]
- **FR-038**: An incoming change MUST only be able to (a) create a new topic inside the tree of the bridge it names, or (b) act on a topic or post already mirrored on that same bridge. A reference to any other local topic or post — including local topics never sent on that bridge, topics on other bridges, topics in other categories and personal messages — MUST be refused. Identifiers supplied by the partner MUST never by themselves select local content. [PRD FR-12, §7.3, changed — see Assumptions]
- **FR-039**: Incoming content MUST only ever be attributed to the partner's own authors (FR-048–FR-052); a partner MUST NOT be able to publish or act as a local account that has not confirmed a match.
- **FR-040**: The text of a post MUST be changeable only by changes coming from the site where the post was written.
- **FR-041**: Formatted output MUST never be accepted from the partner; the receiving site formats the text itself and builds link previews itself under its normal protections. [PRD FR-13]
- **FR-042**: Mirrored posts MUST be exempt from exactly these local posting rules: trust-level limits, rate limits, slow mode, approval queue, minimum length, and new-user link limits. All other protections MUST still apply, including maximum sizes, blocked words and blocked links, tag restrictions, and allowed file types. [PRD FR-11]
- **FR-043**: Mirrored posts MUST carry no more capability than an ordinary new member's post would: they MUST NOT notify groups or large audiences that an ordinary member could not, create tags an ordinary member could not, or gain anything from the standing of a matched local account.
- **FR-044**: Incoming volume per link MUST be bounded so that a partner cannot flood the site; changes over the bound are deferred for the sender to retry, not lost. Incoming changes and their parts (text, tags, attachment count, subcategory path) MUST be bounded in size.
- **FR-045**: Changes to one topic MUST be applied in the order they were made; a reply whose parent has not yet arrived MUST be held and retried for a limited time. [PRD §7.4]
- **FR-046**: Mirrored posts MUST appear in topic lists, search, digests and notifications like local posts, subject to the access rules of the local category they are filed in. [PRD FR-10, §10]
- **FR-047**: Local staff MUST be able to silence or suspend a partner identity; that author's later posts MUST then not be published locally.

#### Identity

- **FR-048**: Each remote author MUST have one partner identity per link, named from their partner username and the link handle (e.g. "maya.nwc"), showing their partner display name and avatar. It MUST have no email address, MUST be unable to sign in or be claimed through sign-up, and MUST be unable to hold staff roles. [PRD FR-14]
- **FR-049**: Partner identities MUST be unmistakable: names in the partner form MUST NOT be available to local sign-ups, the profile card MUST show "Member of <partner>" with a link to the partner profile built from the partner's stored address, and mirrored posts MUST show a "from/via <partner>" badge. [PRD FR-14, FR-16]
- **FR-050**: When a remote author's account-matching value corresponds to an active local account with a verified primary email, the local account holder MUST be asked once whether the partner account is theirs. Only after they confirm are that remote author's mirrored posts — past and future — attributed to the local account, with the usual notifications, badges and stats. [PRD FR-15, changed — see Assumptions]
- **FR-051**: A partner's claim alone MUST never cause content to be attributed to a local account. A declined match MUST not be asked again; a confirmed match MUST be reversible by the account holder and by site admins, returning later posts to the partner identity.
- **FR-052**: When an author is deleted or anonymised on their home site, the partner MUST be told and MUST anonymise the partner identity.

#### Moderation

- **FR-053**: Each bridge MUST have its own local partner-moderators group, newly created with the bridge (never an existing group), visible to staff only, with no owners, not open to join requests, whose membership is managed only by this feature and site admins. [PRD FR-17]
- **FR-054**: When the partner states that an author moderates its side of the bridge, that author's partner identity MUST be added to the group; when a later change says they no longer do, it MUST be removed. [PRD FR-18]
- **FR-055**: A partner's statement that someone is a moderator MUST authorise only the mirrored moderation actions in FR-056, only on topics and posts mirrored on that bridge. It MUST NOT give any account that can sign in locally any standing local powers: a matched local account is listed for site admins as a partner moderator and receives local moderation rights only if a site admin grants them. [PRD FR-18, changed — see Assumptions]
- **FR-056**: Closing, pinning, unlisting, archiving, deleting, recovering and moving within the bridged tree, performed on a mirrored topic or post by someone entitled to do so on their own site, MUST be applied on the other site and recorded there with the partner moderator named. [PRD FR-19]
- **FR-057**: A flag on a mirrored post MUST create a review item on both sites, sharing the post and the reason category but not who raised it or their private notes. Handling it on one site MUST settle it on the other, applying only the outcome for the post; account-level penalties MUST never cross. [PRD FR-19]
- **FR-058**: When a bridge or its link is removed, its partner-moderators group MUST stop moderating the category and its memberships MUST be cleared.

#### Media

- **FR-059**: Images and attachments in mirrored posts MUST be copied to the receiving site and the post made to point at the local copy, so the copy keeps working if the partner goes away. [PRD FR-20, G6]
- **FR-060**: Files MUST be fetched only from hosts accepted for the link (FR-012–FR-019); remote avatars and logos MUST follow the same rules. [PRD FR-21]
- **FR-061**: A file MUST be stored only if it is within the configured size limit (default 25 MB, maximum 100 MB) — enforced during the download, not from what the sender declares — is of a type the receiving site allows, and matches the description in the authenticated delivery. The number of files per post MUST be capped. [PRD FR-20, §9]
- **FR-062**: When a file cannot be imported, the post MUST still be mirrored with the original link kept, and the failure recorded for admins only. [PRD §9]

#### Pausing and ending

- **FR-063**: While a bridge is paused, nothing MUST be sent or applied on it in either direction. [PRD FR-6]
- **FR-064**: When either admin removes a link, all of its bridges MUST end and, from that moment, nothing received from the partner MUST be applied and nothing further MUST be sent except a single authenticated notice of removal. Changes the partner says it queued earlier MUST NOT be accepted. [PRD G5, §5.5; changed from §11 — see Assumptions]
- **FR-065**: After a bridge or link ends, mirrored topics MUST remain, MUST show "This conversation was shared with <partner> until <date>" on both sites, and partner identities MUST no longer be able to add to them. [PRD §5.5]
- **FR-066**: When the partner reports a bridge as gone, the local bridge MUST be marked removed. [PRD §7.4]

#### Oversight and configuration

- **FR-067**: Admins MUST see a list of links with partner title, address, status (pending, active, removed), number of bridges, and last successful delivery each way, including any private hosts awaiting approval. [PRD FR-2]
- **FR-068**: Admins MUST see per-link activity: deliveries each way per day, failures with reasons, and typical delivery delay. Delivery records MUST be kept for 30 days. Failure reasons MUST never be disclosed to the partner. [PRD §12]
- **FR-069**: Inviting, accepting, removing and rotating links; proposing, accepting, pausing and removing bridges; approving private hosts; including restricted subcategories; and granting local rights to partner moderators MUST each be recorded in the staff action log. [PRD §12]
- **FR-070**: The feature MUST be off by default and controlled by a master switch; admins MUST be able to set the maximum number of links (default 10), the attachment size limit (default 25 MB, maximum 100 MB) and the backfill size (default 30). [PRD §11]
- **FR-071**: Turning the feature on MUST require category group moderation to be on, and the admin MUST be prompted to turn it on if it is not. [PRD §11]
- **FR-072**: The feature MUST report product measures: sites with an active link, bridges per link, mirrored posts per week, share of mirrored posts attributed to matched accounts versus partner identities, and time to first reply on bridged versus other topics. [PRD §12]

### Key Entities

- **Link**: The relationship between this site and one partner site. Holds the partner's identity, title, address and handle; the protected shared secret (and the previous one during rotation); status (pending, active, removed) and when it ended; who created it.
- **Accepted host**: A host this site may fetch from on behalf of a link, with whether it is public (automatic) or private (approved by a named admin, or awaiting approval).
- **Bridge**: An agreement to mirror one local category tree with one partner category over a link. Holds direction, status (proposed, active, paused, removed), who proposed and accepted it, its partner-moderators group, and any restricted subcategories an admin has included.
- **Mirrored topic / mirrored post**: The record that a local topic or post is one side of a shared conversation on a specific bridge, and which site it was first written on. It is the only thing that lets an incoming change touch local content.
- **Partner identity**: The local stand-in for a remote author on a link; cannot sign in.
- **Account match**: The pairing of a remote author with a local account, with its state (awaiting answer, confirmed, declined, undone).
- **Delivery**: One change sent or received on a link, with its event type, state, attempts, failure reason and timings; kept 30 days for duplicate detection and the activity page.
- **Link invitation**: A pending link with its single-use code (not readable back), bound partner address and expiry.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A new topic, reply or edit in a bridged category is visible on the partner site within 10 seconds for 95% of changes under normal conditions, at a sustained 20 incoming changes per second per site.
- **SC-002**: For any mirrored topic, both sites show the same posts in the same order with the same text and the same open/closed state within 1 minute of the last change.
- **SC-003**: Two admins can complete linking in under 5 minutes, and a bridge manager can propose a bridge in under 2 minutes.
- **SC-004**: After a link is removed, zero changes from the partner are applied and zero content is sent, measured from the moment of removal.
- **SC-005**: In testing, 100% of incoming changes that refer to content outside the bridge they name are refused with no change to local content.
- **SC-006**: In testing, 100% of fetch attempts to hosts not accepted for a link, to unapproved private hosts, and to reserved addresses are refused, including when reached through a redirect.
- **SC-007**: Zero posts are attributed to a local account whose holder has not confirmed the match.
- **SC-008**: Images and attachments within the limits remain viewable on the receiving site after the originating site becomes unreachable, for at least 99% of mirrored files.
- **SC-009**: Zero whispers, hidden posts, personal messages or posts from uncovered categories are sent to a partner.
- **SC-010**: 90 days after general availability: 150 sites have an active link; cross-site replies are at least 30% of replies on the first design partner's bridged categories; support tickets about cross-posting fall by 50%.
- **SC-011**: At least 80% of people prompted to confirm an account match answer the prompt within 30 days.

## Assumptions

### Decisions that differ from the PRD

Nobody was available to consult, so where the PRD's described behaviour would let a partner site, or anyone able to tamper with one, reach beyond what was deliberately shared, the specification chooses the narrower behaviour. These should be reviewed by the PM, eng lead and hosting reviewer before planning.

- **Account matching needs the account holder's confirmation (FR-050, FR-051; PRD FR-15, G3).** The PRD attributes a mirrored post to a local account whenever the partner supplies a matching email fingerprint. A partner site — or anyone who can set an email on an account there — could then publish as any local member, including staff. A one-time confirmation by the local account holder is required instead; this is one extra step compared with G3's "no extra steps".
- **The account-matching value is specific to the link and sent only for verified emails (FR-034; PRD §7.3).** A plain fingerprint of an email address can be reversed by guessing and compared across sites, so it is not equivalent to "not sending email addresses". Residual exposure: a linked partner can still test whether a specific guessed address belongs to an author it has received posts from.
- **Incoming changes can only touch content already shared on the same bridge (FR-038; PRD §7.3, §8).** The PRD lets a partner name any local topic by its number and creates the sharing record on first reply. That would let a partner post into, and then receive all later posts from, any topic on the site, including restricted categories and personal messages.
- **A moved topic keeps being shared only if its new home is no more restricted (FR-033; PRD §5.3, §8).** The PRD shares a topic "wherever it lives now"; moving a topic into a staff or restricted category would otherwise keep sending its posts to the partner. The PRD's own example (moving to an archive category with the same access) still works.
- **Partner-stated moderator status does not grant standing local powers to accounts that can sign in (FR-055; PRD FR-18, §10).** The PRD adds the author's local account to a category moderation group on the partner's say-so, which would hand full moderation of the local category — including topics that are not shared, and its review queue — to whoever the partner names. Partner moderators can still do everything in G4 from their own site, and a local admin can grant more.
- **Private-network hosts need explicit local admin approval and an operator switch (FR-014–FR-018; PRD §7.2, §9).** The PRD makes any host the partner announces reachable even at private addresses, refreshed daily. A partner could announce hosts inside this site's own network and have their contents fetched and published in a post. Approval remains scoped to the link, so no site-wide setting is edited; public hosts are still picked up automatically.
- **Removal is immediate; no 72-hour acceptance window (FR-064; PRD §11 "Delivery after a link ends").** The window depends on a time stated by the partner, so it would let a partner keep posting for three days after being unlinked, and it contradicts G5. Replies still in transit at removal are lost.
- **More restricted subcategories are not included automatically (FR-024; PRD FR-5).** A subcategory visible to fewer people than its parent is shared only when a site admin includes it; subcategories with the same access, including new ones, come along automatically as the PRD intends.
- **Only the listed posting rules are waived (FR-042, FR-043; PRD FR-11).** Blocked words and links, size limits, tag rules and file-type rules still apply, and mirrored posts cannot trigger group-wide notifications.
- **Post text is editable only from the site it was written on (FR-040).** This also avoids the PRD §9 situation where re-hosted attachments are sent back and re-hosted again.
- **Encrypted connections are required except for approved private upload hosts (FR-019; PRD §9).** Linking and deliveries are never sent unencrypted.
- **Flags share no reporter identity and resolutions carry no account penalties across sites (FR-057; PRD FR-19).**

### Decision kept as the PRD states, with a noted risk

- Bridge managers (category group moderators), not only admins, decide what a category shares with a partner (PRD §4, §10). For an access-restricted category this lets its moderators disclose its content to another organisation. The specification adds a confirmation (FR-023), admin notification and override (FR-028) and logging (FR-069), but keeps the PRD's decision.

### Other assumptions

- PRD open question 1: the partner badge is not customisable per link in v1.
- PRD open question 2: backfill includes open and closed topics that are visible in listings; unlisted, archived and deleted topics are not backfilled.
- PRD open question 3: partner identity names use the dot form ("maya.nwc").
- PRD open question 4: no mirrored-topic counts on the partner's category list in v1.
- A topic that predates the bridge and was not backfilled is shared in full the first time it has new eligible activity.
- A category tree has at most one bridge, so a hub that shares with several partner sites uses a separate category or subcategory per partner.
- The delivery window used to refuse stale changes is 7 days, matching the retry and pause periods; duplicate detection covers 30 days.
- A reply waiting for its parent is retried about 10 times over about 5 minutes before being recorded as failed.
- When the same status is changed on both sites at nearly the same time, the later change wins.
- If a partner cannot be reached at the moment a link is removed, the removal notice is retried; the removing side stops immediately regardless.
- Out of scope for v1, as in the PRD: non-Discourse software; personal messages, chat and whole sites; likes, reactions, poll votes and solved status; merging accounts; bridging tags; linking more than two sites in a ring.
- Depends on the existing category group moderation feature, the existing review queue, staff action log, upload handling and outbound-request protections of the platform.
- Sites on private networks can take part only where the two sites can reach each other over the network and the operator has enabled private-network partners.
- Dates from the PRD: design-partner beta 8 Feb 2027; general availability 22 Mar 2027.
