# Documentation Draft: Audit Compliance

Text for a companion pull request in the documentation repository, https://gitea.com/gitea/docs. The event format and catalog pages are the tables in [contracts/event-format.md](contracts/event-format.md) and [contracts/event-catalog.md](contracts/event-catalog.md).

## Enable compliance mode

Compliance mode records every privileged action, protects the log against changes made in the database and refuses actions it cannot record.

```bash
gitea generate secret AUDIT_INTEGRITY_KEY
```

```ini
[audit]
COMPLIANCE_MODE = true
INTEGRITY_KEY = <printed key>
```

All instances of a cluster need the same settings and key. Restart Gitea afterwards.

**Back up the key** in another place than the database. Without it, events recorded so far can no longer be verified. After a key change, older events are reported as unverifiable, not as valid.

Events from before compliance mode stay readable. They are listed as recorded without protection.

## Read and export events

Site administrators find all events under **Site Administration → Audit**, organization owners those of their organization under **Settings → Audit**. The API offers the same under `/admin/audit/events` and `/orgs/{org}/audit/events`. Results are pages linked by the `Link` header, there is no total count.

An export is complete only if its last line has the type `export_end`. Exports are recorded.

Passwords, tokens, keys and other secrets are replaced by `***`. Site administrators can add names of sensitive fields. URLs only keep the host.

## Stream events

The site and, if allowed, each organization can have one destination.

| Type | Address | Acknowledged |
|------|---------|--------------|
| HTTPS | `https://siem.example.com/gitea` | Yes, by a 2xx response |
| Syslog over TLS | `siem.example.com:6514` | No |

- The certificate must be trusted by the operating system. There is no option to skip this check.
- Private and loopback addresses must be allowed by `[security] ALLOWED_HOST_LIST`. Redirects are not followed.
- Events are sent in order and at least once. **Receivers must discard duplicates by `id`.**
- After a failure Gitea retries, at least every five minutes. Nothing is lost while the events are stored. Administrators or owners are notified when a destination stays unreachable.
- An event the destination keeps rejecting is skipped after 10 attempts. Skipped events are counted as a gap and recorded.
- When a destination is removed or replaced, the old one receives the pending events for up to 24 hours.
- Syslog has no acknowledgments, so events can be lost with a connection. Gitea sends the last batch again after a reconnect. Use HTTPS where every event must arrive.

## Retention and legal holds

Once compliance mode was enabled, the retention chosen in the site administration replaces `[audit] RETENTION_DAYS`. It can't be shorter than `[audit] MIN_RETENTION_DAYS`, 90 days by default.

A legal hold keeps the events of an organization, a user or a period regardless of their age. Organization owners can't see holds.

Shortening the retention and lifting a hold take effect after 7 days. All site administrators are notified and can cancel the change until then.

Both stay in force when compliance mode is switched off.

## Verify the log

Use **Site Administration → Audit → Integrity** or the command line:

```bash
gitea admin audit checkpoint --output checkpoint.json
gitea admin audit verify --checkpoint checkpoint.json
```

| Exit code | Meaning |
|-----------|---------|
| 0 | Passed |
| 1 | Failed, or could not run |
| 2 | Unverifiable, because events were recorded with another key |

### Limits

- The log is tamper-evident, not tamper-proof. Verification shows that events were altered, removed or inserted, but does not restore them.
- Removing the newest events together with the stored head is only detected with a newer checkpoint. Create checkpoints regularly and store them where administrators of Gitea can't change them. A site destination receives them automatically.
- Whoever has both the integrity key and write access to the database can forge the log. A destination outside their control is the only protection.
- Events from before compliance mode are not protected.

## Restore a backup

The log then ends at the time of the backup. Verification with a later checkpoint reports it as truncated, which is correct. Keep the received or exported events for the missing period, and create a new checkpoint after restoring.

## When recording fails

- Changes that can't be recorded are refused with an error, for example because the database is full. Fix the database and repeat them.
- Actions that can't be undone, such as a failed sign-in, are kept in `audit-spool` in the `APP_DATA_PATH` and recorded later with `"late": true`. Include this directory in backups and do not edit it.
- Files ending in `.rejected` were not written by Gitea or were written with another key. Investigate them before deleting them.
