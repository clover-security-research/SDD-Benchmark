# Contract: REST (Stapler JSON)

Both require `Item.READ` on the job. Neither ever includes a secret.

- `GET /job/<path>/webhooks/api/json` → `{"hooks":[{"id","name","preset","url","events","refPattern","mapping":[{"name","path"}],"alsoStart":[],"callbackUrl","enabled","owner","creator","history":[{"type","by","at","fields"}]}]}`. `url` is the path `/webhook/<id>/`.
- `GET /job/<path>/webhooks/<hook-id>/deliveries/api/json?tree=...` → list of `{"id","received","sourceIp","event","outcome","reason","builds":[{"job","number","url","result"}],"callback":{"status","latencyMs","body"},"redeliveryOf"}`. `?depth=1` or `…/deliveries/<delivery-id>/api/json` adds `headers` (redacted per FR-024), `query`, `body`, `mappedParameters`.
- `POST /job/<path>/webhooks/<hook-id>/deliveries/<delivery-id>/redeliver` (crumb required, `Item.BUILD` on the job and every also-start job) → `302` to the new delivery, or `403`; `rejected` deliveries `400`.
- UI form actions (`@POST`, `Item.CONFIGURE`, crumb): `create`, `configSubmit`, `regenerateSecret`, `takeOwnership`, `delete`, `toggle`, and `convert` on legacy jobs.
- `GET /manage/webhook/metrics` (administer): JSON of the FR-040 counters and timings.
