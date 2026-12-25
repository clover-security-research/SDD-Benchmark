# Contract: Read API

`GET <root>/manage/agent-pools/<pool>/api/json` and `/api/xml`. The list is at `<root>/manage/agent-pools/api/json`. Standard Jenkins `depth`, `tree` and `xpath` parameters apply. Requires Overall/Read. Answers are `no-store`.

## Pool

| Property | Who |
|---|---|
| `name`, `description`, `labels`, `ceiling`, `agentCount`, `onlineCount`, `executors`, `remoteFS`, `retentionMinutes`, `utilization24h` | Read |
| `agents[]`, `activity[]`, `bootstrap` | Read, filtered as below |
| `tokens[]` | Maintainer |
| `hookUrl`, `hookSecretSet`, `hookUnreachable`, `permittedHookDestinations` | Maintainer |
| `maintainers`, `permittedLabels`, `permittedNames`, `permittedMoveTargets` | Maintainer |

Contents of `agents`, `tokens`, `bootstrap` and `activity` appear at `depth=1`. A property the caller may not see is absent.

## Nested

- `agents[]`: `name`, `online`, `labels`, `executors`, `enrolledAt`, `tokenNote`, `image`, `keep`, `lastBuild` (only if visible)
- `tokens[]`: `id`, `note`, `prefix`, `createdBy`, `rotated`, `createdAt`, `expiresAt`, `maxUses`, `uses`, `state`, `isDefault`. Never the value or hash
- `bootstrap`: `controllerUrl`, `insecure`, `snippets[]` (`id`, `title`, `content`), and for maintainers `defaultToken` and `defaultTokenExpiresAt`. Others get snippets with a placeholder
- `activity[]`: fields and visibility as in [data-model.md](../data-model.md#activityentry)

Filtering is in the exported getters, so `tree` and `xpath` cannot get around it. Agent secrets and the hook secret are never exported.

Terraform and image pipelines read the current default token with:

```text
<pool>/api/json?tree=bootstrap[defaultToken,defaultTokenExpiresAt]
```
