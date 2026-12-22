# Contract: User interface

**Feature**: `001-community-links` | **Plan**: [../plan.md](../plan.md) | **API**: [admin-api.md](./admin-api.md)

Built from ui-kit primitives (`d-*`), FormKit for every form, BEM classes prefixed `community-links-`, admin pages per `.skills/discourse-admin-ui` (DPageHeader + breadcrumbs, DPageSubheader, `AdminConfigAreaCard`, `d-table`, empty states). All strings live in `config/locales/client.en.yml` / `server.en.yml`, sentence case, placeholders instead of concatenation (FR-042). Partner-supplied text (titles, names, usernames) is always rendered escaped (`{{}}`).

## Admin (site admins only)

Route base: `adminPlugins.show.discourse-community-links` (plugin config nav: "Links", "Settings").

| Screen | Content | Key interactions |
|---|---|---|
| Links list | `d-table`: partner (logo, title), address, status badge (`Pending` / `Active` / `Removed`), bridges, "Last received", "Last sent"; empty state with "Invite a community" and "Accept a link code" buttons. Banner prompting to enable category group moderation if disabled (FR-039). | Invite, Accept |
| Invite (modal/FormKit) | Fields: "Community address", "Display name", "Short handle" (help: used in usernames like `maya.nwc`), "This community is on a private network" (only when allowed). | Submit → shows code once in a copyable read-only field with warning "This code is shown only once and expires in 7 days." |
| Accept (modal/FormKit) | Step 1: "Link code". Step 2 preview: partner logo (no-referrer), title, address; "Short handle"; private-host checkbox if code address is not HTTPS-public. | "Link communities" confirm; errors shown inline (expired, used, altered, address mismatch, limit reached naming the limit) |
| Link detail | Header with status; cards: "Bridges" (category, partner category, direction, status), "Settings" (toggle "Let category moderators manage bridges", private host approvals list), "Partner moderator suggestions", danger zone ("Rotate secret", "Remove link" with confirm dialog explaining immediate effect). | |
| Activity | Daily in/out bar or table (counts, failures), median latency in/out, last success, recent failures table (event, direction, attempts, last error), upload/content warnings. | Range selector 7/14/30 days |

## Category settings (bridge managers)

Outlet `category-custom-settings` → section "Community links" (only if user `can_manage_category_bridges?` for any link, or is admin):

- Toggle "Allow partners to propose bridges to this category" (`community_links_offerable`).
- Existing bridges list: partner, partner category, direction, status; actions Pause/Resume/Remove (confirm dialogs).
- Incoming proposals: "<partner> wants to bridge <partner category> with this category (<direction>)" → Accept / Decline.
- "Bridge with a partner" FormKit: link select → partner category select (loaded from offered categories) → direction radio ("Two-way", "Receive only", "Send only").
- Warning when another bridge covers an ancestor category.

## Topic & post

- **Via badge** (FR-029): post-meta transformer/outlet renders `community-links-via-badge` "via {partner}" next to the username when `post.community_link_via`.
- **Shared-until notice** (FR-038): `topic-above-posts`-style outlet renders `community-links-notice` "This conversation was shared with {partner} until {date}." when `topic.community_link_notice` (also for `left` state: "This conversation is no longer shared with {partner}.").
- **Flags**: no new UI; review queue shows standard flagged-post items; history entry "Resolved on {site} by {username}".

## User

- **User card / profile** (FR-027): for shadow accounts, "Member of {partner}" with link to `profile_url` (opens in new tab, `rel="noopener noreferrer nofollow"`); no message/follow buttons for shadows.
- **Notification** "{partner}: is {username} you? Confirm to have your posts there shown under your account." → links to preferences page.
- **Preferences › Community links**: list of proposed/confirmed matches with "This is me" / "Not me" / "Undo"; "Find my posts on {partner}" (start match) per active link.

## Tests (QUnit)

Component tests for invite/accept forms (code shown once, error rendering), via badge, notice, category section visibility by permission; acceptance test for admin links list with pretender fixtures. System specs (RSpec + page objects) cover the end-to-end admin and category flows (see [../quickstart.md](../quickstart.md)).
