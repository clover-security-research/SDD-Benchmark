# Contract: HTTP Endpoints

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md) | **Research**: [../research.md](../research.md) (R12–R16)

All endpoints are Stapler actions. Paths are relative to a Jenkins root URL (`$ROOT`). `<folder>` and `<item>` are item URL paths (`job/team/job/deploy`). Browser actions are reached from the UI. API actions accept Basic authentication with a user and API token, and they follow the same permissions as the UI (FR-032, FR-034).

Rules that apply to every endpoint:

- Any action that writes uses `POST` and `@RequirePOST`, with the crumb check, except the two exempt paths listed under "CSRF exemptions".
- The passphrase is accepted only in a form or multipart body, never in a query string (FR-003).
- Errors never include a secret value.

## Export (FR-002, FR-003)

| Method | Path | Purpose | Permission |
|--------|------|---------|-----------|
| GET | `<item>/bundle/export` | Export form (passphrase, confirmation) | `Item.EXTENDED_READ` on the item |
| POST | `<item>/bundle/export` | Body: `passphrase`, `confirmPassphrase`. Returns the bundle as `application/zip` with `Content-Disposition: attachment` | `Item.EXTENDED_READ` on the item; folder export includes only readable items |
| POST | `<item>/bundle/api/export` | Same as above for scripts. Body: `passphrase` as form field | Same |

Responses:

- `200` ZIP download.
- `400` passphrase missing or empty, or the two passphrase fields differ.
- `413` bundle larger than the configured maximum. Body names the limit (FR-006). Nothing is returned.
- `403` user lacks `Item.EXTENDED_READ` on the item.

## Import and preview (FR-007–FR-013)

| Method | Path | Purpose | Permission |
|--------|------|---------|-----------|
| GET | `<folder>/bundle/import` | Import form (file, passphrase) | `Item.CREATE` on the folder |
| POST | `<folder>/bundle/import/preview` | Multipart: `bundle` (file), `passphrase`. Stages the bundle and shows the preview page. Returns `303` to `<folder>/bundle/import/<stagingId>` | `Item.CREATE` on the folder |
| GET | `<folder>/bundle/import/<stagingId>` | Preview: each item `create`, `update` or `unchanged`; masked diffs; missing plugins; unknown credential IDs; unmatched labels | Staging owner, `Item.CREATE` on the folder |
| POST | `<folder>/bundle/import/<stagingId>/apply` | Applies the staged import (FR-009) | `Item.CREATE` on the folder. If the folder is protected, creates a promotion request instead (FR-022) |
| POST | `<folder>/bundle/api/import` | Single call that previews and applies (FR-009). Multipart: `bundle`, `passphrase`, `apply` (`true` or `false`) | `Item.CREATE` on the folder for the token's user (FR-034) |

Responses for `api/import`:

```json
{
  "stagingId": "…",
  "applied": true,
  "items": [
    { "path": "team/deploy", "action": "update", "result": "applied" },
    { "path": "team/build", "action": "unchanged", "result": "skipped" }
  ],
  "warnings": [ { "type": "missingPlugin", "plugin": "git", "required": "5.5.0", "present": "5.4.0" } ],
  "promotionRequest": null
}
```

When the folder is protected, `applied` is `false`, `promotionRequest` holds the new request id, and the status is `202`.

Other responses:

- `400` wrong passphrase (message: "The passphrase is wrong"). Nothing is written (FR-013).
- `403` no `Item.CREATE` on the folder. Nothing is written (User Story 6 scenario 2).
- `409` an item's configuration cannot be loaded on the target. Nothing is written. The message names the item (FR-011).
- `413` bundle larger than the limit.
- `422` bundle invalid: bad manifest, unsafe entry name, unsupported format version.

## Linked controllers (FR-014–FR-016)

| Method | Path | Purpose | Permission |
|--------|------|---------|-----------|
| POST | `<folder>/bundle/links` | Body: `name`, `rootAddress`. Fetches the source identity (follows redirects, FR-015). On success creates the link in `pending`. On failure shows the HTTP status and the first 2 KB of the response | `Item.CONFIGURE` on the folder |
| POST | `<folder>/bundle/links/<name>/test` | "Test connection" (FR-014) | `Item.CONFIGURE` on the folder |
| POST | `<folder>/bundle/links/<name>/remove` | Removes the link on the target | `Item.CONFIGURE` on the folder |

The add-link form shows the source's fingerprint and the target's fingerprint (FR-016). The source administrator accepts the target with one action on the source (`POST /bundle-admin/trust`, below).

## Protected folders (FR-022)

| Method | Path | Purpose | Permission |
|--------|------|---------|-----------|
| POST | `<folder>/bundle/protected` | Body: `protected` (`true` or `false`) | `Item.CONFIGURE` on the folder |

## Promote from a linked source (FR-017)

| Method | Path | Purpose | Permission |
|--------|------|---------|-----------|
| GET | `<folder>/bundle/promoteFrom?link=<name>` | Browse the source's items as a tree (signed pull of the item list, FR-018). Refused with a clear message if the link is not accepted (US8 scenario 4) | `Item.CREATE` on the folder |
| POST | `<folder>/bundle/promoteFrom/preview` | Body: `link`, `items` (repeated relative paths). Pulls the bundle (signed, `target-key` protection, FR-019) and shows the preview. Same staging as import | `Item.CREATE` on the folder |
| POST | `<folder>/bundle/promoteFrom/<stagingId>/apply` | Applies the preview. Re-reads from the source for requests (FR-025) | `Item.CREATE` on the folder |

