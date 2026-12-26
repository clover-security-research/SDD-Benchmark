# Contract: Command line

Covers FR-047. Commands are Jenkins CLI commands (`java -jar jenkins-cli.jar -s <url> -auth … <command>` or SSH). Each runs as the authenticated CLI user and enforces the same permissions as the corresponding page in [management-api.md](./management-api.md). When the feature is switched off the commands are not available.

Exit codes follow the existing CLI convention: `0` success, `2` invalid argument or state, `3` bad command-line syntax, `6` permission denied, `1` other error.

## `list-webhooks JOB`

Permission: Item/Read on `JOB`.

Prints one line per hook, tab-separated: `ID  NAME  PRESET  ENABLED  OWNER  URL`. With `--deliveries HOOK` prints that hook's deliveries instead: `SEQ  ID  TIME  SOURCE  EVENT  OUTCOME  REASON`. `--format json` prints the same data as the remote API.

Never prints a secret; redactions, masking and hidden job names are as in the remote API.

## `create-webhook JOB --preset (github|gitlab|bitbucket-cloud|generic) --name NAME [--event EVENT]… [--disabled]`

Permission: Item/Configure on `JOB`.

Creates a hook with the preset's default events (or those given) and default mappings, owned by the CLI user. Prints:

```text
ID: <hook id>
URL: <jenkins-root>/webhook/<hook id>/
Secret: <secret>
```

The secret is printed this one time only. Fails with exit code `2` if the job already has 20 hooks or the name is taken.

Also-start jobs, mappings, patterns and callback address are set through the UI or job configuration.

## `delete-webhook JOB HOOK`

Permission: Item/Configure on `JOB`. Deletes the hook and its delivery history. `HOOK` is the hook ID or its name within the job.

## `redeliver-webhook JOB HOOK DELIVERY`

Permission: Item/Build on `JOB`. `DELIVERY` is the sequence number from `list-webhooks --deliveries`. Prints the new delivery ID. Refusals are as for the Redeliver action (exit code `2` with the explanation; `6` without permission).

## Existing commands

`get-job`, `create-job`, `update-job`, `copy-job` carry hooks as part of job configuration, under the rules in *Job configuration* in [management-api.md](./management-api.md).
