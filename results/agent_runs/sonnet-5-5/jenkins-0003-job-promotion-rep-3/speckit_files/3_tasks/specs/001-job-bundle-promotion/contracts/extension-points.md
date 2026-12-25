# Extension Points

- `jenkins.promotion.PromotionListener` (`ExtensionPoint`): `onImportCompleted(ImportResult)` with importer, source label, per-item outcomes, request id/approver; failures in a listener are logged and ignored.
- `jenkins.promotion.CredentialIdResolver` (`ExtensionPoint`, optional): `boolean exists(ItemGroup context, String id)`; lets the Credentials plugin report missing IDs for the preview. Default none: IDs are listed as "unverified".
