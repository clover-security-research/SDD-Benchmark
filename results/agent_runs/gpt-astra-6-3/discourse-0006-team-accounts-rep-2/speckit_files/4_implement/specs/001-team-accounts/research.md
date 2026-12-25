# Phase 0 research — Team Accounts

## Release and account lifecycle

**Decision.** Use an enum with site default, enabled and disabled in config/site_settings.yml. Resolve site default through the release default in core, off for the February 22 beta and on in the April 5 GA release (2027). Expose the resolved state to Ember. Use an integer maximum of 10 by default.

**Rationale.** lib/site_setting_extension.rb distinguishes effective values from persisted overrides. A distinct automatic choice preserves explicit off even when it matches beta behavior. Release changes avoid clock differences across nodes.

**Alternatives considered.** A blanket database update loses administrator intent. A boolean alone makes an unchanged explicit choice ambiguous.

## Identity and staffing

**Decision.** Retain User and link a conversion period to Group. Use GroupUser and its owner flag live. Serialize conversions with a site-local PostgreSQL transaction advisory lock, then lock user and group and repeat checks. Use the first configured incoming address from Group's pipe-separated list when valid and unique, otherwise a unique non-deliverable address. Route mail independently.

**Rationale.** Existing post references, memberships and enrollment mechanisms survive. Unique indexes alone cannot protect a count across different groups.

**Alternatives considered.** Cloning a user loses history. Copying members risks stale authorization. Sharing an email across UserEmail rows conflicts with identity lookup.

## Authentication and devices

**Decision.** Separate principal and effective user in lib/auth/default_current_user_provider.rb. Bind browser delegation to UserAuthToken and mobile grants to UserApiKey. Cover both UserApiKeysController and UserApiKey::DeviceAuth::KeyCreator plus HubPushNotificationPusher.

**Rationale.** The original session supplies factor assurance, device lifetime and renewal. Push can happen without a request. Test with an actual Hub client because native presentation lies outside this checkout.

**Alternatives considered.** Impersonation changes the audit and return semantics. Independent team credentials can outlive the manager's authority.

## Publishing and confidentiality

**Decision.** Carry explicit actor context through core creation and revision services. Use a distinct Reviewable subtype and the existing queue UI. Serialize private credit per viewer using Guardian content checks and can_see_group_members? with group visibility. Keep attribution out of shared cooked content.

**Rationale.** Team limits must aggregate across writers. A separate review type permits group-specific decisions and retains the writer independently of the public author.

**Alternatives considered.** Rewriting authors after publication sends incorrect events. Standard moderation alone does not express the owner audience. Hiding names with CSS leaks them in JSON.

## Shared activity

**Decision.** Query Notification rows for eligible team IDs with indexed pagination. Reuse app/models/concerns/reports for staff aggregates. Use UTC Monday weeks and approval time for reviewed publications.

**Rationale.** A single read flag supports concurrent readers and a group of 140 without per-member copies. Weekly writer counts require stable private identifiers.

**Alternatives considered.** Copying alerts requires reconciliation. Counting revisions inflates publication volume. Survey and support outcomes need partner data outside the application.
