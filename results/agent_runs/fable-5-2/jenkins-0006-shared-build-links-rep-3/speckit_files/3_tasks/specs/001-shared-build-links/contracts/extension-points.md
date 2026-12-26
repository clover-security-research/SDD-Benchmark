# Contract: Java API added to core

New public API in package `jenkins.sharing`, annotated `@since TODO` per core convention. Everything else in the package is `@Restricted(NoExternalUse.class)`.

## Permission

`hudson.model.Run.SHARE` — group `Run`, scope `RUN`, implied by `Item.CONFIGURE`. Enabled only when the feature is available. Enforced as an explicit requirement only when the administrator restricts sharing (research R6).

## Extension points

### `SharedLinkListener` — audit integrations

```java
public abstract class SharedLinkListener implements ExtensionPoint {
    public void onCreated(SharedLinkEvent event) {}
    public void onExtended(SharedLinkEvent event) {}
    public void onRevoked(SharedLinkEvent event) {}
    public void onDelivered(SharedLinkEvent event) {}   // success or final failure
}
```

`SharedLinkEvent` exposes: reference, job full name, build number, label, sections, sharer id, acting user id, timestamp, and for deliveries the type and outcome. It has no accessor for the link id, address, or any destination. Listener exceptions are logged and never affect the operation.

### `SharedTestResultProvider` — test results for the Tests section

```java
public abstract class SharedTestResultProvider implements ExtensionPoint {
    @CheckForNull public abstract TestSummary getSummary(@NonNull Run<?, ?> run);
}
```

`TestSummary`: total, failed, skipped, and a bounded list of failed tests (name, duration). Plain data only; strings are rendered as text. The Tests section applies to a build when any provider returns non-null. Core ships no implementation.

### `SharedLinkMailSender` — email delivery

```java
public abstract class SharedLinkMailSender implements ExtensionPoint {
    public abstract boolean isAvailable();               // installed and configured
    public abstract void send(@NonNull Collection<String> recipients,
                              @NonNull SharedLinkMessage message) throws IOException;
}
```

`SharedLinkMessage`: subject and plain-text body built by core from the fixed template (label, build, result, link). Core ships no implementation.

## Other public types

- `SharedLinkCause extends hudson.model.Cause` — `getLabel()`, `getSharerId()`, `getReference()`; short description "Started through shared link '<label>' (created by <sharer>)".

## System properties

| Property | Default | Purpose |
|---|---|---|
| `jenkins.sharing.SharedBuildLinks.AVAILABLE` | `false` | Start-up switch for the whole feature until the target release |
| `jenkins.sharing.holder.FragmentCache.maxBytes` | 16 MiB | Memory budget for reused fragments |
| `jenkins.sharing.holder.DownloadLedger.resendWindowBytes` | 4 MiB | Tail of an interrupted response that may be sent once more (0 disables) |

## Changes to existing behaviour

- `jenkins.security.ResourceDomainFilter` also admits paths beginning with `/share/` on the resource address.
- No existing extension point, permission or URL changes meaning.
