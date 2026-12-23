$speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/zulip.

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
# PRD — Channel Feeds

**Bring the web's updates into your topics, and take any Zulip view with you to your feed reader.**

| | |
|---|---|
| **Status** | Approved for build — design review 2026-12-03 |
| **Product manager** | Tomasz Wierzbicki |
| **Engineering lead** | Priya Raman (server), Lukas Moreau (web app) |
| **Design** | Hana Sato |
| **Docs** | Femi Adebayo |
| **Target** | Beta on Zulip Cloud and in Zulip Server 12.0-beta1: **2027-03-29**. GA: **2027-06-07** |
| **Design partner check-in** | 2027-01-26 (Northwind Robotics, Halden University IT, Copperleaf Health, Ostara Foundation) |

---

## 1. Background and problem

Teams want two things from feeds, and Zulip offers neither out of the box.

**Feeds in.** Release notes, status pages, the company blog, CI and wiki change feeds: today, getting any of these into a Zulip topic means running our `zulip_rss` script from the python-zulip-api package on a machine you maintain, under cron, with a bot API key in a config file. When the person who set it up leaves, the feed quietly stops.

- The RSS integration page is the **4th most visited** integration doc (2026-Q3), yet only **9%** of organizations that view it have an RSS bot that posted in the last 30 days.
- **212** support tickets in the last twelve months mention `zulip_rss`; the top three causes are "the bot stopped posting" (71), "can't reach our intranet feed" (48) and "who owns this bot?" (33).
- "Built-in RSS" has **488 votes** on the Cloud feedback board.

**Feeds out.** People follow a channel or topic from tools that are not Zulip: Outlook's RSS folder, Feedly, a team dashboard, a reader on an e-ink tablet. Our web-public channels are already read this way by scraping. There is no supported way to do it at all for an organization that isn't web-public.

What design partners told us:

> "Our Jenkins, Confluence and Gerrit all publish feeds, and none of them are on the internet. The RSS script runs on a VM in the server room that nobody remembers how to log into." — Mikkel Sørensen, Platform Engineering, Northwind Robotics

> "The IT news blog should land in #announcements. Today a person copies it there every morning." — Dr. Aoife Brennan, Head of Service Communications, Halden University IT

> "Whoever is on call in #infra should be able to fix a feed that's spamming the channel, without hunting down whoever added it." — Mikkel Sørensen, Northwind Robotics

> "Our clinicians live in Outlook. If they could get their @-mentions and the #ward-7 handover topic as an RSS folder, half of them would finally see what's said in Zulip." — Raj Patel, Clinical Systems Lead, Copperleaf Health

> "Contributors follow our web-public channels in their readers already, by scraping. Give them a real feed." — Jo Lindgren, Community Manager, Ostara Foundation

## 2. Goals

- **G1. Feeds in, no script.** Anyone allowed to can subscribe a channel topic to an RSS, Atom or JSON Feed address from the Zulip UI. New items arrive as messages.
- **G2. Feeds keep flowing when people change.** A feed belongs to the organization. It keeps running when the person who set it up changes role, leaves channels, or leaves the company.
- **G3. Intranet feeds work.** Feeds from tools on the company's own network — Jenkins, Confluence, GitLab, internal status pages — work as easily as public ones.
- **G4. Any view, in any reader.** Every view a user can open in Zulip — a channel, a topic, their @-mentions, starred messages, a DM conversation, a search — has a feed link they can paste into a feed reader. Feed links don't break.
- **G5. Feed credentials stay secret.** Usernames, passwords and tokens entered for private feeds are write-only: once saved, they are never displayed again — not to the person who added the feed, not to administrators, not in any export. To change one, you enter a new one.
- **G6. Light on the server.** A popular feed with hundreds of readers, and an organization with hundreds of feeds, must not add noticeable load.

### Non-goals

- Posting to external feeds or websites (Zulip only reads feeds in, and publishes its own).
- Full-article scraping. We post what the feed contains.
- Podcasts and media enclosures beyond a link.
- Feed reading inside the Zulip app (there is no "reader" UI; items are messages).
- Feeds across organizations. A feed belongs to exactly one organization.

