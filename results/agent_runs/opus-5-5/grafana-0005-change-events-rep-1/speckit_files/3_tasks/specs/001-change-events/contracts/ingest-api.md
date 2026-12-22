# Contract: Ingest endpoint

**Feature**: `001-change-events` | Related: [data-model.md](../data-model.md) §2–3, [research.md](../research.md) R3, R5, R6, R14

## Endpoint

```text
POST /apis/changeevents.grafana.app/v0alpha1/namespaces/{namespace}/changesources/{name}/ingest/{ingestKey}
```

- **No Grafana credentials.** The authn client `ClientChangeEvents` matches only this path and gives the request an anonymous identity. The connector authorizes subresource `ingest` only.
- **Methods**: `POST` only. Any other method gets `405`.
- **Body**: at most 1 MB (`413` above that). The body is read once and verified over the exact received bytes.
- **Content type**: `application/json` for GitHub, GitLab, Argo CD and Generic. GitHub `application/x-www-form-urlencoded` deliveries (`payload=`) are accepted and decoded after signature verification.
- **Display**: the UI shows this as the "ingest URL", prefixed with the instance's `root_url`.

## Processing order

1. **Find the source**:
   - Resolve `(namespace, name)` from the cache.
   - Compare `ingestKey` with `spec.ingestKey` in constant time.
   - If either fails → `404`. The response is the same for an unknown source, a wrong key or a purged source.
2. **Check the feature flag**: if `grafana.changeEvents` is off at evaluation time → `404`.
3. **Check state**:
   - `disabled` → `410 Gone`. Nothing is stored.
   - `deleted` → continue to step 6, then hold.
