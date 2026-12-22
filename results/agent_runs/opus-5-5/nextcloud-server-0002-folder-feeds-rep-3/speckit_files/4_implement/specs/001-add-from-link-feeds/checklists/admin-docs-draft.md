# Admin documentation draft: Add from link and folder feeds

**Purpose**: Notes for the contributor to turn into a page of the Nextcloud administration manual
(`nextcloud/documentation`, section *Files & sharing*). This draft is not part of the server repository's
shipped code.
**Feature**: [spec.md](../spec.md) · [research.md](../research.md) R3 · [settings contract](../contracts/settings.md)

## Settings overview

All settings live in the *Files* app and can be changed in *Administration settings → Files* or with `occ`.
Changes made in the settings page require password confirmation and are written to the audit log.

| Setting (`occ config:app:set files …`) | Type | Default | Meaning |
|---|---|---|---|
| `feeds_link_enabled` | boolean | `true` | Master switch. When off, *Add from link* and folder feeds disappear for everyone, trigger URLs answer 404 and scheduled runs stop. Existing feeds are kept. |
| `feeds_enabled` | boolean | `true` | Folder feeds only. Has no effect while the master switch is off. |
| `feeds_max_file_size` | integer (bytes) | `2147483648` (2 GiB) | Largest file a link or feed may fetch. Allowed range 1 MiB – 50 GiB. |
| `feeds_daily_budget` | integer (bytes) | `10737418240` (10 GiB) | Bytes one user may download per day through links and the feeds they set up. `0` = unlimited. |
| `feeds_min_interval` | integer (seconds) | `3600` | Shortest schedule users may choose: `3600` (hourly), `86400` (daily) or `604800` (weekly). Applies when feeds are created or their schedule is edited; existing feeds keep their schedule. |
| `feeds_internal_hosts` | JSON list | `[]` | Host names that links and feeds may reach on private network addresses (see below). |

Example:

```sh
occ config:app:set files feeds_max_file_size --value=536870912 --type=integer
occ config:app:set files feeds_internal_hosts --value='["nas.example.lan","*.intranet.example"]' --type=array
```

## Which addresses can be reached

- Only `http` and `https` URLs are accepted. URLs with a user name or password in them (`https://user:pass@host/`)
  are refused; users enter sign-in details in the separate fields instead.
- Before every request, including every redirect hop (at most 5), Nextcloud resolves the host and checks **all**
  addresses it resolves to. The connection is then pinned to the checked addresses, so DNS changes between check
  and connection (DNS rebinding) cannot reach other hosts.
- Public addresses are always allowed.
- **Private addresses** (RFC 1918, unique-local IPv6, CGNAT and similar) are only allowed for hosts listed in
  `feeds_internal_hosts`.
- **Loopback, link-local (including cloud metadata such as `169.254.169.254`), unspecified, multicast and
  reserved addresses are always refused**, even when listed and even when `allow_local_remote_servers` is
  enabled. Use a host name that resolves to the server's LAN address if a service on the Nextcloud machine
  itself must be reachable.
- Addresses embedding an IPv4 address (IPv4-mapped, NAT64, 6to4, Teredo) are judged by the embedded address.
- Other outbound requests of Nextcloud (app store, federation, previews, …) are not affected by this list.

### Internal host patterns

- `nas.example.lan` matches exactly this host name.
- `*.example.lan` matches any subdomain (`files.example.lan`, `a.b.example.lan`) but **not** `example.lan` itself.
  Add both entries if both are needed.
- Matching is case-insensitive; trailing dots and internationalised names are normalised. IP addresses can be
  listed as well (for example `10.0.0.5`).
- Wildcards elsewhere (`nas*.lan`, `*`), schemes, ports and paths are rejected.
- At most 100 entries.
- Invalid values are rejected both in the settings page and by `occ config:app:set` (the command exits with an
  error and the old value stays).

### Known limitation: HTTP proxy

When Nextcloud is configured to use an HTTP proxy (`proxy` in `config.php`) and the target host is not in
`proxyexclude`, the proxy opens the connection and performs the final DNS resolution. Nextcloud still checks the
addresses it resolves itself before sending the request, but it cannot pin the proxy's connection. If links or
feeds must not reach internal networks through the proxy, restrict the proxy itself, or add the internal hosts to
`proxyexclude` so that Nextcloud connects (and pins) directly. This matches how all other outbound requests behave
with a proxy.

## Size limit and daily budget

- The size limit is checked against the announced size (`Content-Length`) before the download starts and against
  the bytes actually received (after decompression) while downloading. A download that grows past the limit is
  aborted immediately and nothing is stored.
- Before a download starts, Nextcloud reserves `min(maximum file size, remaining budget)` of the user's daily
  budget. When the download finishes, only the bytes actually received are counted and the rest is released.
  Parallel downloads therefore cannot exceed the budget by more than what was reserved.
- When a run does not fit into the remaining budget it is skipped (not counted as a failure) and the creator is
  notified. A link or run that exceeds the budget while downloading is aborted and the partial download is
  discarded; the bytes received still count.
- The budget counts downloads by links the user added and by feeds the user set up (the feed's current creator),
  regardless of whose folder they write to.
- `0` disables the limit, but usage is still recorded so that the statistics stay meaningful.
- The day starts at midnight in the server's `default_timezone` (`config.php`), or UTC when unset.
- Usage rows are kept for 7 days and then removed by a background job.

## Timeouts

- Connection set-up: 30 seconds.
- A download that receives no data for 60 seconds is aborted; a single download may take at most 3 hours.
- Checking a link in the *Add from link* dialog takes at most 15 seconds and never downloads the file.

## Background jobs

Scheduled feeds and links are processed by background jobs, so `cron` should be configured as recommended
(system cron every 5 minutes). With AJAX or webcron, feeds run late. Runs that are still marked as running after
6 hours are reset.

## Logging and privacy

- The audit log (`admin_audit`) records setting changes, feed creation/changes/deletion and every run with
  origin (`schedule`, `manual`, `trigger`), result and the URL with user name, password and query values
  removed.
- Sign-in details and signing secrets are stored encrypted and are never shown again, logged, or included in
  API responses, notifications or activities.