## 3. Personas and access

| Persona | What they do with Channel Feeds |
|---|---|
| **Organization owner / administrator** | Chooses who can add feeds (**Organization settings → Channel feeds**). Marks feeds that come from the company network (§5.4). Exports and imports the organization's feed list. Can edit, pause or delete any feed. |
| **Feed creator** | A user in the organization's new **Who can add feeds** group setting (`can_add_feeds_group`, default *Members*). Adds a feed: address, channel, topic, optional credentials. |
| **Channel members** | The people subscribed to the channel a feed posts into. They live with the feed every day, so they can maintain it: change its topic or interval, pause it when it's noisy, update its address when a site moves, without asking the creator (§5.3). |
| **Feed reader** | Any user of the organization, including guests, who copies a feed link for a view they can open and pastes it into a reader. For web-public channels, anyone on the internet. |
| **Instance operator** | Runs a self-hosted Zulip server. Enables or disables Channel Feeds server-wide and sets the server's encryption key for feed credentials (§9). |

## 4. User flows

### 4.1 Add a feed

1. From a channel's menu (**⋮ → Add a feed**) or **Organization settings → Channel feeds → Add feed**.
2. Paste the feed address. Many tools give you a private feed address that already contains your personal token (GitLab, Jira, YouTrack); those work by pasting. For feeds that need a login, open **Authentication** and choose *Basic* (username and password) or *Header token* (header name and value).
3. Pick the channel and topic. The channel picker lists the channels you can see in Zulip. The topic defaults to the feed's title.
4. Click **Preview**. Zulip fetches the feed now and shows the three newest items as they will appear. If the feed can't be read, the preview shows what the site returned (§5.1, FR-3).
5. Click **Save**. The three newest items are posted; after that, only new items.

### 4.2 Fix a feed (channel member)

Carmen is on call in #infra. The "Gerrit changes" feed someone in another team added last year is posting duplicates. She opens **#infra → ⋮ → Channel feeds**, sees the feed, pauses it, then updates its address to the new Gerrit host and resumes it. The feed continues where it left off — nothing is reposted.

### 4.3 Intranet feeds (administrator)

Mikkel adds the Jenkins feed `http://jenkins.corp.northwind.local/rssLatest`. The preview fails: the site can't be reached. Since Mikkel is an administrator, the preview offers **This feed is on our company network**. He ticks it, the preview succeeds, he saves.

### 4.4 Follow a view in a feed reader

Raj opens his @-mentions view, opens the view menu (**⋮ → Copy feed link**) and pastes the link into Outlook's RSS folder. He does the same for the #ward-7 › handover topic. Next month he moves teams and unsubscribes from #ward-7; Outlook keeps showing the folder without errors.

### 4.5 Move feeds between organizations

Halden is consolidating three faculty organizations into one. An administrator exports each organization's feeds (**Channel feeds → Export OPML**) and imports the file into the new organization, mapping each channel by name, without re-entering anything.

## 5. Functional requirements

### 5.1 Adding feeds

- **FR-1. Formats.** RSS 0.9x/2.0, Atom 1.0 and JSON Feed 1.0/1.1. Items are identified by `guid` / `id`, falling back to the item link.
- **FR-2. Fields.** Name (defaults to the feed title), address (`http` or `https`), channel, topic (default: feed title; may contain `{feed}` and `{author}`), polling interval (5, 15, 30 or 60 minutes; default 15), authentication (none, Basic, Header token).
- **FR-3. Preview.** **Preview** fetches the address immediately with the entered settings and shows the three newest items rendered as messages. When the response can't be parsed as a feed, the preview shows the HTTP status and the first 2,000 characters of the response body, so the person can see what the site returned instead (a login page, an error, a moved notice).
- **FR-4. Channel.** Any channel in the channel picker. If the channel is private, the Feed Bot (§6.1) is subscribed to it when the feed is saved.
- **FR-5. First fetch.** Only the three newest items are posted on save; older items are remembered and never posted.

### 5.2 Running feeds

