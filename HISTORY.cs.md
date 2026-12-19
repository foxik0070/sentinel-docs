# Historie změn

## 2026.12.074

- Alert: zálohy, jejich kontrola po každé noci a postup obnovy; DB-IP Lite jako volná náhrada souborů GeoLite2 s uvedením zdroje.
- Agent: jak vypnout kontrolu a schválení několika čekajících strojů najednou.

## 2026.12.073

- Zdokumentováno `/api/v1/status`.
- Zdokumentována kontrola `backup_unverified`.
- Zdokumentovány *Změny za 24 h* v centru událostí a tlačítko SBOM.
- Alert: zdokumentována pravidla blokace podle zemí a ASN.
- Alert: zdokumentována fronta blokací, které se nedostaly k routeru.
- Zdokumentován export SBOM (`/api/sbom/cyclonedx`).
- API: zdokumentován `/api/digest/changes`.
- API: zdokumentován `/api/issues/bulk_resolve`.
- Zdokumentován `--doctor` agenta.
- Zdokumentována volba agenta `containers`.
- Zdokumentována volba agenta `backup.repos`.
- Zdokumentována volba agenta `system.monitor_service_restarts`.
- Nová stránka **Co dělat, když to nefunguje** (Sentinel nenastartuje, prázdná stránka, stroje offline, návrat k předchozí verzi).
- Popsána kontrola adresy správce vůči blokaci.
- Popsána oprava času u podepsaných požadavků.
- Volby agenta `security.auth_failures.unit` a `log_path`: popsáno automatické určení.
- Zdokumentována volba agenta `checks.agent_protect.package_restart_note`.

## 2026.12.072

- Do stránky Samokontrola přidána kontrola `agents_unsigned`.
- Limit příjmu od agentů je teď na ověřeného agenta (30/min) s velkorysou ochranou na adresu (600/min, dřív 120/min na adresu): popsáno na stránce API a ve Zdrojích a zátěži.
- Nová stránka **Zdroje a zátěž**: naměřená spotřeba služeb, zátěžový test příjmu od agentů (25 až 800 agentů na jednom jádře), limity jednotek a chování těžkých kontrol. Zdokumentovány volby `intervals.load_shed_ratio`/`load_shed_max_defer` a self-check `process_cpu`.

## 2026.12.071

- Instalace na RHEL: repozitář používá dva klíče (registr pro metadata, release klíč Sentinelu pro balíčky) s `gpgcheck=1`; starý text tvrdil, že soubory rpm nejsou podepsané.

## 2026.12.070

- Zabezpečení instalace: pod jakým uživatelem běží Sentinel, AI brána a agent.

## 2026.12.069

- Sentinel 146: stroj, který se zaregistruje sám sdíleným tokenem, čeká na schválení (stránka agenta, tabulka self-checku s `agent_pending`).

## 2026.12.068

- Alert 055: sekce *Blocklist feed* na stránce Alertu (klíče pro příjemce, `/feed/*`, volby `[feed]`, co ven jde a co nikdy).

## 2026.12.067

- Agent 067: kontrola `security.monitor_web_roots` (web shelly) na stránce agenta; AI brána: minimální délka klíče 16 na síťové adrese.

## 2026.12.066

- Agent 066: `never_lock.users` přijímá zástupné znaky (`svc-*`); stránka o automatické reakci to ukazuje v příkladu.

## 2026.12.065

- Alert 054: volitelná značka v SSH pasti (`notice`, `notice_share`). Stránka agenta ukazuje aktuální ukázkovou `agent_version`.

## 2026.12.064

- Alert 053: záloha souborů nastavení, falešné služby VNC/MySQL/Redis, tlačítko pro stažení IOC. Opravené stránky aplikace (2026.12.006) a konzole (česky nebo anglicky).

## 2026.12.063

- Alert 052: `ssh_capture` (SSH honeypot se zachycením příkazů), `escalation` (eskalující blokace), export IOC `/api/ioc`.

## 2026.12.062

- Jednotné přihlášení do Alertu (Sentinel 144, Alert 051): `sso` v konfiguraci, `[sso]` v tabulce Alertu, co je nového pro 142–144; vývojářské stránky odpovídají rozdělení modulů.

## 2026.12.061

- Stránka agenta: ruční restart i restart aktualizací balíčku se hlásí (agent 064, Sentinel 142).

## 2026.12.060

- Reference API: 24 chybějících cest (sonda Aegis, lokální účty, hlasiče overwatch, historie a osoby root auditu) a `/api/aegis/ingest`.
- Konfigurace: 23 chybějících klíčů (souhrny a reporty, životní cyklus incidentů, eskalační a SLA pravidla, heartbeaty, DNS kontroly, cíle SLO, InfluxDB); dva klíče, které kód čte, ale nepoužívá, jsou tak pojmenované.
- Co je nového: verze 117 – 141. Stránka konzole: přihlášení API klíčem, hledání configu, nová okna. Stránky overhealth, pluginy a brána aktualizovány dříve v tomto vydání.
- Odstraněny pozůstatky hostovaného webu: starý instalátor `install_docs.py` a sekce o přesměrování nginx v řešení potíží.

## 2026.12.059

- Stránka Overhealth: soubor nastavení a `exclude`, pravidla SSH klíče, návratové kódy; sběr z Home Assistantu odstraněn.

## 2026.12.058

- Stránka Pluginy: nové parametry detektorů (limity teploty, `min_attempts`, `battery_entities`, `audit_logon_types`).

## 2026.12.057

