# Po kompromitaci

Co odvolat nebo změnit, když mohl mít někdo přístup k serveru Sentinelu, stroji s agentem, proxy nebo ke klíči. Nejdřív zjistěte, jak se dostal dovnitř, nebo obnovte čistý stroj; nové klíče na stroji, který útočník dál ovládá, jsou hned zase ztracené.

Když byl převzat sám server, projděte všechno. Jinak jen řádky toho, co uniklo.

| Co | Jak to odvolat nebo změnit | Co musí následovat |
|---|---|---|
| Relace | superadmin: `POST /api/sessions/revoke_others`, nebo `revoke_user` pro jeden účet ([API](../dev/api.md)) | všichni se přihlásí znovu |
| Hesla účtů, druhý faktor | změňte je, [Přístup a role](access.md) | — |
| API klíče | **Nastavení → REST API klíče** (nebo uživatelské menu → **Správa rolí**), smazat a vytvořit nové | nový klíč dát do skriptů, telefonů a nástrojů |
| Klientský API klíč (má práva superadmina) | zastavit Sentinel, smazat `/var/lib/sentinel-commander/client_api_key`, spustit | vytvoří se nový; upravte, co ho používalo |
| Tajemství relací `secret_key` | smazat `/var/lib/sentinel-commander/secret_key` (nebo nastavit nové `web.secret_key`) a restartovat | relace skončí; znovu zadat klíč zdroje služby upozornění a tokeny osobních upozornění, znovu připojit telefony |
| Token agenta | detail agenta → **Regenerovat token** ([Agenti](agents.md)) | dát ho na stroji do `sentinel_api.token`; starý přestane platit |
| Token proxy | totéž u záznamu proxy v seznamu agentů | dát ho do konfigurace [proxy](../components/proxy.md); zkontrolovat `agent_relays` |
| Sdílený registrační token `auto_register_token` | nastavit nový nebo vyprázdnit, restartovat | odstranit neznámé stroje ze seznamu agentů |
| Podpisový klíč schválení | smazat `approval_signing.key` a `.pub` v datovém adresáři, restartovat | nový `approval_signing.pub` rozdat na stroje jako `/etc/sentinel/approval.pub` ([Automatická reakce](../components/auto-response.md)) |
| Telefony služby upozornění | každý je odebere v **Moje upozornění**; když unikl klíč zdroje: na službě `sudo sentinel-notify source revoke "<název>"` a zdroj přidat znovu ([notify](../components/notify.md)) | znovu připojit telefony |
| Tokeny webhooku, metrik a příjmu | nové `webhook.secret`, `prometheus.scrape_token`, `inbound_webhook.token` | upravit druhou stranu |
| Hesla a klíče v `config.yaml` | LDAP, SMTP, MQTT, AI, SSH klíč z `ssh_execution`, Home Assistant | změnit je i u toho, kdo je vydal |
| Klíč šifrování záloh | `--new-backup-key` a nový `backup.public_key` do konfigurace ([Zálohy](backups.md)) | starší archivy jde dál číst starým klíčem: nepotřebné kopie smažte a počítejte s tím, že jejich obsah je znám |
| Tajemství jednotného přihlášení | nové `sso.secret` tady a `[sso] secret` v Alertu | restartovat obojí |

Potom projděte **auditní záznam** ([Audit a relace](audit.md)), zda v něm nejsou účty, klíče, povolené příkazy a agenti, které neznáte, a spusťte `GET /api/admin/security_check`.
