# Contract: Switched Sessions and the Mobile App

## Endpoints

| Method and path | Who | Success |
|---|---|---|
| `POST /team-accounts/:id/session` | Manager in an ordinary browser session | 200 `{"redirect_to": "/"}` |
| `DELETE /team-accounts/session` | Any switched session, live or ended | 200 `{"redirect_to": "/"}` |

`POST` is refused with 403 for API keys, impersonated or anonymous sessions, sessions already switched, and anyone who is not an eligible manager. It rotates the login token, so the cookie metadata names the team account.

## Request resolution

```text
token or key ─▶ team_account_session_id?
  no  ─▶ owner is a team account? ── yes ─▶ refuse
         └ no ─▶ ordinary user
  yes ─▶ session live AND manager still eligible?
         ├ yes ─▶ team user (staff suppressed unless the manager is staff),
         │        Current.actor = manager
         └ no  ─▶ stamp ended_at, no user, "ended" state
```

| Request in the ended state | Response |
|---|---|
| Full page load (HTML `GET`) | Detach, render as the manager with a notice |
| XHR, API, MessageBus | 403 `{"error_type": "team_session_ended", "extras": {"reason": "role_lost"}}` (MessageBus sends no reason), cookie kept |
| `DELETE /team-accounts/session` | 200 |

A custom current-user provider that does not support team sessions must not offer switching: `TeamAccount.switching_supported?` checks for the provider method.

## Acting-user header

Logged-in XHRs send `Discourse-Acting-User-Id`. If it differs from the resolved user and either is a team account: 409 `{"error_type": "acting_user_changed"}`, with no side effects. A missing header is accepted.

## What ends a session

| Event | Mechanism |
|---|---|
| Switch back | Token detached |
| Ownership or membership lost; manager suspended, silenced or deactivated; team account suspended, silenced or reverted; feature off | Policy check on the next request |
| Manager signs out, signs out everywhere, resets their password; token expires | The token is the manager's own and is destroyed |
| The same events, for app connections | `revoke_credentials!`, admin log-out and suspension end the sessions and record the reason. Ending an app session revokes its key |

Group changes also publish to `/team-account-session/:id`, so open tabs react immediately, and delete the team's push subscriptions for that person. Push delivery re-checks the policy.

## Refused while switched

Password, email, second factor, passkey, linked account, session confirmation, one-click login links, DiscourseConnect provider login, MCP authorization, device-code authorization, general user API keys, account deletion or anonymisation, anonymous mode, impersonation, switching to another team.

## Mobile app

1. The manager switches in the app's web view.
2. The app requests `/user-api-key/new` with scopes from `notifications, session_info, push, one_time_password`. Any other scope is refused with 403. `auth_redirect` must be on the site's allowlist, or, without one, `push_url` must be. The site's rule for who may connect apps applies to the manager.
3. The key resolves to the team account and stops under the rules above. The manager's personal key for the same client is kept. Connecting again replaces the older connection to the same team account only.
4. Redeeming a one-time password (`GET`, then `POST /session/otp/:token`) opens a switched session for the manager, never a direct team login. It fails with the usual "invalid token" page if the role is gone or the session it was issued in has ended.
5. On 403 `team_session_ended`, the app removes the connection. This is also the answer for a key that was revoked or expired; `extras.reason` is `null` for an expired one. `DELETE /team-accounts/session` or `POST /user-api-key/revoke` disconnects it, whatever the scopes of the key.

The owner of the key is the manager, so the key only delivers the team's notifications, never the manager's own. A disconnected key cannot be restored with `undo-revoke`.

### Handover to the Mobile team

Not handed over yet: this needs a person. Points for the app to confirm:

- It keeps a personal and a team connection for the same site apart. The payload is the same for both, so the app reads the account from `/session/current.json` (`current_user.team_session` is present only for a team).
- It treats 403 `team_session_ended` as the end of that connection only.
- Where two-factor authentication is enforced for external logins too rarely to cover a manager (`enforce_second_factor` on, `enforce_second_factor_on_external_auth` off), a manager without a second factor can switch in the browser but not connect the app, because a key does not say how its owner signed in.

No contract change has been requested so far.

## Session list

The team account's session list (switched manager, or admin) shows browser and app sessions with `opened_by: {id, username}`. A manager can end any of them.
