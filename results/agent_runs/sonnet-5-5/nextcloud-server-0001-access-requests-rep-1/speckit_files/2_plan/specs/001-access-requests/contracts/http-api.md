# HTTP Contracts

Base for OCS: `/ocs/v2.php/apps/files_sharing/api/v1/accessrequests`. Public pages are root routes (`root => ''`). All endpoints return 404 when the master switch is off.

## Authenticated (OCS, `#[NoAdminRequired]`, CSRF required)
| Method & path | Purpose | Notes |
|---|---|---|
| `GET /card/{fileId}` | Card data for a logged-in user | UserRateLimit; same payload for unknown vs. trashed |
| `POST /` `{fileId, level, message?}` | Create/replace request (FR-009); also upgrade when user already has a share (`upgrade: true`) | 400 invalid level / message >1000; 409 already has access; 403 group folder / external storage |
| `DELETE /{id}` | Withdraw own pending request | requester only |
| `GET /?fileId=` | Pending requests for deciders (sidebar) | requires Share permission |
| `POST /{id}/approve` `{level?}` | Approve; level ≤ requested and ≤ decider permissions | 409 with `decidedBy` if already answered; 400 on share-policy failure (request stays pending) |
| `POST /{id}/decline` `{note?}` | Decline | |
| `GET /rules?folderId=` / `POST /rules` `{folderId, kind, value}` / `DELETE /rules/{id}` | Folder rules | deciders only; 404 if rules disabled |

## Public (no login)
| Method & path | Purpose | Notes |
|---|---|---|
| `GET /accessrequest/{fileId}` | Public request page with card | thumbnail only if admin setting on; AnonRateLimit |
| `POST /accessrequest/{fileId}` `{name, contact, level, message?}` | Submit (email or Federated Cloud ID) | 20/h/IP + per item + per email; rejected when type disabled; local-account email ⇒ login hint |
| `GET /accessrequest/status/{statusToken}` | Status page | read + withdraw only |
| `POST /accessrequest/status/{statusToken}/withdraw` | Withdraw | |
| `GET /accessrequest/verify/{verifyToken}` + `POST` | Prove mailbox control | confirmation tap, then evaluate domain rules |
| `GET /accessrequest/decide/{deciderSecret}` | Landing page showing request and three buttons | **never changes state** |
| `POST /accessrequest/decide/{deciderSecret}` `{action: approve|approve_view|decline, note?}` | Apply decision | re-validates decider; shows "Already answered by {name}" when not pending |

Login page: initial state `requestAccessUrl` is set when the post-login target matches `/f/{id}`.
