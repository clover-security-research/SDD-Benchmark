<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Pair a device

1. In personal settings, open **Managed service accounts** and select the service account.
2. Choose how many devices can enroll, from 1 to 50. Generate a pairing code.
3. Print or copy the setup details while they are visible. Enter the server address, account name, and all six digits, including any leading zeros, on the device.

The code expires after seven days, after its last place is used, or after five incorrect checks against the active code. Replacing it ends the previous code immediately. Devices already paired retain their individually issued credentials.

The device sends a POST to `/ocs/v2.php/core/service-accounts/v1/pair` with the `OCS-APIRequest: true` header and JSON fields `accountName`, `code`, and `deviceName`. Store the returned secret in the device credential store. Each device receives a distinct secret. Use the account name with the secret for normal Nextcloud client authentication.

If the server throttles a request, wait until the time indicated by `Retry-After`. If a code is unavailable, request fresh setup details from a manager.
