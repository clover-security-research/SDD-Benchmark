# Contract: occ Commands

Commands live under `apps/service_accounts/lib/Command/` and are registered in the app's
`Application`. They call the same services as the web API, so results match the web flows
(US7 scenario 3).

| Command | Purpose | Requirement |
|---------|---------|-------------|
| `service-account:create <uid> --display-name=<name> --description=<text> --manager=<user> [--manager=group:<gid>]` | Create an account | FR-001 |
| `service-account:convert <uid> --manager=<user> [--manager=group:<gid>]` | Convert an existing account in place | FR-040, US7 scenario 3 |
| `service-account:enable <uid>` / `service-account:disable <uid>` | Change account state | FR-011 |
| `service-account:list [--filter=active\|disabled]` | List service accounts | FR-003 |
| `service-account:rotate-now <uid>` | Run rotation for one account immediately (validation and support; same path as `RotationJob`) | FR-022 |
| `service-account:setting <key> <value>` | Instance settings: `enabled`, `max-token-lifetime-days`, `manager-groups`, `delivery-enabled` | FR-041..FR-044 |

## Rules

- `convert` requires at least one `--manager` user (FR-040). It fails with a non-zero exit code and no change if none is given.
- `convert` keeps files, shares, groups and app passwords, and removes the password hash (FR-040). It is recorded in the admin audit log.
- `create` never accepts a password argument (FR-002).
- Every command checks the same permissions as the web API. The command runs as the system (CLI), so the policy is applied with an admin actor (FR-006).
- Exit codes: `0` success, `1` validation failure (for example no user manager), `2` account not found or already exists.

## Example

```bash
occ service-account:convert scanner --manager=alice --manager=group:it-ops
occ service-account:setting max-token-lifetime-days 180
```
