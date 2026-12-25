# Contract: Appeal mode

Rules for a suspended member's session. Background: [research R10](../research.md#r10-appeal-mode-for-suspended-members).

## When it applies

`Dsa::AppealMode.active_for?(user)` is true when **all** of these hold, evaluated on every request:

- `moderation_appeals_enabled` and `dsa_reporting_enabled` are on
- the user is suspended and active, and is not a bot, staged or an anonymous-mode account
- the user is the affected member of at least one case that has an undecided appeal, or no appeal and an unexpired deadline

The credential must be a browser session cookie. API keys, user API keys, shared sessions and impersonation never enter appeal mode.

## What the rest of the application sees

| | Value |
|---|---|
| `current_user` | `nil` |
| `guardian` | Signed-out visitor |
| `current_user_provider.appeal_user` | The member. Only appeals controllers may read it |
| MessageBus | 403 |

A custom auth provider that lacks `appeal_user` never enters appeal mode.

## Allowed actions

Everything else is refused. The list lives in `Dsa::AppealMode::ALLOWED_ACTIONS` and contains exact `controller#action` names. Plugins cannot extend it.

| Purpose | Actions |
|---|---|
| Cases | All party endpoints in [http-api.md](./http-api.md), except access requests by accountless parties |
| Session | `session#csrf`, `session#destroy` |
| Page assets | Stylesheets, theme JavaScript, SVG sprite, locale bundles, highlight.js, manifest, favicon, service worker, and avatars and letter avatars |

Refusals: JSON, XHR and non-GET requests get 403 with `error_type: "appeal_mode"`. Page loads redirect to `/appeals/mine`.

## Session life cycle

| Event | Result |
|---|---|
| Member is suspended while signed in | All sessions end, as today |
| Sign-in while suspended, mode applies | Session created. Response has `appeal_mode: true` and `redirect_url: "/appeals/mine"` |
| Sign-in while suspended, mode does not apply | Usual suspended message |
| Suspension ends | Next request is a normal session on the same cookie |
| Nothing left to appeal | Next request is signed out and the cookie deleted |
| Appeals switched off | Same as above |

Sign-in must not consume or answer a pending login to another site (`sso_payload`), replay anonymous actions, promote a developer to admin or bootstrap a first admin.

## Supported sign-in methods

Password, email link, email code, passkey, social login and DiscourseConnect. Second factor, blocked IP address, admin IP allowlist, approval and activation checks run unchanged, before the session is created.

## Required test

A request spec enumerates every route of the application and loaded plugins. For each controller action outside the allowlist it sends a request with an appeal-mode cookie and expects a 403 or a redirect to `/appeals/mine`. It repeats the check for a suspended admin.

## Clarified during implementation

- Appeal mode also lasts while a decided outcome is waiting to be applied, so that the member can follow it.
- The page reloads on `error_type: "appeal_mode"` only when it was loaded outside appeal mode. Inside appeal mode, a refused route leads to My appeals.
- The `webhooks` and `forums` controllers are exempt from the route check. They answer machines and never look at a browser session.
