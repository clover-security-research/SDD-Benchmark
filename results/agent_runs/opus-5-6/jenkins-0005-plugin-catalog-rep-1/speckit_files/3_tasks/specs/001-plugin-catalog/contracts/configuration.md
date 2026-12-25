# Contract: Configuration

`PluginCatalogConfiguration` is a `GlobalConfiguration` in the Security category, symbol `pluginCatalog`. The Security page shows `enabled`, `windowSchedule`, `windowTimeZone` and `allowedSourceHosts`; changing them requires Overall/Administer. Entries and sites are edited on the catalog pages.

Expected configuration-as-code form (support itself ships in that plugin's repository):

```yaml
security:
  pluginCatalog:
    enabled: true
    windowSchedule: "H 2 * * 6"
    windowTimeZone: "Europe/Warsaw"
    allowedSourceHosts:
      - "downloads.vendor.example"
    privateSites:
      - uid: "4f0f1d5e-3c55-4c39-8f0b-0f7d1c1b8a11"
        displayName: "northwind-plugins"
        url: "https://repo.northwind.example/update-center.json"
        certificate: "${readFile:/run/secrets/northwind.pem}"
        token: "${NORTHWIND_TOKEN}"
        tokenParameter: "token"
        owner: "priya"
    entries:
      - pluginId: "git"
        source: "private:4f0f1d5e-3c55-4c39-8f0b-0f7d1c1b8a11"
        policy: "LATEST_PATCH"
        approvedVersion: "5.7.0-nw3"
        notes: "Northwind fork"
```

## Rules

- `entries` merge by `pluginId`, `privateSites` by `uid`. Declared fields win; everything not mentioned stays. Removing an item from the file does not delete it.
- `uid` is required for declared sites. A deleted `uid` is refused and logged.
- `source`: `default`, `existing:<id>`, `private:<uid>` or `unassigned`. Source-URL entries are exported read-only (without the link's query) and cannot be declared.
- Exported tokens are `Secret` values and are not readable.
- Setters require Overall/Administer (startup configuration runs as SYSTEM) and are audited only when a value changes.
- Invalid cron, zone, URL, certificate or id rejects the configuration with a message naming the field.

## Permission

| Title | Id | Implied by |
|---|---|---|
| Plugins/Install | `hudson.PluginManager.Install` | `hudson.model.Hudson.Administer` only |

## Existing system properties

- `hudson.model.DownloadService.noSignatureCheck` disables signature checks for private sites too, with a warning on the Sites and request pages.
- `jenkins.security.SystemReadPermission=true` is needed to grant Overall/SystemRead to auditors.
- `hudson.model.UpdateCenter.never` disables refreshes; windows record that existing data was used.

No property weakens address checks, checksum checks or the approval count.
