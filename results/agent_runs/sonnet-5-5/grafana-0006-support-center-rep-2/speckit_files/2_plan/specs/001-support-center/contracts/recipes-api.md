# Contract: Recipes and trusted publishers

Perm for verify and apply: `support.bundles:create`. For publisher management: `support.bundles.publishers:write`. Org callers act on their current org. The server admin page passes `scope=instance`.

## POST `/api/support-bundles/recipes/verify`
Body: the signed document (see [recipe-format.md](./recipe-format.md)). Does not change any state.
- `200 {"valid":true,"title","publisher":{"keyId","name","type"},"expiresAt","steps":[{"type","summary"}],"requiresServerAdmin":false}`
- `400` with `reason` one of `malformed`, `unknown_publisher`, `bad_signature`, `expired`, `unknown_step`, `invalid_logger`, `invalid_level`, `duration_too_long`.

## POST `/api/support-bundles/recipes/apply`
Body: the same document. Re-verifies, then creates a run. `201 {"runId", …}`.
- `409` if the same recipe ID is active in this org or instance.
- `403` if it has log-level steps from an org publisher and the caller is not a server admin.

## GET `/api/support-bundles/recipes/runs` · GET `/api/support-bundles/recipes/runs/:id`
Status card data: `status`, per-step `{type, status, endsAt|dueAt}`, `bundleUid`, `shareLink` (`{id,url}`) with the URL only in the response that the creator is polling in the window right after creation (see data-model.md).

## POST `/api/support-bundles/recipes/runs/:id/stop`
Restores all levels set by the run immediately. `200`. The run becomes `stopped`.

## Trusted publishers
- `GET /api/support-bundles/publishers` → built-in, instance (read-only flag) and the org's publishers.
- `POST /api/support-bundles/publishers` `{"displayName","publicKey"}` → `201 {"keyId","displayName"}`. `409` if `keyId` collides with a built-in or instance publisher or already exists in the org. `400` invalid key.
- `DELETE /api/support-bundles/publishers/:keyId` → removes an org publisher only. `403` for built-in and instance publishers.
