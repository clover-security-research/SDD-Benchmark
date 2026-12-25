# Contract: extension points

## `jenkins.promotion.PromotionListener` (public `ExtensionPoint`, `@since TODO`)
```java
public abstract class PromotionListener implements ExtensionPoint {
    /** Called after a successful atomic apply, once per created/updated item. */
    public void onItemImported(PromotionEvent event) {}
    public static ExtensionList<PromotionListener> all();
}
// PromotionEvent: item (Item), action (CREATED|UPDATED), importedBy (String user id),
// approver (@CheckForNull String), origin (UPLOAD|LINK|HANDOFF) + originDescription, requestId (@CheckForNull)
```
Not called for unchanged items or rolled-back imports. Listener exceptions are logged and do not affect the import.

## `jenkins.promotion.PromotionMetricsListener` (restricted to bridging, `@Restricted(Beta)`)
Callbacks for: `bundleExported`, `itemImported(created|updated)`, `pullCompleted(success)`, `requestOpened|Approved|Expired`, `previewToApply(Duration)`.
