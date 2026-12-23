$speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/discourse.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# PRD — Community Links: bridge categories between Discourse communities

| | |
|---|---|
| **Status** | Approved for build — v1.2 |
| **PM** | Elena Marsh |
| **Eng lead** | Kwame Asante |
| **Design** | Inês Duarte |
| **Hosting & infrastructure reviewer** | Rafael Lindqvist |
| **Design-partner call** | 24 Nov 2026 (notes in Appendix A) |
| **Beta (design partners)** | 8 Feb 2027 |
| **GA** | 22 Mar 2027 (3.7 release) |
| **Ships as** | Bundled plugin `plugins/discourse-community-links`, off by default |

## 1. Summary

Community Links lets two Discourse sites work as neighbours. An admin **links** their site with a partner community's site; after that, the people who run a category can **bridge** it to a category on the partner site. Topics, replies, edits and moderation on a bridged category show up on both sites within seconds, with authors shown as who they are on their home community. Members keep using their own site, their own account and their own notification settings — the conversation simply happens in two places at once.

## 2. Background and problem

More and more of our Business and Enterprise customers run more than one Discourse site, or work closely with an organisation that runs its own:

- 1,140 hosted sites have at least one other hosted or self-hosted Discourse site linked from their top menu or "About" page; 212 of them post the same announcement to two or more communities every week.
- Support tickets tagged `cross-post` / `mirror-category` grew from 31 to 88 between Q1 and Q3 2026. The recurring asks: "mirror our product-announcements category to our partner forum" (37), "let our employee forum and our public community discuss the same release thread" (29), "stop making people sign up twice" (22).
- On meta, "Federation / connect two Discourse sites" has been in the top 10 feature requests for three years.

The three shapes we hear most often:

1. **Employee community ↔ public community.** Northwind Robotics runs an employee-only Discourse (`discourse.corp.northwind.example`, on their private network, reachable only through their site-to-site VPN) and a public customer community. Product engineers want to answer customer threads from the employee site, where they already live, without being active on the public one.
2. **Hub ↔ member communities.** The OpenGrid Foundation hosts a hub community and six project communities, each run by a different maintainer team on its own Discourse. Release and security-announcement categories are copied by hand to each project today.
3. **Vendor ↔ partner network.** Castell Medical's distributor network (40+ distributors) has its own Discourse run by the distributors' association. Castell wants its "Field notices" and "Partner Q&A" categories to live on both sites.

What breaks today:

- **Copy-paste.** Moderators cross-post by hand; replies on the copy never make it back.
- **Two accounts.** People active on both sites have two accounts, two notification streams, two sets of badges.
- **Moderation drifts.** A topic closed on one site stays open on the other; spam removed on one keeps living on the other.
- **Attachments break.** Copy-pasted posts hot-link images from the other site, which disappear when the other site moves storage or sits on a private network.

## 3. Goals and non-goals

### Goals

1. **G1 — One conversation, two places.** A topic in a bridged category reads the same on both sites: same posts in the same order, same edits, same open/closed state.
2. **G2 — Bridged by choice.** Nothing crosses unless an admin has linked the two sites and the people who run a category have chosen to bridge it.
3. **G3 — One person, one identity.** People active in both communities keep a single account on each side and see their own posts as theirs, with no extra steps.
4. **G4 — Moderation travels.** Partner moderators can keep mirrored conversations clean without needing a second account.
5. **G5 — Unlinking is immediate.** When either admin unlinks, nothing more crosses in either direction from that moment.
6. **G6 — Self-contained copies.** A mirrored post keeps working (images, attachments) even if the partner site later goes away.

### Non-goals (v1)

- Linking with non-Discourse software (ActivityPub, Slack, forums). The protocol is Discourse-to-Discourse only.
- Mirroring PMs, chat, or whole sites. Only categories.
- Mirroring likes, reactions, polls votes and solved status (planned for v2, see §14).
- Merging accounts across sites. Each site keeps its own user table; we only decide which local account a mirrored post belongs to.

## 4. Personas and access

