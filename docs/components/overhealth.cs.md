# Sběrač Overhealth (ukončen)

!!! warning "Ukončeno"
    **Sentinel Overhealth** — sběrač, který se přihlašoval na stroje přes SSH a zapisoval logy pro detektory — se už nevyvíjí ani nevydává. Totéž platí pro balíček [`sentinel-plugins`](plugins.md), který většinu těch logů četl.

## Co použít místo něj

- Místní kontroly stroje dělá [agent Sentinelu](agent.md) ([Nasazení agentů](../admin/agents.md)). Navazuje jen odchozí HTTPS spojení; na stroj se nikdo nepřihlašuje.
- Na infrastrukturních serverech, kde nesmí běžet celá služba agenta, lze použít [Sentinel Overwatch](https://github.com/foxik0070/sentinel-overwatch), hlásič postavený na kódu agenta, který jen čte.

## Odstranění

Na serveru, kde Overhealth běžel:

```bash
sudo systemctl disable --now sentinel-overhealth.timer   # nebo odstraňte záznam v cronu
sudo rm /etc/systemd/system/sentinel-overhealth.timer
sudo apt-get remove sentinel-overhealth                  # RHEL: sudo dnf remove sentinel-overhealth
sudo systemctl daemon-reload
```

Potom:

1. **Odstraňte jeho SSH klíč.** Na každém stroji smažte řádek s klíčem `sentinel-overhealth` z `/root/.ssh/authorized_keys` a zbytky v `/opt/sentinel-overhealth/conf/`.
2. Smažte `/etc/sentinel/overhealth.conf`, pokud jste ho vytvořili.
3. V `/etc/sentinel/config.yaml` vypněte detektory, které četly jeho soubory — viz [Odstranění balíčku sentinel-plugins](plugins.md#odstraneni-balicku-sentinel-plugins); patří k nim i vestavěné `system_detector` a `services_detector`, pokud jejich logy nezapisuje nic jiného.
4. Smažte jeho staré soubory v `log_dir` (`/var/log/sentinel-commander/logs`), aby se nepovažovaly za aktuální data.
