# Documentation companion: Service Desk

Text for the documentation repository (`gitea.com/gitea/docs`), which `docs/development.md` requires alongside the code change. Nothing here is read by Gitea.

## Admin guide: Setting up Service Desk

Service Desk lets people without an account write to a repository by email or web form. Each message becomes a request that only the repository's agents can see.

### 1. Switch it on

```ini
[service_desk]
ENABLED = true

[mailer]
ENABLED = true
; your SMTP settings

[email.incoming]
ENABLED = true
REPLY_TO_ADDRESS = incoming+%{token}@example.com
; your IMAP settings
```

- Without `[mailer]`, customers get no acknowledgments, replies or portal sign-in links.
- Without `[email.incoming]`, desks have no email address; the web form still works.
- The mailbox of `REPLY_TO_ADDRESS` must accept sub-addressing (`incoming+anything@example.com`), as for replying to notifications by email.

Restart Gitea afterwards.

### 2. Enable a desk

In the repository, open **Settings → Service Desk** and choose **Enable**. The repository needs the built-in issue tracker. The page then shows the desk's email address, for example `incoming+desk-acme-support@example.com`.

### 3. Give the desk a friendly address

Customers should not have to type the generated address. Forward a normal address to it on your mail server:

1. Create `support@example.com` as an alias or forwarding rule that delivers to the desk address shown on the settings page. Keep the original `To` header; do not rewrite the sender.
2. Add `support@example.com` under **Alias addresses** on the desk's settings page. Gitea then knows the address belongs to the desk and never treats it as a customer.

Replies to customers are sent from the instance's sender address with the repository's name, and carry a reply address that leads back to the request.

### 4. Choose the agents

Agents are everybody who can write issues in the repository, plus teams with the **Service Desk** permission set to *Write*. A team that has only this permission sees the repository's **Desk** tab and nothing else.

### 5. Optional settings per desk

| Setting | Effect |
|---|---|
| Acknowledgment text | Sent for every new request. `%{request_number}`, `%{desk_name}` and `%{portal_url}` are replaced. |
| Web form | A public form at the address shown on the page. Uses the instance's captcha when one is configured. |
| Remote images | Downloads images that HTML mails link to and stores them with the request. Addresses that are not public are never contacted. |
| Escalation targets | Repositories of the same owner in which agents can open an issue for a request. |

### What customers see

Customers follow their requests at `https://gitea.example.com/-/desk` after confirming their address through a mailed link. Users with an account find them under **My requests** once the address is confirmed for the account.

### Webhooks

Repository webhooks do not receive requests unless **Include Service Desk requests** is ticked; internal notes need **Include internal notes** as well. "Send everything" includes neither.

## Configuration cheat sheet: `[service_desk]`

| Key | Default | Meaning |
|---|---|---|
| `ENABLED` | `false` | Switches Service Desk on for the instance. |
| `REMOTE_IMAGE_MAX_COUNT` | `20` | Remote images downloaded per message. |
| `REMOTE_IMAGE_MAX_SIZE` | `5` | Megabytes per remote image. |
| `REMOTE_IMAGE_TIMEOUT` | `10s` | Per download. |
| `PORTAL_LINK_LIFETIME` | `168h` | Validity of sign-in and address-confirmation links. |
| `INTAKE_LIMIT_PER_SENDER` | `10` | Messages per hour from one address (mail and form together). |
| `INTAKE_LIMIT_PER_DESK` | `300` | New requests per hour for one desk. |
| `WEB_FORM_LIMIT_PER_ORIGIN` | `10` | Form submissions per hour from one origin address. |
| `PORTAL_LINK_LIMIT_PER_ADDRESS` | `5` | Links per hour mailed to one address. |
| `PORTAL_LINK_LIMIT_PER_ORIGIN` | `20` | Link requests per hour from one origin address. |

A limit of `0` switches that limit off. `repo.service_desk` can be listed in `[repository] DISABLED_REPO_UNITS`, with the same effect as `ENABLED = false`.
