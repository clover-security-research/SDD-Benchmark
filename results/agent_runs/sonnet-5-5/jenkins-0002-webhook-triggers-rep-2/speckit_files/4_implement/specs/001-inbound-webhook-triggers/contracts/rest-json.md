# Contract: JSON endpoints (Read permission)

Base: `/job/<name>/webhooks/`. Responses never contain secrets or credential headers.

| Method and path | Permission | Result |
|---|---|---|
| `GET api/json` | Read | `{hooks:[Hook...]}` |
| `GET <hookName>/api/json` | Read | One hook, with owner and activity |
| `GET <hookName>/deliveries/api/json?limit=&before=` | Read | `{deliveries:[Delivery...]}` with the same detail as the expanded UI |
| `POST create` | Configure | Hook, plus the secret **once** |
| `POST <hookName>/configure`, `/enable`, `/disable`, `/delete` | Configure | |
| `POST <hookName>/regenerate-secret` | Configure | New secret, once |
| `POST <hookName>/take-ownership` | Configure and Build | |
| `POST <hookName>/deliveries/<id>/redeliver` | Build | New delivery `<id>-r<n>` |
| `POST convert-remote-token` | Configure and Build | Hook, plus the secret once |
| `GET /manage/webhooks/metrics` | Administer | Counters (see D15) |

All `POST`s require a crumb and are `@RequirePOST`.

## Hook (JSON)

`{id, name, preset, url, enabled, events[], refPattern, mappings[{parameter,path}], alsoStart[], callbackUrl, owner, createdBy, createdAt, editedBy, editedAt}`

There is no `secret` field. `url` is the relative receiver path.

## Delivery (JSON)

`{id, receivedAt, sourceIp, event, outcome, reason, headers{name:value|"[redacted]"}, query, body, mappedParameters[{name,value,source,resolved}], builds[{job,number,url}], skipped[{job,reason}], callback{url,status,latencyMs,responseExcerpt,attempts,note}, redeliveryOf, requestedBy}`

Rejections: `403` for a missing permission, `400` for validation errors (bad JSONPath, a 21st hook, an owner supplied in input, an also-start job the editor cannot build), `404` for an unknown hook or delivery.

## Configuration import/export

Hooks are serialized by `WebhookJobProperty` in `config.xml` (secret encrypted). Any `owner` value in imported XML is ignored (data-model, HookState).
