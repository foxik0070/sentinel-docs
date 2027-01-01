# Bezpečné výchozí nastavení a co je vypnuté

Co čerstvá instalace dělá sama, co čeká na zapnutí a těch několik věcí, které začnou jednat, jakmile je připojíte. Ověřeno proti Sentinel Commanderu 2026.12.206, agentu 2026.12.133, Alertu 2026.12.098 a Aegis 2026.12.022.

## Po připojení jedná samo

Tuhle část si přečtěte první.

| Co | Kdy jedná | Jak to vypnout |
|---|---|---|
| **Blokace od sondy Aegis**: adresy z veřejných seznamů reputace a zdroje závažných útoků se zahazují | jakmile hlásí schválená [sonda](../components/aegis.md#blokace); blokuje se na mostu sondy, nebo na routeru, je-li nastaveno `aegis_blocking` | dva automatické přepínače v záložce **Blokace** okna Aegis; `blocking: {enabled: false}` v konfiguraci sondy |
| **Past** Sentinel Alertu: porty 2222 a 8080 naslouchají a zapisují, kdo přišel. Nikoho neblokuje | s nainstalovaným a spuštěným balíčkem | `[honeypot] enabled = false` |
| **Návnadový soubor** agenta: `/root/.recovery-api.conf`, kritický nález, když ho někdo přečte | s běžícím agentem | `checks.decoy.enabled: false` |
| **Návrhy oprav od AI**: ke kritickým nálezům se navrhne příkaz. Bez člověka se nic nespustí | je-li připojený jazykový model | `auto_remediation_enabled: false` |

## Vypnuté, dokud to nezapnete

| Co | Výchozí stav | Zapíná se |
|---|---|---|
| Autonomie Sentinelu (aktualizace, restart služeb přes SSH) | vypnuto | `autonomy.enabled` |
| Playbook na kompromitovaný účet (agent) | nic; se sekcí jen `dry_run` | `response` s `mode: execute`, viz [Automatická reakce](../components/auto-response.md#rezimy) |
| Blokace zdrojů neúspěšných přihlášení (agent) | vypnuto | `auth_failures_ban` s `mode: execute` |
| Ukončování AI procesů (agent) | vypnuto | vlastní playbook |
| Blokace na routeru od Alertu | vypnuto | `[mikrotik] auto_block = true` |
| Blokace známých škodlivých adres ze seznamů hrozeb (Alert) | vypnuto | `[threat] intel_autoblock = true` |
| Pravidla reakcí Alertu | žádná | vytvoříte je sami |
| Doplňky bludiště v pasti: `lure`, `fake_gpu`, `web_maze` | vypnuto | [Pasti](traps.md) |
| Přeposílání hlášení přes Sentinel Proxy | nikdo nesmí | `agent_relays` |
| Samoregistrace agentů | vypnuto | `auto_register_token` |
| Příchozí webhook | odmítá se | `inbound_webhook.token` |
| Příjem syslogu | vypnuto | `syslog_receiver.enabled` |
| Kontrola aktualizací přes SSH | vypnuto | `ssh_update_check_enabled` |
| Jakákoli upozornění | žádná | každý sám v **Moje notifikace** |
| Upozornění do aplikace | vypnuto | superadmin, [Aplikace v telefonu](channels.md#aplikace-v-telefonu) |
| Jednotné přihlášení do Alertu | vypnuto | `sso.enabled` |

## Co stojí za zapnutí

Vypnuté jsou ve výchozím stavu i některé ochrany, protože potřebují něco vašeho.

| Co | Výchozí stav | Proč zapnout |
|---|---|---|
| HTTPS serveru | vypnuto | bez něj jdou hesla po síti čitelně a agenti na jiných strojích se nespustí |
| Plánované zálohy | vypnuto | bez nich se není k čemu vrátit, viz [Zálohy](backups.md) |
| Šifrování záloh | vypnuto | nešifrovaná záloha obsahuje totéž co soubory, viz [Šifrování záloh](backups.md#sifrovani-zaloh) |
| Dvoufázové přihlášení | vypnuto, dokud si ho člověk nenastaví | viz [Přístup a role](access.md) |

## Telefony a nástěnné displeje

Telefon nic nedostane, dokud ho jeho majitel nespáruje a nepotvrdí otisk. [Nástěnný displej](../components/dashboard.md) nic nedostane, dokud správce neschválí kód, který ukazuje. Schvalování je ve výchozím stavu možné; `dashboard: {pairing: false}` v `config.yaml` přidávání nových displejů zakáže. Displej jen čte.

## Stroje

Stroj, který se zaregistruje sám sdíleným tokenem, [čeká na schválení](agents.md#stroj-ceka-na-schvaleni) a do té doby nic neovlivní. Sonda nebo stroj, které jste neschválili, nic neblokují.
