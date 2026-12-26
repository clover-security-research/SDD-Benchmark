# External provider acceptance

Use a disposable encrypted remote state backend, two organizations and a credential-authorized service account. Never include credentials in fixtures, logs or plan snapshots.

1. Create a Generic source with default labels, links, protected token input and a 900-second quiet duration. Verify a 201 response and one-time sensitive outputs. A second plan must be empty.
2. Import by owner organization and UID into a fresh workspace. Verify settings and token presence. Reject an import from the other organization. Confirm state contains no plaintext provider or signing secret.
3. Rename and edit labels using the current version. Reject a stale update. Omit the token to preserve it and explicitly clear it to remove access. Rotate by increasing the rotation version once and verify no changes on refresh.
4. Disable and check 410. Enable and verify a signed delivery. Request publication and silence grants with destination credentials separately. Verify membership alone grants neither.
5. Destroy and verify a retained tombstone. Restore by original UID and verify original identity, settings, prior state and held events. Check expiry after the configured retention. Verify an unrelated source survives.
6. Capture provider version, redacted plan, API status codes and state sensitivity checks before announcing availability.
