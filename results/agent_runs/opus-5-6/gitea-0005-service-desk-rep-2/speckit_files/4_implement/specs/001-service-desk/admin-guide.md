# Setting up Service Desk

Draft for the documentation repository. The first part is for repository admins, the second for operators of the instance.

Customers without an account send requests by email or a web form. Your agents answer them on the **Desk** tab of a repository. Only agents can see requests, also in a public repository.

## Enable a desk

The operator must have turned on Service Desk for the instance, see [Instance configuration](#instance-configuration).

1. Open the repository's **Settings → Service Desk** and select **Enable Service Desk**.
2. Copy the address of the desk and send an email to it. The request appears on the **Desk** tab.
3. Optional: add a text for the confirmation that customers receive, or enable the web form and link to it from your website. The form also works for private repositories.

Collect the address again after renaming or transferring the repository. A rename keeps the old address working. A transfer to another owner replaces it, and the new owner has to allow escalation again. Links to the web form contain the repository's name and must be updated after a rename.

## Choose agents

Everyone who can write issues in the repository is an agent. For people who should only handle requests:

1. In the organization, create a team with write permission for **Service Desk** and no other permission.
2. Add the team on the repository's Service Desk settings page.

These agents see the Desk tab, but no code, issues or pull requests. Repositories of a user have no teams; add agents as collaborators.

## Use your own support address

Customers should write to an address like `support@example.com`:

1. Forward `support@example.com` to the address of the desk on your mail server. Use a server-side redirect that keeps the original sender and the `Message-ID`.
2. Enter `support@example.com` under **Public support addresses**, so that it is not added as a participant.
3. Send an email to `support@example.com` and check that the request shows your address as the reporter.

Replies to customers come from the address of the instance and not from your support address.

## Answer requests

- Choose **Reply to customer** or **Internal note** before you send. Replies are emailed to all participants, notes are only visible to agents.
- **Unverified** means that the sender could not be proved. Don't share confidential information based on the name alone.
- A customer's reply reopens a closed request.
- Quick actions such as `/assign @name`, `/label name` and `/close` work in replies and notes, also by email. They never run in text of customers.

## Escalate to other repositories

An owner chooses on the settings page to which repositories requests can be escalated. Agents don't need access to them. The names of these repositories, the state of escalated issues and their later comments become visible to all agents of the desk. People who write there see a notice.

Issues in public repositories are public: check the title and summary before you confirm.

## Webhooks

Requests are not part of "All Events". Choose **Custom Events** and **Desk Requests** to receive them. Contact details and internal notes are never sent, but the text of messages is.

## Instance configuration

```ini
[service_desk]
ENABLED = true

[email.incoming]
ENABLED = true
REPLY_TO_ADDRESS = incoming+%{token}@example.com
TRUSTED_AUTHSERV_IDS = mx.example.com
```

Without `[email.incoming]` only the web form can be used. `[mailer]` is needed for confirmations, replies and portal links. At most 25 characters are allowed before and after `%{token}` in front of the `@`.

### Verify senders

Email senders can be forged. Gitea verifies them with the result that your mail server writes into the `Authentication-Results` header:

1. Let the server check SPF, DKIM and DMARC of incoming mail and add the header.
2. **Let the server remove all `Authentication-Results` headers with its own name from incoming mail first.** Otherwise anyone can pretend to be verified.
3. Set `TRUSTED_AUTHSERV_IDS` to the name at the beginning of the header, for example `mx.example.com`.

If the setting is empty, all email senders are shown as unverified. Requests still work.

### Images

Images linked in emails without a plain text part are downloaded once by the instance, so that opening a request does not tell the sender anything. The destinations are restricted by `[security] ALLOWED_HOST_LIST`. If the instance uses an outbound proxy, the proxy must block internal destinations. Admins can turn off downloads for their desk.

### Limits per hour

| Setting | Default | Limits |
|---|---|---|
| `MAX_REQUESTS_PER_SENDER` | 20 | New requests of an address |
| `MAX_REQUESTS_PER_DESK` | 100 | New requests of a desk |
| `MAX_MESSAGES_PER_SENDER` | 60 | Messages of an address |
| `MAX_CONFIRMATIONS_PER_RECIPIENT` | 5 | Confirmations to an address |
| `MAX_PORTAL_LINKS_PER_ADDRESS` | 5 | Sign-in links to an address |
| `MAX_PORTAL_LINKS_PER_CLIENT` | 20 | Sign-in links requested from an IP address |
| `MAX_FORM_SUBMISSIONS_PER_CLIENT` | 10 | Web form submissions from an IP address |

Behind a reverse proxy, set `[security] REVERSE_PROXY_TRUSTED_PROXIES`, or all visitors share one limit. The settings page of a desk shows how many messages were held back.

### Other settings

| Setting | Default | Meaning |
|---|---|---|
| `PORTAL_LINK_LIFETIME` | 168h | Validity of sign-in links |
| `PORTAL_SESSION_LIFETIME` | 24h | Validity of portal sessions, at most 24h |
| `IMAGE_MAX_COUNT` | 20 | Images downloaded per message |
| `IMAGE_MAX_SIZE` | 5242880 | Size of a downloaded image in bytes |

Turning Service Desk off hides all requests, also from agents. Nothing is deleted.
