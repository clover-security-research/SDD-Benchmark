# Contract: Audit trail and log lines

## Destinations

- Logger: `jenkins.plugincatalog.audit`, level INFO.
- File: `$JENKINS_HOME/logs/plugin-catalog-audit.log`, append-only, UTF-8, one record per line. This feature never truncates or deletes it.

## Record format

One JSON object per line:

```json
{"ts":"2026-12-25T02:00:00.123Z","event":"request.approved","actor":"bob","actorType":"user","objects":{"request":42,"plugin":"git"},"details":{"contentRevision":3,"approvers":["alice","bob"]}}
```

| Key | Content |
|---|---|
| `ts` | UTC, ISO-8601, millisecond precision |
| `event` | one of the names below |
| `actor` | user id, or `SYSTEM` |
| `actorType` | `user` or `system` |
| `objects` | ids of what was affected: `plugin`, `request`, `site`, `action`, `window` |
| `details` | event-specific values |

Encoding rules (FR-053):

- Every string is JSON-encoded with all characters below `U+0020`, `U+007F`, `U+2028` and `U+2029` written as `\uXXXX`. A record therefore never contains a raw line break, whatever the user typed.
- User-supplied text (justification, comment, names, notes) is truncated to 1,024 characters with a trailing `…`.
- URLs appear only in redacted form: no user-info, no token parameter.
- No token, credential or preview excerpt is ever written. Token changes are recorded as the events `site.tokenSet` / `site.tokenCleared` with no value.

## Events (FR-052)

| Event | When | Notable `details` |
|---|---|---|
| `catalog.enabled` / `catalog.disabled` | switch changed | `bootstrappedEntries` |
| `entry.added` / `entry.edited` / `entry.removed` | administrator edit, request approval, dependency | `policy`, `source`, `before`/`after`, `cancelledActions` |
| `request.filed` | request created | `kind`, `plugin`, `version`, `source` |
| `request.edited` | pending request changed | `fields`, `before`/`after` |
| `request.approvalRecorded` | one reviewer approved | `contentRevision` |
| `request.approvalsCleared` | content changed, or approver no longer qualifies at count time | `reason` |
| `request.approved` | second valid approval | `approvers` |
| `request.rejected` | rejection | `comment` |
| `preview.fetched` | source-URL fetch attempted | `destination` (redacted), `state`, `redirects` (redacted hosts) |
| `preview.refused` | destination not allowed or rate limit hit | `destination` (host only), `reason` |
| `site.added` / `site.edited` / `site.deleted` / `site.reordered` / `site.converted` / `site.reassigned` | site management | `fields`, `before`/`after` (redacted) |
| `site.tokenSet` / `site.tokenCleared` | token changed | — |
| `site.changeConfirmed` | pending change confirmed | `changedBy` |
| `action.queued` / `action.cancelled` | queue change | `action`, `plugin`, `trigger`, `parentAction` |
| `window.started` / `window.finished` | run begins/ends (schedule, Apply now, Roll back now) | `trigger`, `changed`, `restartRequested` |
| `window.rejected` | a run was requested while one is in progress | `trigger` |
| `action.result` | each install, upgrade, rollback outcome | `status`, `version`, `location` (redacted), `sha256`, `reason` |

Scheduled windows, policy-driven upgrades and their dependencies use `actor: "SYSTEM"`, `actorType: "system"`.

## Download log line (FR-054)

Logger `jenkins.plugincatalog.MaintenanceRunner`, level INFO, before each download:

```text
Downloading <plugin> <version> from <location>
```

`<location>` is the redacted URL. Plugin id and version come from validated metadata or the approved preview and are restricted to the characters allowed in plugin ids and versions before being logged; anything else fails the action instead of being logged.
