# Contract: Recipes and trusted publishers API

All routes are under `/api/support-bundles`, need a signed-in user, and exist only when the toggle is on.
`scope=org` (default when the caller has no instance access) or `scope=instance`, as in
[support-bundles-api.md](./support-bundles-api.md).

## Recipes

| Method & path | Permission | Notes |
|---|---|---|
| `POST /recipes/verify?scope=` | `support.bundles:create` in scope | See [recipe-document.md](./recipe-document.md). |
| `POST /recipes/apply?scope=` | `support.bundles:create` in scope | Body `{"document": "...", "confirm": true}`. |
| `GET /recipes/runs?scope=` | `support.bundles:read` in scope | `[]RecipeRunDTO`, newest first. Org scope → current org only. Instance scope → instance runs only. |
| `GET /recipes/runs/:runUid` | `support.bundles:read`, run in scope | `RecipeRunDTO`. A run outside the scope → `404`. |
| `POST /recipes/runs/:runUid/stop` | `support.bundles:create`, run in scope | Restores levels and cancels the pending bundle step. `200 RecipeRunDTO`. Already ended → `409 recipe_run_not_active`. |

Apply semantics:

1. Re-verify the document (same checks as verify, evaluated at apply time). `confirm` must be `true`, otherwise
   `400 recipe_confirmation_required`.
2. If the recipe has a `bundle` step with `share: true`, the caller must hold `support.bundles:share`, otherwise
   `403 recipe_share_forbidden` (FR-034).
3. Insert the run with `active_key` set. A unique conflict returns `409 {"messageId":"recipe_already_active","details":{"runUid":"…"}}` (FR-037).
4. Insert log level overrides with `expires_at = now + durationMinutes`. The local replica reconciles at once. Other
   replicas pick them up within `recipe_poll_interval`.
5. Set `next_action_at = now + waitMinutes` when there is a bundle step.
6. Write the audit line `recipe_applied` and increment the usage stat by publisher type.
7. `201 RecipeRunDTO`.

```jsonc
// RecipeRunDTO
{
  "uid": "rr_…",
  "scope": "org", "orgId": 3,
  "recipe": { "id": "prom-timeouts-418223", "title": "Debug Prometheus query timeouts" },
  "publisher": { "keyId": "3fa1c09e5b7d2a44", "displayName": "Grafana Labs Support", "type": "builtin" },
  "appliedBy": "dana", "appliedAt": "2026-12-13T10:00:00Z",
  "state": "active", "stateReason": null, "endedAt": null,
  "steps": [
    { "index": 0, "type": "logLevel", "summary": "…", "state": "running", "endsAt": "2026-12-13T14:00:00Z" },
    { "index": 4, "type": "bundle", "summary": "…", "state": "pending", "startsAt": "2026-12-13T14:00:00Z" }
  ],
  "bundleUid": null,
  "share": null   // after the share step: {"uid":"sh_…","expiresAt":"…","url":"…"} — url is returned only to the user who applied the run (see below)
}
```

Share link token for recipe runs: the token is created by the background step, after the applying user's request has
finished. The full URL is stored **encrypted** with Grafana's secrets service (`secrets.Service.Encrypt`) in a nullable
column `share_url_encrypted` on the run. It is returned in `share.url` **only** to the user who applied the run
(`applied_by == requester ID`). The column is cleared when that user first reads it, or when the link is revoked or
expires. Everyone else sees the link metadata only. This keeps "shown once" (FR-021) while still letting the status
card show the link to the person who asked for it (US6).

## Trusted publishers

| Method & path | Permission | Notes |
|---|---|---|
| `GET /publishers?scope=org` | `support.publishers:read` | `[]PublisherDTO`: built-in, instance and current-org publishers (`type` tells which). |
| `GET /publishers?scope=instance` | instance access with `support.bundles:read` | Built-in and instance publishers. Read-only (configured in ini). |
| `POST /publishers` | `support.publishers:write` | Org only. Body `{"displayName": "Kestrel L2", "publicKey": "<PEM or base64>"}`. `201 PublisherDTO`. Errors `publisher_key_invalid`, `publisher_name_required`, `publisher_key_reserved`, `publisher_key_exists` (all `400`, except `409` for `exists`). |
| `DELETE /publishers/:keyId` | `support.publishers:write` | Org only. Deletes the current org's row. Built-in and instance → `404`. Running recipes are not affected. |

```jsonc
// PublisherDTO
{ "keyId": "3fa1c09e5b7d2a44", "displayName": "Kestrel L2", "type": "org",
  "orgId": 3, "createdBy": "dana", "createdAt": "2026-12-13T09:00:00Z" }
```
