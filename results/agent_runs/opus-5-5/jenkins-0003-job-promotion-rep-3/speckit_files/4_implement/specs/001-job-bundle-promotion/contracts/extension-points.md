# Contract: Public Extension Points (Java API, `@since TODO`)

Only these two types are public API. Everything else in `jenkins.promotion` is `@Restricted(NoExternalUse.class)`.

## `jenkins.promotion.PromotionListener` (FR-037)

```java
public abstract class PromotionListener implements ExtensionPoint {
    public void onExported(@NonNull PromotionEvent.Exported e) {}
    public void onPullServed(@NonNull PromotionEvent.PullServed e) {}
    public void onImportApplied(@NonNull PromotionEvent.ImportApplied e) {}   // includes failures (outcome)
    public void onRequestOpened(@NonNull PromotionEvent.RequestEvent e) {}
    public void onRequestApproved(@NonNull PromotionEvent.RequestEvent e) {}
    public void onRequestRefreshed(@NonNull PromotionEvent.RequestEvent e) {}
    public void onRequestExpired(@NonNull PromotionEvent.RequestEvent e) {}
    public static ExtensionList<PromotionListener> all() { … }
}
```

Event payloads are immutable. Common fields are `time`, `userId` (or `SYSTEM:<fingerprint>`), `source` (link name + fingerprint, or bundle fingerprint), `destination`, `items` (full names + action), and `outcome` (`APPLIED`, `FAILED(reason)`, `REQUESTED`, …).

Payloads never contain secret values, passphrases or configuration XML. Listener exceptions are caught and logged at `WARNING`; they never affect the operation. Listeners are invoked synchronously after the operation commits.

## `jenkins.promotion.PromotionPermissionCheck` (FR-011, "additional permission by hand")

```java
public abstract class PromotionPermissionCheck implements ExtensionPoint {
    /** Return true if this check is responsible for the given property/element class. */
    public abstract boolean handles(@NonNull Class<?> propertyClass);
    /**
     * Return the permissions (on {@code context}) the user would need to make this change by hand,
     * or an empty set. {@code before} is null for creates.
     */
    @NonNull
    public abstract Set<Permission> requiredPermissions(@NonNull AccessControlled context,
            @CheckForNull Object before, @NonNull Object after);
}
```

**Core fallback (fail closed)**: a change to a property whose class is "sensitive" and that no `PromotionPermissionCheck` `handles` requires `Jenkins.ADMINISTER`. A class is sensitive when either:
- its simple name contains `Authorization` or `RoleBased`; or
- it is listed in the system property `jenkins.promotion.sensitivePropertyClasses` (comma-separated).

A property counts as changed when its XStream XML differs between the target item and the bundle item, or when it is present in only one of them.
