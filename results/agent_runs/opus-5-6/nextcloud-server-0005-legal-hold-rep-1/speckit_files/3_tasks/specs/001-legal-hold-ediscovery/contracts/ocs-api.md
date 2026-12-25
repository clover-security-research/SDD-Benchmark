# Contract: Pages and OCS API

Base path of the API: `/ocs/v2.php/apps/legal_hold/api/v1`. Response types are declared in `ResponseDefinitions.php`; `openapi.json` is generated with `build/openapi-checker.sh`. `{caseId}` is always the random public ID.

## Permissions

| Permission | Owner | Member | Instance admin | Closed case |
|---|---|---|---|---|
| `view` case, log | yes | yes | yes | yes |
| `results` read result sets and tags | yes | yes | only as member | yes |
| `content` open, search, tag, export | yes | yes | only as member | no |
| `custodians` add, remove, change type | yes, any account | yes, within range | only as member | no |
| `destinations` manage, test, deliver | yes | yes | only as member | no |
| `download_export` | yes | yes | only as member | until expiry |
| `team` members, handover | yes | no | yes | yes, so access can still be withdrawn |
| `range` custodian range | yes | no | no | no |
| `lifecycle` close, delete | yes | no | yes | delete only |

- The owner counts as owner only while they hold the eDiscovery right or are instance admin.
- Rights are read from the database for every request and every background step.
- **Uniform refusal**: No access, unknown case and a sub-resource of another case all return `404` with body `{"error": "not_found"}`. A member lacking a permission gets `403 forbidden`. A change to a closed case gets `409 case_closed`.
- Unknown case IDs count towards brute-force protection. Searching for accounts and testing destinations are rate limited.

## Pages

| Route | Purpose |
|---|---|
| `GET /apps/legal_hold/` | Case list and case pages |
| `GET /apps/legal_hold/cases/{caseId}/items/{itemRef}` | Viewer; `itemRef` accepts any character |
| `GET /apps/legal_hold/notices/{noticeId}` | Notice with **Acknowledge** button, for its custodian only; 404 for everyone else. Opening it does not acknowledge |

The navigation entry appears only for people who can open or see at least one case. It is never shown to custodians as such.

## Cases and team

| Method and path | Permission |
|---|---|
| `GET /cases` | any account; returns only visible cases |
| `POST /cases` | eDiscovery right or instance admin |
| `GET /cases/{caseId}` | `view` |
| `PATCH /cases/{caseId}` name, matter number, description, notice text, default type | `lifecycle`, open cases |
| `POST /cases/{caseId}/close` `{confirmed: true}` | `lifecycle` |
| `DELETE /cases/{caseId}` | `lifecycle`; closed cases only |
| `POST /cases/{caseId}/handover` `{uid}` | `team` |
| `GET`, `POST /cases/{caseId}/members`, `DELETE …/members/{uid}` | `view`; `team` |
| `GET`, `PUT /cases/{caseId}/range` | `view`; `range` |
| `GET /cases/{caseId}/log` | `view` |

Setting the range to `all` without `confirmed: true` returns `412` with the warning text.

## Custodians

| Method and path | Notes |
|---|---|
| `GET /cases/{caseId}/custodians` | Type, state, start, notice and email status, acknowledgement |
| `GET /cases/{caseId}/custodians/candidates?search=` | Name, email or user ID, including disabled accounts; for members limited to the range |
| `POST /cases/{caseId}/custodians` `{uid, holdType}` | `201` when active, `202` while pending |
| `PATCH …/custodians/{uid}` `{holdType}` | Notified → silent returns a warning |
| `DELETE …/custodians/{uid}` `{confirmed: true}` | |

- `holdType` is required. The client must show and send it.
- For members, an account outside the range and an unknown account both return `404 account_not_available`.
- Other errors: `409 is_team_member`, `409 already_custodian`, `503 preservation_unavailable`.
- No answer mentions holds in other cases. `412 confirmation_required` says only that preserved copies will be deleted.

## Notices

`POST /notices/{noticeId}/acknowledge`: only the custodian concerned, signed in; repeated calls keep the first time.

## Searches

| Method and path | Permission |
|---|---|
| `GET /cases/{caseId}/sources` | `content`. Sources, searchable properties, notes and availability |
| `GET /cases/{caseId}/searches`, `GET …/{id}`, `GET …/{id}/results` | `results` |
| `POST /cases/{caseId}/searches`, `POST …/{id}/rerun`, `DELETE …/{id}` | `content` |

### Filters

```json
{
  "scope": ["jdoe", "asmith"],
  "sources": ["files", "calendar"],
  "filters": {
    "files": {"and": [
      {"field": "name", "op": "contains", "value": "Harbor"},
      {"field": "modified", "op": "between", "value": ["2026-01-01", "2026-03-31"]}
    ]},
    "calendar": {"and": [
      {"field": "content", "op": "contains", "value": "Harbor"},
      {"field": "event_date", "op": "between", "value": ["2026-01-01", "2026-03-31"]}
    ]}
  }
}
```

- Groups: `and`, `or`, `not`; depth at most 5, at most 50 conditions.
- Operators: `equals`, `contains`, `in_folder` (files `path` only), `before`, `after`, `between`.
- Fields must be searchable for that source, otherwise `422 unsupported_condition`.
- `event_date` is the only field not taken from the provider. It means "overlaps the range", must be `between`, and maps to `event_start` and `event_end`.
- Dates are inclusive and interpreted in the user's time zone.

## Items

`ref` is a query parameter. See [Item references](item-reference.md).

| Method and path | Result |
|---|---|
| `GET /cases/{caseId}/item?ref=` | Properties, sharing, tags, versions; or preserved copies if the live file is gone |
| `PUT /cases/{caseId}/item/tags?ref=` `{tagIds}` | Replaces the item's tags in this case |
| `GET`, `POST /cases/{caseId}/tags`, `DELETE …/tags/{id}` | Case tags; built-in tags cannot be deleted |

Content is served by ordinary routes below `/apps/legal_hold/cases/{caseId}/`:

| Route | Headers |
|---|---|
| `item-download?ref=[&version=\|&copy=]` | `Content-Disposition: attachment`, `application/octet-stream` |
| `item-image?ref=…` | Re-encoded PNG or JPEG only |
| `item-text?ref=…` | `text/plain`, at most 64 KB |

All send `X-Content-Type-Options: nosniff`, `Cache-Control: no-store` and a policy of `default-src 'none'; sandbox`. Routes must not contain a `/preview` path directly after the app name, because the server's service worker caches such addresses.

## Exports and deliveries

| Method and path | Permission |
|---|---|
| `GET /cases/{caseId}/exports`, `GET …/{id}` | `results` |
| `POST /cases/{caseId}/exports` `{searchId, tagIds}` or `{refs: [...]}` | `content` |
| `DELETE …/exports/{id}` | `content` |
| `GET /apps/legal_hold/cases/{caseId}/exports/{id}/download` | `download_export` |
| `POST …/exports/{id}/deliveries` `{destinationId}` | `destinations` |

More than 50,000 lines returns `422 too_many_items` and starts nothing. Malformed references are returned in `invalidRefs`; the export is still created if valid ones remain.

## Destinations

`GET`, `POST /cases/{caseId}/destinations`, `PATCH`, `DELETE …/{id}`, `POST …/{id}/test`. Behaviour: [Destinations](destinations.md). Responses contain `hasCredentials`, never credentials.

## Administration

`GET`, `PUT /admin/settings`; `GET`, `POST /admin/platforms`, `DELETE …/{id}`; `GET /admin/storage`. Instance admins only. Changes need password confirmation.