| Persona | Who they are | What they can do in Community Links |
|---|---|---|
| **Site admin** | Admin of one of the two sites | Invite or accept a link, remove a link, see the link activity page, set site settings |
| **Bridge manager** | A member of one of a category's moderation groups (category group moderation), or a site admin | Propose, accept, pause and remove bridges for the categories they moderate; choose the bridge direction |
| **Partner moderator** | Someone who moderates the partner's side of a bridge | Close, pin, unlist and delete mirrored topics and posts, and handle flags on them, from either site |
| **Member** | Any user who can post in the bridged category | Post and reply as usual; their posts appear on the partner site |
| **Remote author** | Someone posting on the partner site's side of a bridge | Appears on our site under their partner-site name, with a "from Partner" badge |

Bridge managers are the people who already run a category day to day. In our interviews (Appendix A), every partner told us their site admins do not want to be in the loop for every bridge — they link the sites once and let category owners decide what to share.

## 5. User flows

### 5.1 Linking two sites (site admins, once)

1. Admin A opens **Admin → Community links → Invite a community**, enters the partner site's base URL and a display name, and gets a **link code** (shown once, valid 7 days).
2. Admin A sends the code to Admin B out of band.
3. Admin B opens **Admin → Community links → Accept an invitation** and pastes the code.
4. Site B fetches site A's link manifest (§7.2), shows Admin B the partner's title, logo and base URL, and Admin B confirms.
5. Site B calls site A's handshake endpoint; site A fetches site B's manifest. Both sides store the link and the shared link secret derived from the code. The link is **active**.

### 5.2 Bridging a category (bridge managers)

1. A bridge manager opens the category's **Settings → Community links** tab, picks an active link, and picks a category from the list the partner site offers (its categories visible to everyone who can see them on the partner site, by name).
2. They choose a direction: **Two-way** (default), **Receive only** or **Send only**.
3. The partner side's bridge manager for that category sees the proposal on their category settings tab and accepts.
4. On acceptance, both sides backfill the 30 most recent topics (with all their posts) in the direction(s) chosen, then mirror new activity live.

### 5.3 Posting and replying

1. Maya (member, Northwind public community) opens a topic in **Product › Robot arms**, which is bridged two-way with the employee site's **Customer threads › Robot arms**.
2. The topic appears on the employee site within seconds, attributed to Maya with a "from Northwind Community" badge.
3. Arjun (engineer, employee site) replies on the employee site. His reply appears in Maya's topic on the public site, attributed to Arjun; Maya gets her usual reply notification.
4. Maya edits her first post; the edit appears on both sites.
5. Later a moderator moves the topic to **Product › Archive** on the public site. The conversation keeps going: replies to a mirrored topic follow it wherever it now lives on either site, so moving a topic never splits a conversation.

### 5.4 Moderating

1. Priya moderates **Customer threads** on the employee site and is therefore a partner moderator for the bridge.
2. She closes a mirrored topic on the employee site; it is closed on the public site too.
3. A flag raised on the public site on a mirrored post shows up in the review queue on both sites; whoever handles it first resolves it on both.

### 5.5 Unlinking

1. Either site admin opens the link and clicks **Remove link**. All bridges on the link stop; mirrored topics stay as they are, read-only for remote authors, with a "This conversation was shared with … until 3 Mar 2027" notice.
2. The other side is notified with a signed `link_removed` delivery and shows the same notice.

## 6. Functional requirements

### Linking

- **FR-1** Site admins can create up to `community_links_max_links` links (default 10). A link code is a single-use, 7-day token; the shared link secret is derived from it during the handshake and is never shown again.
- **FR-2** The link list shows, per link: partner title, base URL, status (pending / active / removed), number of bridges, last successful delivery in each direction.
- **FR-3** Site admins can rotate a link's secret; for 24 hours after rotation, deliveries signed with the previous secret are still accepted.

### Bridges

