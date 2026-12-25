# Contract: Appeal-mode allowlist (deny by default)

When `session[:appeal_mode]` is active and the user is still eligible, the server permits only:

| Area | Routes |
|---|---|
| My appeals | `GET /my/appeals(.json)`, `GET /my/appeals/:reference(.json)`, case file |
| Case posting | `POST /my/appeals/:reference/posts`, `POST /my/appeals/uploads`, draft read/write for case composer keys only |
| Notifications | appeal-related notification read/list and mark-read |
| Session | `DELETE /session/:username` (sign out), `GET /session/current`-style preload, static assets, `/message-bus` limited to own channels, `GET /srv/status`, locale/translations bundles, theme/stylesheets |

Everything else: HTML ⇒ 302 to `/my/appeals`; XHR/JSON/API ⇒ 403 `{error, reason: "appeal_mode"}`. Enforced in a controller concern included first in `ApplicationController`; routes not on the list (including future ones) are refused. Mode ends per request when suspension is over, no appealable decision/open case remains, or the session is destroyed; it never lengthens session life.
