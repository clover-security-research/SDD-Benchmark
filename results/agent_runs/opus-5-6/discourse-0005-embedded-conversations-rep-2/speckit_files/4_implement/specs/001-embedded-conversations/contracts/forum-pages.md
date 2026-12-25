# Contract: Forum Pages

Top-level forum pages, opened in a new tab. They refuse to be framed and use the `no_ember` layout. All return 404 while the feature is off.

## Confirm a link

### `GET /embed/link/:token`

Never changes anything.

| Visitor | Page |
|---|---|
| Signed in as the account's owner | Names the host, shows the account, lists what it allows, **Confirm** and **Cancel** |
| Not signed in | **Log in**, or **Email me a link**. Does not show the username |
| Signed in as someone else | Says the link is for another account, without naming it |
| Arrived from the emailed link | As for the owner. An account with a second factor is asked to log in instead |
| Token used, expired or unknown | One generic message |

The page states that the host will be able to:

1. let this person comment under its articles as this account;
2. match this account to its own reader record;
3. sign this account in to the forum when the person opens the full discussion.

The emailed token differs from the page token, so the page's address alone is not proof of owning the email.

### `POST /embed/link/:token/email`

Sends the link to the account's primary email. Limits: 3 per address in 24 hours across all hosts, and the host's hourly limit. The response is the same whether or not an email was sent.

### `POST /embed/link/:token`

CSRF token required. Needs the owner's login or the emailed token. Checks again that the host exists, the link still names this account and the account is not staff. It consumes the token and sets the link to `confirmed`. With the emailed token it also confirms the account's email.

Afterwards, the page returns to the article's topic. It signs the person in only when the email was requested from **Open full discussion** by an account created from the embed, and then under the same sign-in rules as `POST /embed/continue`.

## Open full discussion

1. On click, the iframe opens a blank tab and requests a code from `POST /embed/reader/hand-off`.
2. It submits a form with `code` to `POST /embed/continue` in that tab.
3. If anything fails, the tab goes to the topic's normal address without signing in.

A visitor's button is a normal link to the topic.

### `POST /embed/continue`

The `Origin` header must equal the forum's origin; otherwise 403. The code is consumed first, whatever happens next. The destination is always the topic stored with the code.

| Situation | Result |
|---|---|
| Code used, expired or unknown | Generic page with a link to the forum. Nobody is signed in |
| Already signed in as this account | 303 to the topic |
| Signed in as another account | Page naming both accounts, with **Switch** and **Stay**. Switching posts a new single-use code with a CSRF token |
| Link confirmed, nothing else required | Signed in, 303 to the topic |
| Second factor enabled | The forum's existing second-factor page, then the topic |
| Suspended, awaiting approval, or blocked address | The forum's normal message; not signed in |
| Account created from the embed, email unconfirmed | Offers one confirmation email. Its link confirms the email and the link, signs in and opens the topic |
| Account became staff | Not signed in; pointer to the normal login |

## Linked sites in preferences

On the member's **Apps** preferences page. Only the member can use these; admins cannot.

- `GET /embed/links.json` → `{ "links": [{ "id": 7, "host": "news.example.com", "confirmed_at": "…", "last_signed_in_at": "…" }] }`
- `DELETE /embed/links/:id.json` → 204. The host can no longer act as the account; open embeds lose access on their next request.
