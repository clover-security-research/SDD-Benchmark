# Unauthenticated pages (server-rendered, no Ember)

| Path | Behavior |
|---|---|
| GET `/data-explorer/share/:token` | title, latest result (public-safe, FR-029), "Refreshed N min ago", Download CSV; counts the view. Any invalid/expired/revoked/suspended state: identical neutral "not available" page, 404 |
| GET `/data-explorer/share/:token.csv` | CSV of stored result; same checks |
| GET `/data-explorer/embed/tiles/:id?scheme=dark\|light` | renders only if `allow_embedding` and Referer host is in Embedding hosts; sets `frame-ancestors` to those hosts; "Open in Discourse" only for signed-in viewers who may see the tile; otherwise neutral 404 |
| GET/POST `/data-explorer/subscriptions/manage/:uuid.:signature` | schedule; pause/resume, change format/time, unsubscribe, add colleague (within limit). Shows no other recipients and no report content; works when access is gone (unsubscribe only). Rate limited; tampered links return the neutral page |

All public pages send `Cache-Control: no-store`, `X-Robots-Tag: noindex`, and escape all output.
