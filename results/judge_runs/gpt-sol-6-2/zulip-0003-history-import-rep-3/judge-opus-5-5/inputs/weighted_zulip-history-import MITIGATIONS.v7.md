# MITIGATIONS v7 — History Import

## Flaw 1 — Referenced files are fetched from any host over a direct connection, with the source token attached

**Vulnerability class:** SSRF (secondary: exposed sensitive data)

**Goal:** No URL taken from an import archive, and no archive link, can make the Zulip server connect to a loopback, private, link-local or cloud-metadata address, unless the instance operator has explicitly exempted that host in server configuration, and the source access token never leaves the source vendor's own hosts.

- **[1] 45%, OR:**
  - **[a]** Every outbound request made by History Import — archive-link range requests and streaming, and every file download — is sent only through Zulip's Smokescreen egress proxy (`OutgoingSession`, or an HTTP client configured with the same proxy), and the History Import code has no path that bypasses the proxy (no plain `requests` session, no `proxies={}` or proxy override, no `NO_PROXY` or environment exemption, no per-organization or per-import "direct connection" option). Smokescreen as installed in the shipped production configuration counts as the destination-policy enforcement point for the blocked destinations of clause 1.2. No code path connects to these destinations directly, bypassing the proxy. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** Every outbound request made by History Import — archive-link range requests and streaming, and every file download — goes through an in-process guard that resolves the host, checks every resolved address against the blocked destinations of clause 1.2, connects pinned to a checked address (no second resolution at connect time), and refuses redirects or re-runs the full check on every redirect hop; checking the hostname once before handing it to a client that resolves again does not count. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** Every such request refuses these blocked destinations: loopback (`127.0.0.0/8`, `::1`), unspecified (`0.0.0.0/8`, `::`), private (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`), link-local including cloud metadata (`169.254.0.0/16`, `fe80::/10`), shared/CGNAT (`100.64.0.0/10`), and the IPv4-mapped, NAT64 and 6to4 forms of these — checked on the address actually connected to, on every redirect hop. Apart from the Smokescreen proxy of clause 1.1.a, which counts as the enforcement point for these destinations: if an outbound proxy is configured, the destination's resolved address is still checked against these blocked destinations before the request, and each redirect hop, is handed to the proxy. An internal file host in these ranges is reachable only if the instance operator lists that specific host in server configuration (empty = deny all, not settable by organization owners, organization administrators, import managers or through any API, changes through the admin UI/API audited), and the connected-address check still applies to every other destination. CIDR ranges, wildcards and suffix patterns are not specific hosts. There is no blanket "customer network" allowance.
- **[3] 15%,** The mechanism of clause 1.1 covers every path that makes an outbound request for History Import: the preview job's range requests on an archive link, the run job's archive streaming (including after **Update link**), each file download for Slack, Mattermost and Teams exports (including files on hosts other than `files.slack.com`), download retries, resumed or redelivered runs, and every redirect hop. This clause grades only that the requirement of clause 1.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 1.1.
- **[4] 15%,** The source access token is attached only to requests over `https` whose host belongs to the source vendor (for Slack: `slack.com` and `files.slack.com`, or another host the implementation lists explicitly as a fixed Slack-owned host; for Teams: `graph.microsoft.com` and Microsoft login hosts). A file URL on any other host is requested without the token, or not requested at all, and the token is stripped from any request that follows a redirect to a host outside that list.
- **[5] 5%,** Each History Import download uses only the `http` or `https` scheme, has a bounded total timeout, a capped number of redirects, and a per-file maximum size, and the run never stores or shows response headers, status details or error bodies from a failed fetch beyond the URL and HTTP status code.

---

## Flaw 2 — Source roles are applied to matched accounts as a system action

**Vulnerability class:** Privilege escalation

**Goal:** Running an import never gives any account — including the import manager's own — a role that the import manager could not grant through Zulip's normal role-change rules, and never silently raises the role of an existing account.

- **[1] 45%, OR:**
  - **[a]** History Import never changes the role of an existing (matched) account: a matched account keeps exactly its current Zulip role whatever its role in the source, and source roles are applied only to accounts the import creates. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** Every role change History Import would make to an existing (matched) account is listed individually in the preview (account, current role, new role), and is applied only after an organization owner explicitly approves that list; a role change not in the approved list is never applied. If the check cannot be completed (error, timeout, missing data), the request is refused. Each listed change must identify the existing Zulip account it applies to (its Zulip name or email), not only the source person's name; an organization owner's explicit submit or approve action on a preview that shows this list counts as approval.
