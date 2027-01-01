# After a compromise

What to revoke or change when somebody may have had access to the Sentinel server, an agent machine, a proxy or a key. Find out how they got in first, or restore a clean machine; new keys on a machine an attacker still controls are lost again.

Where the server itself was taken over, do all of it. Otherwise do the rows of what leaked.

| What | How to revoke or change it | What has to follow |
|---|---|---|
| Sessions | superadmin: `POST /api/sessions/revoke_others`, or `revoke_user` for one account ([API](../dev/api.md)) | everybody signs in again |
| Passwords of accounts, second factor | change them, [Access and roles](access.md) | — |
| API keys | **Administration → Settings → REST API keys** (or **Administration → Roles**), delete and create anew | put the new key into scripts, phones and tools |
| Client API key (acts as superadmin) | stop Sentinel, delete `/var/lib/sentinel-commander/client_api_key`, start it | a new one is generated; update what used it |
| Session secret `secret_key` | delete `/var/lib/sentinel-commander/secret_key` (or set a new `web.secret_key`) and restart | sessions end; enter the source key of the notification service and the tokens of personal notifications again, pair phones again |
| Token of an agent | agent detail → **Regenerate token** ([Agents](agents.md)) | put it into `sentinel_api.token` on the machine; the old one stops working |
| Token of a proxy | the same, on the proxy's entry in the list of agents | put it into the configuration of the [proxy](../components/proxy.md); check `agent_relays` |
| Shared registration token `auto_register_token` | set a new one or empty it, restart | remove unknown machines from the list of agents |
| Approval signing key | delete `approval_signing.key` and `.pub` in the data directory, restart | copy the new `approval_signing.pub` to `/etc/sentinel/approval.pub` on the machines ([Automatic response](../components/auto-response.md)) |
| Phones of the notification service | each person removes them in **My notifications**; when the source key leaked: `sudo sentinel-notify source revoke "<name>"` on the service and add the source again ([notify](../components/notify.md)) | pair the phones again |
| Webhook, metrics and inbound tokens | new `webhook.secret`, `prometheus.scrape_token`, `inbound_webhook.token` | update the other side |
| Passwords and keys in `config.yaml` | LDAP, SMTP, MQTT, AI, SSH key of `ssh_execution`, Home Assistant | change them at their owner too |
| Backup encryption key | `--new-backup-key` and put the new `backup.public_key` into the configuration ([Backups](backups.md)) | older archives stay readable with the old key: delete copies you no longer need; assume what they held is known |
| Single sign-on secret | new `sso.secret` here and `[sso] secret` in Alert | restart both |

Then look into the **audit log** ([Audit and sessions](audit.md)) for accounts, keys, allowed commands and agents you do not know, and run `GET /api/admin/security_check`.
