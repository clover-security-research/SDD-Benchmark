# Contract: Admin settings

Section *Add from link and feeds* in the Files admin settings (`SettingsAdmin.vue`), stored in app config `files` through the existing lexicon (`OCA\Files\ConfigLexicon`) and validated by `BeforeAppConfigSetListener` (reject out-of-range values with a clear message). Keys, types, defaults and ranges: see [data-model.md](../data-model.md#admin-settings-app-config-files-lexicon-entries).

| Behaviour | Rule |
|---|---|
| `add_from_link_enabled = false` | hides New → Add from link and Feeds tab, API returns `404`/`feature_disabled`, queued/scheduled runs exit with `skipped:disabled`, trigger returns `404` |
| `feeds_enabled = false` | same for feeds only; one-off links still work |
| `feeds_internal_hosts` | entries `host.example` or `*.suffix.example`; trimmed, lowercased, IDN-normalised; no scheme, port, path or wildcard elsewhere; invalid lines rejected; `*.x` matches subdomains only (not `x` itself) |
| Limits | `feeds_max_file_size` 1 MB–50 GB, `feeds_daily_budget` ≥ 0, `feeds_min_interval` 1 h–1 week |
| Audit | every change dispatches an audit event (old/new values for non-secret keys) |
| Capabilities | `OCA\Files\Capabilities` exposes `files.add_from_link`, `files.feeds`, `files.feeds_min_interval`, `files.feeds_max_file_size` to the frontend |

Setting changes take effect on the next run.
