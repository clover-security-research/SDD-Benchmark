# Contract: Enterprise Extension Points

Interfaces live in `pkg/services/pluginsintegration/pluginhub`. The versions in this repository are bound in `pluginsintegration.WireExtensionSet`, so Enterprise can replace them. Signatures are indicative; the obligations are the contract.

```go
type AccountProvider interface {
	Current(ctx context.Context) (Account, Stack, error)
}

type StackDirectory interface {
	Stacks(ctx context.Context, account Account) ([]Stack, error)
}

type AuditSink interface {
	Publish(ctx context.Context, event AuditEvent) error
}
```

`CatalogStore` covers the account-scoped tables in [data-model.md](../data-model.md).

## Obligations

**`AccountProvider`**
- Derives the account from trusted server identity, never from request input.
- Returns an error when it cannot be sure. Callers then refuse the action.
- Maps account roles to `plugins.catalog:*` in the global organization only.

**`StackDirectory`**
- Returns only stacks in the given account.
- Is used for display and rollout status. It never grants access.

**`CatalogStore`**
- Isolates accounts, including against incorrect identifiers.
- Applies status changes atomically by comparing `revision`.
- Enforces uniqueness of plugin ID and version, and immutability after submission.
- Writes the audit event in the same transaction as the account change it describes.
- Accepts audit events forwarded by stacks, ignoring repeats of the same `event_uid`.
- Keeps credentials encrypted at rest, sends them only over authenticated, encrypted connections, and returns them only for an approved install.
- Distinguishes "not found" from "unavailable". Treating an outage as missing data could remove or unblock plugins.

**`AuditSink`**
- May fail or be slow without affecting the action, because the database record is authoritative.

## Trust

Stacks do not rely on the catalog's word that content is safe. Each stack verifies checksums, signatures and files itself. A remote catalog is still trusted for which keys an account accepts and which entries are approved, so its connection must be authenticated in both directions.

## Conformance

This repository provides a reusable test suite for `CatalogStore`. Every implementation must pass it, including tests for account isolation, conflicting decisions and lease expiry.

| Implementation here | Behaviour |
|---|---|
| `LocalAccountProvider` | One account and one stack for this deployment |
| `LocalStackDirectory` | That stack only |
| `SQLCatalogStore` | Grafana's own database |
| `NoopAuditSink` | Nothing beyond the database record |
