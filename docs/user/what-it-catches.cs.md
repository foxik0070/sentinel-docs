# Co zachytí a co se potom stane

U každého útoku nebo poruchy: která část to vidí, co se stane samo a co zbývá na člověka. O částech samotných viz [Komponenty](../components/index.md).

!!! info "Jak číst sloupec „samo“"
    Sentinel vždy založí nález a pošle upozornění podle vašeho nastavení. Sloupec říká, co se stane **navíc**. *Volitelně* znamená, že se nic neděje, dokud to nezapnete; většina reakcí začíná nanečisto, jen se zapíše, co by se provedlo. Viz [Automatická reakce](../components/auto-response.md).

## Útoky

| Co se děje | Kdo to vidí | Samo | Co udělá člověk |
|---|---|---|---|
| Někdo hádá hesla přes SSH | agent (`security.auth_failures`) | volitelně: adresa se zablokuje ve fail2ban toho stroje (`auth_failures_ban`) | ověří, že se nikdo nedostal dovnitř; nález uzavře, nález o blokaci se sám nezavře |
| Někdo z internetu se připojí k [pasti](../admin/traps.md) | Alert (honeypot) | volitelně (`[mikrotik] auto_block`, domácí režim): blokace na routeru po 3 zásazích během 24 hodin | obvykle nic |
| Provoz z adresy na veřejném seznamu útočníků | Aegis | adresa se zablokuje na routeru nebo na mostu sondy, jakmile je blokování nastavené | nic; odblokuje, když to byl někdo známý |
| Závažný poplach o průniku v síťovém provozu | Aegis | vnější adresa se zablokuje, s [výjimkami](../components/aegis.md#co-se-nikdy-neblokuje-automaticky); v nejasných případech se jen nabídne člověku | podívá se na zařízení uvnitř: odpovědělo, je aktuální? |
| Někdo přečetl návnadový soubor | agent, Overwatch | nic | považuje účet za napadený, dokud neví, kdo soubor četl; může to být záloha nebo antivirus |
| Někdo použil klíč z návnadového souboru | Alert | nic | totéž, navíc zná adresu, odkud přišel |
| Změnily se `authorized_keys` nebo cron | agent (`security.monitor_suspicious`) | seberou se důkazy; volitelně: účet se zamkne, jeho procesy se ukončí a adresy zablokují | zeptá se majitele účtu; když o změně neví, nechá účet zamčený a stroj prověří |
| Reverzní shell, těžba kryptoměn, program běžící z `/tmp` nebo ze smazaného souboru | agent (`security.monitor_suspicious`) | nic | odpojí stroj od sítě a nechá ho běžet kvůli prověření |
| Rootkit přes `/etc/ld.so.preload`, další účet s UID 0, soubor SUID v dočasném adresáři | agent (`security.monitor_suspicious`) | nic | totéž; když se to potvrdí, stroj znovu nainstaluje |
| Web shell v adresářích webu | agent (`security.monitor_web_roots`) | nic | odstraní skript, zjistí, jak se tam dostal, a změní hesla, která web používá |
| Nový naslouchající port, nový člen privilegované skupiny, spojení na port typický pro reverzní shell | agent (`monitor_ports`, `monitor_priv_groups`, `monitor_outbound`) | nic | byla to plánovaná změna? když ne, najde program nebo člověka |
| Přihlásil se root | agent (`security.monitor_root_logins`) | nic | ověří, že to byl někdo z vás |
| Někdo změnil soubory agenta nebo systémové logy | agent (ochrana sebe sama) | nic | někdo možná zametá stopy: porovná čas s aktualizací a stroj prověří |
| AI nástroj běží tam, kde je zakázaný | agent (`ai.monitor_sessions`) | volitelně: proces se ukončí (`ai_processes`) | promluví si s uživatelem |
| Je nainstalovaný balíček se známou zranitelností | Sentinel, ze seznamu balíčků od agenta (`checks.inventory`) | nic | aktualizuje; začne těmi, které se zneužívají, viz [Zranitelnosti](../admin/vulnerabilities.md) |

## Poruchy

| Co se děje | Kdo to vidí | Samo | Co udělá člověk |
|---|---|---|---|
| Plní se disk | agent (`storage`); [predikce](predictions.md) řekne, kdy bude plný | uzavře se, když je zase místo | uvolní místo nebo disk zvětší |
| Disk dosluhuje, pole je degradované | agent (`storage.monitor_disk_health`, `monitor_wearout`, `monitor_raid`) | nic | ověří zálohy a disk vymění |
| Služba spadla nebo se pořád restartuje | agent (`services`, `system.*`) | nic; u nálezů detektorů logů volitelně `systemctl restart` | přečte žurnál služby |
| Svazek není připojený nebo neodpovídá | agent (`mounts`) | u nálezů detektorů logů volitelně `mount -a` | zkontroluje síť a úložiště |
| Došla paměť a jádro ukončilo proces | agent (`kernel.monitor_oom`) | nic | najde, co ji spotřebovalo |
| Přehřátí, stojící ventilátor, běh na baterii | agent (`temperature`, `hardware.*`) | nic | zkontroluje chlazení nebo napájení |
| Stroj se odmlčel | Sentinel, po 3 minutách | uzavře se, když se stroj zase ozve | je vypnutý stroj, nebo jen agent či síť? |
| Čekají bezpečnostní aktualizace | agent (`security.check_system_updates`) | volitelně: Sentinel stroj aktualizuje, nikdy ho nerestartuje | aktualizuje a naplánuje restart |
| Končí certifikát | agent (`security.ssl_certs`) | nic | obnoví ho |
| Záloha je stará | agent (`backup.*`) | nic | spustí ji a zkusí z ní něco obnovit |
| Web nebo služba v síti neodpovídá | agent (`network.http_checks`), Alert (kontroly služeb) | uzavře se, když zase odpovídá | podívá se na službu |
| V síti je neznámé zařízení | Alert (sken sítě) | nic | pojmenuje ho, nebo zjistí, čí je |

## Když se porouchá samo hlídání

Mrtvý hlídač vypadá jako klidný den. Proto je i jeho mlčení nález.

| Co se porouchalo | Jak se to dozvíte |
|---|---|
| Aegis nevidí provoz, Suricata neběží, sonda mlčí | vysoký nález, [oznamuje se jako kritický](notifications.md#zavady-oznamovane-jako-kriticke) |
| honeypot je nezvykle tichý nebo se jeho události nedostanou do databáze | nález od Alertu, viz [Pasti](../admin/traps.md#kdyz-selze-past-sama) |
| log, který čte detektor, přestal přibývat | nález pro ten zdroj |
| neodpovídá služba upozornění nebo webhook | [samokontrola](../admin/self-check.md) Sentinelu |
| Sentinel Proxy mlčí nebo ztratila hlášení | [její nálezy](../components/proxy.md#nalezy) |
| neběží sám Sentinel | **zevnitř vám to nic neřekne**; hlídejte jeho adresu odjinud |

## Co nedělá

- Nenahrazuje zálohy, aktualizace ani firewall.
- Nevidí do šifrovaného provozu. Aegis vidí, kdo s kým mluví, a to, co šifrované není.
- Většina kontrol agenta je **vypnutá**, dokud je nezapnete. Názvy v závorkách jsou přepínače pod `checks:` v [jeho konfiguraci](../components/agent.md#kontroly).
- Kontrola, která bere první běh jako výchozí stav (soubory, programy SUID, porty), neví, že tam něco špatného už bylo. Agenta instalujte na čistý stroj.