- Stránka AI Gateway: limity generování, jména klientů, aktivní sonda, počítání tokenů ze streamu.

## 2026.12.056

- Nové stránky: Oprávnění a rozsah strojů, Samokontrola.
- Komponenty: zabezpečení a motivy webu HW, watchdog a chráněné adresy Aegis, motivy Alertu.

## 2026.12.055

- Stránka Zranitelnosti: filtr stavu opravy, dlaždice, seskupení.

## 2026.12.054

- Stránka agenta: změna konfigurace se hlásí hodinu.

## 2026.12.053

- Stránka Zranitelnosti: stránka CVE, pohled Podle CVE, `fetch_details`.

## 2026.12.052

- Stránka Zálohy: osobní údaje (GDPR) a upravitelná retence.

## 2026.12.051

- Nová stránka Zálohy a retence.

## 2026.12.050

- Nová stránka Audit a relace.

## 2026.12.049

- Security Center: stroje bez agenta (síťový pohled).

## 2026.12.048

- Security Center: nástroje seznamu, okno stroje, skupina menu Bezpečnost.

## 2026.12.047

- Alert: záložka Security Center je pryč (je to Security Center Sentinelu).

## 2026.12.046

- Security Center: nálezy a notifikace.

## 2026.12.045

- Agent: `critical_files_ignore`.

## 2026.12.044

- Nová stránka Security Center; nastavení agenta `checks.posture`.

## 2026.12.043

- Zranitelnosti: závažnost z CVSS, stroje bez seznamu balíčků v seznamu.

## 2026.12.042

- Autonomní aktualizace: stroje, které jsou vypnuté, se nezkouší a nehlásí (Sentinel 2026.12.128).

## 2026.12.041

- Playbook pro blokování zdrojů hrubé síly (agent 2026.12.056).

## 2026.12.040

- Nová stránka Zranitelnosti (administrátoři): seznam balíčků z agentů porovnaný s offline daty OSV/KEV/EPSS ve Sentinelu; nastavení agenta `checks.inventory`; API `/api/vulns/*`.

## 2026.12.039

- Známý externí přístup (`root_known_external`); nastavení swapu agenta.

## 2026.12.038

- Stránka agenta: ochrana proti zásahům (nálezy, pravidlo auditu pro čtení tokenu, kritické soubory, záznam reakcí, jistič).

## 2026.12.037

- Jednotka agenta: Python se spouští jen s `-E`.

## 2026.12.036

- Jednotka agenta: Python se spouští s `-E -s` (ne `-I`).

## 2026.12.035

- Reakce čekající na schválení (agent a server), limity API klíčů, ostree souborové systémy.

## 2026.12.034

- Protokol agenta: podepsané požadavky, připnutí certifikátu, rotace tokenů, přepínač pozastavení (konfigurace agenta a serveru).

## 2026.12.033

- „Zabezpečení instalace“: odkud balíčky pocházejí (podpisy, závislosti se zámkem hashů, SBOM a audit).

## 2026.12.032

- Agent: holé HTTP se odmítá, kontroly sebe sama, užší jednotka (klíče configu, bezpečnostní model, tabulka sandboxu).

## 2026.12.031

- Nová stránka „Zabezpečení instalace“ (počáteční heslo, rozhraní, TLS, vzorový firewall, nálezy samokontroly); klíče `[server]` a `[honeypot]` Alertu.

## 2026.12.030

- Novinky: Alert 2026.12.043–044 (bezpečnostní audit).

## 2026.12.029 — Bezpečnostní audit

- Nová sekce „Sandbox služeb“ (Údržba), config klíče `alert_url`, `hsts_seconds`, `verify_tls` a `ca_bundle` v `[pihole]`/`[siem]` Alertu, `[sentinel] public_url`. Novinky pro Sentinel 113–116.

## 2026.12.028 — Bezpečnostní audit a úklid

- Role: surové logy pro adminy; povolené příkazy a nastavení přihlašování, dat a cílů příkazů pro superadmina. Nové sekce configu `rt` (ověřování certifikátu) a `hw` (přihlášení HW proxy). Novinky Sentinelu 105–112.

## 2026.12.027 — Nasazení Aegis

- Nová stránka *Nasazení Aegis*: NanoPi R5S a alternativní desky, mini PC, Proxmox VE (mosty nebo passthrough), VMware ESXi; most, Suricata, pravidla a paměť, agent, ověření. Stránka Aegis popisuje vydanou sondu.

## 2026.12.025 — Stav a Alert

- Stavová stránka za přihlášením; přihlašování v Alertu; blokace z Aegis.

## 2026.12.024 — Licence

- Licence změněna na PolyForm Noncommercial 1.0.0 (dřív MIT).

## 2026.12.014–2026.12.019 — Dokumentace podle rolí

- Přepsáno podle rolí: *Začínáme*, *Pro uživatele*, *Pro správce*, *Komponenty*, *Pro vývojáře*, *Reference*. Každá stránka komponenty ověřena proti kódu; diagramy z lokální knihovny; staré příručky vyřazeny.

## 2026.12.001–2026.12.013 — Vestavěná dokumentace

- Dokumentace je vestavěná v Sentinelu (ikona knihy) z tohoto balíčku; hostovaný web zrušen.
- Průběžně srovnávaná s vydáními Sentinelu, agenta a Alertu v prosinci 2026 (predikce, kategorie upozornění, srozumitelné nálezy, konfigurace agenta).
- `tests/test_docs.py` staví dokumentaci ve striktním režimu (rozbité odkazy a kotvy selžou).
