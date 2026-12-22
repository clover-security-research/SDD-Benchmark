# Gitea Apps settings

Set these options in the `[apps]` section of `app.ini`.

| Option | Default | Description |
| --- | --- | --- |
| `ENABLED` | `true` | Enable app registration, installations, and app credentials. |
| `PERSONAL_REGISTRATION_ENABLED` | `true` | Let users register apps owned by their personal accounts. |
| `OWNER_LIMIT` | `100` | Maximum number of app registrations per account. |
| `LOGO_SIZE_LIMIT` | `1 MiB` | Maximum download size when fetching an app logo. |
| `INSTALLATION_TOKEN_LIFETIME` | `1h` | Installation token lifetime. Values greater than one hour are capped at one hour. |
| `DELEGATED_TOKEN_LIFETIME` | `8h` | Delegated access token lifetime. |
| `REFRESH_TOKEN_LIFETIME` | `720h` | Delegated refresh token lifetime. |
