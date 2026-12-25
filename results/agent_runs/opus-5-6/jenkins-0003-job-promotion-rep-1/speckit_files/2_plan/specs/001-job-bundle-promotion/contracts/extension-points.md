# Contract: Java Extension Points

New public API in `jenkins.promotion`, marked `@since TODO` as this repository requires. Every other class in the package is `@Restricted(NoExternalUse.class)`.

| Type | Purpose | Contract |
|---|---|---|
| `PromotionListener` | Audit plugins (FR-046) | `onExported`, `onPulled`, `onImported`, `onRequestOpened`, `onRequestApproved`, `onRequestExpired`. Called after the fact. Exceptions are logged and never undo an import. Events carry users, items, source and time, never secrets or configurations. |
| `PromotionConfigFilter` | Elements that must stay on their controller (FR-006) | `boolean isLocal(String className)`. A matching element is removed on export, refused on import and kept from the target on update. Core supplies the folder credentials property. |
| `CredentialAvailability` | Preview check (FR-013) | `Set<String> findMissing(ItemGroup<?> destination, Set<String> ids)`. Answers only for the IDs given. Core supplies a reflective bridge to the credentials plugin. |
| `AccessControlElement` | Separate call-out of access-control changes (FR-013) | `boolean matches(String className)`. Core supplies the matrix-auth item and folder properties, authorize-project's property and the job's remote trigger token. |

`ExtensionPoint` implementations are found with `ExtensionList.lookup`. If a `PromotionConfigFilter` throws, the export or import is refused; a failing preview check adds a warning that it could not run.
