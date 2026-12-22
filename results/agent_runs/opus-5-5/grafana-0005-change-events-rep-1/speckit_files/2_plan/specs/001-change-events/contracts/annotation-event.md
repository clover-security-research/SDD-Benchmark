# Contract: Change event annotation format

**Feature**: `001-change-events` | Related: [data-model.md](../data-model.md) §3, [research.md](../research.md) R7–R9

Each change event is stored as one org-wide annotation per target org. Hand-built annotations stay valid. Any client can identify change events by the `change` tag plus `data.changeEvent.version`.

## Columns

| Field | Value |
|---|---|
| `dashboardUID` | empty (org-wide) |
| `time` / `timeEnd` | event time (ms) |
| `text` | one-line summary, ≤ 1 KB |
| `tags` | `["change", "change_kind:<kind>", "service:<s>"?, "env:<e>"?, "change_source:<sourceUID>"]` |

Tag value normalisation is applied to `<s>`, `<e>` and `<kind>`:
1. Trim the value.
2. Replace `:`, `,` and control characters with `_`.
3. Cut to 100 runes.

All tags together stay within `[annotations] tags_length`.

## `data` (JSON, ≤ 60 KB)

```json
{
  "changeEvent": {
    "version": 1,
    "id": "01JF3K…",
    "kind": "deploy.started",
    "message": "payments-api v2.14.3",
    "deploymentId": "1234567",
    "labels": { "service": "payments-api", "env": "prod", "team": "payments" },
    "links": [ { "title": "Workflow run", "url": "https://github.com/acme/payments/actions/runs/1" } ],
    "repositoryUrl": "https://github.com/acme/payments",
    "author": "luis.m",
    "commits": [
      { "sha": "9f2c1e7…", "repositoryUrl": "https://github.com/acme/payments",
        "title": "fix retry budget", "author": "luis.m", "additions": 38, "deletions": 12,
        "pr": { "number": 4412, "title": "Fix retry budget", "url": "https://github.com/acme/payments/pull/4412" } }
    ],
    "source": { "uid": "6b1e…", "title": "payments-ci", "type": "github", "ownerOrgId": 1 },
    "format": "github",
    "formatEvent": "deployment",
    "test": false,
    "receivedAt": "2026-12-13T10:00:00.123Z",
    "rawRef": { "orgId": 1, "eventId": "01JF3K…" },
    "enrichment": {
      "status": "done",
      "updatedAt": "2026-12-13T10:00:01Z",
      "errors": [ { "sha": "…", "host": "github.kestrel.internal", "message": "403 {\"message\":\"Resource not accessible by integration\"…} (token [REDACTED])" } ]
    },
    "notes": [ "No silence created: event has no service label" ],
    "silences": [ { "orgId": 1, "silenceId": "a1b2…", "endsAt": "2026-12-13T10:15:00Z" } ]
  }
}
```

**Never present in `data`**:
- the ingest key or ingest URL
- the source `metadata.name` or namespace
- signing secrets or the enrichment token
- request headers

`ownerOrgId` is a numeric org ID, kept so the UI can decide whether to offer **Copy as curl**.

## Text rendering

`text` is generated server-side:

```text
<service or source title> <version label if any> · <head commit title> (#<pr>) · +<additions>/−<deletions> · <verb> by <author>
```

Missing parts are omitted. `<verb>` depends on the kind:

| Kind | Verb |
|---|---|
| `deploy.started` | deploying |
| `deploy.finished` | deployed |
| `deploy.failed` | failed |
| `rollback` | rolled back |
| `config.change` | changed |
| `flag.change` | flipped |
| `custom` | the message |

The frontend escapes `text` and `data` when rendering. Link URLs other than `http`/`https` are dropped at ingest.
