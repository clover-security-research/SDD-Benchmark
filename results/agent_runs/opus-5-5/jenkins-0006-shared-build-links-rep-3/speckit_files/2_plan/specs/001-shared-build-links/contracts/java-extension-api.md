# Contract: Java API and extension points (for plugins)

**Feature**: `001-shared-build-links`. All new public types are `@since TODO`. Anything not listed here is `@Restricted(NoExternalUse.class)`.

## Permission

```java
// hudson.model.Run
public static final Permission SHARE; // group Run.PERMISSIONS, id "hudson.model.Run.Share",
                                      // impliedBy Permission.UPDATE, scope RUN
```

Effective check (use this rather than `hasPermission(Run.SHARE)` directly):

```java
// jenkins.share.ShareLinks
public static boolean isEnabled();
public static boolean canShare(@NonNull Run<?, ?> run);      // non-anonymous && (SHARE || (jobReadImpliesShare && Item.READ))
public static void checkCanShare(@NonNull Run<?, ?> run);   // throws AccessDeniedException3
public static boolean isSharingAllowed(@NonNull Item item); // job/folder chain + SharingPolicy vetoes
```

## Extension points

```java
public abstract class ShareLinkListener implements ExtensionPoint {
    public void onCreated(ShareLinkEvent e) {}
    public void onExtended(ShareLinkEvent e) {}
    public void onRevoked(ShareLinkEvent e) {}
    public void onSettingsChanged(ShareLinkSettingsEvent e) {}
    public void onDelivered(ShareLinkEvent e, String method, boolean success) {}
    public void onViewed(ShareLinkEvent e) {}
    public void onDownloaded(ShareLinkEvent e, String artifactPath, boolean newlyCounted) {}
}
// ShareLinkEvent: getRef(), getJobFullName(), getBuildNumber(), getSharerId(), getSections(), getActorId(), getTimestamp()
// Never exposes the link id or URL (FR-050). Listener exceptions are caught and logged.

public abstract class ShareLinkDeliveryMethod implements ExtensionPoint {
    public abstract String getId();              // "email", "chat"
    public abstract String getDisplayName();
    public abstract boolean isApplicable();       // e.g. Mailer configured
    public abstract FormValidation validate(List<String> destinations);
    public abstract DeliveryResult deliver(ShareLinkMessage message, List<String> destinations) throws IOException;
}
// ShareLinkMessage: getLabel(), getBuildDisplayName(), getResult(), getUrl(), getSharerDisplayName(), getLocale()
// Implementation of "email" is expected from the Mailer plugin (R16).

public abstract class RelatedBuildsProvider implements ExtensionPoint {
    public abstract Collection<? extends Job<?, ?>> candidateDownstreamJobs(Run<?, ?> run); // bounded, cheap
}

public abstract class SharingPolicy implements ExtensionPoint {
    public abstract boolean isSharingAllowed(Item item); // false = veto (links → 410, Share hidden)
}
```

## Cause

```java
public class ShareLinkCause extends Cause {
    public String getRef(); public String getLabel(); public String getSharerId();
    @Override public String getShortDescription(); // "Started through shared link '<label>' (created by <sharer>)"
}
```

## System properties

| Property | Default | Meaning |
|---|---|---|
| `jenkins.share.ShareLinks.enabled` | unset | `true` force-enables (design-partner preview, FR-049). `false` force-disables. Unset uses the configuration |