4. **Rate limit**: per source. Over the limit → `429` with `Retry-After`.
5. **Size limit**: over 1 MB → `413`.
6. **Detect the format and authenticate** (see the two tables below). Failure → `401`, and nothing is written or held.
7. **Parse**: malformed JSON in a recognised format → `400`.
8. **Map** the delivery (see [Mapping](#mapping)). An unsupported event type, or a push to a non-default branch → `202 {"status":"ignored"}`.
9. **If the source is deleted**: store the held delivery → `202 {"status":"held"}`.
10. **Enqueue**: queue full → `503` with `Retry-After: 5`. Otherwise → `202 {"status":"accepted","eventId":"<ULID>"}`.

Target latency: p99 < 150 ms for steps 1–10 (SC-002).

## Format detection (FR-009)

| Order | Condition | Format |
|---|---|---|
| 1 | `X-GitHub-Event` header present | `github` |
| 2 | `X-Gitlab-Event` header present | `gitlab` |
| 3 | `User-Agent` starts with `argocd-notifications`, OR the JSON body has a top-level object `app` | `argocd` |
| 4 | otherwise | `generic` |

Any source type accepts any format (FR-010). The source `type` affects only defaults: setup instructions, `allowUnsignedArgoCD`, and the enrichment provider.

## Authentication (FR-011, FR-022)

`S` is the set of candidate secrets: the current `signingSecret`, plus `previousSigningSecret` while `now < status.previousSecretExpiresAt`. If no secret exists, every signed format fails.

| Format | Required | Check |
|---|---|---|
| `github` | `X-Hub-Signature-256: sha256=<hex>` | `hmac.Equal(hex(HMAC_SHA256(s, body)), <hex>)` for some `s ∈ S` |
| `gitlab` | `X-Gitlab-Token: <token>` | `subtle.ConstantTimeCompare(token, s)` for some `s ∈ S` |
| `generic` | `X-Grafana-Signature: t=<unix-seconds>,v1=<hex>` | `abs(now − t) ≤ 300s`, AND `hmac.Equal(hex(HMAC_SHA256(s, "<t>.<body>")), <hex>)` for some `s ∈ S` |
| `argocd` | if `spec.allowUnsignedArgoCD`: none. Otherwise `X-Grafana-Token: <secret>` | constant-time compare for some `s ∈ S` |

Notes:
- Choosing a format never relaxes checks for a source with `allowUnsignedArgoCD=false`.
- Signature headers are never logged or stored.

## Responses

| Status | Body | Meaning |
|---|---|---|
| 202 | `{"status":"accepted","eventId":"01J…"}` | Queued for writing |
| 202 | `{"status":"ignored","reason":"unsupported_event"}` | Recognised format, unmapped event (FR-012) |
| 202 | `{"status":"held"}` | Source is deleted; the delivery was stored for replay (FR-016) |
| 400 | `{"status":"bad_request","message":"…"}` | Malformed JSON, or a Generic body that fails schema validation |
| 401 | `{"status":"unauthorized"}` | Missing or wrong signature or token |
| 404 | `{"status":"not_found"}` | Unknown source or key, purged source, or flag off |
| 410 | `{"status":"gone"}` | Source disabled (FR-015) |
| 413 | `{"status":"too_large"}` | Body > 1 MB |
| 429 | `{"status":"rate_limited"}` + `Retry-After` | Per-source limit exceeded (FR-014) |
| 503 | `{"status":"unavailable"}` + `Retry-After` | Worker queue full |

All responses are `application/json`. Error bodies never echo request content.

## Generic format body (schema)

```json
{
  "kind": "deploy.started",          // required, one of the 7 kinds
  "message": "payments-api v2.14.3", // required, ≤ 4 KB (truncated)
  "time": "2026-12-13T10:00:00Z",    // optional RFC3339 or epoch ms; default = receipt time
  "deploymentId": "run-8812",        // optional
  "labels": {"service": "payments-api", "env": "prod"},
  "links": [{"title": "Pipeline", "url": "https://ci.example.com/run/8812"}],
  "repositoryUrl": "https://github.com/acme/payments",
  "commits": ["9f2c1e7", "…"],      // or [{"sha": "…", "repositoryUrl": "…"}]
  "author": "luis.m"
}
```

Unknown fields are ignored. Labels and links follow the limits in [data-model.md](../data-model.md) §3.

## Mapping

Field paths come from the public payload documentation of each tool. The PRD's §9.1 table was not in the repository; where it differs, the implementation should follow the PRD.

### GitHub (`X-GitHub-Event`)

| Event | Condition | kind | deploymentId | repositoryUrl | commits | labels added | message |
|---|---|---|---|---|---|---|---|
| `deployment` | — | `deploy.started` | `deployment.id` | `repository.html_url` | `[deployment.sha]` | `env=deployment.environment` | `deployment.description` or `"<repo> <ref>"` |
| `deployment_status` | `state ∈ {in_progress, queued, pending}` | `deploy.started` | `deployment.id` | `repository.html_url` | `[deployment.sha]` | `env` | `"<repo> <ref> <state>"` |
| `deployment_status` | `state = success` | `deploy.finished` | same | same | same | `env` | same |
| `deployment_status` | `state ∈ {failure, error}` | `deploy.failed` | same | same | same | `env` | same |
| `deployment_status` | `state = inactive` | ignored | | | | | |
| `push` | `ref == "refs/heads/" + repository.default_branch` | `config.change` | — | `repository.html_url` | `commits[].id` (first 20 enriched) | — | head commit message (first line) |
| `release` | `action = published` | `custom` | — | `repository.html_url` | `[]` (tag only) | `version=release.tag_name` | `release.name` or tag |
| `ping` | — | ignored (202) | | | | | |
| anything else | — | ignored (202) | | | | | |

`author` = `sender.login`. Links: `deployment_status.target_url` or `log_url`, `release.html_url`, `compare` (push).

### GitLab (`X-Gitlab-Event`)

| Event | Condition | kind | deploymentId | repositoryUrl | commits |
|---|---|---|---|---|---|
| `Deployment Hook` | `status ∈ {created, running}` | `deploy.started` | `deployment_id` | `project.web_url` | `[short_sha]` (resolved via `commit_url`) |
| `Deployment Hook` | `status = success` | `deploy.finished` | same | same | same |
| `Deployment Hook` | `status ∈ {failed, canceled}` | `deploy.failed` | same | same | same |
| `Push Hook` | `ref == "refs/heads/" + project.default_branch` | `config.change` | — | `project.web_url` | `commits[].id` |
| `Release Hook` | `action = create` | `custom` | — | `project.web_url` | — |
| anything else | — | ignored | | | |

`env` = `environment` (Deployment Hook). `author` = `user.username` / `user_username`.

### Argo CD notifications

The template-supplied body must include the `app` object; the default Grafana-provided template is in the setup instructions. The trigger is read from the body field `trigger`, which the template sets.

| `trigger` | kind | deploymentId |
|---|---|---|
| `on-sync-running` | `deploy.started` | `app.status.operationState.operation.sync.revision` + `app.metadata.name` |
| `on-sync-succeeded`, `on-deployed` | `deploy.finished` | same |
| `on-sync-failed` | `deploy.failed` | same |
| missing or other | ignored | |

Other fields:
- `repositoryUrl` = `app.spec.source.repoURL`.
- `commits` = `[app.status.sync.revision]`.
- Labels: `service=app.metadata.name` (overridable by the template's `labels`), `env` from `labels` if present.
- `rollback`: the template may set the body field `kind: "rollback"` (for example from an `on-rollback` custom trigger), which overrides the trigger-derived kind. Rollbacks are not inferred from history.

### Labels from deliveries

- GitHub and GitLab carry no free-form labels. Only the derived labels above plus the source `defaultLabels` apply.
- Generic and Argo CD may carry `labels`.
- In every format, delivery labels override defaults. `change_*` keys are dropped (FR-018, FR-020).
