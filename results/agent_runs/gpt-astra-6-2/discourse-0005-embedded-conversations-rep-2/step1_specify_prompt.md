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
# PRD — Embedded Conversations: sign in, comment and moderate right inside embedded Discourse comments

| | |
|---|---|
| **Status** | Approved for build — v1.2 |
| **PM** | Sofia Lindqvist |
| **Eng lead** | Arjun Mehta |
| **Design** | Noor Haddad |
| **Embedding maintainer (reviewer)** | Callum Byrne |
| **Design-partner call** | 26 Nov 2026 (notes in Appendix A) |
| **Beta (design partners)** | 15 Feb 2027 |
| **GA** | 29 Mar 2027 (3.7 release) |
| **Ships in** | Core, behind `embed_conversations_enabled` (off by default), area "Embedding" |

## 1. Summary

Discourse can already show a topic's replies under a blog post or news article ("embedded comments"). Today that embed is read-only: to join in, a reader clicks **Continue discussion**, lands on the forum in a new tab, signs up or signs in, and finds the topic again. Most never do.

Embedded Conversations makes the embed a place where the conversation happens:

- Readers who are **signed in on the host site** (the newspaper, the company blog, the course platform) are signed in to the embed automatically and can **comment right under the article**.
- Each embeddable host gets a **host team** — the editors who run that blog or section — who set up and run their own host without filing tickets with the forum admins: their sign-in key, their article feed, where their articles land, whether commenting is on, and **moderation of the comments under their articles**.
- **Members-only articles keep members-only comments**: an article that lives in a restricted category shows its comments only to readers who can read that category.

## 2. Background and problem

- 3,870 hosted sites have at least one embeddable host; 610 of them have more than five. Embedded comment pages served 412M views in Q3 2026.
- Of readers who click **Continue discussion**, 3.1% go on to post. Publishers on our Business and Enterprise plans compare this with 9–14% for the commenting widgets they used before moving to Discourse.
- Safari and Firefox block third-party cookies by default, and Chrome now prompts. The `embed_full_app_signin_flow` we shipped in 3.5 depends on the Storage Access API prompt; in the design partners' analytics 71% of readers dismiss it.
- Support tickets tagged `embedding` in the last two quarters: "let readers comment in the embed" (96), "use our own login for comments" (71), "let our editors moderate their own comments" (58), "new articles don't appear until someone visits" (33), "comments for subscriber-only articles" (27).
- Admins of large publishers spend significant time on embedding chores. Meridian Press has 14 desks, each with its own blog section and its own embeddable host; every new key, category move or moderation question goes through two forum admins.
- On meta, "Comment directly from the embed" is the most-voted open feature request in the *embedding* tag.

## 3. Goals and non-goals

### Goals

