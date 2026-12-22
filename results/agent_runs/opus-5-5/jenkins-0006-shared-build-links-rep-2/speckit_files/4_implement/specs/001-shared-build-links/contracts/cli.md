# Contract: CLI commands

Both commands are `@Extension` subclasses of `hudson.cli.CLICommand` in package `jenkins.share`, use
args4j, and authenticate like every other CLI command.

## `create-share-link`

```text
java -jar jenkins-cli.jar -s <url> -auth <user>:<token> create-share-link JOB BUILD#
     -label <text>                 (required)
     -section CONSOLE|TESTS|ARTIFACTS|RELATED|RERUN   (repeatable, at least one)
     ( -days 1|7|14|30 | -until yyyy-MM-dd )          (exactly one)
     [-download-limit 1|3|5|10]
     [-editable-param NAME]        (repeatable, requires -section RERUN)
```

- `JOB` is the job full name. `BUILD#` is a build number or a permalink (`lastSuccessfulBuild`, …),
  resolved as in `console`/`set-build-description`.
- Permission and validation are identical to `POST share-build/create`
  ([sharer-rest.md](./sharer-rest.md)), through `SharedLinkService.create`.
- Delivery options are not offered on the CLI.

| Outcome | stdout | stderr | exit code |
|---|---|---|---|
| Created | link URL + newline | — | `0` |
| Validation failure (e.g. lifetime beyond maximum) | — | localised message | `3` (`IllegalArgumentException`) |
| Permission denied | — | `ERROR: … is missing the Run/Share permission` | `6` |
| Job or build not found | — | message | `3` |
| Feature disabled or sharing off for job | — | message | `1` (`IllegalStateException`) |

## `revoke-share-link`

```text
java -jar jenkins-cli.jar … revoke-share-link REF [REF…]
```

- `REF` is the non-secret reference shown in lists.
- Permission: the sharer of the link (with Run/Share), Item/Configure on its job, or Administer.
  This matches FR-045.
- Exit `0` when every listed link was revoked. Unknown refs are reported on stderr and give exit
  `3`.
