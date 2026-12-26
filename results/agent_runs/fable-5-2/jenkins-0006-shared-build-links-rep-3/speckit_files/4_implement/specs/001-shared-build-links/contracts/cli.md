# Contract: CLI command `create-share-link`

Implemented by `hudson.cli.CreateShareLinkCommand` (args4j `CLICommand`, `@Extension`). Registered only when the feature is available.

```text
create-share-link JOB BUILD --label LABEL [--sections LIST] (--days N | --expires DATE)
                  [--download-limit N] [--changeable-param NAME]... [--email ADDRESS]...
                  [--webhook-stdin] [--send-when-finished]
```

| Argument | Meaning |
|---|---|
| `JOB` | Job full name |
| `BUILD` | Build number |
| `--label` | Required label |
| `--sections` | Comma-separated: `console,tests,artifacts,related,rerun` (default: none, Summary only) |
| `--days` / `--expires` | Lifetime in days, or an ISO date; exactly one |
| `--download-limit` | 1, 3, 5 or 10 |
| `--changeable-param` | Repeatable; parameter the holder may change |
| `--email` | Repeatable; at most 10 |
| `--webhook-stdin` | Read one chat webhook address from standard input (kept off the command line because it is a secret) |
| `--send-when-finished` | Deliver when the running build completes |

**Behaviour**: runs as the authenticated CLI user and calls the same validation and creation service as the web dialog; no rule is CLI-specific. An unauthenticated or anonymous invocation is refused.

**Output**: on success, exit code 0 and exactly one line on standard output — the link address. Nothing else prints the address.

**Exit codes** (the standard table in `hudson.cli.CLICommand#main`): 0 success; 2 malformed command line (`CmdLineException`: missing label, unknown option, both or neither of `--days`/`--expires`); 3 invalid value (`IllegalArgumentException`: no such job or build, unknown section, lifetime over the maximum, limit not allowed, destination not allowed); 5 feature disabled or sharing turned off for the job (`AbortException`); 6 permission denied (`AccessDeniedException`: not signed in, no create permission, or a requested section not permitted to the caller).
