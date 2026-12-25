# Documentation drafts: Service accounts

Drafts for the `nextcloud/documentation` repository. The first page belongs in the administration manual, the other two in the user and developer manuals.

---

## 1. Administration manual: Service accounts

A service account belongs to a device or an integration, not to a person. Use one for copiers, scanners, build jobs and other systems that need access to files without somebody signing in.

A service account

- has no password and cannot sign in with a browser, a client or single sign-on,
- works only with tokens, which always expire,
- has one or more managers, who are responsible for it,
- never has administration rights.

### Who can do what

| | Administrator | Service-account administrator | Manager |
|---|---|---|---|
| Create accounts, change managers, see all accounts | yes | yes | no |
| Change display name and description | yes | yes | yes |
| Add the account to groups | any group without administration rights | groups they belong to | groups they belong to |
| Tokens, pairing codes, delivery, *Scan to me* | yes | only for accounts they manage | yes |
| Disable an account | yes | only accounts they manage | yes |
| Enable an account | yes | only accounts they manage | yes, unless an administrator disabled it |
| Delete or convert an account | yes | no | no |
| Change policies | yes | can read them | no |

To make somebody a service-account administrator, open *Administration settings > Administration privileges* and assign *Service accounts* to a group.

### Create an account

1. Open *Administration settings > Service accounts* and choose *New service account*.
2. Enter an account name. Devices use it, and it cannot be changed later.
3. Describe what the account is for. People see the description when they share with the account.
4. Choose at least one person as a manager. You can add groups as well. A group alone is not enough, because it can become empty.

Managers find the account under *Personal settings > Service accounts*.

### Policies

| Policy | Default | Effect |
|---|---|---|
| Allow service accounts | on | When off, all tokens and pairing codes are refused at once. They work again when it is turned on |
| Maximum token lifetime | 90 days | 7 to 365 days. Lowering it also shortens existing tokens |
| Groups whose members can be managers | everyone | Managers outside these groups lose access |
| Rotate and deliver tokens | on | Whether the server replaces tokens and sends them to integrations |
| Approved delivery destinations | none | Internal addresses and unencrypted connections that may receive tokens |

Change the maximum lifetime only in the settings. With `occ config:app:set` it applies to new tokens but does not shorten existing ones.

### Convert a personal account

If devices already use a personal account, an administrator can convert it in the Accounts list or on the command line:

```bash
occ service-account:convert scanner --manager=tomasz --dry-run
occ service-account:convert scanner --manager=tomasz
```

Files, shares, groups and app passwords are kept. The app passwords are listed as tokens and get an expiry date. The password, open sessions, passkeys and authorised third-party clients end. Devices that sign in with the **password** stop working and need a token.

A conversion cannot be undone. Accounts with administration rights, accounts from LDAP or another external directory, managers of service accounts and your own account cannot be converted.

`occ service-account:list` shows all service accounts with their managers and tokens.

### Limits

