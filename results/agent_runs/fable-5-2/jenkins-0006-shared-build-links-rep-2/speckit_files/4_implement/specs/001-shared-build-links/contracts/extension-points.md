# Contract: Extension points for plugins

Public Java API added in package `jenkins.share`. Marked `@Restricted(Beta.class)` and `@since TODO` for the first release. Everything else in the package is `@Restricted(NoExternalUse.class)`.

Signatures are indicative; exact generics and nullability annotations follow core conventions (`@NonNull`, `@CheckForNull`).

## `SharedBuildLinkListener` — the documented notification point (FR-067)

```java
public abstract class SharedBuildLinkListener implements ExtensionPoint {
    public void onCreated(SharedBuildLinkEvent event) {}
    public void onExtended(SharedBuildLinkEvent event) {}
    public void onRevoked(SharedBuildLinkEvent event) {}
    public void onDelivered(SharedBuildLinkEvent event, DeliveryOutcome outcome) {}
    public void onRerun(SharedBuildLinkEvent event, int newBuildNumber) {}
}
```

`SharedBuildLinkEvent` (immutable): `getReference()`, `getJobFullName()`, `getBuildNumber()`, `getLabel()`, `getSections()`, `getActorId()` (the acting user; `null` for a holder-triggered re-run), `getSharerId()`, `getExpiresAt()`, `getTimestamp()`.

`DeliveryOutcome`: `getKind()` (email / chat), `getDestinationSummary()` (webhook host, or number of recipients), `isSuccess()`.

Guarantees:

- The link identifier, the link address and full webhook addresses are **never** passed to listeners.
- Listeners are called after the change is persisted, outside the link's lock; an exception from a listener is logged and does not affect the operation or other listeners.
- Views and downloads are not notified (they are counted, FR-068).

## `SharedTestResultsProvider` — supplies the Tests section

```java
public abstract class SharedTestResultsProvider implements ExtensionPoint {
    /** Null if this provider has no test results for the build. */
    @CheckForNull public abstract SharedTestSummary getSummary(@NonNull Run<?, ?> build);
    /** One case of that build by the id given in the summary; null if unknown. */
    @CheckForNull public abstract SharedTestCase getCase(@NonNull Run<?, ?> build, @NonNull String caseId);
}
```

- `SharedTestSummary`: totals (total, failed, skipped, passed), duration, and a list of `SharedTestCaseRef` (`id`, `suiteName`, `name`, `status`, `durationSeconds`). `id` must be stable for the build and URL-safe.
- `SharedTestCase`: the ref plus `errorDetails`, `stackTrace`, `stdout`, `stderr` — all plain text.
- A provider must return data for the given build only: no history, no links, no objects that expose other builds (FR-018). Returned text is rendered escaped.
- Called under the system identity. The first provider returning non-null wins.
- Core ships no implementation. With none installed, Tests does not apply to any build.

## `SharedLinkMailer` — supplies email delivery

```java
public abstract class SharedLinkMailer implements ExtensionPoint {
    /** True if outgoing mail is installed and configured well enough to try. */
    public abstract boolean isConfigured();
    /** Sends one plain-text message to each recipient individually. */
    public abstract void send(@NonNull Collection<String> recipients,
                              @NonNull String subject,
                              @NonNull String plainTextBody) throws IOException;
}
```

- Core ships no implementation. With none configured, the email option is not offered and REST/CLI requests asking for email are refused (`email-unavailable`).
- The body contains the link address; implementations must not log it.

## `SharingRestriction` — where sharing is switched off

```java
public abstract class SharingRestriction implements ExtensionPoint {
    /** True if sharing is switched off at exactly this item (not its ancestors). */
    public abstract boolean isSharingDisabled(@NonNull Item item);
}
```

- Core walks from the job through every ancestor `Item` and asks every registered restriction at each level.
- Must be fast and side-effect free; it runs on every holder request.
- Core implementations: the job property, and the per-item switch file for item groups.

## Existing extension points the feature implements (not new API)

| Extension point | Implementation | Purpose |
|-----------------|----------------|---------|
| `UnprotectedRootAction` | `SharedBuildLinkRootAction` | `/share/…` |
| `TransientActionFactory<Run>` | `ShareRunActionFactory` | Share entry and link list on builds |
| `TransientActionFactory<Job>` / `<AbstractItem>` | `SharedLinksItemActionFactory` | Shared links tab / folder switch |
| `ManagementLink` | `SharedBuildLinksManagementLink` | Administration page |
| `GlobalConfiguration` | `SharedBuildLinksConfiguration` | Settings |
| `OptionalJobProperty` | `DisableSharingJobProperty` | Job switch |
| `UserProperty` | `RecentWebhooksProperty` | Last five webhooks |
| `RunListener`, `ItemListener` | `SharedBuildLinkLifecycle` | Delete, rename, send-when-finished, downstream index |
| `CLICommand` | `CreateShareLinkCommand` | CLI |
| `CrumbExclusion` | `HolderRerunCrumbExclusion` | Holder re-run POST only |
| `Telemetry` | `SharedBuildLinksTelemetry` | Aggregate usage figures |
| `PeriodicWork` | `SharedBuildLinkMaintenance` | Counter flush, removal of ended links, cache trim |
