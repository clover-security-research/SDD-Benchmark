# Contract: `create-share-link`

```text
java -jar jenkins-cli.jar -s <root URL> create-share-link JOB BUILD
     --label TEXT
     [--sections console,tests,artifacts,related,rerun]
     [--days N | --expires DATE-TIME]
     [--download-limit 1|3|5|10]
```

- `JOB` and `BUILD` are resolved as in other build commands. Jobs the user can't see are reported as nonexistent.
- Without `--sections`, only Summary is shared. Without `--days` or `--expires`, the default lifetime applies.
- Output: the link's address and a newline on standard output, nothing else. Messages go to standard error.
- Delivery isn't available from the CLI; use REST.
- All rules are enforced by the same service as [REST](management-http.md).

| Exit code | Meaning (standard `CLICommand` codes) |
|---|---|
| 0 | Created |
| 2 | Invalid arguments |
| 3 | Job or build not found, or a value was rejected |
| 4 | Sharing is disabled, root URL missing, or section unavailable |
| 6 | Permission missing |
