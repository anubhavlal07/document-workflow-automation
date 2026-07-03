# Troubleshooting sync errors and data not updating

If your data is not syncing, first check the status indicator in the top bar. A
red indicator means the client cannot reach our servers — verify your network and
any firewall or VPN. Signing out and back in forces a fresh sync token, which
resolves most stale-data issues. If a specific record fails to sync, note its ID
and the exact error message. Persistent "409 conflict" errors mean the same record
was edited on two devices; the most recent change wins and the older is preserved
in history. Data is never lost during a failed sync — it is queued and retried.
