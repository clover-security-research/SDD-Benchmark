# Contract: Partner link protocol

**Audience**: another Discourse site running this plugin, at the address the admin entered.
**Transport**: HTTPS only. Requests use JSON bodies. Requests made for a link are subject to R-02 (declared hosts may be private; nothing else is).
**Scope**: linking, manifest, offered categories, secret rotation and removal. Content changes are in [delivery-api.md](delivery-api.md).

Base path: `{partner_base_url}/community-links/v1`

---

## 1. Manifest (public, unauthenticated)

`GET {partner_base_url}/.well-known/community-links.json`

Used by the accepting admin to see the partner's title, logo and address before confirming (FR-002).

```json
{
  "protocol": 1,
  "title": "Northwind Community",
  "base_url": "https://community.northwind.example",
  "logo_url": "https://community.northwind.example/uploads/default/logo.png",
  "upload_hosts": ["uploads.northwind.example"]
}
```

| Field | Rule |
|---|---|
| `protocol` | Must equal the supported version. Otherwise linking is refused (FR-007, A-12). |
| `upload_hosts` | The partner's own declared hosts. The receiving site allows downloads only from these and the base host (FR-037). |

**Status codes**: `200` manifest returned. The feature disabled on the partner returns `404`.

---

## 2. Redeem invitation (acceptor → originator)

`POST {originator_base_url}/community-links/v1/invitations/redeem`

Sent once, when the accepting admin confirms (US1 scenario 2).

Request:
```json
{
  "invitation_id": 42,
  "code_secret": "<secret part of the code>",
  "partner": {
    "base_url": "https://partner.example",
    "title": "Partner Name",
    "handle": "pnm",
    "protocol": 1,
    "upload_hosts": ["uploads.partner.example"]
  }
}
```

Behaviour on the originator:
1. Look up `invitation_id`. Compare SHA-256 of `code_secret` to the stored digest in constant time.
2. Reject if the invitation is used or expired (US1 scenario 3).
3. Reject if the originator is at its link maximum (FR-003, US1 scenario 4).
4. Create the link as `active`, generate the shared secret, and mark the invitation used.

Response on success: `201 Created`. The shared secret is returned here, over TLS, and only here.
```json
{
  "link_id": 7,
  "link_key": "<originator's link key, used in signed notices>",
  "secret": "<new shared secret>",
  "partner": { "base_url": "https://originator.example", "title": "Originator Name", "upload_hosts": ["uploads.originator.example"] }
}
```

| Status | Meaning |
|---|---|
| `201` | Link created and active. |
| `404` | Unknown invitation. Same response as a wrong code, to avoid revealing which identifiers exist. |
| `410` | Invitation expired or already used (US1 scenario 3). |
| `409` | Originator is at its link maximum. |
| `422` | Protocol version not supported. |

The acceptor stores `link_key` as its `partner_link_key`. Signed notices (§4, §5) and the `X-CL-Link` header use this key, not `link_id`.

Because the secret is returned only on success, it is never stored in readable form on the invitation side (spec line 240).

---

## 3. Offered categories (authenticated)

`GET {partner_base_url}/community-links/v1/categories`

Signed with the link's current secret (see `delivery-api.md` §Signing). Returns only categories readable by everyone (FR-009, A-5), so restricted names are not revealed.

```json
{
  "categories": [
    { "id": 12, "title": "Support", "slug": "support", "parent_id": null, "path": "support" }
  ]
}
```

**Status codes**: `200` list returned. `401` bad signature. `403` link not active on the partner.

---

## 4. Secret rotation (authenticated, sent by the rotating side)

`POST {partner_base_url}/community-links/v1/links/{link_id}/secret`

Signed with the **current** secret. The body carries the new secret.

```json
{ "secret": "<new shared secret>" }
```

Behaviour on the receiver:
- The new secret becomes current.
- The old secret stays valid for verification for 24 hours (FR-005, US1 scenario 5).
- Email fingerprints are recomputed in the background (R-08).

| Status | Meaning |
|---|---|
| `200` | Rotated. |
| `401` | Signature did not verify against the current or overlap secret. |

---

## 5. Link removal notice (authenticated)

`POST {partner_base_url}/community-links/v1/links/{link_id}/remove`

Signed with the current secret. Sent when either admin removes the link (US7 scenario 4). The receiver marks the link `removed`, sets `removed_at`, and shows the "shared until [date]" notice on mirrored topics (US7 scenario 5).

| Status | Meaning |
|---|---|
| `204` | Recorded. |
| `401` | Signature did not verify. |

Removal is idempotent: a second notice for an already removed link returns `204` with no further effect.

---

## Compatibility

- Both sites must share a protocol version to link (A-12). A later version is a separate change.
- Unknown fields in requests and responses are ignored, so minor additions do not break linked sites.