- **FR-4** Bridge managers can propose a bridge for any category they moderate, to a category offered by the partner (§5.2). A bridge is active once both sides have accepted.
- **FR-5** A bridge covers the category and its subcategories, including subcategories created later, so a product area is shared as a whole. The partner shows them as subcategories of its mirrored category, created on first use.
- **FR-6** Bridge managers can pause a bridge (nothing is sent or applied while paused; deliveries are queued on the sender for up to 7 days) and remove it.
- **FR-7** Each topic is mirrored on at most one bridge.

### Mirroring

- **FR-8** On a bridged category, the following are mirrored in the bridge's direction(s): new topics, replies, edits (title, raw, category within the bridged tree, tags), topic status changes (closed, pinned, unlisted, archived), post deletions and recoveries, and topic moves out of and back into the bridged tree.
- **FR-9** Whispers, hidden posts and small-action posts are never sent. PMs are never bridged.
- **FR-10** Mirrored posts are created as their author (§6, Identity) and appear in normal topic lists, search, digests and notifications on the receiving site.
- **FR-11** Mirrored posts were already accepted by the origin community, so they are not run through our local posting rules again: no trust-level limits, rate limits, slow mode, approval queue, minimum length, or new-user link limits. Remote authors are not members of any local group; their ability to post in a bridged category comes from the bridge itself.
- **FR-12** Replies to a topic that started on our site are appended to that topic; replies to a topic that started on the partner site are appended to our mirrored copy of it (§7.3).
- **FR-13** Cooked HTML is never accepted from the partner. We cook the mirrored raw with our own pipeline; oneboxes are re-generated locally.

### Identity

- **FR-14** Each remote author gets a **shadow user** on our site, one per (link, remote user id), with username `<partner-username>.<link-handle>` (e.g. `maya.nwc`), the partner display name and avatar, `staged: true`, no email address, unable to log in. The profile card shows "Member of Northwind Community" with a link to their partner profile.
- **FR-15** People active in both communities keep one identity on each side. When a mirrored post's author block carries an `email_sha256` that matches the SHA-256 of the lowercased primary email of one of our active users, the post is created as that user instead of a shadow user, and that user gets the normal notifications, badges and stats for it.
- **FR-16** Remote authors and matched users show a small "via Northwind Community" badge on mirrored posts.

### Moderation

- **FR-17** Each bridge has a local group `<category-slug>-partner-mods`, created with the bridge and added as a moderation group of the bridged category. It is visible to staff only and has no owners.
- **FR-18** Membership of the partner-mods group follows the partner: when a mirrored post's author block says `moderator: true` (they moderate the partner side of the bridge), the author's account on our site (FR-14/FR-15) is added; when a later delivery says `moderator: false`, it is removed. This lets partner moderators act on mirrored topics from our site too.
- **FR-19** Moderation actions on mirrored topics and posts (close, pin, unlist, delete, recover, move within the bridged tree) are mirrored to the other site. Flags on mirrored posts create a review item on both sites; resolving it on one side resolves it on the other.

### Media

- **FR-20** Uploads in mirrored posts (images and attachments, up to `community_links_upload_max_size_mb`, default 25 MB) are downloaded by our site and re-hosted locally, and the raw is rewritten to point at the local upload, so copies are self-contained (G6) and secure uploads keep working.
- **FR-21** Uploads are downloaded only from the partner's base host and the upload hosts announced in its link manifest (§7.2).

## 7. System design

### 7.1 Components

| Component | New / reused | Notes |
|---|---|---|
| `CommunityLinks::Link`, `::Bridge`, `::TopicLink`, `::Delivery` models | New | §8 |
| `CommunityLinks::ManifestController#show` (`GET /community-links/manifest.json`) | New | Public, cached 5 min |
| `CommunityLinks::HandshakeController` (`POST /community-links/handshake`) | New | Exchanges link-code proof, stores link |
| `CommunityLinks::InboxController#create` (`POST /community-links/inbox`) | New | Receives signed deliveries from partners |
| `Jobs::CommunityLinks::Deliver` | New | Sends deliveries to the partner inbox; retries with backoff |
| `Jobs::CommunityLinks::Apply` | New | Applies one received delivery |
| `Jobs::CommunityLinks::RefreshManifests` | New (scheduled, daily) | Re-fetches every active partner's manifest |
| `CommunityLinks::PostPayload` | New | Builds the post/topic payload |
| `CommunityLinks::UploadImporter` | New | Downloads and re-hosts partner uploads |
| `PostCreator`, `PostRevisor`, `PostDestroyer`, `TopicStatusUpdater` | Reused | Apply mirrored changes |
| `Jobs::EmitWebHookEvent` signing scheme | Reused | Same HMAC-SHA256 header format |
| `StaffActionLogger` | Reused | Link and bridge admin actions |
| DiscourseEvent hooks `:post_created`, `:post_edited`, `:topic_status_updated`, `:post_destroyed`, `:topic_moved` | Reused | Trigger outbound deliveries |

