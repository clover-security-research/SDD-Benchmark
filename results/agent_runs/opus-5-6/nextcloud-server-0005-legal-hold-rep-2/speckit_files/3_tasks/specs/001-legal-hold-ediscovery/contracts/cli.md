# Contract: Command Line

All commands support `--output=plain|json|json_pretty`. Exit codes: 0 success, 1 failure, 2 invalid input. Listing commands only read.

| Command | Output |
|---|---|
| `occ legalhold:cases [--status=open\|closed]` | ID, name, matter number, owner, status, numbers of members and custodians, created, closed |
| `occ legalhold:custodians <case-id>` | Account, hold type, state, placed, active since, notice state, acknowledged |
| `occ legalhold:accounts` | Held accounts with number of holds, whether expiry is paused, preserved copies and bytes |
| `occ legalhold:stats` | The aggregates of FR-067, without names or identifiers |

Listings include silent holds; people with command-line access can see holds (specification, assumptions).

`occ app:disable legalhold` with unreleased holds prints the number of held accounts and that preservation would stop, changes nothing and returns 2. To proceed: `occ config:app:set legalhold allow_disable --type=boolean --value=true`. The setting is reset when the app is enabled again.
