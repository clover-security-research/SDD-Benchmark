# Contract: CLI, Pipeline and extension events

**CLI**: `create-share-link JOB BUILD --label TEXT [--sections console,tests,artifacts,related,rerun] [--days N | --expires DATE] [--download-limit 1|3|5|10] [--email ADDR]…`. It prints the link address on stdout. Exit code: 0 on success, otherwise the standard CLI codes for permission (6) or illegal-argument (3). It enforces the same rules as the dialog. A Pipeline step is out of scope for this release, and Pipeline users call the CLI or REST endpoint.

**Extension point `SharedLinkListener`** (`@Restricted(NoExternalUse)` until stabilised): `onCreated`, `onExtended`, `onRevoked`, `onDelivery`. The payload carries job, build, sharer, sections and `ref`, and never the address or webhook URL.

**Log lines** (INFO): `Shared link created ref=<8hex> job=<full name> build=<n> sharer=<id> sections=<…>`. Views and downloads are logged at FINE.
