# Contract: extension points for plugins

New public Java API in package `jenkins.promotion`, marked `@since TODO`. Everything else in the package is `@Restricted(NoExternalUse.class)`.

## `PromotionListener` (FR-057)

`ExtensionPoint` with no-op default methods, called after the event has completed and been persisted. Exceptions thrown by a listener are logged and do not affect the operation.

| Method | When |
|--------|------|
| `onExported(ExportEvent)` | a bundle was produced (user, root item, item count, whether secrets were included) |
| `onPulled(PullEvent)` | source side: a `bundle` request was served or refused (controller, stated user, items, outcome) |
| `onImported(ImportEvent)` | an apply completed (acting user, destination, origin, items with outcome, request and approver if any) |
| `onRequestOpened(PromotionRequestEvent)` | a promotion request was created |
| `onRequestApproved(PromotionRequestEvent)` | a request was approved, before apply |
| `onRequestClosed(PromotionRequestEvent)` | a request reached `APPLIED`, `FAILED` or `EXPIRED` |

Events expose identifiers, names, times and outcomes. They never expose secret values, passphrases, signatures, nonces or configuration bodies.

## `BundleConfigFilter` (FR-007, FR-008, FR-021)

`ExtensionPoint` naming XML elements of an item's configuration that belong to the controller and must not travel:

- `Set<String> localOnlyElements(Class<? extends Item> type)` — element names removed on export, removed from incoming bundles, and preserved from the existing item on update.

Core registers the folder-stored credentials property. A plugin that keeps controller-local state inside an item's `config.xml` adds its element here.

## `CredentialReferenceInspector` (FR-014, FR-016)

`ExtensionPoint`:

- `Set<String> findReferences(Document config)` — credential IDs a configuration refers to.
- `Availability check(String id, ItemGroup<?> destination, Authentication user)` — `AVAILABLE`, `MISSING` or `UNKNOWN`, answered only with respect to what `user` may use in `destination`.

## Reused, not new

- `jenkins.security.ExtendedReadRedaction` — applied to exports by users without Item/Configure and to the existing side of diffs.
- `hudson.model.listeners.ItemListener`, `SaveableListener` — fire as for by-hand create and update.
- `jenkins.model.identity.InstanceIdentityProvider` — the controller identity.
