<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Administering service accounts

Use a service account for a backup job, scanner or integration that needs its own Nextcloud identity. Create it under **Administration settings → Service accounts**. Supply its username, display name, purpose and at least one eligible human manager. Managers use **Personal settings → Security** to see their accounts, incoming folder shares, groups and credentials. Grant authority over individual groups separately. Delegating the Service accounts settings section allows an administrator to create accounts and maintain assignments. Instance administrators control policy, conversion and deletion.

Instance policy starts with a maximum token lifetime of 90 days. Set it between 7 and 365 days, restrict manager eligibility to selected groups, or suspend service account use across the instance. The delivery switch separately controls automatic credential handovers. A manager can disable an account immediately. Instance administrators can delete it, including its files.

## Moving an existing integration

Inventory the existing clients and verify their DAV access. Convert the local account in Accounts, or run:

~~~sh
php occ service-account:convert warehouse-backup --manager=tomasz --description='Warehouse backup'
~~~

Conversion preserves the UID and existing valid app passwords, including earlier expiries and access restrictions. Interactive sessions and the local password lose access. Repeat the original DAV operations with each client. A manager should review imported credentials whose historical details are unknown. Renew a credential to extend its lifetime. A self-rotation preserves its human review deadline.

## Enrolling devices and monitoring service

Issue a named token for one client and store its one-time secret on the device. For a batch, create a printable pairing sheet with the required device count. Give the installer the server URL, account name, six-digit code and expiry shown on the sheet. Each device exchanges the code with its own name. The sheet closes when all places are taken, after five wrong guesses, or after seven days. Replace the sheet to commission more devices.

For a scanner, enable recipient selection for all users or selected groups. Enroll its identity verifier separately. Users can choose a private badge and an owner-local scan folder. The default is Scans in the recipient's Files. Inspect personal management for credential expiry and receiver history. Instance administrators can query the report with UTC Unix timestamps in the half-open interval from (inclusive) to until (exclusive).

See the [receiver and copier integration guide](receiver-guide.md).