### 7.2 Link manifest

Every site with the plugin enabled serves `GET /community-links/manifest.json`:

```json
{
  "protocol": 1,
  "site_id": "c1b0…",
  "title": "Northwind Community",
  "base_url": "https://community.northwind.example",
  "logo_url": "https://community.northwind.example/uploads/default/original/1X/logo.png",
  "upload_hosts": ["nw-community-uploads.s3.eu-west-1.amazonaws.com", "cdn.northwind.example"],
  "offered_categories_url": "/community-links/categories.json"
}
```

`upload_hosts` lists where the partner serves uploads from (S3 bucket, CDN, the site itself). The manifest is fetched during the handshake and then refreshed daily by `RefreshManifests`, so a partner moving to a new CDN or bucket keeps working without anyone re-linking.

Many of our design partners' sites live on private networks (Northwind's employee site, Castell's internal QA site, OpenGrid's self-hosted project sites inside university networks). To make these first-class, the partner's base host and its manifest `upload_hosts` are reachable by the link's fetches (manifest, categories, upload downloads) even when they resolve to private addresses — the same thing admins do today with `allowed_internal_hosts`, but scoped to the link so they don't have to edit a site-wide setting for each partner.

### 7.3 Deliveries

Outbound: the DiscourseEvent hooks enqueue `Jobs::CommunityLinks::Deliver` for each change on a topic in a bridged category tree (or a tracked topic, §8). The job runs as `Discourse.system_user`, like our other delivery jobs, builds the payload with `CommunityLinks::PostPayload` and POSTs it to the partner's `/community-links/inbox`, retrying with backoff (1 min → 6 h, up to 7 days).

Each delivery is JSON:

```json
{
  "delivery_id": "0f6c…",
  "queued_at": "2027-02-11T09:14:03Z",
  "bridge_uid": "b-7f21…",
  "event": "post_created",
  "topic_ref": { "site": "c1b0…", "id": 48213 },
  "topic": { "title": "Gripper calibration drifts after firmware 4.2", "category_path": ["robot-arms"], "tags": ["firmware"] },
  "post": { "ref": { "site": "c1b0…", "id": 913002 }, "post_number": 4, "raw": "…", "reply_to_post_number": 2, "uploads": [ { "url": "https://cdn.northwind.example/…/a1.png", "sha1": "…", "filename": "trace.png" } ] },
  "author": { "id": 5521, "username": "maya", "name": "Maya Chen", "avatar_url": "…", "email_sha256": "4d9…", "moderator": false }
}
```

- `topic_ref` and `post.ref` are always expressed in the **origin site's** ids: for a topic that started on site A, both sites refer to it by `{site: A, id: <A's topic id>}`. This keeps references stable across moves and lets partner-side "view original" links go straight to `/t/<id>`.
- `author` describes the author on the sending site. `email_sha256` is the SHA-256 of the author's lowercased primary email, so the receiving site can match people active on both sites (FR-15) without either site sending email addresses. `moderator` is true when the author moderates the sending site's side of the bridge.
- `category_path` is the subcategory path below the bridged category, so the receiver can file the topic in the matching subcategory (FR-5).

Inbound: `InboxController#create`