## Promote to a linked controller: browser handoff (FR-020, FR-021)

Source side (controller A):

| Method | Path | Purpose | Permission |
|--------|------|---------|-----------|
| POST | `<item>/bundle/promoteTo` | Body: `link`. Mints a one-time handoff token (five-minute lifetime, bound to the signed-in user, the items and the link's fingerprint). Returns an HTML page with an auto-submitting form that POSTs to the target | `Item.EXTENDED_READ` on the item |

Target side (controller B):

| Method | Path | Purpose | Permission |
|--------|------|---------|-----------|
| POST | `<folder>/bundle/stage` | Form fields: `sourceAddress`, `token`. Verifies the source identity against the link, fetches the bundle, stages a preview only, and returns `303` to `<folder>/bundle/staged/<stagingId>`. **No apply path exists here** (FR-021) | None beyond the token. CSRF exempt (see below) |
| GET | `<folder>/bundle/staged/<stagingId>` | Preview. Requires sign-in. Shows the preview and the Apply button | Signed-in user with `Item.CREATE` on the folder |
| POST | `<folder>/bundle/staged/<stagingId>/apply` | Applies the staged preview. Crumb checked | Signed-in user with `Item.CREATE` on the folder |

## Promotion requests (FR-022–FR-028)

| Method | Path | Purpose | Permission |
|--------|------|---------|-----------|
| GET | `<folder>/bundle/requests` | List requests for the folder: id, source, items, requester, state, expiry | Read on the folder |
| GET | `<folder>/bundle/requests/<id>` | Request detail and the preview shown at request time | Read on the folder |
| POST | `<folder>/bundle/requests/<id>/approve` | Records approver and time (FR-024). Refused if the approver is the requester | `Item.CREATE` on the folder |
| POST | `<folder>/bundle/requests/<id>/refresh` | Re-reads the preview from the source; keeps id and state (FR-026) | Requester only |
| POST | `<folder>/bundle/requests/<id>/apply` | Applies an approved request after the re-checks in FR-028. If the source content changed since approval, the request returns to `open` with the new preview (FR-025) | `Item.CREATE` on the folder for the user doing the apply |

Responses for `apply`:

- `200` applied (request state `applied`).
- `409` not approved, expired, or the source content changed (state now `open`; body holds the new preview).
- `410` request expired (FR-027).
- `403` a re-check failed (rights removed, folder unprotected, link not trusted). Nothing is written (FR-028).
- `502` source unreachable at apply time. State becomes `failed`, nothing is written (Edge Cases).

## History (FR-030)

| Method | Path | Purpose | Permission |
|--------|------|---------|-----------|
| GET | `<item>/bundle/history` | "Promotion history" page | Read on the item |

## Source endpoints (controller acting as source)

| Method | Path | Purpose | Authentication |
|--------|------|---------|----------------|
| GET | `/bundle-source/identity` | Identity page: fingerprint, public key, name, version. Used by "Add link" (FR-015) | None (public, as the fingerprint is not secret) |
| POST | `/bundle-source/pull` | Body: JSON `{ "op": "list" \| "bundle", "folder": "…", "items": [ … ] }`. Returns the item list or a bundle with `target-key` protection | Signed request (R12): `X-Bundle-Fingerprint`, `X-Bundle-Timestamp`, `X-Bundle-Signature` headers. Refused with `401` when unsigned, stale (over 5 minutes), replayed, or from an untrusted or removed controller (FR-018, US8 scenarios 4 and 5) |
| POST | `/bundle-source/handoff/fetch` | Body: `token`. Returns the bundle and consumes the token (R14) | Token, single use, bound to the target's fingerprint |
| POST | `/bundle-admin/trust` | Administrator accepts a target controller: body `fingerprint`, `name`, `publicKey`. Shows the trust scope before accepting (Assumptions) | Administer on this controller (FR-033) |
| POST | `/bundle-admin/trust/<fingerprint>/remove` | Removes trust; later pulls refused (US8 scenario 5) | Administer on this controller |

## CSRF exemptions (R13)

Exactly these paths are added to `BundleApiCrumbExclusion`, and no other bundle path:

- `/bundle-source/pull`: authenticated by signature instead of crumb.
- `<folder>/bundle/stage`: the browser handoff. Limited to staging, with no apply path.

Everything else keeps the crumb check.

## Status summary

| Code | Meaning |
|------|---------|
| 200 | Done |
| 202 | Accepted as a promotion request (protected folder) |
| 303 | Redirect to the staged preview |
| 400 | Bad input, or wrong passphrase |
| 401 | Pull not authenticated, stale, replayed or untrusted |
| 403 | Missing permission |
| 409 | Conflict: content changed, not approved, or item cannot load |
| 410 | Request expired |
| 413 | Bundle over the size limit |
| 422 | Invalid bundle |
| 502 | Source unreachable |
