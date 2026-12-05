# Automatická reakce na bezpečnostní nález

Sentinel umí na bezpečnostní nález zareagovat sám: posbírat důkazy, navrhnout
zásah, nebo zásah provést. Tahle stránka říká, co to dělá, jak se to nastavuje
a — především — jaké jsou pojistky a proč každá existuje.

!!! warning "Výchozí je režim načisto"
    Automatický zásah je **vypnutý**. Reakce se vyhodnotí a zaloguje, ale nic
    se nespustí, dokud režim vědomě nepřepne správce. Zapínejte ho teprve, když
    z běhu načisto víte, jak často a na koho by to zasáhlo.

## Kde to běží a proč právě tam

Reakce běží **v agentovi, na dotčeném stroji** — ne na serveru přes SSH.

Agent na tom stroji už je, takže k zásahu nepotřebuje žádné přihlašovací údaje,
a funguje i ve chvíli, kdy na uzel server nedosáhne. To je přesně okamžik, kdy
na reakci záleží nejvíc: pokud se rozbila právě cesta od serveru, reakce řízená
po SSH by nebyla k dispozici tehdy, kdy je potřeba.

## Dvě vrstvy

### Sběr důkazů — výhradně čtení

Nález sám o sobě říká jen *něco se změnilo*. Kdo byl v tu chvíli přihlášen,
odkud, co běželo a jak soubor doopravdy vypadá jsou údaje, které rozhodují,
jestli šlo o legitimní změnu — a za pár minut zmizí.

Sběr proto běží hned při nálezu a **nic nemění**: žádný zápis, žádný shell, jen
čtecí programy. Selhání sběru nikdy neshodí hlášení samotného nálezu.

Všechen sebraný text prochází redakcí tajemství, než opustí stroj. Redakce podle
vzorů je best-effort, takže limity jsou záměrně nízké: čím méně textu stroj
opustí, tím menší plocha pro únik.

### Zásah — za brankou

Zásah je rozdělený na **rozhodování**, které nic nespouští a je proto celé
testovatelné, a na **provedení** s jedinou brankou. Bez `mode: execute` provedení
neudělá nic než zápis do žurnálu.

Dodávaný playbook `compromised_account` má tři kroky:

| Krok | Co udělá |
|---|---|
| `ban_source_ips` | Zablokuje adresy aktivních sezení účtu |
| `lock_shell` | Přidá do shellových souborů hlášku a `exit 1` |
| `kill_user_processes` | Ukončí **všechny** procesy účtu |

## Konfigurace

```yaml
checks:
  security:
    evidence:
      enabled: true
      collect: [files, processes, connections, logins, crontab]

    auto_response:
      mode: dry_run            # log_only | dry_run | propose | execute

      limits:
        max_per_host_per_hour: 3
        max_total_per_hour: 10

      never_lock:
        uid_below: 1000
        users: []              # doplnit před přechodem na execute
        hosts: []              # např. vzory managementu

      undo_dir: /var/lib/sentinel

      playbooks:
        compromised_account:
          triggers:
            - "persistence:authorized_keys"
            - "persistence:cron"
          steps: [ban_source_ips, lock_shell, kill_user_processes]
          message: |
            Účet byl uzamčen kvůli podezřelému chování.
            Kontaktujte prosím správce systému.
```

Agent čte konfiguraci **jen na SIGHUP**, ne sám. Po úpravě je potřeba poslat
`kill -HUP <PID agenta>`.

## Pojistky a důvod, proč každá existuje

**Výchozí je `dry_run`.** Vše se vyhodnotí a zaloguje, nic se nespustí.

**Prázdný `never_lock.users` režim `execute` odmítá.** Zamknutí služebního účtu
by oslepilo monitoring přesně ve chvíli incidentu, takže ten seznam musí být
vědomý zápis, ne výchozí hodnota, kterou nikdo neprošel.

**Strop zásahů přežije restart.** Je součástí ukládaného stavu agenta, takže se
nedá obejít smyčkou restartů.

**Účet, u kterého nejde zjistit UID, se považuje za chráněný.** Když nevíme, co
je to za účet, nezamykáme ho.

**Playbook spouští jen změna klíčů nebo cronu.** To je silný signál. Spouštět ho
na každý nález podezřelého chování by znamenalo i běžné věci, a každá by zamkla
uživatele.

**Hláška je konfigurace, ne kód**, takže kontaktní údaje patří nasazení, ne
projektu.

## Následky, které je potřeba zvážit předem

Nejde o nedomyšlenosti, ale o vědomé kompromisy:

- **Zámek nevyprší sám.** Falešný nález drží uživatele uzamčeného, dokud někdo
  nespustí odemykací skript.
- **Ukončí se i dávkové úlohy.** Na výpočetním login uzlu to může znamenat
  ztrátu hodin práce, kterou útočník nezpůsobil.
- **Zablokování adresy aktivního sezení může zasáhnout i jiné**, pokud uživatel
  chodí přes NAT.
- **Když účet není přihlášen, nezablokuje se žádná adresa** a zbylé kroky se
  přesto provedou.

## Vrácení zásahu

Zamknutí zazálohuje původní shellové soubory a vyrobí odemykací skript v
`undo_dir`. Každý provedený zásah se navíc zapíše do **trvalé bezpečnostní
historie** se spouštěčem, účtem a cestou k tomu skriptu — takže ten, komu
uzamčený uživatel zavolá, vidí, co se stalo, místo hádání. Ta historie žije mimo
databázi a přežije i potvrzení nebo smazání nálezu.

Odemčení záměrně **neodblokuje** adresy a nevrátí ukončené procesy. To jsou
samostatné, výslovné kroky.

Celý postup je v `UNLOCK.md` v repozitáři agenta.

!!! note "Odemčení samo nic neřeší"
    Zámek spustila změna SSH klíčů nebo cronu. Pokud byl účet skutečně
    kompromitovaný a vy ho jen odemknete, útočník si přístup zachová. Ověřte, že
    změna byla legitimní — důkazy přiložené k nálezu jsou tam právě na to — a
    teprve pak odemykejte.

## Proč se bezpečnostní nálezy nezavírají samy

Nález v bezpečnostním kanálu se **nezavře**, když ho zdroj přestane hlásit.
„Útok přestal" není „útok nebyl", a rozhodně to není „někdo se na to podíval".

Když zdroj pošle OK, zaznamená se čas, kdy to přestalo být vidět, a nález
zůstává aktivní, dokud ho člověk nepotvrdí. Notifikace to říká: *již neprobíhá —
čeká na potvrzení*, místo *vyřešeno*.

Které detekce jsou bezpečnostní, určuje mapování kanálů, takže přidání detektoru
nevyžaduje změnu kódu:

```yaml
channels:
  root:     ["root_monitor", "agent_security_root_monitor"]
  security: ["agent_security_*", "detector_security", "sentinel_alert_*"]
```

Vyhodnocuje se v daném pořadí a **vyhrává první shoda** — vzory se překrývají,
takže na pořadí záleží.
