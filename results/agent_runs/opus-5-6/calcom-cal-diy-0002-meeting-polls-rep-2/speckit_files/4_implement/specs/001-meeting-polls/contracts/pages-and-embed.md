# Contract: pages and embed

## Routes

| Route | Access | Purpose |
|---|---|---|
| `/poll/[uid]` | Anyone with the link | Participant page, and the panel for managers |
| `/poll/[uid]/embed` | Anyone with the link | Participant functions only |
| `/bookings/polls` | Signed-in | Own polls |
| `/polls/new` | Signed-in | Editor. Optional `?eventTypeId=` |
| `/polls/[uid]/edit` | Owner | Same editor. Co-organizers edit from the panel on `/poll/[uid]` |
| `/settings/admin/polls` | Administrator | Settings and measures |

`/bookings/polls` is its own page and takes precedence over `/bookings/[status]`. `polls` is not added to `validStatuses`, because it is not a booking filter. Permission checks are in `page.tsx`.

## Headers

| Header | `/poll/[uid]` | `/poll/[uid]/embed` |
|---|---|---|
| `Cache-Control` | `private, no-store` | `private, no-store` |
| `X-Robots-Tag` | `noindex, nofollow` | `noindex, nofollow` |
| `Referrer-Policy` | `same-origin` | `same-origin` |
| `Content-Security-Policy` | `frame-ancestors 'self'` | Not set |

In `next.config.ts`, these entries go after the general `/:path*` entry, whose `Referrer-Policy` would otherwise win. `same-origin` sends nothing to other sites and keeps the `Origin` header that mutations need.

## Browser cookie

| | Full page | Embed |
|---|---|---|
| Name | `cal-poll-browser` | `cal-poll-browser-embed` |
| Attributes | `HttpOnly; Path=/; SameSite=Lax; Secure` over HTTPS | `HttpOnly; Path=/; SameSite=None; Secure; Partitioned` |
| Lifetime | 180 days | 180 days |

## Personal link

`<WEBAPP_URL>/poll/<uid>#k=<participantUid>.<mac>`

1. A script reads the fragment before any other client code runs and removes it with `history.replaceState`.
2. It calls `openPersonalLink`, then reloads the poll data.
3. An invalid link shows "This link no longer works" with the option to confirm an address.

## Embed element

```html
<cal-poll poll="POLL_UID"></cal-poll>
```

| Attribute | Required | Meaning |
|---|---|---|
| `poll` | Yes | Poll uid. Letters, digits, `-` and `_` only |
| `cal-origin` | No | Instance address, if it differs from the script's configuration |
| `theme` | No | `light`, `dark` or `auto` |

It uses the existing embed script and snippet. Changing `poll` reloads the frame. Management links open the full page in a new tab.

## Accessibility and layout

- Answers are native radio inputs in a labelled group per time. Colour is never the only sign of an answer, a conflict or a full time.
- Results of saves, claims and code entry are announced in a live region.
- The grid becomes a list of cards on small screens.
- The time zone name is always visible beside the times, with a switcher.
