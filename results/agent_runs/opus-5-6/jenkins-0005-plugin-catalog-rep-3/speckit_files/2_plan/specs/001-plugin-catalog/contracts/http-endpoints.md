# Contract: Pages and Actions

Base path `/plugin-catalog`. Every change is `POST` with a crumb; other methods get 405. Permission is checked on the server
by the page object and again in each action. The catalog's own state is checked under the lock.

**R** = Overall/Read, **S** = R and signed in, **I** = Plugins/Install, **A** = Overall/Administer (implies I),
**SR** = Overall/SystemRead.

## Pages

| Path | Allowed | Content |
|---|---|---|
| `/` | R | Entries, dependencies, policy, source, newer version outside policy |
| `/entry/<pluginId>/` | R | Entry and its install history. Requester and approvers only to those who may see the request |
| `/requests/` | S, SR | Own requests; all requests for I and SR |
| `/requests/new` | S | Request form |
| `/requests/<id>/` | Requester, I, SR | Full details; everyone else gets 404, as for a missing id |
| `/requests/<id>/export` | I, SR | CSV of approval history |
| `/sites/` | R | Order, name, address, owner, state. Never a token; I and A see whether one is set |
| `/queue/` | R | Waiting, running and finished actions, next window |
| `/queue/api/json` | R | See [queue-api.md](./queue-api.md) |
| Manage Jenkins → Security → Plugin catalog | A (SR read-only) | On/off, schedule, allowed internal hosts |

While the catalog is off, pages remain readable with a notice, and every action below returns 409. The sidebar link is hidden.

## Actions

| Path | Allowed | Main parameters | Notes |
|---|---|---|---|
| `/addEntry` | A | `pluginId`, `version`, `policy`, `source`, `notes` | |
| `/entry/<id>/configure`, `/entry/<id>/remove` | A | | Removal cancels waiting actions |
| `/entry/<id>/install` | I | `liftHoldFor?` | Installs or upgrades within policy; 409 with a link if an action is waiting. `liftHoldFor` must equal the held version |
| `/entry/<id>/rollback` | I | `version`, `now` | `now` runs only this rollback; 409 while a window is running or Jenkins is quieting down |
| `/queue/<id>/cancel` | A, or the I holder who queued it | | Only while queued |
| `/queue/applyNow` | A | | Starts a window |
| `/requests/create` | S | `pluginId`, `version?`, `source` or `link`, `pin`, `justification` | 429 over a limit |
| `/requests/<id>/edit` | Requester | As above, plus `revision` | Pending only; 409 if `revision` is old; empty `link` keeps the stored one |
| `/requests/<id>/choosePlugin` | Requester | `pluginId`, `revision` | For a linked update site |
| `/requests/<id>/retrieve` | I | `revision` | Starts the review download |
| `/requests/<id>/approve` | I, not the requester | `contentDigest` | 409 "review the current content" if it differs; 403 for the requester. Both audited |
| `/requests/<id>/reject` | I | `comment` | Comment required |
| `/sites/create` | I | `name`, `address`, `certificate`, `token?`, `tokenParameter?` | |
| `/sites/testConnection` | I | As above, `siteId?` | For an existing site: owner or A. Returns plugin count and signature result only |
| `/sites/<id>/configure`, `/sites/<id>/delete` | Owner with I, or A | | Changing origin requires the token again |
| `/sites/<id>/confirm` | I, not the editor; or A | `trustRevision` | One A, or two I |
| `/sites/<id>/moveUp`, `/sites/<id>/moveDown` | Private site: owner with I, or A. Admin site: A | | |
| `/sites/<id>/manageAsPrivate` | A | `certificate`, `token?` | Admin sites only |

An owner who no longer holds Plugins/Install is refused. SYSTEM and anonymous are never a requester or reviewer.

## Errors

Messages come from fixed, localised texts plus plugin id, version and redacted address. They never contain a raw
exception, response content (except the source-link excerpt), a token, or the name or address of a refused target.

## CSV export

`text/csv; charset=UTF-8`, sent as an attachment with `X-Content-Type-Options: nosniff`. Columns: `request`, `requester`,
`time`, `actor`, `event`, `plugin`, `version`, `source`, `sha256`, `contentDigest`, `superseded`, `oldValue`, `newValue`,
`comment`. All cells are quoted. A cell starting with `=`, `+`, `-`, `@`, tab or carriage return is prefixed with `'`.

## Permission

`Install` in group *Plugins*, owner class `jenkins.plugincatalog.PluginCatalog`; id `jenkins.plugincatalog.PluginCatalog.Install`.
Implied by Overall/Administer only. Registered before `SYSTEM_CONFIG_LOADED`, so stored grants load. Description:

> Install, upgrade and roll back plugins in the plugin catalog, approve plugin requests, and register private update sites.
> Plugins run with full control of Jenkins: two holders acting together can add any plugin. Grant this only to people you trust.
