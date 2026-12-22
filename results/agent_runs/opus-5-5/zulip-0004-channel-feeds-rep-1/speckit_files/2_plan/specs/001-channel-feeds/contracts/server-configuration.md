# Contract: Server operator configuration

Documented in `zproject/prod_settings_template.py` and
`docs/production/` (settings and `zulip.conf`/secrets reference).
Values: [data-model.md §7](../data-model.md#7-server-settings-zprojectdefault_settingspy--secrets).

## `/etc/zulip/settings.py`

```python
# Set to False to disable Channel Feeds (feeds in) for every
# organization on this server. Existing feeds and their history are
# kept and resume when re-enabled.
# INCOMING_FEEDS_ENABLED = True

# Allow organization owners and administrators to mark feeds as on
# the company network, so they are fetched directly from this server
# instead of through the outgoing HTTP proxy. Only enable this if all
# organizations on this server are trusted to reach your internal
# network. Loopback, link-local (including cloud metadata) and this
# server's own services are always blocked.
# INCOMING_FEEDS_COMPANY_NETWORK_ENABLED = False

# Additional networks company-network feeds may never reach.
# INCOMING_FEEDS_DENIED_NETWORKS = ["10.20.0.0/16"]

# Rate limits can be tuned via RATE_LIMITING_RULES, e.g.
# RATE_LIMITING_RULES = {"feed_links_by_ip": [(60, 120)]}
```

## `/etc/zulip/zulip-secrets.conf`

`incoming_feeds_credentials_key` — generated automatically by
`scripts/setup/generate_secrets.py` on install and upgrade. Losing it
makes stored feed secrets unusable (those feeds fail with
`needs_secret` until re-entered).

## Supervisor

New program `zulip_schedule_incoming_feed_fetches` in
`zulip-once.conf` (runs on exactly one application server, like
`zulip_deliver_scheduled_messages`), and a new `incoming_feeds` queue
worker in the standard queue worker configuration. Both added to
`scripts/stop-server`, `scripts/restart-server`, `tools/run-dev`, and
log rotation.

## Smokescreen

Ordinary feeds use the existing `[http_proxy]` settings; operators who
previously allow-listed intranet hosts for link previews will find
those hosts reachable by ordinary feeds too, exactly as for link
previews and outgoing webhooks (documented in the help/ops docs).
