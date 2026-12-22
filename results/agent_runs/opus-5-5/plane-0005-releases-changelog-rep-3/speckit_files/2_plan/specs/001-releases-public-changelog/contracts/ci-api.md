# Contract: Public REST API for CI (FR-051)

- **Location**: `/api/v1/workspaces/{slug}/`.
- **Auth**: `X-API-Key` (`APIKeyAuthentication`).
- **Rate limit**: `ApiKeyRateThrottle`.
- **Permissions**: actions run as the token's user with the same rules as the app. Guests get 403. Item adds are limited to projects accessible to that user.
- **Documentation**: drf-spectacular, through a `release_docs` decorator with the tag `Releases`.

| Method & path | Body | Response |
|---|---|---|
| `GET releases/` | `?status=&cursor=` | paginated `Release[]` |
| `POST releases/` | `{name, version, target_date?}` | `201 Release` (owner = token user) |
| `GET releases/{release_id}/` | — | `Release` |
| `PATCH releases/{release_id}/` | `{name?, version?, target_date?}` | `200 Release` (same re-approval rules) |
| `GET releases/{release_id}/items/` | — | `[{work_item_id, identifier, section}]` |
| `POST releases/{release_id}/items/` | `{"work_items": ["WEB-1412", "API-388", "<uuid>", "https://…/browse/BILL-97/"]}` (≤ 500) | `200 {added:[…], already_in_release:[…], not_found_or_inaccessible:[…]}`; over 500 entries gives `400 PASTE_LIMIT` |

**`Release` (API shape)**:

```json
{"id","name","version","version_badge","slug","status","owner_id","target_date","publish_at","published_at","created_at","updated_at"}
```

**Out of scope for v1**: submit, approve, schedule, publish and settings remain app-only.
