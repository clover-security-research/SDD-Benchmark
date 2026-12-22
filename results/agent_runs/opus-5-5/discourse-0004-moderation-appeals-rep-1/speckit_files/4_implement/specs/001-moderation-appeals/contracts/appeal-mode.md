# Contract: Appeal mode (suspended members)

## Eligibility

`Dsa::AppealEligibility.eligible?(user)` is true when **all** of these hold:

- `Dsa::Appeals.enabled?` (reporting and appeals both on)
- `user.suspended?`
- one of:
  - an `EXISTS` statement with `affected_user_id = user.id`, `decision_type <> no_action`, `case_reference IS NOT NULL` and `appealable_until > now()`, or
  - an `EXISTS` case where the user is a non-removed party (or the affected member) with `status IN (not_appealed, open, under_review)`.

"Decided" cases do not keep a member in appeal mode once the window has also passed (FR-033). Decided case pages remain readable for non-suspended members.

## Sign-in (FR-030)

| Path | Change |
|---|---|
| `SessionController#login_error_check` (password, passkey, email login, login codes, SSO) | When the user is suspended and eligible, skip `failed_to_login`. `log_on_user` proceeds. The JSON response includes `appeal_mode: true` and the client navigates to `/my-appeals`. |
| `Users::OmniauthCallbacksController#pre_activation_blocked_message` | Return nil for suspended and eligible users. |
| Not eligible | Unchanged: `{ error: user.suspended_message, reason: "suspended" }` (US3-AS2). |

## Per-request (FR-033)

`Auth::DefaultCurrentUserProvider#current_user`, safeguard at line 262:

```text
suspended && !active?        -> nil (unchanged)
suspended && eligible        -> current_user, env["discourse.appeal_mode"] = true
suspended && !eligible       -> nil (signed out in effect; the client sees anonymous)
not suspended                -> unchanged (appeal mode ends automatically)
```

API key and User API key requests for suspended users stay refused. `MessageBus.user_id_lookup` and `group_ids_lookup` return nil or empty in appeal mode.

`current_user.appeal_mode?` is exposed for the request (instance flag set by the provider). `CurrentUserSerializer#appeal_mode` (boolean) is included only when true.

## Server allowlist (FR-031)

`ApplicationController#enforce_appeal_mode` (`before_action`, ordered right after `ensure_current_user` resolution and before all other filters that act on data) checks the list below. In appeal mode, any request not on it gets:

- XHR/JSON: `403 { "errors": [I18n.t("dsa_appeals.appeal_mode_forbidden")], "error_type": "appeal_mode" }`
- HTML GET: `302` to `/my-appeals`

| Controller#action | Extra constraint |
|---|---|
| `dsa_appeals#mine`, `#show`, `#appeal`, `#replies`, `#case_file`, `#index`, `#join` | Case must resolve for this user (normal access rules) |
| `dsa_appeals_register#index` | none (public page) |
| `uploads#create` | `type == "dsa_appeal_case"` and `dsa_appeal_reference` is a case of the user |
| `uploads#show_secure`, `uploads#show` | Upload's access-control post belongs to one of the user's case threads (guardian check) |
| `draft#show`, `#create`, `#destroy` | `draft_key` matches `dsa-appeal-case-<id>` for a case of the user |
| `notifications#index`, `#mark_read`, `#totals` | Index is filtered server-side to `dsa_appeal_update` notifications in appeal mode |
| `session#destroy`, `session#current`, `session#csrf` | none |
| `static#show` | Only for the `tos` and `privacy` pages (legal pages stay readable) |
| `extra_locales#show`, `stylesheets#*`, `theme_javascripts#*`, `svg_sprite#*`, `highlight_js#*`, `bootstrap#*`, `site#site`, `site#basic_info` | Boot and asset endpoints only, returning no user content |
| `user_avatars#show` | Own avatar only |

Explicitly **denied**, among everything else not listed: `presence#*`, `users#*` (profile and preferences), `posts#*`, `topics#*`, `list#*`, `search#*`, `user_api_keys#*`, `chat` endpoints, `about#index`.

The allowlist lives in `Dsa::AppealMode::ALLOWED_ACTIONS` with per-entry constraint lambdas. A request spec iterates every route in `Rails.application.routes` and asserts denial for every entry not in the list (SC-006).

## Client (FR-032)

- `currentUser.appeal_mode` → the `appeal-mode` service `active`.
- The application route `beforeModel` and `router.on("routeWillChange")` abort any transition whose target is not in `["my-appeals", "appeals.index", "appeals.case", "appeals-register", "logout"]` and redirect to `my-appeals`.
- The application template hides `SiteHeader`, `Sidebar` and `Footer` when appeal mode is active, and renders `<DsaAppeals::Layout>`, which has the site logo, an "Appeal mode" banner explaining the restriction, and Sign out.
- When an XHR gets a `403` with `error_type: "appeal_mode"`, the app transitions to `my-appeals`.
- Ending: on the next request after unsuspension the server returns the normal current user, and the client reloads once it sees `appeal_mode` missing (checked on route transition with `session/current`). If the server returns anonymous, the client shows the login page with the existing "suspended" message.