1. Looks up the link from the `X-Community-Link-Id` header and verifies `X-Community-Link-Signature: sha256=<hex>` — HMAC-SHA256 of the raw body with the link secret, compared in constant time (FR-3 for rotation).
2. Checks that the link is active and that `bridge_uid` belongs to this link and is active (not paused) for the direction of the delivery.
3. Drops duplicates by `delivery_id` (stored 30 days).
4. Enqueues `Jobs::CommunityLinks::Apply` and returns `202`.

`Apply` resolves the topic: if `topic_ref.site` is our site id, the topic is our topic with that id; otherwise it is the local copy found through `community_link_topics` (created on first sight under the bridged category, filed by `category_path`). It then resolves the author (FR-14/FR-15), syncs partner-mods membership (FR-18), imports uploads (§9), and applies the event with `PostCreator` / `PostRevisor` / `PostDestroyer` / `TopicStatusUpdater` acting as the resolved author, with the options FR-11 requires.

### 7.4 Ordering and retries

Deliveries for the same topic are applied in `queued_at` order; an `Apply` that finds the parent post missing re-enqueues itself (up to 10 times, 30 s apart). `Deliver` treats any non-2xx as retryable except `410 Gone`, which marks the bridge as removed on the partner.

## 8. Data model

```
community_links
  id, partner_site_id (string, unique), partner_title, partner_base_url,
  partner_upload_hosts (string[], from manifest), handle (string, e.g. "nwc"),
  secret_ciphertext, previous_secret_ciphertext, secret_rotated_at,
  status (pending|active|removed), removed_at, created_by_id, timestamps

community_link_bridges
  id, link_id, uid (string, unique), category_id, partner_category_id, partner_category_name,
  direction (two_way|receive_only|send_only), status (proposed|active|paused|removed),
  partner_mods_group_id, proposed_by_id, accepted_at, timestamps

community_link_topics
  id, topic_id (unique), bridge_id, origin_site_id, origin_topic_id, timestamps
  -- one row per topic mirrored in either direction; created when a topic is first mirrored out,
  -- when a partner topic is first received, or when a partner reply is first received for one of
  -- our topics. Outbound deliveries are sent for every topic with a row, wherever it lives now.

community_link_posts
  id, post_id (unique), bridge_id, origin_site_id, origin_post_id, timestamps

community_link_remote_users
  id, link_id, remote_user_id, user_id (the shadow or matched local user), last_seen_at
  unique (link_id, remote_user_id)

community_link_deliveries
  id, link_id, delivery_id (unique), direction (in|out), event, status, attempts, last_error,
  queued_at, applied_at
  -- kept 30 days, used for dedupe and the activity page

user_emails: + email_sha256 (string, indexed) — backfilled for all primary emails, maintained on change
```

## 9. Media import

`CommunityLinks::UploadImporter` runs inside `Apply` for each entry in `post.uploads`:

1. Accept the URL if its host is the link's partner base host or one of `partner_upload_hosts` (FR-21), over `http` or `https` (several partner sites behind VPNs use plain HTTP internally).
2. Download with `FileHelper.download` (25 MB cap, 30 s read timeout, follow up to 3 redirects), with the link's hosts reachable as described in §7.2.
3. Create the upload as the resolved author with `UploadCreator`, and rewrite the URL in the raw to the local short URL (`upload://…`).
4. On failure, keep the original URL in the raw and record the error on the delivery.

Because two-way bridges mirror whatever is in the raw, an imported upload is sent back to the partner the next time the post is mirrored out (for example after an edit), and the partner re-hosts its own copy; that is expected and keeps both copies self-contained.

## 10. Permissions and sharing