- **Cron**: reminders, rotation and repeated deliveries need [system cron](https://docs.nextcloud.com/server/latest/admin_manual/configuration_server/background_jobs_configuration.html). With AJAX cron they run late.
- **Proxy**: deliveries do not use the configured outgoing proxy. A server that reaches the internet only through a proxy cannot deliver to public destinations.
- **Encryption**: service accounts are not available with server-side encryption that uses a key per user, because they have no password to unlock theirs.
- **Rate limits**: the limits for pairing and scan identification need the rate limit protection. Do not turn off `ratelimit.protection.enabled` in production.
- **AppAPI**: an app installed through AppAPI can act as any account, including a service account. Administrators grant this trust when they install such an app, and the restrictions on this page do not apply to it.

### Activity and audit

Managers see changes to their accounts in Activity. The audit log records every change with the acting person, or with the token if an integration acted. Tokens, codes and badge numbers never appear in either.

---

## 2. User manual: Connect devices

For installers and managers.

### Prepare the account

1. Open *Personal settings > Service accounts* and choose the account.
2. Under *Access*, add it to the groups whose folders the devices need. You can add groups you belong to; ask an administrator for others.
3. Under *Connect devices*, choose *New pairing code* and enter the number of devices, up to 50.
4. Print the setup sheet or write down the server address, account name and code. **The code is shown only once.**

### At each device

Enter the server address, the account name, the code and a name for the device, such as "Copier 3rd floor". Each device gets a token of its own, so you can later revoke a single device.

### If it does not work

| Problem | What to do |
|---|---|
| "The device could not be paired" | Check the account name and code. The message is the same for every reason |
| The code stopped working | It ends after 7 days, when all devices are connected, or after five wrong tries. Replace it on the account page |
| "Too many wrong tries" | More than 20 tries failed at this site within an hour. Wait an hour |
| The connection broke while pairing | Look at the token list. If the device is listed there, revoke it and pair it again |

### Renew tokens

Managers are reminded by notification and email 7 days before tokens expire, or halfway through for tokens valid for less than 14 days. Select the tokens on the account page and choose *Renew*. Devices keep working without a change. An expired token can be renewed for another 30 days; after that it is deleted.

### Scan to me

If *Scan to me* is turned on, people can enter their username or badge number at the copier. The scan arrives in their `Scans` folder. Under *Personal settings > Scan to me* everybody can choose another folder or stop receiving scans. Badge numbers are set by those who manage accounts.

---

## 3. Developer manual: Integrate a device or hub

All addresses start with `/ocs/v2.php/apps/service_accounts/api/v1` and need the header `OCS-APIRequest: true`.

### Pair

```bash
curl -H 'OCS-APIRequest: true' -H 'Accept: application/json' \
  -d account=warehouse-scanners -d code=123456 -d 'deviceName=Copier 3rd floor' \
  https://cloud.example.org/ocs/v2.php/apps/service_accounts/api/v1/pair
```

The reply contains `account`, `token`, `tokenId` and `expires`. Store the token; it is not shown again. Do not repeat the request automatically if the reply is lost, because the device then already counts as paired.

Afterwards sign in with HTTP Basic (account name and token) or `Authorization: Bearer <token>`. This also works for WebDAV.

### Replace the token yourself

`POST /ocs/v2.php/core/apppassword/rotate` returns a new token. The old one stops working at once. The expiry date does not change: only a manager can extend it.

### Let the server replace tokens

The server can create a new token every 30 days and send it to a hub. Set the address on the account page, or propose it with `PUT /self/delivery-url`. A proposal takes effect after a manager confirms it.

The server sends:

```json
{
  "version": 1,
  "event": "token.rotated",
  "deliveryId": "b1f0c9…",
  "server": "https://cloud.example.org",
  "account": "warehouse-scanners",
  "tokenId": 812,
  "tokenName": "Copier 3rd floor",
  "token": "…",
  "expires": 1774776000
}
```

- Answer with a 2xx status within 10 seconds, after you stored the token. Redirects are not followed.
- Do not repeat the token in the reply. The first 4 KB of it are kept in a log that managers can read.
- Use `deliveryId` to ignore repeated deliveries, and ignore fields you do not know.
- Until you confirm, the old and the new token both work. If you use the new one, that counts as confirmation too.
- Failed deliveries are repeated for 24 hours. Then the new token is discarded and the old one keeps working until it expires.
- `POST /self/delivery/test` sends an example with the event `test`. `GET /self/delivery/log` shows the latest attempts.

Public addresses need HTTPS with a trusted certificate. An administrator must approve internal and unencrypted addresses.

### Deliver scans

```bash
curl -u "warehouse-scanners:$TOKEN" -H 'OCS-APIRequest: true' -H 'Accept: application/json' \
  -F username=aydin -F 'file=@scan.pdf' \
  https://cloud.example.org/ocs/v2.php/apps/service_accounts/api/v1/scans
```

Send `badgeNumber` instead of `username` if people use badges. Show the returned `recipientDisplayName`, so that somebody who mistyped the name notices.

The reply also contains a `visit`. For 10 minutes after the latest scan, `GET /visits/{visit}/scans` lists up to five scans of this visit, and `/visits/{visit}/scans/{id}/content` returns one for printing. End the visit with `DELETE /visits/{visit}` when the person leaves or the screen times out.
