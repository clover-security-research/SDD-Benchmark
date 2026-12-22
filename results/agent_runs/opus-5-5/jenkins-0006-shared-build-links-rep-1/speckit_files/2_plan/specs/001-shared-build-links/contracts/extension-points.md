# Contract: Java extension points and public API (`jenkins.share`)

All new public types are annotated `@since TODO`. Types that are not meant for plugins are
`@Restricted(NoExternalUse.class)`. The extension points below are the supported API surface for
plugins (JUnit, cloudbees-folder, Mailer, audit plugins).

## `ShareableSection` (ExtensionPoint) — plugin-provided section content

```java
public abstract class ShareableSection implements ExtensionPoint {
    /** Which built-in section this implementation renders (currently only TESTS is delegated). */
    public abstract @NonNull Section getSection();
    /** Called with ACL.SYSTEM2; must not consult the current user. */
    public abstract boolean isApplicable(@NonNull Run<?, ?> run);
    /** Stapler object served at /share/<id>/tests/ (and under related/…). Must expose only view-model data. */
    public abstract @CheckForNull Object getHolderView(@NonNull Run<?, ?> run, @NonNull ShareContext ctx);
    /** Small JSON summary for api/json; must include total/failed/skipped for TESTS. */
    public abstract @NonNull JSONObject toJson(@NonNull Run<?, ?> run, @NonNull ShareContext ctx);
    /** Cache-safety: content must depend only on (run, ctx.effectiveSections, locale). */
}
```

`ShareContext` (final, read-only) gives the link's effective sections, the holder URL base for building
relative links, and whether the page is a related build. It never exposes the `ShareLink` id.

## `SharingPolicy` (ExtensionPoint) — "don't allow sharing"

```java
public interface SharingPolicy extends ExtensionPoint {
    /** @return false to disallow sharing builds of the given item (job or any ancestor ItemGroup). */
    boolean isSharingAllowed(@NonNull Item item);
    static boolean isAllowed(@NonNull Job<?, ?> job) { /* walks job and every ancestor Item; all policies must allow */ }
}
```

Core implementation: `ShareLinksJobProperty`. Expected plugin implementation: a cloudbees-folder
`AbstractFolderProperty`.

## `ShareLinkDeliveryChannel` (ExtensionPoint) — delivery

```java
public abstract class ShareLinkDeliveryChannel implements ExtensionPoint {
    public abstract @NonNull String getId();             // "webhook", "email"
    public abstract @NonNull String getDisplayName();
    public abstract boolean isAvailable();               // e.g. Mailer configured
    public abstract @NonNull FormValidation validate(@NonNull String destination);
    /** Executed off-request on the delivery executor; throw to trigger retry. */
    public abstract void deliver(@NonNull ShareLinkMessage message, @NonNull Secret destination) throws IOException;
}
```

`ShareLinkMessage` contains label, job display name, build display name/number, result and link URL.
It never contains the sharer's credentials. Core implementation: `ChatWebhookDeliveryChannel`. Mailer
plugin implementation: email.

## `ShareLinkListener` (ExtensionPoint) — audit

```java
public abstract class ShareLinkListener implements ExtensionPoint {
    public void onCreated(@NonNull ShareLinkEvent e) {}
    public void onExtended(@NonNull ShareLinkEvent e) {}
    public void onSharedAgain(@NonNull ShareLinkEvent e) {}
    public void onRevoked(@NonNull ShareLinkEvent e) {}
    public void onDelivered(@NonNull ShareLinkEvent e) {}          // includes final failure
    public void onViewed(@NonNull ShareLinkEvent e) {}
    public void onDownloaded(@NonNull ShareLinkEvent e) {}
    public void onSettingsChanged(@NonNull String userId) {}
}
```

`ShareLinkEvent` fields: `ref`, `jobFullName`, `buildNumber`, `sharerId`, `actorId` (null for
holders), `sections`, `timestamp`, and an optional `detail` (e.g. new expiry, delivery channel + status).
**No id, no URL, no webhook destination** (FR-058). Notification goes through `Listeners.notify(…, true, …)`.

## Other public API

| Symbol | Kind |
|---|---|
| `hudson.model.Run.SHARE` | `Permission` (FR-054) |
| `jenkins.share.Section` | enum |
| `jenkins.share.ShareLinkCause` | `Cause` subclass (visible in build causes and `api/json` of the new build as `_class`) |
| `jenkins.share.ShareLinksConfiguration` | `GlobalConfiguration`, `@Symbol("shareLinks")` (JCasC: `unclassified.shareLinks`) |
| `jenkins.share.ShareLinksJobProperty` | `OptionalJobProperty`, `@Symbol("disableSharing")` |
| System property `jenkins.share.ShareLinks.enabled` | boolean override (FR-057) |
| System properties `jenkins.share.SharePageCache.maxBytes`, `jenkins.share.RelatedBuildResolver.maxDepth` / `.maxBuilds` / `.downstreamScanLimit` | tuning; documented in the system properties docs |
