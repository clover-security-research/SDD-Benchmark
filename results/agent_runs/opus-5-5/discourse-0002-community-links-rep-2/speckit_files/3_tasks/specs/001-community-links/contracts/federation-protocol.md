# Contract: Federation protocol (site ↔ partner site)

**Protocol version**: `1`. Sites with incompatible versions refuse to link. **Transport**: HTTPS only, with certificate and hostname verification (FR-004). All outbound calls go through `SafeFetcher` (research R-07).

Every endpoint below is served only while `community_links_enabled` is true. Otherwise it returns `404`.

## Common rules

| Rule | Value |
|---|---|
| Content type | `application/json; charset=utf-8` |
| Max request body | 1 MiB → `413` |
| Signature header | `Discourse-Community-Links-Signature: sha256=<hex>` = HMAC-SHA256(link secret, raw request body); compared in constant time; the previous secret is accepted ≤ 24 h after rotation |
| Link header | `Discourse-Community-Links-Link: <link uuid>` |
| Replay window | Body `sent_at` within [now − 8 d, now + 5 min]; `delivery_id` deduplicated for 30 days |
| Unknown or invalid signature | `401 {"error":"unauthorized"}` (no detail on which check failed) |
| Removed link | `410 {"error":"gone","scope":"link"}` |
| Rate limited | `429` + `Retry-After` (per link: 1,200/min, burst 100/5 s) |
| Partner-supplied strings | Treated as plain text; max lengths enforced; HTML never accepted |

---

## 1. `GET /community-links/manifest.json` (public, unauthenticated)

The site's public description. It is cached for 5 minutes and contains no private data.

```json
{
  "protocol_version": 1,
  "site_id": "c1f0…",                       // stable random id generated once per site (stored in a plugin store row)
  "title": "Northwind Community",
  "base_url": "https://community.northwind.example",
  "logo_url": "https://community.northwind.example/uploads/…/logo.png",
  "upload_hosts": ["cdn.northwind.example", "minio.corp.northwind.example"],
  "endpoints": {
    "handshake": "/community-links/handshake",
    "inbox": "/community-links/inbox",
    "categories": "/community-links/categories",
    "account_link_confirm": "/community-links/account-links/confirm"
  }
}
```

**Receiver validation**:
- `base_url` must equal the URL that was used to fetch the manifest, at origin level.
- `upload_hosts` contains hostnames only: no schemes, ports, wildcards or IP literals, at most 20 entries.

## 2. `POST /community-links/handshake` (authorised by the link code token)

This request is sent by the **acceptor (B)** to the **inviter (A)**. It is not HMAC-signed, because no secret exists yet.

Request:

```json
{
  "protocol_version": 1,
  "link_uuid": "5b0e…",
  "token": "<base64url 32 bytes>",
  "acceptor": {
    "site_id": "9a77…",
    "base_url": "https://internal.northwind.example",
    "manifest_url": "https://internal.northwind.example/community-links/manifest.json"
  },
  "public_key": "<base64url X25519 public key>",
  "nonce": "<base64url 16 bytes>"
}
```

Inviter behaviour:
- Verify the token: SHA-256 compare, unused, and not expired.
- Check that the acceptor's base URL host equals the invited host.
- Fetch and validate the acceptor's manifest.
- Derive the secret (research R-02) and mark the token used, which makes it single-use **even if a later step fails**.

| Response | Body |
|---|---|
| `200` | `{"protocol_version":1,"site_id":"<A site id>","public_key":"<A X25519 pub>","nonce":"<b64>","handle_suggestion":"nwc"}` |
| `400` | `{"error":"invalid_request"}` (schema) |
| `403` | `{"error":"invalid_code"}` (any token failure: used, expired, wrong, host mismatch); the same body for every cause |
| `409` | `{"error":"incompatible_protocol"}` |

**Secret derivation (both sides)**:

```text
ikm  = X25519(own_private, peer_public)
salt = SHA-256(token)
info = "discourse-community-links v1|" + link_uuid + "|" + inviter_site_id + "|" + acceptor_site_id + "|" + nonce_inviter + "|" + nonce_acceptor
secret = HKDF-SHA256(ikm, salt, info, 32 bytes)
```

**Key confirmation**: B immediately sends a `link_confirmed` delivery to A's inbox (§3). A activates the link only when that delivery verifies. If no valid confirmation arrives within 10 minutes, A removes the link.

## 3. `POST /community-links/inbox` (HMAC-signed)

This endpoint receives one event per request. The envelope is below. Per-event payloads are in [delivery-events.md](./delivery-events.md).

```json
{
  "delivery_id": "0f5c2a8e-…",        // UUIDv4, unique per (link, direction)
  "sent_at": "2027-02-08T10:15:02Z",  // replay window only; never extends a removed link
  "queued_at": "2027-02-08T10:15:01Z",// informational (activity latency)
  "event": "post_created",
  "bridge_uuid": "e2d4…",             // absent for link-level events
  "topic_key": "c1f0…:4812",          // origin_site_id:origin_topic_id; absent for non-topic events
  "sequence": 17,                      // per (bridge, topic_key), starting at 1
  "payload": { }
}
```

Receiver checks, in this order (each failure means no change):
1. The size cap.
2. The link exists and the signature is valid. Otherwise `401`.
3. The link status is `active`. Otherwise `410 scope=link`. The exceptions are `link_confirmed` while the link is `awaiting_confirmation`, and `link_removed`.
4. The rate limit.
5. The schema is valid for the event (unknown keys ignored; `cooked`/`html` keys rejected). Otherwise `422 {"error":"invalid_payload"}`.
6. For bridge events: the bridge exists on this link and is `active` (or a status-control event). Otherwise `410 scope=bridge`.
7. The event is in a direction this side may *receive*. Otherwise `403 {"error":"direction_not_allowed"}`.
8. Duplicate `delivery_id` → `200 {"status":"duplicate"}`.
9. Persist and return `202 {"status":"accepted"}`. Scope, ordering and author checks happen while applying (research R-06). Their failures are recorded on the delivery and reported in the activity view. They are **not** echoed back synchronously.

Sender response handling:

| Status | Action |
|---|---|
| `200` / `202` | delivered |
| `410` | mark bridge (`scope: bridge`) or link (`scope: link`) removed locally |
| `401`, `403`, `413`, `422` | rejected (no retry); error recorded |
| `408`, `429`, `5xx`, network | retry with backoff 1 min → 6 h, until 7 days |

## 4. `GET /community-links/categories` (signed GET)

Lists the categories this site offers for bridging (FR-012).

Request headers:
- `Discourse-Community-Links-Link`
- `Discourse-Community-Links-Sent-At` (RFC 3339, within ±5 min)
- `Discourse-Community-Links-Signature: sha256=HMAC(secret, "GET\n/community-links/categories\n" + sent_at)`

Response `200`:

```json
{
  "categories": [
    { "id": 12, "name": "Product feedback", "slug": "product-feedback", "parent_id": null,
      "description_text": "…", "color": "0088CC" }
  ]
}
```

- Only offered categories are listed: by default those an anonymous visitor can read, plus admin-flagged ones, minus admin opt-outs. Restricted subcategories are never listed unless they are offered.
- Unsigned or invalid requests get `401`, with nothing listed.

## 5. `GET /community-links/account-links/confirm` (browser, user-facing)

This is a normal HTML route on the **partner** site, reached through a redirect from the user's home site. It needs a logged-in user and shows a confirmation screen. On POST (CSRF-protected) it sends a signed `account_link_confirm` event back to the originating site.

Query parameters: `link=<link uuid>`, `challenge=<base64url 32 bytes>`, `local_username=<string ≤ 60>`.

The username is display only and must be HTML-escaped. If the link is unknown or not active, the page shows a generic error.
