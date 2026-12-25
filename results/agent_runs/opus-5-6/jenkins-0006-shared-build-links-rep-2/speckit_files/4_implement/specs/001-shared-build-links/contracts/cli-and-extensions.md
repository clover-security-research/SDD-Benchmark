# Contract: CLI and extension points

## `create-share-link`

```text
java -jar jenkins-cli.jar create-share-link JOB BUILD --label TEXT
    [--sections console,tests,artifacts,related,rerun] [--days N] [--download-limit 1|3|5|10]
```

- `JOB` and `BUILD` are read as in the `console` command; `BUILD` may be a permalink such as `lastBuild`.
- Prints only the URL to standard output. Same service, checks and defaults as REST.
- Exit codes follow `CLICommand`: `0` success, `2` wrong arguments, `3` invalid value or missing job or build, `4` refused state (for
  example sharing off), `6` missing permission or not signed in.

## Extension points (`jenkins.share`)

| Type | Purpose |
|------|---------|
| `ShareLinkListener` | `onCreated`, `onExtended`, `onRevoked`, `onDelivery`, `onRerun` for audit plugins. The event has the reference, job, build, acting user (if known), sharer and sections, never the URL. A failing listener cannot block the operation |
| `SharedTestResultProvider` | `Optional<SharedTestResults> resultsOf(Run<?, ?>)`: counts, cases and case details as plain text. The first provider with a result is used |
| `ShareMailSender` | `getUnavailableReason()` and `send(recipient, subject, body)` |
| `SharePermissions.canShare(Job<?, ?>, Authentication)` | The correct Run/Share check, including the Job/Read default |

## Log

`jenkins.share` logs creation, extension, revocation, delivery and re-runs at `INFO`; views and downloads at `FINE`. Text from users has control
characters escaped.
