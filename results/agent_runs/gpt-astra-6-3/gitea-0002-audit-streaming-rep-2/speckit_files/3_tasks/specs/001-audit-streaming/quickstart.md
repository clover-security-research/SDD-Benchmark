# Validation after implementation

Use a disposable checkout with the pinned Go toolchain, Node and pnpm, SQLite, test CA, two TLS receivers with capture and outage controls, and an independent append-only witness. Use synthetic identities and credentials only. From the repository root run:

```sh
make help
make build
go test ./models/audit/ ./services/audit/
make test-integration
make test-e2e
./gitea web
```

Complete local installation. Create a site administrator, owners for A and B, an ordinary user, automation token and runner. Configure the witness and trust roots per the [interfaces](contracts/interfaces.md). Start with default settings. Restart after changing custom/conf/app.ini:

```ini
[audit]
COMPLIANCE = true
```

1. Before enabling, verify legacy behavior and absence of new routes, rows and outbound traffic. Enable, configure both site and A receivers, disable with pending work and restart enabled. Expect preserved state and visible coverage gap without off-period delivery or cleanup.
2. Exercise the [plan](plan.md) operation matrix with success, failure and denial for each applicable actor and entry point. Designate and remove a service account, change visibility, add members and rotate a runner secret. Seed nested aliases, copied test secrets, URL credentials and newline names. Compare all outcomes to the operation ledger. Inspect audit storage, diagnostics, exports and captures for zero leaks or extra messages. Inject append failure and verify rollback, withheld credentials and operator alert.
3. Seed 100,000 events including tied times and a transfer. Compare ordered IDs for combined filters and snapshot export during concurrent inserts. Try cross-scope cursors, revoke ownership mid-export and verify denial without counts. Tighten masking before retry. Check complete and human views. Require four of five investigators to locate and export the requested change independently within five minutes.
4. Send 10,000 events and compare unique IDs by receiver. Require 99% within one minute. Stop A for ten minutes, restart Gitea and restore A at twice input capacity. Require no missing IDs within 15 minutes and uninterrupted site delivery. Exercise invalid certificates, redirects, DNS changes to prohibited addresses, empty probes and replacement. Verify zero prohibited connections, frozen old backlog, accurate health and syslog byte framing with unconfirmed status.
5. Use a controlled test clock and trigger two daily runs around the exact age cutoff. Overlap user, organization and interval holds with pending deliveries. Confirm shortening and release previews, race a hold against cleanup and reconcile exact survivors and permanent receipts against the [model](data-model.md). Verify isolated copies with inserted, changed, removed, reordered and truncated rows at both ends. Check separate results for authorized expiry, disabled chaining and witness outage. Repeat transaction and migration checks on each supported database.