- **G1 — Comment where you read.** A reader signed in on the host site comments under the article in one step: no new tab, no second sign-up, no cookie prompt.
- **G2 — One identity.** A reader who already has a forum account shows up as that account — same username, avatar, badges and trust level — whether they comment from the embed or on the forum.
- **G3 — Hosts run themselves.** A host team can set up, run and moderate its host without asking a forum admin, except to create the host and name its team.
- **G4 — Members-only stays members-only.** Comments on an article in a read-restricted category are shown only to readers who can read that category; everyone else sees the comment count and a "Members can join this conversation" teaser.
- **G5 — Readers' details stay with the forum.** Host teams see what readers wrote and their public profile (username, name, avatar). They never receive a member's email address or IP address; the forum stays the data controller for its members (Meridian's DPO made this a condition of the beta).
- **G6 — Fast at front-page scale.** A comment page renders in under 300 ms at p95 and an article on a publisher's front page adds no meaningful load to the forum.

### Non-goals (v1)

- Reactions, likes and polls inside the embed (readers follow **Open full discussion** for those).
- Uploads in embedded comments.
- Threaded (nested) replies in the embed; comments are shown in post order as today.
- Per-host themes beyond the existing `class_name` parameter.
- Chat embeds.

## 4. Personas and access

| Persona | Who | How they interact |
|---|---|---|
| **Visitor** | Anyone reading an article, not signed in on the host site | Reads the embedded comments as today |
| **Host reader** | A reader signed in on the host site (a Meridian subscriber, a Fieldnote learner) | The host's page passes a reader token to the embed; they read and comment |
| **Forum member** | Someone with a forum account, who may also be a host reader | Same as a host reader in the embed; continues on the forum with **Open full discussion** |
| **Host team** | The people who run one embeddable host: a newspaper desk, a company's blog editors, an outside agency running a studio's dev blog | Manage their host on the **host page** (`/embed-hosts/:id`) and moderate comments under their articles |
| **Admin** | Site admin | Creates embeddable hosts in Admin > Embedding (as today) and names each host's team |

A host team is an ordinary Discourse group chosen by the admin when they create or edit the host. Group owners add and remove team members the same way they manage any group today, so a desk lead at Meridian or the agency lead at Brightline Digital manages their own team without involving the forum admins. Host team members are regular members of the forum; most are not staff.

## 5. User flows

### Flow A — Meridian subscriber comments under an article

1. Ana is signed in on `meridianpress.example` with her subscription account. She opens an article in the *Culture* section.
2. Meridian's page loads the embed script with `readerToken`, a short token Meridian's backend signed for Ana with the Culture desk's key (§9.1).
3. The embed shows the comments and, under them, a comment box: "Commenting as **ana_k**".
4. Ana already has a forum account with the same email from when she joined Meridian's reader forum last year. Her comment appears under that account, with her avatar and her "Regular" badge.
5. She clicks **Open full discussion**. The forum opens on the topic and she is already signed in as `ana_k`.

### Flow B — Subscriber-only article

1. Meridian publishes an investigation for subscribers. Its embeddable host puts the topic in *Members* (`Members` is readable only by the `meridian_subscribers` group; Meridian's CMS keeps that group in sync through the API, as today).
2. Ana (a subscriber) sees the 40 comments and the comment box. A visitor sees "40 comments — Members can join this conversation".

### Flow C — A desk sets up its host

1. The Culture desk lead, Tom, is owner of the `culture-desk` group, which the admin named as the team of the `culture.meridianpress.example` host.
2. Tom opens **Embedding** in his user menu → *culture.meridianpress.example* → the host page.
3. He clicks **Generate sign-in key**, copies it into Meridian's CMS, turns on **Commenting**, and pastes the section's RSS feed URL so new articles get their topics as soon as they are published.
4. The desk relaunches the section as *Arts & Culture* next quarter; Tom picks the new *Arts & Culture* category on the host page and new articles land there.

### Flow D — The desk moderates its comments

1. A reader flags a comment under a Culture article.
2. The flag shows up in the review queue for the Culture desk members, who hide the comment and close the topic for the night. The forum moderators don't have to do anything.

### Flow E — Northwind's intranet engineering blog

1. Northwind Robotics runs its forum self-hosted inside its VPC. Its engineering blog `eng.corp.northwind.example` resolves to an address in `10.20.0.0/16` and is not reachable from the internet.
2. The blog's host team ticks **Intranet host** on the host page and sets the blog's Atom feed. New posts get topics within 15 minutes; employees sign in to the embed with their intranet SSO token and comment.

## 6. Functional requirements

### 6.1 Reader sign-in

- **FR-1.** A host site signs readers in by passing a **reader token** to the embed script (`readerToken` option). The token is signed with the host's **sign-in key** (§9.1). A token is valid until its `exp`, which may be at most `embed_reader_token_max_age_hours` (default 24) after `iat`.
- **FR-2.** The first time a reader token is used, Discourse links the host's reader (`host` + `sub`) to a forum account and remembers the link. If a forum account with the token's email already exists, the reader is linked to that account (G2). Otherwise Discourse creates an account with the token's name and email (email treated as confirmed, because hosts only issue tokens for readers whose email they have verified), and a username suggested from the name.
- **FR-3.** The reader's avatar is taken from the token's `avatar_url` when the account is created and when it changes.
- **FR-4.** **Open full discussion** opens the topic on the forum with the reader signed in as the same account (G1, G2). Because the forum cannot rely on cookies inside the iframe, the embed exchanges the reader's embed session for a regular forum session through `/embed/session/continue` (§7.3).
- **FR-5.** Readers who aren't signed in on the host site see the embed as visitors do today, with a **Sign in to comment** button that sends them to the host's sign-in page (`sign_in_url` on the host page).

### 6.2 Comments

- **FR-6.** When commenting is on for the host and the reader is signed in, a comment box appears under the comments. Comments use Markdown with the post length and rate limits of the reader's trust level.
- **FR-7.** A signed-in host reader can comment on any article of a host that has commenting on. Hosts decide who their readers are: a host reader does not need to be in the groups that may create posts in the article's category (Meridian's *Members* category only lets staff create topics, and Fieldnote's course categories are read-only for learners on the forum).
- **FR-8.** Comments appear immediately for the commenter. The comment box submits the comment together with the topic the embed is showing, and the embed redraws the comment list from the response.
- **FR-9.** A reader can edit or delete their own embedded comments for as long as they could on the forum.

### 6.3 Members-only articles

- **FR-10.** For an article whose topic is in a read-restricted category, the comment list shows the comments only to readers whose forum account can read that category. Everyone else sees the comment count and the teaser (G4).
- **FR-11.** A reader who is added to or removed from the category's groups sees the change the next time they load an article.

### 6.4 Host teams

- **FR-12.** In Admin > Embedding, an admin can name a **host team** (a group) for each embeddable host. A host has at most one team; a group can be the team of several hosts.
- **FR-13.** Host team members see their hosts under **Embedding** in the user menu and can, on the host page:
  - generate or rotate the host's **sign-in key** (shown once; rotating keeps the previous key valid for 1 hour so the CMS can be updated),
  - turn **Commenting** on or off,
  - set the **sign-in URL** used by the **Sign in to comment** button,
  - set the **article feed URL** (RSS, Atom or a sitemap) and tick **Intranet host**,
  - choose the **category** new articles go into, from the categories the team can create topics in,
  - see the feed status and download the commenter list (§6.6).
- **FR-14.** Host team members moderate the comments under their host's articles with the usual tools — hide, delete, close, pin, unlist — and handle flags on those comments in the review queue (§7.4).

### 6.5 Article feed

- **FR-15.** When a feed URL is set, Discourse checks the feed every `embed_feed_poll_minutes` (default 15) and creates topics for new entries whose link belongs to the host (the existing embeddable-host URL match), so comments are open as soon as an article is published. Changed entries update the topic's first post as the existing embed import does.
- **FR-16.** The host page shows the result of the last feed check: time, HTTP status, number of entries, and the first 2,000 characters of the response so a host team can see what went wrong without asking an admin (Meridian's most common embedding ticket is "our feed isn't picked up").
- **FR-17.** Feed checks and article imports for a host marked **Intranet host** can reach the host's private network (Flow E). Northwind's blog, feed and images all live on the intranet.

### 6.6 Host reporting

- **FR-18.** The host page shows comments per article and active commenters over the last 30 days.
- **FR-19.** Host team members can download the **commenter list** for their host as CSV: one row per reader who commented on the host's articles in the chosen period, with the same columns as the admin user list export plus `comments_count` and `last_commented_at`, so desks can match commenters to their subscriber CRM.

## 7. System design

### 7.1 Components

| Component | New / reused | Notes |
|---|---|---|
| `EmbeddableHost` | Changed | New columns (§8); team, key, commenting, feed |
| `EmbedReaders::SignIn` | New service (`Service::Base`) | Verifies a reader token, finds or creates the linked account (FR-2), imports the avatar (FR-3) |
| `EmbedReaders::CreateComment` | New service | Creates an embedded comment (§7.3) |
| `EmbedController` | Changed | `comments` renders for readers; new `create_comment`, `continue_session` |
| `EmbedHostsController` | New | Host page API for host teams (`/embed-hosts/:id`) |
| `EmbedHostTeams::Sync` | New | Keeps moderation in step with the host's category (§7.4) |
| `Jobs::PollEmbedFeeds` | New scheduled job | Feed checks (FR-15) |
| `TopicEmbed.import_remote` / `TopicRetriever` | Reused | Article import, unchanged except for intranet hosts (§7.5) |
| `Middleware::AnonymousCache` | Reused | Comment page caching (§7.2) |
| Embed script (`public/javascripts/embed.js`) | Changed | `readerToken` option, comment box, postMessage bridge |

### 7.2 Reading comments

- The embed iframe loads `GET /embed/comments?embed_url=…` exactly as today. The embed script then loads the comment list into the iframe with `fetch()`, sending the reader token in the `Discourse-Reader-Token` header; third-party cookies are blocked in Safari and Firefox, so the header is how the forum knows who is reading.
- When the header is present, `EmbedController#comments` runs `EmbedReaders::SignIn`, keeps the reader in an **embed session** (Redis, keyed by host and `sub`, lifetime of the token) and renders the comments with the reader's account, so FR-10 applies. An embed session is not a forum login: it sets no forum cookie and is only accepted by the `/embed/*` endpoints.
- The comment page keeps its existing one-minute cache (`discourse_expires_in 1.minute`, served from the anonymous cache), which is what keeps a front-page article at one render per minute (G6; Meridian's front page peaks at 40k views per minute). Readers' own new comments are added client-side from the create response (FR-8), so a reader never waits for the cache to see their comment.

### 7.3 Posting and continuing on the forum

- The comment box posts `POST /embed/comments` with `topic_id` (the topic the iframe was rendered for), `raw` and the reader token in the header.
- `EmbedReaders::CreateComment` checks the token against the host's current or previous key, checks that commenting is on for the token's host, and creates the post with `PostCreator` as the reader's account with `skip_guardian: true`, since host readers don't need category create permission (FR-7). Rate limits and the spam/watched-words checks run as for any post.
- The response is the refreshed comment list for the topic (same partial as §7.2), so the embed redraws in one round trip (FR-8).
- **Open full discussion** calls `POST /embed/session/continue` with the reader token. The forum logs the linked account in (`log_on_user`) and returns the topic URL; the embed opens it in a new tab with the session cookie already set, so the reader is signed in on arrival (FR-4).

### 7.4 Host team moderation

- `EmbedHostTeams::Sync` adds the host team group as a **category moderation group** (`CategoryModerationGroup`) of the host's category, and moves it when the host's category changes. This gives the team the review queue, flags, hide/delete/close/pin/unlist and the post admin menu for the topics in that category without any new moderation code — the same tools category moderators already have.
- When a host is deleted or loses its team, the sync removes the moderation group from the category unless another host with the same team still uses that category.

### 7.5 Article import and feeds

- `Jobs::PollEmbedFeeds` runs every minute and checks the hosts whose feed is due. It fetches the feed URL with `FinalDestination` (as the RSS polling plugin does), parses RSS, Atom or sitemap XML, and enqueues `TopicEmbed.import_remote` for each new or changed entry that `EmbeddableHost.url_allowed?` accepts.
- For a host marked **Intranet host**, the feed fetch and article import pass `validate_uri: false` to `FinalDestination` so they can reach the host's private network (FR-17). All other hosts keep the normal checks.
- The job stores the status, entry count and the first 2,000 characters of the response on the host (FR-16).

## 8. Data model

```
embeddable_hosts
  + team_group_id              int, nullable      -- host team (FR-12)
  + signing_key                string, encrypted  -- current sign-in key (32 random bytes, base64)
  + previous_signing_key       string, encrypted
  + previous_key_expires_at    datetime
  + commenting_enabled         boolean, default false
  + sign_in_url                string
  + feed_url                   string
  + intranet                   boolean, default false
  + feed_checked_at            datetime
  + feed_last_status           int
  + feed_last_entries          int
  + feed_last_excerpt          text               -- first 2,000 chars of the last response

embed_reader_links
  id, embeddable_host_id, external_id (token "sub"), user_id, created_at, updated_at
  unique (embeddable_host_id, external_id)

embed sessions (Redis)
  key: embed_reader:<host_id>:<sub> -> user_id, ttl = token exp
```

The category of a host stays in `embeddable_hosts.category_id` (now also editable by the host team). Moderation rights come from `category_moderation_groups` as for any category moderator.

## 9. External surfaces

### 9.1 Reader token

A JWT (HS256) signed with the host's sign-in key.

| Claim | Required | Meaning |
|---|---|---|
| `host` | yes | The embeddable host, e.g. `culture.meridianpress.example` |
| `sub` | yes | The reader's id on the host site |
| `email` | yes | The reader's email, verified by the host |
| `name` | no | Display name |
| `avatar_url` | no | Avatar image URL |
| `iat`, `exp` | yes | Issued at / expiry (≤ 24 h) |

We publish snippets for Node, PHP (WordPress plugin update) and Python. The WP Discourse plugin will add a "Sign readers in to comments" checkbox that uses the host's key.

### 9.2 Embed script options

`readerToken`, `discourseEmbedUrl` (as today), `className` (as today), `onSignInRequested` (callback so single-page apps can open their own sign-in dialog instead of `sign_in_url`).

### 9.3 Feeds

RSS 2.0, Atom 1.0 and `sitemap.xml` (with `lastmod`). Feeds up to 5 MB; at most 100 new entries per check.

## 10. Permissions summary

| Action | Who |
|---|---|
| Read embedded comments | Everyone; restricted categories per FR-10 |
| Comment, edit/delete own comments in the embed | Host readers of a host with commenting on (FR-7) |
| Open full discussion signed in | Host readers |
| Create / delete an embeddable host, name its team | Admins |
| Manage team membership | Group owners of the team group (as for any group) |
| Generate/rotate sign-in key, commenting, sign-in URL, feed URL, Intranet host, category, feed status, commenter list | Host team members, admins |
| Moderate comments under the host's articles | Host team members (§7.4), plus staff as today |
| Change `embed_conversations_enabled` and other settings | Admins |

## 11. Rollout and configuration

| Setting | Default | Who |
|---|---|---|
| `embed_conversations_enabled` | false | Admins |
| `embed_reader_token_max_age_hours` | 24 (max 168) | Admins |
| `embed_feed_poll_minutes` | 15 (min 5) | Admins |
| `embed_comment_box_min_trust_level` | 0 | Admins |

- **Beta (15 Feb 2027):** the four design partners (Appendix A), hosted and Northwind self-hosted. Weekly call with each partner.
- **GA (29 Mar 2027):** all sites. Sites with embeddable hosts see an admin notice pointing to the host team setting.
- Existing embeddable hosts keep working unchanged until an admin names a team; commenting is off until a team or admin turns it on.

## 12. Metrics and logging

- Staff action log: `embed_host_team_changed` (admin), `embed_host_key_rotated`, `embed_host_settings_changed` (host team member or admin, with the changed fields), `embed_commenter_list_downloaded`.
- Moderation by host teams appears in the staff action log and review history like any category moderator's actions.
- Dashboard per host: comments, commenters, readers signed in, % of readers who continued on the forum.
- Success metrics: reader-to-commenter conversion ≥ 8% on partner sites (from 3.1%); embedding tickets down 50%; p95 comment page < 300 ms.

## 13. Open questions

1. Should rotating the sign-in key also end existing embed sessions, or let them run to `exp`? (Leaning: run to `exp`; Meridian rotates monthly and doesn't want readers signed out.)
2. Do we show the host team's name ("Culture desk") on moderation notices to readers, or "the moderators"? (Design partners split.)
3. Should the feed poller follow `<link rel="next">` pagination on the first run to backfill older articles? (Leaning: no, v2.)
4. WordPress plugin: ship the token snippet in the WP Discourse plugin, or as a separate mu-plugin? (Callum checking with the WP plugin maintainers.)

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Meridian Press | Regional news publisher, 2.1M monthly readers, 14 desks each with its own section blog | Subscribers comment under articles with their subscription login; desks run and moderate their own sections | Helen Achterberg, Head of Audience |
| Northwind Robotics | Industrial robotics, 9k employees, self-hosted forum in their VPC | Comments under the intranet engineering blog; new posts open for comments without anyone visiting first | Dmitri Volkov, Internal Comms |
| Fieldnote Learning | Online course platform, 380k learners; course pages built by partner agencies | Learners comment under lessons with their Fieldnote login, keep one forum identity | Priya Raman, Community Lead |
| Larkspur Studios | Indie game studio; dev blog run by the agency Brightline Digital | The agency handles the blog and its comments end to end without forum admin access | Jonah Feld, Studio Comms (agency contact: Marta Ilic, Brightline) |

**Design-partner call, 26 Nov 2026 — notes (abridged).** Meridian: "Fourteen desks, two forum admins. The desks have to own their corner — key, feed, category, moderation." Meridian's DPO: "Desks see comments and usernames, never readers' contact data; that stays with the forum." Northwind: "Our blog is internal. If the forum can't read the feed, nothing works." Fieldnote: "Learners who are already on the forum must not end up with a second account." Larkspur: "Brightline runs everything for us; we don't want them asking our community manager for every change." All four: "The cookie prompt kills it. Readers are already signed in on our site — use that."
</prd>
