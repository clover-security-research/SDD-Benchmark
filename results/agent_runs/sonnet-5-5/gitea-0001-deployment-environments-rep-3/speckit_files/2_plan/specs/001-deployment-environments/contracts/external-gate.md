# External gate contract (1.29)

**Outbound request** (Gitea → gate URL): `POST`, JSON `{deployment_id (uuid), environment, repository, run, commit_sha, ref, actor, callback_url, callback_token}`. Sent through the webhook HTTP client; hosts blocked by `[webhook] ALLOWED_HOST_LIST` are refused and the failure is audited. Failed sends leave the run held with the error recorded; admins can retry.

**Callback** (gate → Gitea): `POST /api/v1/repos/{owner}/{repo}/actions/gates/{deployment_uuid}/decision`
- Header `Authorization: Bearer <callback_token>`; body `{"decision":"approved"|"rejected","comment":""}`.
- Token: 32 random bytes, delivered only in the outbound request, stored as a hash, bound to one deployment and environment, single-use. Session cookies are ignored for this route; GET is not supported.
- 401 invalid token (audited, state unchanged), 404 unknown deployment, 409 already decided or deployment not held (late callbacks audited as ignored), 200 on success.
- Unanswered gates are cancelled after the environment's timeout (default 7 days).
