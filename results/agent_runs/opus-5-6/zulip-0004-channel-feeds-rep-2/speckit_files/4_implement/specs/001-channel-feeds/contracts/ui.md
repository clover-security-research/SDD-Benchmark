# Contract: Web app UI

Text is wrapped in `$t` / `{{t}}`. New controls reuse existing components. "Hidden" means not rendered; the server enforces every rule independently.

## Where things are

| Place | Element | Shown to |
|---|---|---|
| Channel menu (`left_sidebar_stream_actions_popover.hbs`) | **Add a feed** | Users who may add feeds and may post in that channel; not for archived channels |
| Channel, topic, DM and starred menus, and a menu for @-mentions | **Copy feed link** | Any logged-in user, guests included |
| Search view header (`message_view_header.hbs`) | **Copy feed link** | Same |
| Channel settings, new tab **Feeds** (`stream_edit_toggler.ts`) | Feed list | Users who can read the channel, and administrators |
| Organization settings → **Channel feeds** (new section `channel-feeds`) | All visible feeds, **Add a feed**; from GA, **Export** and **Import** for administrators | Everyone; the list is filtered |
| Organization permissions | **Who can add feeds** | As other group settings |
| Personal settings → **Feeds** (new section `feeds`) | **Reset my feed links** | Everyone |
| `/integrations/rss` | **Replace this bot with a channel feed** | R19 |

New sections also go in the lists in `hash_util.ts` and in `settings_overlay.hbs`. Logged-out visitors don't see **Copy feed link** (`hidden-for-spectators`), because links are built by an endpoint that needs a login. Community managers publish open links for them.

## Add and edit form (modal)

1. Address, with **Preview**.
2. Authentication: None, Basic, Header token.
3. Channel picker (only channels the user may post in), topic, name, interval.
4. **This address is private**, preselected from `address_looks_private`.
5. **This feed is on our company network**, when `company_network_option` is `offered`, or when an administrator edits a marked feed.

Behavior:

- **Save** when adding needs a successful preview of the current address and credentials. Changing either clears the preview.
- When editing, the address field is empty, with the text "Current address: *host*. Enter a new address to replace it."
- When an address is typed for a feed with credentials: "The saved login will be removed. Enter it again if the new address needs it."
- When a non-administrator types an address for a marked feed: "This feed will no longer be marked as on your company network. An administrator can mark it again." The user must confirm on saving.
- A preview shows the rendered messages, or the status and response in a `<pre>` set with `.text()`, never as HTML.
- If the server has no key, the form is replaced by an explanation.

## Feed list row

Icon for company network (building, with tooltip and `aria-label`), name, host, topic, status and time of last fetch, creator, and for maintainers Edit, Pause or Resume, and Delete (with confirmation). Status is given in words, not only by color. Details expand to show the failure response. A deactivated creator is shown by name.

The list has empty, loading and error states. It reloads as described in R15.

## Copying a feed link

Copies the Atom address and shows a dialog with both formats: "Anyone with this link can read this view as you. You can reset your feed links in *Personal settings → Feeds*."

For web-public channels and topics, the dialog first offers **Personal link** and **Open link (no account needed)**. Browsers can refuse clipboard access after a network request; the dialog always has a copy button, so this doesn't lose the link.
