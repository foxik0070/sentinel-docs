# Rejstřík druhů nálezů

Jeden řádek pro každý druh nálezu. Druh je jméno kontroly nebo detektoru; karta ukazuje jeho čitelnou podobu, viz [Nálezy](findings.md). Znak `*` zastupuje zbytek jména. Útoky a co se stane samo popisuje [Co zachytí](what-it-catches.md).

Většina nálezů se zavře sama, když příčina zmizí. Některé [čekají na člověka](../components/auto-response.md#security-findings-and-how-they-close): útok, který skončil, se přesto stal.

## Agent: známky útoku {#agent-attacks}

Za dvojtečkou: která část kontroly hlásí.

| Druh | Co znamená | Co udělat |
|---|---|---|
| `agent_security_suspicious_activity`: processes | Reverzní shell, těžba nebo program spuštěný z dočasného či smazaného místa | Odpojte stroj od sítě, nechte ho běžet a prozkoumejte |
| `agent_security_suspicious_activity`: ld_preload | `/etc/ld.so.preload` je aktivní (možný rootkit) | Zjistěte, kdo tam knihovnu dal; po potvrzení stroj přeinstalujte |
| `agent_security_suspicious_activity`: uid0_accounts | Jiný účet než root má UID 0 | Zamkněte ho a zjistěte, kdo ho vytvořil |
| `agent_security_suspicious_activity`: suid_binaries, suid_baseline | SUID program v dočasném adresáři nebo nový SUID/SGID soubor od prvního běhu | Ověřte, že ho nainstaloval balíček; jinak berte stroj jako napadený |
| `agent_security_suspicious_activity`: auth_failures | Neúspěšné pokusy o `sudo` nebo `su` | Zeptejte se uživatele; opakované pokusy mohou znamenat převzatý účet |
| `agent_security_suspicious_activity`: raw_sockets, promisc_interfaces | Proces drží raw socket, nebo rozhraní poslouchá veškerý provoz | Najděte program; povolte jen známý nástroj |
| `agent_security_suspicious_activity`: immutable_files | Soubor v dočasném či spouštěcím místě nejde změnit (`chattr +i`) | Zjistěte, kdo ho tak zamkl a proč |
| `agent_security_suspicious_activity`: kernel_modules | Byl zaveden nový modul jádra | Ověřte, že patří k plánované změně |
| `agent_security_file_change` | Změnily se SSH klíče, úlohy cronu nebo důležité systémové soubory | Ověřte u vlastníka; neznámá změna znamená napadení |
| `agent_security_escalation` | Účet se snaží získat víc práv, než mu patří | Zeptejte se uživatele; když o tom neví, účet zamkněte |
| `agent_security_web_roots` | Nový či změněný skript nebo web shell v adresáři webu; také když adresáře nejdou číst | Web shell odstraňte a zjistěte, jak se tam dostal; opravte práva čtení |
| `agent_security_outbound_monitor` | Spojení na port typický pro reverzní shell nebo těžbu | Najděte proces a cíl spojení |
| `agent_security_auth_failures` | Opakovaná neúspěšná přihlášení | Ověřte, že žádný pokus neuspěl; omezte SSH |
| `agent_security_auth_ban` | Zdroje hádání hesel byly zablokovány | Zkontrolujte a ručně zavřete |
| `agent_security_auth_ban_failed` | Blokace se nepodařila | Zkontrolujte fail2ban a adresu zablokujte sami |
| `agent_decoy_read` | Někdo přečetl návnadový soubor (na Proxmoxu i soubor kontejneru) | Zjistěte, kdo to byl; číst ho může i záloha nebo antivirus |

## Agent: přihlášení, účty a AI nástroje {#agent-access}

| Druh | Co znamená | Co udělat |
|---|---|---|
| `agent_security_root_monitor` | Někdo je přes SSH přihlášen jako root | Ověřte, že je to někdo od vás |
| `agent_security_priv_groups` | Nový člen skupiny s právy jako root | Potvrďte, že je to záměr, jinak ho odeberte |
| `agent_security_user_ssh_keys` | Uživatelé mají SSH klíče v domovských adresářích, kde to není dovoleno | Odstraňte je nebo přesuňte na spravované místo |
| `agent_ai_session_monitor` | Na stroji běží AI agenti; varování, pokud pod neschváleným účtem | Promluvte s uživatelem |
| `agent_ai_response` | Procesy AI byly ukončeny, nebo by byly (běh nanečisto) | Zkontrolujte seznam a režim reakce |
| `agent_response_approved` | Schválená reakce proběhla, nebo proběhnout nemohla | Zkontrolujte výsledek na stroji |
| `agent_approval_key` | Chybí nebo je vadný klíč pro ověření schválených zámků účtů | Zkopírujte veřejný klíč ze serveru |

## Agent: síť a konfigurace {#agent-network}

| Druh | Co znamená | Co udělat |
|---|---|---|
| `agent_network_port_security` | Nový naslouchající port od prvního běhu | Najděte program; neplánovaný zastavte |
| `agent_netconfig_firewall` | Změnila se pravidla firewallu | Porovnejte s plánovanou změnou |
| `agent_netconfig_routes` | Změnily se trasy nebo výchozí brána | Ověřte změnu, hlavně výchozí trasy |
| `agent_netconfig_dns` | Změnily se DNS servery nebo jejich nastavení | Ověřte, že nejde o přesměrování |
| `agent_netconfig_vpn` | Na stroji je vlastní VPN nebo tunel uživatele | Zeptejte se uživatele; obchází pravidla sítě |
| `agent_netfilter_monitor` | Plní se tabulka spojení firewallu | Najděte zdroj spojení nebo zvyšte limit |
| `agent_network_reachability` | Cíl nebo brána neodpovídá či je pomalý | Zkontrolujte cíl a linku |
| `agent_network_http_monitor` | Kontrola webu selhává, vrací jiný kód nebo je pomalá | Podívejte se na službu |
| `agent_network_dns_monitor` | Testovací jméno nejde přeložit | Zkontrolujte resolver a síť |
| `agent_network_ip_monitor` | Změnila se hlavní IP adresa | Upravte to, co spoléhá na starou adresu |
| `agent_network_bandwidth_monitor` | Provoz na rozhraní je nad limitem | Zjistěte, co tolik přenáší |
| `agent_network_mdns_monitor` | Jiné zařízení má stejné jméno (mDNS) | Jedno z nich přejmenujte |

## Agent: hardware a úložiště {#agent-hardware}

| Druh | Co znamená | Co udělat |
|---|---|---|
| `agent_storage_capacity_monitor` | Svazek se plní (místo nebo inody), nebo neodpovídá | Uvolněte místo, zvětšete ho nebo zkontrolujte síťové připojení |
| `agent_mounts_monitor` | Přípojný bod chybí nebo visí | Zkontrolujte připojení a úložný server |
| `agent_raid_monitor` | Pole RAID je degradované nebo se obnovuje | Vyměňte vadný disk |
| `agent_disk_health_monitor` | SMART hlásí chybu nebo vadné sektory | Zálohujte a vyměňte disk |
| `agent_ssd_wearout_monitor` | SSD se blíží konci životnosti | Naplánujte výměnu |
| `agent_filesystem_readonly_monitor` | Souborový systém se přepnul jen pro čtení | Zkontrolujte disk či kartu a zálohujte |
| `agent_temperature_monitor`, `agent_fan_monitor` | Procesor se přehřívá, nebo stojí ventilátor | Zkontrolujte chlazení |
| `agent_rpi_power_monitor` | Raspberry Pi hlásí podpětí nebo omezování výkonu | Zkontrolujte zdroj, kabel a chlazení |
| `agent_ups_monitor` | UPS běží na baterii nebo je vybitá | Obnovte napájení nebo stroje korektně vypněte |

## Agent: systém a služby {#agent-system}

| Druh | Co znamená | Co udělat |
|---|---|---|
| `agent_services_monitor` | Sledovaná služba neběží | Přečtěte její log a spusťte ji |
| `agent_systemd_global_monitor` | Některé jednotky systemd selhaly | Projděte `systemctl --failed` a opravte |
| `agent_service_restarts` | systemd službu opakovaně restartuje | Zjistěte, proč padá |
| `agent_containers` | Kontejner má víc práv, než potřebuje | Práva odeberte, nebo ho zařaďte mezi povolené |
| `agent_memory_monitor` | Paměť nebo swap jsou téměř plné | Najděte, kdo je zabírá |
| `agent_kernel_oom_monitor` | Jádro zabíjelo procesy pro nedostatek paměti; informace, když to nejde sledovat | Omezte náročný program nebo přidejte paměť |
| `agent_kernel_io_monitor` | Procesy visí na čekání na disk | Zkontrolujte disky a síťové svazky |
| `agent_process_zombie_monitor` | Příliš mnoho zombie procesů | Restartujte rodičovský program |
| `agent_kernel_taint_monitor` | Jádro je označené jako „tainted“ | Zjistěte příčinu: cizí modul nebo dřívější chyba |
| `agent_system_time_sync` | Čas není synchronizovaný | Opravte NTP |
| `agent_user_load` | Jeden uživatel zabírá příliš ze sdíleného stroje | Požádejte ho, aby zátěž omezil |

## Agent: aktualizace, certifikáty a zálohy {#agent-maintenance}

| Druh | Co znamená | Co udělat |
|---|---|---|
| `agent_security_vulnerability_scan` | Čekají aktualizace, hlavně bezpečnostní | Nainstalujte je |
| `agent_package_repository` | Repozitář balíčků nejde načíst, takže aktualizace nejsou známé | Opravte repozitář |
| `agent_security_reboot_required` | Nainstalované opravy čekají na restart | Naplánujte restart |
| `agent_security_needrestart` | Služby stále používají staré knihovny, nebo to nejde zjistit | Restartujte služby |
| `agent_security_unattended_upgrades` | Automatické aktualizace selhávají nebo dlouho neběžely | Zkontrolujte jejich log |
| `agent_security_kernel_cve` | Verze jádra spadá do rozsahu se známou eskalací práv | Aktualizujte jádro |
| `agent_security_package_integrity` | Soubory balíčků se liší od originálu, nebo je nešlo ověřit | Vysvětlete každou změnu; balíček přeinstalujte |
| `agent_security_firewall_fail2ban` | fail2ban blokuje nezvykle mnoho adres | Zjistěte, kdo útočí a co je otevřené |
| `agent_ssl_cert_monitor` | Certifikát brzy vyprší nebo nejde přečíst | Obnovte ho nebo opravte cestu |
| `agent_backup_repos` | Záloha restic, borg či rsnapshot je stará nebo chybí | Spusťte zálohu a zkontrolujte ji |
| `agent_backup_pbs`, `agent_backup_pbs_access` | Záloha na Proxmox Backup Serveru je stará, nebo kontrola nemá přístup | Spusťte zálohu nebo přidejte přístup |
| `agent_security_network_suid` | SUID/SGID soubory na síťovém disku bez `nosuid` | Zkontrolujte je; připojujte s `nosuid` |

## Agent: ochrana samotného agenta {#agent-self}

| Druh | Co znamená | Co udělat |
|---|---|---|
| `agent_offline` | Stroj se nehlásí; nález zakládá server | Ověřte, že běží, je dostupný a agent funguje |
| `agent_self_integrity` | Soubory agenta se změnily mimo správce balíčků | Berte jako zásah; po prozkoumání přeinstalujte |
| `agent_self_tamper` | Agenta někdo trasuje, má cizí kód, nebo jiný program četl jeho token | Prozkoumejte stroj a vyměňte token |
| `agent_log_integrity` | Logy přihlášení či auditu byly zkráceny či smazány, nebo se přestalo logovat | Předpokládejte zametání stop a vyšetřete |
| `agent_audit_log` | Záznam agenta o jeho reakcích byl upraven | Prozkoumejte stroj |
| `agent_audit_writing` | auditd běží, ale nic nezapisuje | Zkontrolujte místo na disku a auditd |
| `agent_decoy_watch` | Nelze nastavit auditní sledování návnady | Přidejte pravidlo do pravidel auditu |
| `agent_self_config`, `agent_self_config_copies` | Konfigurace se změnila, má chybná práva či nastavení, nebo jsou čitelné její kopie s tokenem | Ověřte změnu; opravte práva; kopie smažte |
| `agent_self_unit`, `reporter_self_unit` | Jednotka systemd přišla o část ochrany | Odstraňte své úpravy nebo přeinstalujte |
| `agent_self_restart` | Agent neskončil čistě, nebo ho někdo zastavil ručně | Zjistěte, kdo nebo co ho zastavilo |
| `agent_self_admin` | Vzdálená relace přichází z adresy, kterou blokace přihlášení nechrání | Přidejte síť mezi chráněné |
| `agent_package_rights` | Balíček Sentinelu nedal službě vše potřebné | Odstraňte příčinu a přeinstalujte |
| `agent_root_helper` | Kontrola neběží nebo pokrývá jen část stroje | Přečtěte `journalctl -u 'sentinel-agent-root@*'` |
| `agent_check_breaker` | Kontroly jsou pozastavené po chybách či dlouhém běhu | Podívejte se do logu agenta |
| `agent_cycle_monitor` | Kolo kontrol trvá příliš dlouho | Najděte pomalou kontrolu |
| `agent_state_file` | Stavový soubor nešel přečíst; výchozí stavy vznikly znovu | Počítejte s tím, že starší změny se nenahlásí |
| `agent_transport_security` | Spojení se serverem není chráněné | Použijte HTTPS s ověřením |
| `agent_server_route` | Nefunguje první cesta k serveru | Opravte ji; používá se záložní |
| `agent_clock` | Hodiny stroje se liší od serveru | Opravte synchronizaci času |
| `agent_event_loss` | Během nedostupnosti serveru se události zahodily | Zkontrolujte to období sami |
| `agent_upgrade` | Po aktualizaci selhaly v prvním kole některé kontroly | Které, najdete v nálezu |
| `agent_reaction_pending` | Reakce agenta čeká na schválení; nález zakládá server | Schvalte ji nebo zamítněte |
| `agent_test` | Zkušební událost poslaná ručně (`--test`) | Zavřete ji |

## Overwatch: infrastrukturní servery {#overwatch}

| Druh | Co znamená | Co udělat |
|---|---|---|
| `overwatch_slurm_uzly_*` | Uzly clusteru jsou mimo provoz, jeden nález na důvod | Uzly opravte nebo vraťte do provozu |
| `overwatch_slurm_unreachable`, `overwatch_slurm_slurmctld` | Plánovač úloh neodpovídá | Zkontrolujte službu řídicího uzlu |
| `overwatch_slurm_ulohy_*` | Chyby úloh v logu řídicí služby | Přečtěte log a zkontrolujte uzel |
| `overwatch_ib_*` | Port InfiniBand není aktivní, případně žádný | Zkontrolujte kabel, port a switch |
| `overwatch_system_sssd` | `sssd` neběží | Spusťte ho; závisí na něm přihlašování |
| `overwatch_system_jednotka_*` | Jednotka systemd selhala | Přečtěte její log |
| `overwatch_check_*` | Selhává sama kontrola Overwatch; její nálezy zůstávají | Opravte, co uvádí zpráva |
| `overwatch_ai_root` | AI agent běží pod rootem | Ukončete ho a promluvte s dotyčným |

## Síťová sonda a Alert {#network-and-alert}

| Druh | Co znamená | Co udělat |
|---|---|---|
| `aegis_ids` | Vážné hlášení o útoku v síťovém provozu | Zkontrolujte vnitřní zařízení; je zdroj blokovaný? |
| `aegis_sensor` | Sonda mlčí, Suricata neběží, nebo nevidí provoz | Opravte sondu; do té doby nechrání |
| `fail2ban_honeypot`, `fail2ban` | Někdo narazil na past, nebo byla adresa zablokována | Obvykle nic |
| `sentinel_alert_decoy` | Někdo použil klíč z návnadového souboru | Berte, že na daném stroji soubor četl útočník |
| `sentinel_alert_maze` | Útočník hraje návnadovou hru | Nic; sledujte, co zkouší |
| `service_monitor` | Služba sledovaná Alertem neběží | Podívejte se na službu |
| `port_security` | Nové zařízení v místní síti, nebo nějaké zmizelo či se vrátilo | Pojmenujte ho nebo zjistěte, čí je |
| `sentinel_alert_honeypot_watch` | Honeypot je nezvykle tichý nebo nepředává události | Zkontrolujte službu honeypotu |
| `sentinel_alert_router_watch` | Alert nemůže blokovat na routeru | Zkontrolujte klíč, přihlášení a router |
| `sentinel_alert_router_pull`, `sentinel_alert_router_full` | Router přestal stahovat seznam blokací, nebo je seznam příliš dlouhý | Zkontrolujte skript v routeru a limit |
| `sentinel_alert_geoip_db` | Databáze GeoIP chybí nebo jsou staré | Aktualizujte je |
| `sentinel_alert_backup` | Záloha Alertu nevznikla nebo nejde obnovit | Opravte to a udělejte novou |

## Sentinel Proxy {#proxy}

Podrobnosti v [nálezech proxy](../components/proxy.md#nalezy).

| Druh | Co znamená | Co udělat |
|---|---|---|
| `proxy_queue` | V proxy čekají hlášení | Zkontrolujte spojení se serverem |
| `proxy_loss` | Za posledních 24 hodin se něco ztratilo, bylo odmítnuto či poškozeno | Přečtěte čísla a zkontrolujte dotčené stroje |
| `proxy_server` | Server byl z proxy nedostupný | Zkontrolujte síť a server |
| `proxy_certificate` | Brzy vyprší certifikát proxy nebo serveru | Obnovte ho |
| `proxy_refused` | Proxy odmítla požadavky (bez podpisu, přes limit, velké) | Zjistěte odesílatele |
| `proxy_late_critical` | Kritické nálezy dorazily po výpadku a už se neopakovaly | Zkontrolujte stroj; samostatně se neotevřely |

## Security Center {#security-center}

Viz [Security Center](../admin/security-center.md).

| Druh | Co znamená | Co udělat |
|---|---|---|
| `seccenter`: uid0, no_pw, empty_ssh | Další účet s UID 0, prázdné heslo nebo SSH s prázdnými hesly | Opravte hned |
| `seccenter`: root_ssh, pw_ssh | SSH dovoluje rootovi či všem přihlášení heslem | Přejděte na klíče |
| `seccenter`: eol, eol_soon | Systém už nedostává, nebo brzy nebude dostávat opravy | Naplánujte přechod na novou verzi |
| `seccenter`: kev, critical_cve | Zneužívané nebo kritické zranitelnosti s dostupnou opravou | Aktualizujte, nejdřív zneužívané |
| `seccenter`: no_firewall, no_fail2ban | Neplatí žádný firewall, nebo neběží fail2ban | Zapněte je |

## Předpovědi a metriky {#trends}

| Druh | Co znamená | Co udělat |
|---|---|---|
| `hw_trend` | Disk se zaplní či opotřebí, nebo mu rostou chyby | Jednejte před uvedeným termínem |
| `sensor_trend` | Hodnota čidla míří mimo obvyklé meze | Zjistěte příčinu |
| `telemetry_anomaly` | Metrika je daleko od obvyklé hodnoty | Podívejte se na graf; očekávané ignorujte |
| `telemetry_alert`, `agent_threshold` | Metrika překročila váš limit | Reagujte, nebo upravte pravidlo |

## Logy, kontroly a jiné systémy {#sources}

| Druh | Co znamená | Co udělat |
|---|---|---|
| `system_detector` | Nedostatek paměti, pád jádra či jiná chyba v systémovém logu | Přečtěte řádek a zkontrolujte stroj |
| `services_detector` | V logu je služba uvedená jako selhaná | Opravte službu |
| `custom_pattern` | Řádek odpovídá vašemu vzoru | Podle účelu vzoru |
| `syslog_*` | Zpráva přijatá přes syslog | Prověřte ji u odesílatele |
| `grafana_*`, `am_*`, `zabbix_*`, `inbound_webhook` | Hlášení z Grafany, Alertmanageru, Zabbixu nebo webhooku | Řešte ve zdrojovém systému; webhooky mohou mít vlastní jméno |
| `heartbeat_monitor`, `ssl_expiry_check` | Sledovaná adresa neodpovídá, nebo jí brzy vyprší certifikát | Zkontrolujte službu; obnovte certifikát |
| `dns_monitor` | Doména se nepřekládá, nebo se změnil její záznam | Potvrďte plánovanou změnu; jinak vyšetřete |
| `ssh_update_check`, `ssh_host_key` | Aktualizace zjištěné přes SSH, nebo nesedí klíč stroje a kontrola neběží | Aktualizujte; klíč před přijetím ověřte |
| `auto_remediation` | Automatická náprava selhala | Opravte ručně |
| `root_login` | Přihlášení roota z neznámého klíče či adresy | Ověřte, kdo to byl |
| `file_integrity_monitor` | Soubor sledovaný serverem se změnil, zmizel či vrátil | Ověřte změnu |
| `sentinel_api_watch` | Někdo sáhl na nastraženou cestu či údaj v API Sentinelu | Najděte zdroj a zablokujte ho |

## Zdraví Sentinelu {#sentinel-health}

Patří samotnému serveru („Kontrola Sentinelu“); zpráva nese jméno v závorce nebo popisuje detektor. Viz [kontrola sebe sama](../admin/self-check.md).

| Druh | Co znamená | Co udělat |
|---|---|---|
| `disk_low`, `db_large`, `wal_large` | Málo místa na disku, nebo velká databáze či její log | Uvolněte místo; zkontrolujte dobu uchování |
| `db_integrity`, `audit_chain` | Poškozená databáze nebo řetěz auditu | Nezasahujte, obnovte ze zálohy nebo vyšetřete |
| `backup_old`, `backup_unverified`, `backup_failed`, `backup_plain` | Zálohy jsou staré, neověřitelné, selhávají nebo nejsou šifrované | Opravte zálohování; nastavte veřejný klíč |
| `vuln_data_old`, `vuln_no_data` | Data o zranitelnostech jsou stará nebo pro některé stroje chybí | Zkontrolujte stahování |
| `webhooks_failing`, `notify_app_down`, `notify_app_phones` | Zprávy neodcházejí, nebo chybí spárované telefony | Zkontrolujte příjemce; spárujte znovu |
| `ai_gateway_down` | Brána AI neodpovídá | Zkontrolujte bránu |
| `cert_expiring` | Brzy vyprší certifikát webu | Obnovte ho |
| `process_memory`, `process_threads`, `process_cpu`, `queue_stuck` | Sentinel si bere příliš, nebo uvázly úlohy | Přečtěte log; případně restartujte |
| `restart_loop`, `runs_as_root` | Sentinel se často restartuje, nebo součást běží jako root | Najděte příčinu; vraťte vlastní účet |
| `config_not_loaded`, `log_unread` | Nenačetla se konfigurace nebo se nezpracoval log | Opravte uvedenou chybu |
| `fim_unreadable` | Sledované soubory nejdou číst | Přidejte práva, nebo je odeberte |
| `agent_pending`, `agents_unsigned` | Nové stroje čekají na schválení, nebo stroje nepodepisují požadavky | Schvalte jen známé; zapněte podpisy |
| `admins_no_2fa`, `phone_keys_unused` | Správci bez druhého faktoru, nebo nepoužívané klíče telefonů | Zapněte TOTP; staré klíče smažte |
| `duty_config`, `duty_old`, `duty_people` | Rozpis služeb je chybný, zastaralý nebo v něm chybí lidé | Opravte rozpis |
| `detectors_missing` | Nenačetly se detektory z konfigurace | Doinstalujte je nebo opravte konfiguraci |
| `detector_failing`, `bad_ok_match` | Detektor opakovaně padá, nebo má nepoužitelný vzor úspěchu | Opravte detektor či vzor |
| `stale_input` | Do logu, který detektor čte, přestala chodit data | Opravte zdroj dat |

## Nezabezpečená instalace {#installation}

Také kontroly samotného serveru, viz [kontrola sebe sama](../admin/self-check.md).

| Druh | Co znamená | Co udělat |
|---|---|---|
| `weak_secret_key`, `initial_password`, `plaintext_password` | Nebezpečný tajný klíč, stále první heslo, nebo heslo v čitelné podobě | Změňte je |
| `plain_http`, `ldap_plain` | Web nebo LDAP běží bez šifrování | Zapněte TLS |
| `config_readable`, `secret_files`, `data_dir_open` | Ostatní uživatelé mohou číst konfiguraci, tajemství nebo data | Zpřísněte práva |