- **FR-6. Polling.** Each feed is fetched on its interval, with `If-None-Match` / `If-Modified-Since` from the previous response. Redirects are followed (up to 5). On a permanent redirect (301/308), the stored address is updated to the new location.
- **FR-7. Message format.** One message per new item: bold linked title, author and date line, then the summary converted to Zulip Markdown and truncated at 1,000 characters. See Appendix B.
- **FR-8. Rate.** At most 10 messages per feed per fetch; the rest are summarised in one "and N more" message.
- **FR-9. Feed health.** After 3 consecutive failed fetches, the Feed Bot posts one notice in the feed's topic: the HTTP status (or connection error) and the first 500 characters of the response body, so that the channel can see what went wrong without asking an administrator to look at logs. After 7 days of failures the feed is paused and the notice is updated.
- **FR-10. People changes.** A feed keeps running when its creator is deactivated, changes role, or unsubscribes from the channel. The creator is still shown on the feed for reference.

### 5.3 Maintaining feeds

- **FR-11. Who can maintain a feed.** A feed can be edited, paused, resumed or deleted by its creator, by organization administrators, and by any user subscribed to the channel the feed posts into.
- **FR-12. What can be changed.** Name, address, channel, topic, interval, authentication, paused. The edit form and `PATCH /api/v1/channel_feeds/{feed_id}` accept the same fields as adding a feed.
- **FR-13. Continuity.** Editing a feed keeps its identity: its history of posted items, its settings and its creator stay with it, so changing the address or moving it to another channel never reposts items that were already posted.
- **FR-14. Channel feeds panel.** **Channel settings → Feeds** lists every feed posting into the channel with its name, address host, topic, last fetch status and creator.

### 5.4 Company-network feeds

- **FR-15.** Organization owners and administrators can mark a feed as **On our company network** (in the preview, in the edit form, or with `on_company_network` in the API). Company-network feeds are fetched from the Zulip server's own network, so they reach the hosts the server itself can reach (§6.2).
- **FR-16.** The mark is shown as a small building icon next to the feed in the feeds panel.

### 5.5 Feed links for any view

- **FR-17. Every view has a feed.** The view menu of every narrow — channel, topic, @-mentions, starred, DM conversation or group DM, search — has **Copy feed link**. It is offered only for views the user can currently open.
- **FR-18. Link format.** `https://<org>/feed/<narrow path>.atom?u=<user id>&sig=<signature>`, where `<narrow path>` is the same path as in the view's URL after `#narrow/` (for example `channel/42-ward-7/topic/handover`, `is/mentioned`, `dm/12-raj`), and `<signature>` is an HMAC-SHA256 of the user ID and narrow path with the user's feed-link secret (§7). `.json` instead of `.atom` returns JSON Feed 1.1.
- **FR-19. Links don't break.** Feed readers silently drop a feed the first time it errors, and users rarely notice until they've missed weeks of messages. Feed links therefore keep working through channel renames, topic moves and renames, archiving and unarchiving, and changes to the user's channel subscriptions, name, email and settings. A user's links stop working only when they click **Reset my feed links** (**Personal settings → Feeds**) or when their account is deactivated.
- **FR-20. Content.** The 50 newest messages in the view, newest first: rendered message HTML, sender name and avatar, timestamp, and a link to the message in Zulip. Message edits update the item; deleted messages are removed.
- **FR-21. Web-public channels.** For channels and topics that are web-public, **Copy feed link** offers a link without `u` and `sig` that anyone can use.

### 5.6 Export and import

