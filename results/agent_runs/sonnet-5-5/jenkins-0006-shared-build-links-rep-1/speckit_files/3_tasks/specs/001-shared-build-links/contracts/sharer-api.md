# Contract: Sharer and admin interfaces

**Create**: `POST <build URL>/share/create` (crumb and normal authentication, with `Run.SHARE`).

Body:
```json
{"label":"…","sections":["console","artifacts"],"days":7,"expires":"2027-01-10","downloadLimit":3,
 "delivery":{"emails":["a@b.c"],"chatUrl":"https://…","sendWhenFinished":true}}
```
`days` and `expires` are mutually exclusive, and both are limited by the maximum lifetime.

Response `200`: `{"url":"https://…/share/<id>/","expiresAt":"…","ref":"<8 hex>"}`. This is the only response that contains the secret address. Failures: `400` for invalid input or an inapplicable section, `403` for missing rights or anonymous users, `409` if the feature is off.

**Other endpoints** (all under `<build URL>/share/`): `extend` (link ref, new date), `duplicate` (link ref, new label; the response has the new url), `revoke` (link ref), `test-webhook` (POST `url` → `{status, body}` or the generic "not permitted" message). Each uses POST and the rights listed in research R5.

**Job tab**: `<job URL>/shared-links/` (needs `Item.CONFIGURE`) with Revoke.

**Admin**: `<root>/manage/shared-build-links/` (needs `Jenkins.ADMINISTER`) with filters (`job`, `sharer`, `expiry`), bulk revoke and settings.

**Listings** show label, sections, sharer, expiry, downloads used, views and delivery status, plus `ref`. They never show the address.
