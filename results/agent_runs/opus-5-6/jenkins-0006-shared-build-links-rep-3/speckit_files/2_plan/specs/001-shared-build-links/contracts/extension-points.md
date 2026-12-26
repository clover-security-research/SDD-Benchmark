# Contract: Java API and Extension Points

Package `jenkins.share`. New public API is marked `@since TODO`; everything not listed is `@Restricted(NoExternalUse.class)`.

## Permission

`Run.SHARE`: "Run/Share". Plugins must call `SharePermissions.canShare(Run<?, ?>)` and not `hasPermission(Run.SHARE)`, which is false for ordinary readers in the default mode.

## Extension points (`@Restricted(Beta.class)`)

**SharedTestResultSource**: supplies test results.

- `resultsFor(Run<?, ?>)` returns `SharedTestResults` or null if not applicable.
- `SharedTestResults`: totals and cases (`id`, `name`, `status`, `durationMillis`, `errorDetails`, `stackTrace`, `stdout`, `stderr`). Text only, for this build only, with no addresses or history.
- Called as SYSTEM. The first non-null answer is used; the built-in JUnit source comes last.

**SharedLinkMailTransport**: sends email.

- `isAvailable()`
- `send(List<String> recipients, String subject, String plainTextBody)`. Throws `IOException` on failure, which leads to a retry.
- Values are already validated. Implementations must not log the body, which contains the link's URL.

**SharedLinkListener**: for audit plugins.

- `onCreated`, `onExtended`, `onRevoked`, `onDelivered`, `onRerun`, each with a `SharedLinkEvent`: `reference`, `label`, `jobFullName`, `buildNumber`, `actor` (user id or "link holder"), `sections`, `time`.
- Never contains the id, URL, webhook address or recipients.
- Called after the change is saved. Exceptions are logged and ignored.