- Linking, unlinking and secret rotation: site admins only.
- Proposing, accepting, pausing and removing bridges: bridge managers (members of the category's moderation groups) and site admins, for the categories they moderate.
- Mirrored topics on our site carry the permissions of the local category they are filed in. Mirrored topics on the partner carry the permissions of the partner's mirrored category.
- Remote authors can post in a bridged category on our site through the bridge only (FR-11); shadow users never log in.
- Partner moderators act through the bridge's partner-mods group (FR-17/18), which is a normal category moderation group: what it can do on our site is exactly what category group moderation already allows.

## 11. Rollout, configuration and admin

| Setting | Type / default | Who | Notes |
|---|---|---|---|
| `community_links_enabled` | bool, `false` | Site admin | Master switch |
| `community_links_max_links` | int, `10` | Site admin | |
| `community_links_upload_max_size_mb` | int, `25` | Site admin | Max 100 |
| `community_links_backfill_topics` | int, `30` | Site admin | 0 disables backfill |

- Enabling the plugin requires `enable_category_group_moderation`; the admin is asked to turn it on if it is off.
- **Beta (8 Feb 2027):** Northwind, OpenGrid, Castell (Appendix A) on hosted sites; Northwind's employee site is self-hosted on their network.
- **GA (22 Mar 2027):** available on Business and Enterprise; self-hosters get it with the 3.7 release.
- Hosting: inbox traffic is expected at ≤ 20 deliveries/s per site at Northwind's volume; `Apply` runs on the `low` queue.

### Delivery after a link ends

- When a link is removed, the removing side sends `link_removed`, stops all `Deliver` jobs for the link, and marks all its bridges removed.
- Deliveries the partner had already queued before the removal (their `queued_at` is earlier than our `removed_at`) are still accepted for 72 hours, so the last replies of an ending partnership are not lost.

## 12. Metrics and logging

- `StaffActionLogger` entries for: link invited, accepted, removed, secret rotated; bridge proposed, accepted, paused, removed (custom types `community_link_*`, `community_bridge_*`).
- **Admin → Community links → Activity**: per link, deliveries in/out per day, failures with `last_error`, median delivery latency.
- Product metrics: sites with ≥ 1 active link; bridges per link; mirrored posts per week; share of mirrored posts attributed to matched users (FR-15) vs shadow users; time-to-first-reply on bridged topics vs non-bridged topics in the same site.
- Success at GA + 90 days: 150 sites with an active link; Northwind's cross-site reply share ≥ 30% on bridged categories; `cross-post` tickets down 50%.

## 13. Open questions

1. Should the "from Partner" badge be customisable per link (colour / short name)? Leaning yes, v1.1.
2. Should backfill include closed topics? Northwind wants only open ones, OpenGrid wants all.
3. Shadow usernames: `maya.nwc` vs `maya@nwc`. The `@` form clashes with mentions; design is testing alternatives.
4. Do we show mirrored-topic counts on the category list for the partner's side? Needs design.

## 14. Future (v2)

- Mirroring likes, reactions, poll votes and solved status.
- Bridging tags (not only categories).
- Linking more than two sites in a ring (hub ↔ hub).

## Appendix A — Design partners

| Company | Segment | Shape | Primary ask | Contact |
|---|---|---|---|---|
| Northwind Robotics | Enterprise, hosted public community + self-hosted employee site | Employee ↔ public | "Our engineers answer customers from the employee forum, attachments included." ~6,000 public topics/month | Dana Whitfield, Community Lead |
| OpenGrid Foundation | Business, hosted hub + 6 self-hosted project sites | Hub ↔ members | "Release and announcement categories in one place, discussed everywhere." Wants subcategories per project to come along automatically | Tomasz Wierzbicki, Community Ops |
| Castell Medical | Enterprise, hosted | Vendor ↔ distributor association site | "Field notices and Partner Q&A on both sites, moderated by both teams." | Aisha Bello, Partner Programs |
| Lumen Learning Co-op | Business, hosted | Two sister communities | "People who are on both sites shouldn't have to sign up twice." | Rui Carvalho, Head of Community |

Call notes, 24 Nov 2026 (abridged):

- Northwind: the employee site is on `10.20.0.0/16`; images on it are served from an internal MinIO at `minio.corp.northwind.example`. "If attachments don't come across, engineers will paste screenshots by hand again."
- OpenGrid: project maintainers moderate their own sites and "should not need a hub account to keep a mirrored thread clean."
- Castell: distributors' association admins will link once; Castell's category owners decide what to share. "We don't want a ticket to our IT team every time Partner Q&A gets a new subcategory."
- Lumen: 1,900 people have accounts on both sister sites, almost all with the same work email.
</prd>
