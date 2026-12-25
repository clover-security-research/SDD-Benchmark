# Contract: occ commands

**Feature**: 001-legal-hold-ediscovery | **Requirements**: FR-044, FR-047 | **Research**: [R-16](../research.md)

Commands are registered under the `legal_hold:` namespace, following `apps/files_reminders/lib/Command/ListCommand.php`. Each command runs as an administrator and uses the same services as the REST API, so the access rules and case-log writes are the same.

## `legal_hold:case:list`

Lists cases.

```text
occ legal_hold:case:list [--status=open|closed|all] [--output=table|json]
```

Output fields: `id`, `name`, `matterNumber`, `ownerUid`, `status`, `custodianCount`, `createdAt`, `closedAt`.

## `legal_hold:custodian:list`

Lists the custodians of one case.

```text
occ legal_hold:custodian:list <caseId> [--output=table|json]
```

Output fields: `userUid`, `holdType`, `addedAt`, `lastNoticeAt`, `acknowledgedAt`, `removedAt`.

Exit code `1` if the case does not exist.

## `legal_hold:held:list`

Lists accounts that are currently held (derived, see data-model.md).

```text
occ legal_hold:held:list [--output=table|json]
```

Output fields: `userUid`, `caseIds`, `holdTypes`, `preservedBytes`.

## `legal_hold:metrics`

Prints the FR-047 metrics. No data leaves the instance (R-16).

```text
occ legal_hold:metrics [--output=table|json]
```

Fields: `openCases`, `heldAccounts`, `preservedBytes`, `medianSearchSeconds` per provider, `incompleteCustodianShare`, `deliveriesPerDestinationType`.

The command refuses to run unless the instance has the opt-in config key `legal_hold.metrics_opt_in` set to `true`. Without it, it prints the reason and exits `1`.

## Exit codes (all commands)

| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | Entity not found, or opt-in not set (metrics) |
| 2 | Invalid option value |
