<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Service account integration

Use Nextcloud's ordinary app-password authentication and existing DAV or OCS endpoints. For the Service Accounts API, include `OCS-APIRequest: true`. Store issued secrets when they are returned. Inventory displays credential metadata and never repeats the bearer.

## Credential rotation and delivery

A device can call `POST /ocs/v2.php/core/apppassword/rotate` using its current app password. Persist `apppassword` from the reply. Self-rotation replaces the preceding bearer when the transaction commits.

For managed delivery, the administrator approves an exact HTTPS URL. The receiver handles a POST with JSON fields `type`, `deliveryId`, `tokenId`, `secret`, and `expiresAt`. Treat `test` payloads as samples and omit them from the live credential store.

For a rotation, durably install the replacement before responding with a 2xx status. Deduplicate by `deliveryId` and acknowledge an already installed delivery again. Retries carry the same ID, secret, and expiry. The replacement works while delivery is pending. The preceding bearer works until acknowledgment or its original expiry, whichever comes first. A terminal failure discards the staged replacement. The server retries with increasing delays for up to 24 hours. Redirect targets need their own approvals and must pass the same connection checks.

Only a manager, administrator, or same-account credential with the explicit delivery grant can manage delivery for an account. History shows response status and failure category. The server discards receiver response bodies.

## Scan to me

A paired device starts a challenge with a username or private badge. Send the verification URL to the human recipient. They sign in to Nextcloud and explicitly confirm. Poll the exchange endpoint with the challenge handle, then use the returned short-lived session in the `X-Nextcloud-Scan-Session` header alongside the device's app password.

Upload raw scan bytes to the scans endpoint with the `filename` query parameter. The list shows up to five eligible deliveries from this account in the recipient's current scan folder. Use the returned delivery ID to request a thumbnail or retrieve the content through the same session. Consult the [OCS contract](contracts/service-accounts.md) for endpoint paths.
