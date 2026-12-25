# Contract: Remote API (read-only)

Covers FR-050, FR-052. Served by the standard remote API in its JSON and XML forms, with the usual `depth` and
`tree` parameters. Requires read access. There are no state-changing remote-API calls beyond the page actions in
[web-ui.md](./web-ui.md) and the enrollment endpoint.

## `GET /agent-pools/api/json`

```json
{
  "pools": [
    { "name": "gpu-prod", "description": "…", "labels": ["gpu", "linux"],
      "agentsOnline": 12, "agentCount": 14, "ceiling": 40,
      "url": "https://jenkins.example.com/agent-pools/gpu-prod/" }
  ]
}
```

## `GET /agent-pools/<pool>/api/json?depth=1`

| Property | Reader | Maintainer / admin | Content |
|---|---|---|---|
| `name`, `description`, `labels`, `agentsOnline`, `agentCount`, `ceiling` | ✔ | ✔ | Overview |
| `utilization` | ✔ | ✔ | busy and total executors over the last 24 hours |
| `statistics` | ✔ | ✔ | enrollments over time, refusals by reason, hook response-time buckets, mean time from enrollment to first build |
| `agents[]` | ✔ | ✔ | name, online, labels, executors, enrolledAt, tokenNote, image, lastBuild, keep |
| `bootstrap` | ✔ | ✔ | controller address, warnings, and the four snippets — **always** with the token placeholder |
| `activity[]` | redacted | full | see below |
| `tokens[]` | `null` | ✔ | note, prefix, createdBy, rotatedAutomatically, createdAt, expiresAt, maxUses, uses, status, defaultToken |
| `settings` | `null` | ✔ | all pool settings; `hook.hasSecret` (boolean) instead of the secret |

`activity[]` for readers: `time`, `type`, `outcome`, `agent`, `tokenNote`, `tokenCreator`, `actor`, `reasonCode`,
and for summaries `count`, `firstTime`, `lastTime`. Maintainers additionally get `sourceAddress`, `facts`,
`labelsApplied`, `labelsIgnored`, `executorsRequested`, `executorsGranted`, `hookUrl`, `hookStatus`,
`hookDurationMs`, `hookExcerpt`, `detail`.

## Guarantees

- No property, for any caller, at any depth, contains a token value, a token hash or the hook shared secret.
- The token placeholder in snippets is the literal `<ENROLLMENT-TOKEN>`.
- The hook address appears only inside `settings` and maintainer-only Activity fields.
- An unknown pool and a switched-off feature both answer "not found".