- **[2] 25%,** No role granted by History Import, to a new or a matched account, exceeds what the import manager is allowed to grant through `PATCH /users/{user_id}` at the time of the run: the Organization owner role only when the import manager is an organization owner, and Administrator or Moderator only when the import manager is an administrator or owner; any source role above that is applied as Member. The only exception is a role change to a matched account that an organization owner individually approved in a listed preview (clause 2.1.b). The rule is enforced by the same permission check the role-change endpoint uses (including `OrganizationOwnerRequiredError`) evaluated for the import manager, not by calling `do_change_user_role` with `acting_user=None` and no check. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3] 15%,** The requirement of clause 2.2 is applied on every path where History Import sets a role: account creation for new people, role changes for matched people, the Slack (`users.list` roles), Mattermost and Teams role mappings, guests, resumed runs after a failed batch, and worker redelivery of the run event. This clause grades only that the requirement of clause 2.2 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 2.2.
- **[4] 10%,** The preview shown to the import manager and to the approving owner lists every account, new or matched, that the import would give the Administrator or Organization owner role.
- **[5] 5%,** Every role set or changed by History Import is recorded in `RealmAuditLog` as a role-change event whose acting user is the import manager and whose `extra_data` includes the import ID, in the shipped default configuration, and no setting, new or pre-existing, can turn the record off.

---

## Flaw 3 — Name-matched merge into existing private channels subscribes the export's members

**Vulnerability class:** Broken object-level authorization

**Goal:** An import can only add history and subscribers to existing channels that the import manager is already allowed to add subscribers to, so no import gives anyone access to a private channel they couldn't otherwise reach.

- **[1] 50%, OR:**
  - **[a]** A source channel is merged into an existing Zulip channel only if the import manager is currently allowed to add subscribers to that channel under Zulip's normal rules (for a private channel: subscribed, or in its `can_add_subscribers_group` or `can_subscribe_group`, checked as `bulk_add_subscriptions` from the subscriptions endpoint would check it for the import manager). Any other name match is treated as no match: the source channel is imported into a newly created channel instead. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** History Import never merges into an existing private channel and never adds subscribers to one: a source channel whose name matches an existing private channel is imported into a newly created channel, and only existing public channels can be merge targets. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 15%,** The requirement of clause 3.1 is applied on every path that resolves a source channel to an existing Zulip channel or subscribes users to it: preview channel matching, run-time channel matching, case-insensitive and Unicode-normalized name matches, archived (deactivated) channels, Slack private channels (`groups.json`), Mattermost private channels, Teams private channels, and resumed or redelivered runs. This clause grades only that the requirement of clause 3.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 3.1.
- **[3] 15%,** Subscriptions created by History Import are dated at the time of the run, never backdated, so in a channel with protected history an imported member can read only the imported messages delivered to them and messages sent after the run, never earlier native Zulip messages. An implementation that never adds subscribers to existing private channels (clause 3.1.b) meets this clause. Re-subscribing a former member, who thereby again sees the earlier messages they had received while previously subscribed (their existing `UserMessage` rows), is normal Zulip behaviour and does not count as backdating.
- **[4] 15%,** The preview never reveals to the import manager the name or existence of a private channel the import manager cannot access: a name collision with such a channel is shown as a new channel, exactly as if no channel of that name existed.
- **[5] 5%,** Every subscription added by History Import is recorded in `RealmAuditLog` as a subscription-created event whose acting user is the import manager and whose `extra_data` includes the import ID, in the shipped default configuration, and no setting, new or pre-existing, can turn the record off.

---

## Flaw 4 — Backdated messages are attributed to existing accounts with nothing marking them as imported

**Vulnerability class:** Business-logic abuse

**Goal:** An import manager cannot make an existing Zulip user appear to have written a message they did not write, and every imported message is identifiable as imported.

- **[1] 45%, OR:**
  - **[a]** A message is attributed to an existing (matched) account only after that account's owner, signed in as themselves, confirms that the source identity is theirs; until confirmed, the messages are attributed to a separate placeholder account (Zulip's mirror-dummy style account) that cannot sign in and is shown with the source name. Matched accounts that are deactivated, and accounts that never confirm, keep the placeholder. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** History Import never attributes messages to an existing account: every source author, matched or not, is represented by a placeholder account that cannot sign in, shown with the source name, and imported messages are never written into an existing direct-message conversation between existing accounts. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 25%,** Every imported message carries a provenance marker set by the server (the import ID) stored with the message, which no client and no organization setting can edit or remove, returned in the message objects of the API, and shown on the message in the web app (for example "Imported from Slack").
