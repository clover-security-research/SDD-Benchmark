# HTTP Endpoints

All state-changing endpoints are `@RequirePOST` (crumb or API token) unless noted. Item URLs are `<item>/promotion/…`.

| Endpoint | Method | Permission | Purpose |
|---|---|---|---|
| `<item>/promotion/export` | POST (`passphrase`) | Configure (secrets) / ExtendedRead (blanked) | stream `.jbundle`; response header lists omitted items |
| `<folder>/promotion/import` | POST multipart `bundle`,`passphrase`,`apply` | Create on folder (+Configure on updated) | stage preview; `apply=true` applies or creates request |
| `<folder>/promotion/staged/<id>` | GET / POST `apply` | staging owner only | view preview / apply |
| `<folder>/promotion/sources` , `…/configure`, `…/test` | GET/POST | Configure | manage and test source links |
| `<folder>/promotion/protect` | POST | Configure | set protected flag |
| `<folder>/promotion/pull` | POST `link`,`items[]` | Create on folder | pull then stage |
| `<folder>/promotion/browse?link=` | GET | Create on folder | source's in-scope tree |
| `<folder>/promotion/requests`, `…/<id>/approve`, `…/refresh` | GET/POST | requester or Configure | request lifecycle |
| `<item>/promotion/history` | GET | Read (details: ExtendedRead) | history |
| `/promotion-pull/` | POST (signed JSON) | none; signature + trusted controller | source side; returns encrypted, signed bundle. Rejects stale (>5 min), reused nonce, wrong source, out-of-scope items |
| `/promotion-pull/tree` | POST (signed) | signature | in-scope tree |
| `/promotion/receive` | cross-site POST `bundle`,`target` | authenticated user (login redirect when anonymous) | handoff: stage only, no item change; redirects to staged preview |
| `/manage/promotion/trusted` | GET/POST | Administer | accept/revoke targets with scope |
| `/manage/configure` section "Promotion" | POST | Administer | max size, retention, expiry, host allow-list |

Responses for apply: JSON `{"outcome":"APPLIED|REQUEST_CREATED","items":[{path,action}],"requestId":…}`. Errors: 400 invalid bundle/passphrase, 403 permission, 404, 409 conflict/type mismatch, 410 expired.
