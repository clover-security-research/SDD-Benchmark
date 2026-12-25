# Contract: Events, Identity Assertion, Snapshot

## Webhook event `release.published`
Emitted once per release in `transaction.on_commit` via the existing webhook pipeline (`plane/bgtasks/webhook_task.py`; add `release` to its model/serializer mapper). Payload: `{event:"release", action:"published", workspace_id, data:{id, name, version, slug, published_at, url, entry_count}}` — no audience-targeted content.

## Identity assertion (customer backend → widget)
HS256 JWT signed with the workspace **identity secret** (not the widget key):
`{ "uid": str, "email": str, "name": str, "audiences": [str], "iat": int, "exp": int }`
Valid iff signature verifies, `exp` present and in the future, `exp - iat ≤ 86400`, alg pinned to HS256. Otherwise the reader is anonymous. Unknown audience keys ignored.

## Snapshot (`Release.snapshot`)
```json
{
  "name": "", "version": "", "slug": "", "published_at": "",
  "audiences": [],
  "intro": "",
  "sections": [
    {"id": "", "name": "New", "intro_html": "", "audiences": [],
     "entries": [{"id": "", "identifier": "WEB-1412", "title": "", "html": "", "audiences": []}]}
  ]
}
```
HTML is sanitized with `plane.utils.html_processor` at snapshot time. Readers filter by audiences; a section with no visible entries is dropped, and a release with no visible content is omitted entirely (no shell titles).