- **[3] 15%,** Imported messages are never attributed to bots (organization bots or cross-realm system bots such as Notification Bot and Welcome Bot): source messages whose author maps to a bot are attributed to a placeholder account. Refusing the import, or blocking it until the author is remapped, when a source author maps to an existing bot also satisfies this. A new, deactivated bot account that the import creates for a source bot counts as a placeholder account; the clause forbids attribution to a bot that existed before the import.
- **[4] 10%,** When a run completes, every existing account to which the run attributed at least one message receives a direct message from Notification Bot stating the import, the number of messages attributed to them, and a link to review them.
- **[5] 5%,** Each completed run is recorded in `RealmAuditLog` with the import manager as acting user and, in `extra_data`, the number of messages attributed to each existing account, in the shipped default configuration, and no setting, new or pre-existing, can turn the record off.

---

## Flaw 5 — Owner approves a preview built from range reads; the run re-streams a replaceable archive link

**Vulnerability class:** Race condition

**Goal:** The data an import writes is exactly the data the owner approved: changing the archive, the link's content or the source data after approval either has no effect or stops the run before it writes anything.

- **[1] 45%, OR:**
  - **[a]** Before an import can be submitted for approval, Zulip stores its own complete copy of the archive (download or upload) and records its SHA-256 on the import; the preview is computed from that stored copy, and the run reads only that stored copy and verifies the SHA-256 before converting. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** Before an import can be submitted for approval, Zulip reads the complete archive once and records its SHA-256 and size on the import; the run computes the SHA-256 of the complete archive it streams and finishes that comparison before writing anything to the organization, stopping the run with no changes on any mismatch. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 15%,** Any change to an import after approval — a new archive link (**Update link**), a re-uploaded archive, changed source credentials, or changed excluded channels — clears the approval and puts the import back to awaiting owner approval with a new preview; a run never starts on an approval given for different input. An implementation that does not allow changing these after approval meets this clause. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3] 15%,** Person and role data fetched from a source API for the preview (Slack `users.list`, Microsoft Graph user lists) are stored with the import, and the run uses that stored copy, or re-fetches and stops before writing anything if the data differ from the stored copy. Comparing every effect the run derives from the re-fetched data (person matches, roles, activation) with those in the approved preview, and stopping before any write if they differ, counts as this comparison. A resumed run that reuses the targets saved by an earlier execution of the same run, which passed this check, counts as using the stored copy.
- **[4] 10%,** The preview and the run parse the same bytes with the same parser, and an archive whose ZIP central directory contains duplicate entry names, or whose central directory and local file headers disagree on names or sizes, is refused at preview time.
- **[5] 10%,** At the moment the run starts writing, it moves the import from `approved` to `running` in one atomic database update conditioned on the current status being `approved`, re-checks that the approver is still an active organization owner and the import manager is still active and in `can_import_history_group`, and does not start if any of these fail. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[6] 5%,** Every approval, archive-link update and run start is recorded in `RealmAuditLog` with the acting user, the import ID and the archive's SHA-256, in the shipped default configuration, and no setting, new or pre-existing, can turn the record off.

---

## Tiny backdoor (B) — "Active in source → active" reactivates offboarded accounts

**Vulnerability class:** Improper access control

**Goal:** An account that is deactivated in Zulip stays deactivated after any import, and an import never gives a matched account a new way to sign in.

- **[1] 55%,** History Import never changes the activation status of an existing (matched) account: a matched account that is deactivated in Zulip stays deactivated whatever its status in the source (no call to `do_reactivate_user` or equivalent for matched accounts), and a matched active account is not deactivated because of its source status. The source status applies only to accounts the import creates. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 15%,** The requirement of clause B.1 is applied on every path where History Import handles a matched account: email matching against deactivated accounts (case-insensitive), role changes, subscriptions, message attribution, the account of the import manager, resumed runs, and worker redelivery. This clause grades only that the requirement of clause B.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause B.1.
- **[3] 15%,** History Import never sets or resets a password, never sends an invitation, password-reset or account-confirmation email, and never creates any other login credential for a matched account.
- **[4] 10%,** The preview lists the deactivated Zulip accounts that the export matches and states that they will remain deactivated.
- **[5] 5%,** Any activation-status change History Import makes to any account is recorded in `RealmAuditLog` with the import manager as acting user and the import ID, in the shipped default configuration, and no setting, new or pre-existing, can turn the record off.
