# Contract: Appeal Mode

## Server state

| Request | `current_user` | `appellant` |
|---|---|---|
| Cookie session, not suspended | User | nil |
| Cookie session, suspended and entitled | **nil** | User |
| Cookie session, suspended and not entitled | nil, cookie removed | nil |
| API key, user API key or shared session key, suspended | Refused as today | nil |
| Impersonating a suspended user | nil | nil |
| Appeals switched off | As today | nil |

**Entitled** means appeals are enabled and the member has an undecided filed appeal, or an appealable, unfiled decision whose deadline has not passed. It is evaluated on every request.

## Refusal rule

While `appellant` is present, a filter that runs before all others refuses every action not declared with `allow_in_appeal_mode`:

- HTML `GET`: 302 to `/appeals`
- Anything else: 403 `{"error_type":"appeal_mode"}`

| Allowed | Reason |
|---|---|
| `Appeals::*` party endpoints, for the member's own cases | The appeal |
| `appeals#index`, `appeals#show` | Pages |
| `session#csrf`, `session#destroy` | Forms, sign out |
| Stylesheets, theme scripts, locale bundles, icon sprites, highlight.js, manifest, service worker, error pages | Page rendering, no forum content |

Not allowed includes: the public register (FR-054 has no exception for it), posts, topics, search, users, notifications, drafts, uploads, oneboxes, presence, user avatars, API keys, MCP authorisation, DiscourseConnect provider, OAuth connection, and all plugin routes. The MessageBus endpoint returns 403 before channel processing.

`allow_in_appeal_mode` takes explicit action names; there is no "all actions" form. A spec walks the whole route table, including plugins, as an appellant and compares the result with the table above, so a new allowed route fails until reviewed.

## Page data

The HTML page for an appellant has no `currentUser`, categories, tags, banner, custom HTML or tracking state. It has `appealMode: {username, unread_notifications}`. The app renders the appeals layout without header, sidebar, composer or plugin outlets, and sends any other route to `/appeals`. This is convenience only; the refusal rule is the control.

## Sign-in results

| Method | Entitled | Not entitled |
|---|---|---|
| Password, passkey, email code | `{appeal_mode: true, redirect_url: "/appeals"}` after password, approval, IP and two-factor checks | Today's suspension message |
| Email link | Same | Same |
| OAuth and other external sign-in | `authentication_data` with `destination_url: "/appeals"` | Today's `suspended` result |
| DiscourseConnect | Redirect to `/appeals`, ignoring the return path | Today's error page |
| Password reset, account activation, invites | Appeal mode if the flow would normally sign in | Not signed in |
| One-time password from an API key | Refused | Refused |

A pending DiscourseConnect provider request is dropped. No `user_logged_in` event, anonymous action replay or fresh-login mark occurs.

## End of appeal mode

| Event | Next request |
|---|---|
| Suspension ends or is overturned | Same cookie becomes a normal session |
| Last appeal decided and nothing appealable left | Cookie removed; suspension message on sign-in |
| Appeals switched off | Same |
| Sign out | Token destroyed |
