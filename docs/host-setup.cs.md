# Příprava monitorovaného stroje pro funkce AI

Aby vrstva AI fungovala naplno, potřebuje Sentinel na každém monitorovaném stroji účet a přesně vymezená oprávnění. Tento dokument říká, **co nastavit a proč** — nejen příkazy ke zkopírování.

Bez této přípravy Sentinel dál běží a hlásí problémy, ale **neumí je podrobně prošetřit**. Diagnostika nic nevrátí, AI odpovídá z jediného řádku logu a její návrhy jsou mnohem méně užitečné.

---

## Proč vlastní účet a ne root

Sentinel má přes SSH přístup k celé infrastruktuře a část jeho rozhodnutí navrhuje jazykový model. Kdyby se přihlašoval jako root, měla by jakákoli chyba — v kódu, v modelu nebo podstrčená útočníkem přes obsah logu — neomezený dopad.

Účet `sentinel` proto ve výchozím stavu nemá žádná zvláštní práva. Práva roota dostane jen pro konkrétní příkazy uvedené v sudoers a ten seznam si můžete přečíst a schválit. **Co na seznamu není, Sentinel neprovede** — ani když to model navrhne.

---

## 1. Uživatel a klíč SSH

Založte účet bez hesla; interaktivní shell není potřeba — Sentinel spouští jednotlivé příkazy, ne relace.

```bash
useradd --system --create-home --shell /bin/bash sentinel
mkdir -p /home/sentinel/.ssh && chmod 700 /home/sentinel/.ssh
# Veřejný klíč Sentinelu (protějšek ssh_execution.key_path na serveru)
echo 'ssh-ed25519 AAAA... sentinel@monitor01' > /home/sentinel/.ssh/authorized_keys
chmod 600 /home/sentinel/.ssh/authorized_keys
chown -R sentinel:sentinel /home/sentinel/.ssh
```

Sentinel se připojuje s `BatchMode=yes` — **žádný příkaz nesmí chtít heslo**. Pokud ho chce, spojení tiše selže. Proto je níže v sudoers `NOPASSWD`.

Klíč doporučujeme omezit i v `authorized_keys` (`from="SENTINEL_IP"`), aby ho nešlo použít odjinud.

---

## 2. Skupina `systemd-journal` — bez ní je diagnostika napůl slepá

Na tento krok se zapomíná nejčastěji a projeví se nenápadně: `journalctl` zdvořile odpoví, že nic nevidí, a AI z toho usoudí, že v logu nic není.

```bash
usermod -aG systemd-journal sentinel
```

Členství začne platit **až po novém přihlášení**. Pozor na sdílená spojení SSH (`ControlPersist`) — drží původní skupiny, dokud nevyprší.

Ověření:

```bash
ssh sentinel@HOST id -nG          # musí obsahovat systemd-journal
ssh sentinel@HOST journalctl -n 5 --no-pager
```

Vypíše-li druhý příkaz *"You are currently not seeing messages from other users and the system"*, skupina chybí nebo ještě neplatí.

---

## 3. Sudoers — co smí Sentinel jako root

Soubor sudoers má být **podmnožinou** seznamu povolených příkazů aplikace (`allowed_commands` v konfiguraci Sentinelu). Aplikace i systém se musí shodnout, jinak se příkaz neprovede — dvě nezávislé pojistky.

Vytvořte `/etc/sudoers.d/sentinel` (vždy přes `visudo -f`, ať překlep nezamkne sudo):

```
# Výpis svazků (bez argumentů) a `mount -a`, nic víc
sentinel ALL=(root) NOPASSWD: /bin/mount "", /bin/mount -a

# Náprava — jen konkrétní služby, žádné hvězdičky
sentinel ALL=(root) NOPASSWD: /bin/systemctl restart nginx.service
sentinel ALL=(root) NOPASSWD: /bin/systemctl restart <další konkrétní jednotky>

# Aktualizace všech balíčků (deploy/sentinel-update z repozitáře Sentinelu, root:root 0755)
sentinel ALL=(root) NOPASSWD: /usr/local/sbin/sentinel-update

# Údržba logů
sentinel ALL=(root) NOPASSWD: /usr/bin/journalctl --vacuum-time=7d
sentinel ALL=(root) NOPASSWD: /usr/bin/journalctl --rotate
```

Dobře si rozmyslete, co sem dáte. **Nepište `systemctl restart *`** — dovolilo by restartovat cokoli včetně `sshd`, a tím přijít o vlastní přístup ke stroji. Vyjmenujte jednotky, které chcete spravovat automaticky.

**Nepište samotné `/bin/mount`.** Bez seznamu argumentů dovoluje každé připojení a připojení přes systémový adresář dává roota. Řádek výše povoluje přesně dva tvary, které Sentinel potřebuje: `""` znamená žádné argumenty.

**Nepište ani `apt-get upgrade`, `apt`, `dnf` nebo `dpkg`.** Dotaz dpkg na změněný soubor otevírá shell roota. Od 2026.12.198 Sentinel navrhuje a spouští každou aktualizaci všech balíčků jako `/usr/local/sbin/sentinel-update`, pro apt i dnf. Pokud skript na stroji chybí, řekne to výstup akce.

Ověření (nesmí chtít heslo):

```bash
ssh sentinel@HOST 'sudo -n mount | head -3'
```

### Které příkazy potřebují sudo

Sentinel doplňuje `sudo -n` **jen** před tyto začátky příkazů; všechno ostatní běží bez zvýšených práv:

