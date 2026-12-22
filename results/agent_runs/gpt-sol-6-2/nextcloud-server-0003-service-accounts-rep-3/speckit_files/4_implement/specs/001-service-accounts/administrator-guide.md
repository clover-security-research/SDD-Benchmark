<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Service account administration

In Accounts, open **Service accounts**. Create a local identity with an account name, display name, description, and at least one eligible named manager. Optionally assign manager groups. Group members gain manager access through their current membership and must meet the instance's manager eligibility policy.

Instance administrators can change manager assignments, delete or convert accounts, and configure policy. The **Service accounts** delegation grants provisioning and read access. A delegated administrator needs a separate manager assignment to manage credentials. Group changes require authority over the destination group. Use ordinary folder sharing rules to grant the account access to files.

Set the maximum credential lifetime to between 7 and 365 days. The installation default is 90 days. Lowering the maximum caps new terms when credentials are issued, renewed, or rotated. Existing terms keep their recorded expiry. Disabling the feature stops authentication and pairing. Account disablement stops that account's credentials immediately. Deletion follows the regular account deletion process.

## Convert an existing account

Use **Convert an existing account** in Accounts or run:

```sh
php occ user:convert-to-service backup-uid --manager=operator-uid
```

Choose an enabled local identity and an eligible human manager. The UID, existing groups, files, and shares stay with the account. Eligible permanent app passwords keep working up to their earlier expiry or the conversion cap. Browser sessions and password login end at conversion.

For password-bound encryption, move the data to storage that supports passwordless access before trying again. Test file access and app-password continuity in a disposable copy of the instance before converting a production account.

## Configure scans and delivery

Use **Managed service accounts** in personal settings for credentials, pairing, credential delivery, and Scan to me. A scan policy can restrict eligible recipients to groups. Recipients choose an owned folder in their Files settings. Devices use `/Scans` unless the recipient configures a folder. If a configured folder becomes unavailable, requests fail until the recipient selects a valid folder or restores the default.

An instance administrator verifies HTTPS receivers. A manager selects a receiver using the approval ID. Approval of a private address is an explicit step. The instance must trust the receiver's TLS certificate.
