# Contract: Java Extension Points (public API for plugins)

These are new public types in `jenkins.promotion`. Each one carries `@since TODO`, following the core convention. Everything else in the feature is `@Restricted(NoExternalUse.class)`.

## `PromotionListener` (FR-034)

```java
public abstract class PromotionListener implements ExtensionPoint {
    public void onRequested(PromotionEvent e) {}
    public void onApproved(PromotionEvent e) {}
    public void onApplied(PromotionEvent e) {}
    public void onFailed(PromotionEvent e) {}
    public void onExpired(PromotionEvent e) {}
    public static ExtensionList<PromotionListener> all();
}
```

`PromotionEvent` is immutable and has these getters:

- `getImportId()`
- `getRequestId()` (nullable)
- `getDestination()`
- `getItems()` (a list of `{fullName, action}`)
- `getActingUserId()`
- `getRequesterId()` (nullable)
- `getApproverId()` (nullable)
- `getOrigin()` (`PromotionOrigin`: type, link name or file SHA-256, source fingerprint)
- `getOutcomeMessage()`

It never carries secrets or configuration content.

Listeners are called through `jenkins.util.Listeners.notify` **after** the transaction commits or rolls back, so one listener's exception is logged and does not affect the others.

## `BundleReferenceInspector` (FR-006, FR-009)

```java
public abstract class BundleReferenceInspector implements ExtensionPoint {
    /** Inspect one incoming item configuration; add warnings or blocking reasons to the row. */
    public abstract void inspect(InspectionContext ctx, PreviewRowBuilder row);
}
```

`InspectionContext` exposes:

- the destination `ItemGroup`;
- the incoming XML as a read-only DOM, with secret placeholders still in place;
- the existing item, which may be null;
- the manifest.

Core implementations are `PluginVersionInspector`, `LabelExpressionInspector` and `CredentialsIdInspector`.

## `CredentialsIdResolver` (FR-006)

```java
public abstract class CredentialsIdResolver implements ExtensionPoint {
    /** @return true if a credential with this id is visible to items at {@code context}. */
    public abstract boolean exists(@NonNull ItemGroup<?> context, @NonNull String credentialsId);
}
```

When no implementation is present, the preview shows `CREDENTIALS_UNCHECKED`. The `credentials` plugin is expected to implement this outside this repository.

## `BundleImportGuard` (FR-010, edge case on folder-level permission settings)

```java
public abstract class BundleImportGuard implements ExtensionPoint {
    /** @return blocking reasons (empty = allowed) for applying {@code incomingXml} over {@code existing}. */
    public abstract List<String> check(@CheckForNull Item existing, @CheckForNull String currentXml,
                                       @NonNull String incomingXml, @NonNull Authentication auth);
}
```

Core ships `ViewChangeGuard`, which requires `View.CREATE`, `View.CONFIGURE` and `View.DELETE` for added, changed and removed folder views. Authorization plugins add guards for their folder properties.

## Existing extension points that fire unchanged

- `ItemListener.fireOnCreated` and `fireOnUpdated` (through `createProjectFromXML` and `updateByXml`).
- `SaveableListener.fireOnChange` (item `config.xml`; `promotion.xml` settings).
- `ExtendedReadRedaction` (used for exports without Item/Configure and for diffs).
