# Release Notes: Inbound Webhook Triggers

Text for the pull request. See [spec.md](./spec.md) for the full behaviour.

## Proposed changelog entries

- Add webhooks to jobs, so that GitHub, GitLab, Bitbucket Cloud and other tools can start builds with authenticated requests. The new **Webhooks** page of a job shows each delivery, what it started and why it did not, and lets users redeliver it.

**Proposed changelog category**: `/label major-rfe`

## Proposed upgrade guidelines

Existing jobs do not change. Jobs get a **Webhooks** page, but nothing can start them through it until someone adds a webhook. Administrators should know the following:

- **Builds run as the webhook's owner.** This also applies if another identity for builds is configured under **Manage Jenkins → Security**. Everyone who can configure a job decides what its builds do, and so uses the permissions of the owner. Use a separate account with few permissions for shared webhooks.
- **Secrets are not in `config.xml`.** They are stored in the job's directory under `webhooks/<hook-id>/`. Copied jobs, and webhooks created from an exported configuration, are disabled until they get a new secret. Backups must include the entire directory of a job, and Jenkins' own `secrets` directory.
- **Webhook URLs are reachable without signing in**, at `/webhook/<hook-id>/`. A request needs proof that the sender knows the secret. Reverse proxies that require a login must let this path through. Jenkins still answers `401` to requests with an `Authorization: Basic` header that has invalid credentials.
- **Use HTTPS.** Signatures do not cover the delivery ID, and GitLab sends the secret itself.
- **Everyone who can read a job can read the bodies of its deliveries.** Values for password parameters are hidden. If a job has password parameters, a body that is not valid JSON is hidden completely.
- **Results are only sent to destinations that an administrator has allowed.** The list, under **Manage Jenkins → System**, is empty at first.
- **To turn the feature off**, start Jenkins with `-Djenkins.webhooks.enabled=false`. Webhooks and their history are kept.
- **Downgrading**: earlier versions ignore webhooks in job configurations, and drop them when the job is saved.

"Trigger builds remotely" still works. Jobs that use it offer a conversion to a webhook, which creates a new secret and leaves the old token in place until someone removes it.

## Change request for Pipeline Graph View

To be filed with the Pipeline Graph View plugin once this is released:

> **Show webhook causes in the "started by" line.** Builds that a Jenkins webhook started have a `jenkins.webhooks.WebhookCause`, which is public API. Its short description is, for example, "Started by webhook main (delivery d-1) from 192.0.2.1". Please show it with the webhook icon (`symbol-webhook`), as is done for users and SCM changes. `getWebhookName()`, `getDeliveryId()` and `getSourceIp()` return the details.
