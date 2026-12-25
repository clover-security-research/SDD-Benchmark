# Contract: occ commands of the legal_hold app

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md)

Instance admins use these commands for listing and support (FR-045). They run as the server user with `occ`, so they do not go through web access checks, but they only read data and never change holds, cases or copies. Output is human-readable by default and JSON with `--output=json`, following the conventions of existing `occ` commands.

## `legal_hold:cases:list`

List cases.

```text
occ legal_hold:cases:list [--status=open|closed] [--output=json|plain]
```

Columns: `id`, `name`, `matter number`, `owner`, `status`, `default hold type`, `created`, `closed`.

## `legal_hold:custodians:list`

List the custodians of one case.

```text
occ legal_hold:custodians:list <caseId> [--output=json|plain]
```

Columns: `uid`, `hold type`, `added`, `removed`, `notice sent`, `acknowledged`. Disabled accounts are listed with a `disabled` marker. An account that was deleted from the instance is listed with a `no longer exists` marker, so the admin knows (spec edge case).

Exit codes: `0` on success; `1` if the case does not exist.

## `legal_hold:holds:list`

List the accounts currently on hold.

```text
occ legal_hold:holds:list [--output=json|plain]
```

Columns: `uid`, `held since`, `open cases`. Only accounts with at least one open case are listed (FR-045).

## Notes

- Commands never print credentials, destination endpoints or the content of notices, to keep output safe to paste into tickets.
- Commands are registered in `lib/Command/` and listed in `appinfo/info.xml` under `<commands>`. A PR that adds them includes tests for the output format and exit codes.