- **FR-22. Export.** Owners and administrators can download the organization's feeds as an OPML 2.0 file. Each outline contains the feed's name, address, channel name, topic, interval and authentication, so that the file can be imported into another organization or server without re-entering anything.
- **FR-23. Import.** Owners and administrators can upload an OPML file (ours, or any feed reader's). Feeds are matched to channels by name; unmatched entries go to a channel chosen at import time.

## 6. System design

### 6.1 Components

| Component | New / reused | Notes |
|---|---|---|
| `ChannelFeed`, `ChannelFeedItem` models | New | §7 |
| `zerver/actions/channel_feeds.py` | New | create / edit / delete / mark company network; writes `RealmAuditLog` |
| `zerver/views/channel_feeds.py` | New | REST endpoints (§8) |
| `zerver/lib/feed_fetch.py` | New | fetch, parse (`feedparser`), dedupe, render items |
| `channel_feeds` queue worker | New | `zerver/worker/channel_feeds.py`; a `deliver_channel_feeds` management command run every minute by cron enqueues feeds that are due |
| **Feed Bot** (`feed-bot@zulip.com`) | New system bot | Added to `INTERNAL_BOTS` next to Notification Bot and Welcome Bot |
| `zerver/views/feed_links.py` | New | serves `/feed/…` (§6.3) |
| `NarrowBuilder` (`zerver/lib/narrow.py`) | Reused | builds the message query for a feed link |
| `OutgoingSession` (`zerver/lib/outgoing_http.py`) | Reused | outbound fetches |

Feed items are posted by the Feed Bot with `internal_send_stream_message`, the same path Notification Bot uses. Posts are not tied to any person's account, which is what keeps feeds flowing when people change roles or leave (G2, FR-10) and gives every feed in the organization one recognisable sender.

### 6.2 Fetching

The worker fetches each due feed with a 10-second timeout and a 2 MB response cap, parses it with `feedparser`, and posts new items.

- Feeds fetch through `OutgoingSession(role="channel_feed")`, i.e. through Smokescreen like outgoing webhooks and link previews.
- Smokescreen only connects to public internet addresses unless the operator lists exceptions, and asking operators to add each intranet host to `[http_proxy] allow_addresses` in `zulip.conf` was the main reason partners kept running `zulip_rss` on a machine inside their network (48 tickets). **Company-network feeds (FR-15) are fetched with a plain `requests` session** with the same timeout and size limits, so they reach the same hosts the Zulip server can.
- The session is chosen at fetch time from the feed's `on_company_network` field. The preview (FR-3) uses the same fetch function, so it behaves exactly like the scheduled fetch.
- Credentials are decrypted in the worker only, immediately before the request, and sent as `Authorization` (Basic) or the configured header.

### 6.3 Serving feed links

`/feed/<narrow path>.atom` and `.json` are served by Django without a session, since feed readers don't carry Zulip cookies.

1. If `u` and `sig` are present, look up the user, compute the HMAC of `u` and the narrow path with the user's `feed_link_secret`, and compare in constant time. A deactivated user or a mismatch is a 404.
2. If they are absent, the narrow must be web-public (`is_web_public_narrow`), otherwise 404.
3. Build the feed. A channel or topic feed is the channel's messages, the same for every reader, so its query is a plain filter on the channel's recipient (and topic). Personal views — @-mentions, starred, DMs, searches — are built with `NarrowBuilder` for that user. Web-public links are built as a spectator. Take the 50 newest messages and render Atom or JSON Feed.

**Caching (G6).** Feed readers poll aggressively (Outlook every 5 minutes by default, many readers every minute). Rendered feeds are cached in memcached for 5 minutes, keyed on the narrow path and format, so a busy channel feed with hundreds of readers is rendered once per five minutes however many people follow it. The cached entry stores the body and its ETag; readers that send `If-None-Match` get a 304.

## 7. Data model

**`ChannelFeed`**

| Field | Type | Notes |
|---|---|---|
| `realm` | FK Realm | |
| `name` | text | |
| `url` | text | as entered; updated on permanent redirect |
| `channel` | FK Stream | |
| `topic_template` | text | |
| `interval_minutes` | smallint | 5 / 15 / 30 / 60 |
| `auth_type` | smallint | none / basic / header |
| `auth_username`, `auth_header_name` | text | |
| `auth_secret` | bytes | encrypted with `CHANNEL_FEED_CREDENTIALS_KEY` (Fernet) |
| `on_company_network` | bool | default false |
| `creator` | FK UserProfile | kept for display |
| `paused` | bool | |
| `etag`, `last_modified`, `last_fetched_at`, `last_status`, `failure_count` | | |
| `date_created` | datetime | |

**`ChannelFeedItem`**: `feed` (FK), `item_key_hash` (SHA-256 of guid/id/link), `message_id` (nullable), `date_seen`. Unique on (`feed`, `item_key_hash`).

**`UserProfile.feed_link_secret`**: 32 random bytes from `secrets.token_bytes`; regenerated by **Reset my feed links**.

**Realm setting** `can_add_feeds_group` (group setting, default *role:members*, `allow_everyone_group=False`).

## 8. API

All under `/api/v1` (and `/json` for the web app), documented in `zerver/openapi/zulip.yaml` with a feature level.

| Method | Path | Who |
|---|---|---|
| `GET` | `/channel_feeds` (optional `channel_id`) | any member; lists feeds in channels the user can access |
| `POST` | `/channel_feeds` | `can_add_feeds_group` |
| `POST` | `/channel_feeds/preview` | `can_add_feeds_group` |
| `PATCH` | `/channel_feeds/{feed_id}` | per FR-11 |
| `DELETE` | `/channel_feeds/{feed_id}` | per FR-11 |
| `GET` | `/channel_feeds/export` | owners, administrators |
| `POST` | `/channel_feeds/import` | owners, administrators |
| `POST` | `/users/me/feed_links/reset` | the user |

`POST` and `PATCH` take `name`, `url`, `channel_id`, `topic`, `interval_minutes`, `auth_type`, `auth_username`, `auth_header_name`, `auth_secret`, `paused` and (administrators) `on_company_network`. Responses never include `auth_secret`. Events: `channel_feed` add / update / remove, sent to users who can access the feed's channel.

## 9. Rollout and configuration

- **Server settings (instance operator):** `CHANNEL_FEEDS_ENABLED` (default `True`), `CHANNEL_FEED_CREDENTIALS_KEY` (generated by the installer into `zulip-secrets.conf`; feeds with authentication can't be added without it).
- **Organization settings (owners / administrators):** **Who can add feeds** (`can_add_feeds_group`). Company-network marking is per feed (FR-15).
- **Plans:** Zulip Cloud Standard and Plus; all self-hosted plans.
- **Migration helper:** the help center's RSS integration page links to a one-click "Replace this bot with a channel feed" for organizations with an active `zulip_rss` bot.
- **Phasing:** feeds in (§5.1–5.4) and feed links (§5.5) ship together in beta; OPML (§5.6) at GA.

## 10. Metrics and logging

- `RealmAuditLog` entries: `CHANNEL_FEED_CREATED`, `CHANNEL_FEED_UPDATED` (changed field names), `CHANNEL_FEED_DELETED`, `CHANNEL_FEED_COMPANY_NETWORK_CHANGED`, `USER_FEED_LINKS_RESET`.
- Analytics: feeds per realm, items posted per day, fetch failures by cause, feed-link requests per day and cache hit rate.
- Success metrics at GA + 90 days: 25% of Standard/Plus organizations with at least one active feed; `zulip_rss` tickets down 70%; feed-link cache hit rate above 90%.

## 11. Open questions

1. Should the topic template support `{category}` for feeds that tag items (Confluence spaces)? Leaning yes for GA.
2. Do we add a "digest" mode (one message per hour listing items) for very busy feeds, or is FR-8 enough?
3. Should JSON Feed links include message reactions? Ostara asked; low priority.
4. Mobile: is **Copy feed link** worth adding to the mobile view menu, given most readers are on desktop?

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Northwind Robotics | Self-hosted, 900 users, manufacturing | Jenkins / Confluence / Gerrit feeds from the intranet; on-call can fix feeds | Mikkel Sørensen, Platform Engineering |
| Halden University IT | Zulip Cloud Plus, 6,400 users | IT news blog into #announcements; consolidating faculty organizations | Dr. Aoife Brennan, Service Communications |
| Copperleaf Health | Self-hosted, 2,100 users, healthcare | @-mentions and handover topics in Outlook | Raj Patel, Clinical Systems Lead |
| Ostara Foundation | Zulip Cloud Standard (sponsored), web-public | Real feeds for web-public channels | Jo Lindgren, Community Manager |

## Appendix B — Item message format

```
**[Jenkins: nightly-build #4412 failed](http://jenkins.corp.northwind.local/job/nightly-build/4412/)**
*Jenkins · 2027-02-14 03:12 UTC*

Build failed in stage "integration-tests" (3 failures). Changes: …
```
</prd>
