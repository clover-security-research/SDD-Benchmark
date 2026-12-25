# Contract: Authenticated creation and management

## REST (requires authentication, crumb as usual, SHARE permission on the build)

`POST <build URL>/share/create` — body (JSON, mirrors dialog):

```json
{ "label": "Acme CM – Dec firmware", "sections": ["console","artifacts"], "days": 7,
  "expires": "2027-01-15", "downloadLimit": 3,
  "delivery": {"type":"chat","url":"https://hooks.example/…","whenFinished":true} }
```
`days` XOR `expires`. Response `200`: `{"url":"<root>/share/<id>/","ref":"ab12cd34","expiresAt":"…"}`; `400` validation message; `403` no permission; `404` not visible.

Other build-level endpoints (same rules): `POST <build>/share/<ref>/extend`, `/revoke`, `/shareAgain`; `GET <build>/share/api/json` lists links (no ids revealed to users who cannot see the link; webhook URLs never).
Job: `POST <job>/shareSettings/toggle` (CONFIGURE), `POST <job>/sharedLinks/<ref>/revoke`. Admin: `POST <root>/manage/shared-build-links/bulkRevoke`.

## CLI

`create-share-link JOB BUILD --label TEXT --sections console,tests,artifacts,related,rerun [--days N | --until YYYY-MM-DD] [--download-limit N]` prints the URL on stdout. Same validation and permission checks as REST (`Item.READ` + SHARE); errors on stderr, non-zero exit. Usable from Pipeline via `sh 'java -jar jenkins-cli.jar …'` or REST; no new Pipeline step in this release.
