# Contract: Administration Settings and Capabilities

Settings are app config keys in `files_access_requests`, set with `occ config:app:set` or the admin settings section (FR-041 to FR-043). Every setting is read through `IAppConfig`, not `IConfig`, so defaults are explicit in one place.

## App config keys

| Key | Type | Default | Constraint | Spec |
|---|---|---|---|---|
| `enabled` | bool | `yes` | Master switch | FR-041, Target in Assumptions |
| `anonymous_requests_enabled` | bool | Same as sharing by email (`sharebymail` enabled) | Only when email works | FR-041, FR-043 |
| `federated_requests_enabled` | bool | Same as sharing with other servers (federation enabled) | | FR-041, FR-043 |
| `rules_enabled` | bool | `yes` | Hides rule UI and skips rule matching when off | FR-041, FR-030 |
| `expiry_days` | int | `30` | 1 to 90 | FR-009, FR-042 |

Defaults that depend on other apps are computed when the app is installed and written once, so changing the sharing settings later does not silently flip request settings.

Invalid values (for example `expiry_days = 0` or `91`) are rejected by the settings controller with 422 and are not saved (FR-042).

## Occ examples

```
occ config:app:set files_access_requests enabled --value=yes
occ config:app:set files_access_requests expiry_days --value=30
occ config:app:set files_access_requests anonymous_requests_enabled --value=no
```

## Capabilities

The app exposes a capability in `GET /ocs/v2.php/cloud/capabilities` under `files_access_requests`:

```json
{
  "files_access_requests": {
    "enabled": true,
    "anonymousRequests": true,
    "federatedRequests": false,
    "rules": true,
    "expiryDays": 30
  }
}
```

The Files client reads this to decide whether to show the request card and which requester options to offer. The server still enforces every setting on each request (FR-041).

## Audit and events

Changes to these keys are logged in the admin audit log (SC-009, rule changes). Rule creation and removal are logged in the same way.
