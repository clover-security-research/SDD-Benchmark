# Contract: CLI and automation

`share-build JOB BUILD --label TEXT [--section console|tests|artifacts|related|rerun]... [--days N] [--download-limit 1|3|5|10]`

- Prints the link address on stdout. Exit codes follow the CLI convention (0 ok; 3 = illegal argument for bad label, section, or days over the maximum; 6 = permission denied via `AccessDeniedException`).
- Same rules as the dialog: Run/Share required, maximum lifetime, controller-wide section availability.
- Pipelines use the REST contract (`management-api.md`) or this command; no Pipeline step is added in core.
