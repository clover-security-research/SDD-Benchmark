# Contract: Extension points and settings

- `jenkins.share.ShareLinkListener` (`ExtensionPoint`): `onCreated`, `onExtended`, `onRevoked`, `onDelivery(ShareLinkEvent)`; events carry job, build, sharer, sections and non-secret `ref` only.
- `ShareLinks` settings via Manage Jenkins → Shared Build Links: enable, max lifetime (1–180), per-section switches, destination allowlist, rerun limits.
- System property `jenkins.share.ShareLinks.enabled=true` enables on upgraded controllers.
- Permission `Item.SHARE` ("Share", implied by `Item.READ`).
- Build cause `jenkins.share.ShareLinkCause`.