| Skupina | Příkazy |
|---|---|
| Správa služeb | `systemctl restart/start/stop/enable/disable/mask/unmask/reload/daemon-reload` |
| Souborové systémy | `mount`, `umount` |
| Balíčky | `/usr/local/sbin/sentinel-update`; `apt-get`, `apt` a `dpkg`, když něco mění (pravidla výše je odmítnou) |
| Údržba logů | `journalctl --rotate`, `journalctl --vacuum` |
| Zálohy | `proxmox-backup-client garbage-collect` |
| Restart stroje | `reboot`, `shutdown`, `poweroff` |

Běžná diagnostika běží **bez sudo**: `ss`, `du`, `apt list`, `dpkg -l`, `df`, `free`, `uptime`, `ps`, `systemctl status`, `systemctl --failed`, `journalctl -p err`, `ip addr`, `dmesg`, `who`, `uname`.

---

## 4. Potřebné balíčky na stroji

Diagnostika AI vybírá z pevného katalogu příkazů. Chybějící nástroj Sentinel neshodí — krok vrátí chybu — ale zbytečně zhorší kvalitu diagnostiky.

| Balíček | K čemu |
|---|---|
| `iproute2` | `ss`, `ip` — porty a rozhraní |
| `procps` | `free`, `uptime`, `ps` |
| `coreutils` | `df`, `du`, `who` |
| `systemd` | `systemctl`, `journalctl`, `timedatectl` |
| `util-linux` | `dmesg`, `mount` |

V minimálních obrazech (Alpine, kontejnery distroless) mohou některé chybět nebo mít jinou syntaxi. Počítejte tam s omezenou diagnostikou.

---

## 5. Čtení logů aplikací

Sentinel čte systémový žurnál, ale aplikace často píší do vlastních souborů. Je-li adresář přístupný jen rootovi, diagnostika se tam nedostane a **dozvíte se jen, že služba spadla, ne proč**.

Tři možnosti, od nejlepší:

1. **Nasměrujte aplikaci do žurnálu** (`StandardOutput=journal` v jednotce). Nejčistší — Sentinel má přístup přes `systemd-journal` a nic dalšího se nastavovat nemusí.
2. **Přidejte `sentinel` do skupiny, které logy patří** (`usermod -aG adm sentinel`, patří-li skupině `adm`).
3. **Povolte konkrétní čtení v sudoers** — nejvýslovnější, ale chce údržbu:
   ```
   sentinel ALL=(root) NOPASSWD: /usr/bin/tail -n 50 /var/log/myapp/app.log
   ```

> Skutečný příklad: `/var/log/rpi-backup/` má práva `drwxr-x--- root root`, takže Sentinel ví, že záloha selhala, ale důvod z logu nepřečte.

---

## 6. Ověření přípravy

```bash
HOST=vas-stroj

ssh sentinel@$HOST id -nG                    # obsahuje systemd-journal?
ssh sentinel@$HOST journalctl -n 3 --no-pager # vrací záznamy, ne hlášku o právech?
ssh sentinel@$HOST 'sudo -n mount | head' # projde bez dotazu na heslo?
ssh sentinel@$HOST 'df -h; free -m; systemctl --failed --no-pager'
```

Přímo ze Sentinelu:

```bash
sudo python3 -c "
from sentinel import actions
for c in ('id -nG', 'journalctl -n 3 --no-pager', 'df -h'):
    ok, out = actions.run_ssh_command_real('$HOST', c, timeout=20, internal=True)
    print(('OK  ' if ok else 'ERROR'), c, '->', out[:80].replace(chr(10),' '))"
```

Poznámka: spouštějte jako **root** (`sudo`), protože soubor známých strojů `/var/lib/sentinel-commander/known_hosts` vlastní root. Pod jiným uživatelem selže přidání neznámého stroje.

---

## 7. Když AI odpovídá špatně

Než začnete ladit prompty, zkontrolujte tohle — příčina bývá většinou tady:

| Příznak | Nejpravděpodobnější příčina |
|---|---|
| Na všechno „nemám dost informací“ | chybí členství v `systemd-journal`, diagnostika vrací prázdno |
| Diagnostika hlásí prázdný výstup | chybí nástroj (`iproute2`, `procps`) |
| Obecné návrhy bez vazby na stav stroje | kroky diagnostiky selhávají — zkontrolujte sudoers |
| „sudo: a password is required“ | chybí `NOPASSWD` nebo příkaz není v sudoers |
| Ví, že služba spadla, ale ne proč | log aplikace je mimo žurnál a nečitelný — viz část 5 |

Úplný seznam provozních úskalí je v [Řešení potíží](TROUBLESHOOTING.md).

---

## Nejmenší kontrolní seznam přípravy

```bash
useradd --system --create-home --shell /bin/bash sentinel
usermod -aG systemd-journal sentinel
install -d -m 700 -o sentinel -g sentinel /home/sentinel/.ssh
echo 'ssh-ed25519 AAAA... sentinel@monitor01' > /home/sentinel/.ssh/authorized_keys
chmod 600 /home/sentinel/.ssh/authorized_keys
chown sentinel:sentinel /home/sentinel/.ssh/authorized_keys
visudo -f /etc/sudoers.d/sentinel     # viz část 3
```

Tím Sentinel získá **právo číst stav stroje a systémový log**. Právo cokoli měnit dostane jen tam, kde ho výslovně napíšete do sudoers — a i tak každý návrh změny prochází schválením v rozhraní.
