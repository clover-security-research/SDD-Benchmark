# HTTP Contracts

All routes in `apps/files_sharing/appinfo/routes.php`. Base: `/index.php/apps/files_sharing`. OCS base: `/ocs/v2.php/apps/files_sharing/api/v1/access-requests`. Error bodies never reveal internal details (federated lookup failures, item existence for anonymous visitors).

## Pages (HTML)

| Method / path | Auth | Purpose |
|---|---|---|
| `GET /request/{fileid}` (`\d+`) | PublicPage; session optional | Card + form. Logged-in: local flow (path shown). Anonymous: public form (path hidden). States: card, pending, no longer exists, "Ask the folder administrator", disabled → 404 as today. Throttled |
| `GET /request/status/{token}` | requester token | Status page: state, level, decider display names, requester preview, withdraw button. Throttled |
| `GET /request/decide/{token}?action=approve\|approve_view\|decline&level=` | decider token | Confirmation screen only; **never** changes state. Names requester, item, effective (capped) level. Level parameter is advisory |
| `GET /request/verify/{token}` | verify token | Confirmation screen for email verification |

## Form / JSON endpoints

| Method / path | Auth | Body → Result |
|---|---|---|
| `POST /request/{fileid}` | PublicPage, anon limit 20/h/IP, brute-force protected | `{level, message?}` for session users; `{level, message?, name, email}` or `{level, message?, name, cloudId}` for visitors. 200 `{status:'pending'|'approved_auto', shareUrl?}`; 400 invalid/too long; 403 disabled type; 429 throttled; 409 cool-down |
| `POST /request/status/{token}/withdraw` | requester token | 200; 409 if not pending |
| `POST /request/decide/{token}` | decider token, `action`, `level` | Applies after confirmation. 200 result; 409 `{answeredBy}` if already decided; 422 `{reason}` if sharing policy blocks (request remains pending); 403 if decider lost Share permission or token invalid. Decider identity from token only |
| `POST /request/verify/{token}` | verify token | Marks email verified; may trigger rule approval; returns share link when auto-approved |
| `GET /request/{fileid}/preview` | session or PublicPage | 256 px thumbnail or icon; throttled |

## OCS (sidebar, authenticated)

| Method / path | Result |
|---|---|
| `GET /access-requests?fileId=` | Pending requests the user can decide on (requester info with unverified flag, level, message) |
| `POST /access-requests/{id}/approve` `{level}` | `level ≤ requested` and `≤ decider permissions` else 403 |
| `POST /access-requests/{id}/decline` `{note?}` | |
| `DELETE /access-requests/{id}` | Requester withdraws own request |
| `POST /access-requests/raise` `{shareId, level}` | US6: creates a request with `existing_share_id` |
| `GET/POST/DELETE /access-requests/rules` (`folderId`, `kind`, `value`) | List / add (creator must hold Share permission and be group member for group rules; disabled → 403) / remove (any decider) |

OCS status codes: 100/200 ok, 400 bad input, 403 forbidden, 404 unknown, 409 conflict, 429 throttled.

## Admin settings

Stored through the existing sharing admin settings form / `IAppConfig` lexicon keys listed in [data-model.md](../data-model.md); expiry validated to 1–90; lookup hosts validated as CIDR or hostname suffix.
