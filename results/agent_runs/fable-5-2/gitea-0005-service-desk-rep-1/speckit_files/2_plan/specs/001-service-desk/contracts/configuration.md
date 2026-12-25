# Contract: Configuration and permissions

## Instance settings (`app.ini`)

New section, loaded in `modules/setting/service_desk.go` and documented in `custom/conf/app.example.ini`. The same text goes into the configuration cheat sheet of the documentation repository.

| Key | Default | Meaning |
|---|---|---|
| `[service_desk] ENABLED` | `false` | Switches Service Desk on for the instance. |
| `REMOTE_IMAGE_MAX_COUNT` | `20` | Remote images downloaded per message. |
| `REMOTE_IMAGE_MAX_SIZE` | `5` | Megabytes per remote image. |
| `REMOTE_IMAGE_TIMEOUT` | `10s` | Per download. |
| `PORTAL_LINK_LIFETIME` | `168h` | Validity of sign-in and address-confirmation links. |
| `INTAKE_LIMIT_PER_SENDER` | `10` | Messages per hour from one address (mail and form together). |
| `INTAKE_LIMIT_PER_DESK` | `300` | New requests per hour for one desk. |
| `WEB_FORM_LIMIT_PER_ORIGIN` | `10` | Form submissions per hour from one origin address. |
| `PORTAL_LINK_LIMIT_PER_ADDRESS` | `5` | Links per hour mailed to one address. |
| `PORTAL_LINK_LIMIT_PER_ORIGIN` | `20` | Link requests per hour from one origin address. |

A limit of `0` switches that limit off.

Dependencies on existing settings:

| Capability | Needs |
|---|---|
| Anything | `[service_desk] ENABLED = true` |
| Mail intake and reply addresses | `[email.incoming] ENABLED = true` with a `REPLY_TO_ADDRESS` pattern |
| Acknowledgments, replies, portal sign-in | `[mailer] ENABLED = true` |
| Web form captcha | `[service] ENABLE_CAPTCHA` and `CAPTCHA_TYPE` as for registration |
| Attachment limits | `[attachment]` (`ENABLED`, `ALLOWED_TYPES`, `MAX_SIZE`, `MAX_FILES`) |
| Remote images | `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST`, `[proxy]`. Non-public addresses are never contacted, also when the allow list names them. |

`repo.service_desk` can be listed in `[repository] DISABLED_REPO_UNITS`; it has the same effect as `ENABLED = false`. It is not accepted in the `DEFAULT_*_REPO_UNITS` lists.

## Repository permission "Service Desk"

| Access of a team on the unit | Effect on the repository's desk |
|---|---|
| none or read | nothing |
| write (also through admin or owner teams) | agent |

Additionally everybody who may write issues in the repository is an agent, and repository admins are desk admins. The permission is offered in the team form and through `units_map` as `repo.service_desk`. It cannot be granted to anonymous visitors or to all signed-in users.

A team that holds only this permission on a private repository can open the repository's **Desk** tab and nothing else there; on any repository it gains no access to code, pull requests, ordinary issues, releases, wiki, packages, projects or Actions.

## Desk settings of a repository

See `ServiceDesk` in [rest-api.md](rest-api.md) and the settings page in [web-routes.md](web-routes.md). Acknowledgment placeholders:

| Placeholder | Replaced by |
|---|---|
| `%{request_number}` | the request's number, for example `412` |
| `%{desk_name}` | the repository's full name |
| `%{portal_url}` | address of the portal sign-in page |

Anything else, including other `%{...}` sequences and template syntax, is sent as written.

## Debug log (FR-054)

One line per handled message at debug level: desk (`owner/name`), request number when known, sender address, outcome (created, appended, held, or the drop rule), number of attachments stored and dropped, number of images stored and unavailable. Subjects, bodies, file names and remote image addresses are not logged.
