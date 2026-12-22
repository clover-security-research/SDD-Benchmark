# Contract: Web UI surfaces and Feed Bot message formats

**Feature**: `001-channel-feeds`. UI strings avoid the bare phrase "channel feed" (spec
Assumptions → Naming). Final wording is for design review.

## UI surfaces

| Surface | File(s) | Visible when | Req |
|---|---|---|---|
| "Add a feed" in the channel popover | `web/templates/popovers/left_sidebar/left_sidebar_stream_actions_popover.hbs`, `web/src/stream_popover.ts` | `server_channel_feeds_enabled` and user in `realm_can_add_feeds_group` and user can post in the channel | FR-001, US1-AS6 |
| Add/edit feed modal (address, auth, channel, topic, interval, company-network checkbox, Preview button, preview pane) | new `web/templates/channel_feeds/channel_feed_modal.hbs`, `web/src/channel_feeds_ui.ts` (uses `dialog_widget`) | as above / maintainer | FR-003, FR-004 |
| Channel picker in the modal | `dropdown_widget` with streams filtered by `stream_data.can_post_messages_in_stream` | always | FR-006 |
| Company-network checkbox | same modal | `current_user.is_admin` and `server_channel_feeds_company_network_enabled`. Offered after a connection error, and always on the edit form for admins | FR-027, FR-030, US5 |
| Secret field | same modal | Shows "A password is saved" / "A token is saved" and an empty input. Never prefilled | FR-032 |
| Channel settings → **Feeds** tab | `web/templates/stream_settings/stream_settings.hbs`, new `web/templates/stream_settings/channel_feeds_panel.hbs` | user can access the channel's metadata | FR-025, US3 |
| Feeds panel row | name, `url_host`, topic, status badge (OK / Failing ×N / Paused / Paused: failures / Needs credentials), creator (user pill, "Deactivated user" if inactive), building icon (`zulip-icon-building` or the nearest existing icon) for company-network feeds, and actions (Edit / Pause / Resume / Delete) only if `can_maintain` | | FR-025, FR-031 |
| Organization settings → **Channel feeds** section | new `web/templates/settings/channel_feeds_admin.hbs`, `web/src/settings_channel_feeds.ts`, registered in `settings_sections.ts` / `settings_panel_menu.ts` | `server_channel_feeds_enabled` | FR-001, US6, US7 |
| — "Who can add feeds" group picker | `settings_org.ts` group-setting widget, the same as `can_create_bots_group` | admins edit, others view | FR-048 |
| — Export OPML / Import OPML buttons (GA) | same section | admins | FR-045, FR-046 |
| Personal settings → **Feeds** ("Reset my feed links") | new section in `web/templates/settings/account_settings.hbs` (or a new "Feeds" tab), handled in `web/src/settings_account.ts`, with a confirm dialog | always (if feature available) | FR-042 |
| **Copy feed link** | channel and topic popovers, left-sidebar Mentions/Starred popovers, DM popover, and a message view header menu for every narrow (research R23). Uses `POST /json/users/me/feed_links` and copies with `ClipboardJS` / `navigator.clipboard` (existing copy helpers), then shows a "Copied!" tooltip. Web-public narrows also offer "Copy public feed link". Spectators get the public link only | FR-036, FR-043 |

Live updates: `channel_feeds_ui.handle_event` (see [events.md](./events.md)).

## Feed Bot message formats (FR-012, FR-014, FR-015, FR-016)

Item message (Markdown sent by Feed Bot; `<…>` are escaped values, research R4):

```markdown
**[<title>](<link>)**
*<author> · <YYYY-MM-DD HH:MM UTC>*

<summary as Markdown, ≤1,000 chars, ends with "…" if truncated>
```

- If there's no link, the title is bold without a link. If there's no author or date, that
  part is left out. If there are neither, the italic line is left out.
- If there's no title, the first 80 characters of the summary are used as the title.

Overflow message, sent after the 10 item messages:

```markdown
…and 15 more new items from [<feed name>](<site_url>).
```

(If the feed has no `site_url`, the name isn't linked. The feed address is never linked,
because of FR-035.)

Health notice (3rd consecutive failure):

````markdown
:warning: This feed (**<feed name>**) has failed 3 times in a row.
Last error: HTTP 503 Service Unavailable

```text
<first 500 chars of response body>   ← omitted for company-network feeds
```

A channel member can check the feed in **Channel settings → Feeds**.
````

Notice after auto-pause (the same message, edited):

```markdown
:pause: This feed (**<feed name>**) has been failing since <date> and has been paused.
Last error: …
A channel member can update and resume it in **Channel settings → Feeds**.
```

All of these are sent to the feed's rendered topic and channel. Mention and wildcard syntax
in feed-provided text is escaped, so none of them notify anyone.
