# Sentinel Dashboard (nástěnný displej)

!!! note "Ještě nevyzkoušeno naživo"
    Proti skutečnému Sentinelu ani na skutečném Raspberry Pi zatím neběžel. Aplikace pro televizi je vyzkoušená na televizi (jedna televize s Androidem 14); párovací obrazovka na televizi zatím vyzkoušená není.

Obraz jednoho nebo více Sentinelů jen pro čtení, pro televizi, tablet nebo prohlížeč: stav jedním velkým číslem, nejnovější vážné nálezy, stroje, služba dne, útoky na glóbu a služby. Z obrazovky nejde nic změnit.

```mermaid
flowchart LR
    A["Sentinel A"] --> D["sentinel-dashboard"]
    B["Sentinel B"] --> D
    D --> TV["Televize s Raspberry Pi"]
    D --> TAB["Tablet, počítač"]
```

## Co potřebuje

| Část | Požadavek |
|---|---|
| Služba dashboardu | Debian 13 nebo Raspberry Pi OS na něm založený (nebo jiný systém s Pythonem 3.11+), HTTPS ke každému Sentinelu |
| Sentinel | 2026.12.202 nebo novější kvůli klíči, který smí číst jen displej; starší fungují s širším klíčem |
| Útoky, místa a služby | Sentinel Alert nastavený v Sentinelu; místa a služby potřebují Alert 2026.12.096 nebo novější |
| Obrazovka | současný prohlížeč, který uchovává cookies |

Které Sentinely se ukazují, se volí pro každé nasazení: jedna sekce `[sentinel:<id>]` pro každý, jedna nebo více.

## Instalace a připojení

Balíček je v [repozitáři balíčků](../admin/installation.md#1-pridejte-repozitar-balicku):

```bash
sudo apt install sentinel-dashboard      # RHEL: sudo dnf install sentinel-dashboard
```

První instalace službu spustí; nic se needituje. Na obrazovce, která má být displejem, otevřete `https://<tento stroj>:5059/` (vlastní certifikát, prohlížeč jednou varuje; na stroji samotném `http://localhost:5159/`). Obrazovka ukáže QR kód a kód. Připojte ji volbou **Přidat displej** v Sentinelu nebo naskenováním v aplikaci, viz [Spárování nástěnné obrazovky](../admin/access.md#sparovani-nastenne-obrazovky) (Sentinel Commander 2026.12.203 nebo novější). Obrazovka, která kód ukázala, je pak spárovaná; další Sentinel přidáte tlačítkem **+** na spárované plné obrazovce.

**Dokud nemá první Sentinel, může si svůj připojit kdokoli, kdo se na dashboard dostane.** Připojte ho hned po instalaci. `sentinel-dashboard sentinels` vypíše připojené, `forget <id>` odebere.

Sentinel lze také zapsat do `/etc/sentinel-dashboard/dashboard.conf` s klíčem rozsahu **`read:display`** ([Přístup a role](../admin/access.md#klic-nastenne-obrazovky)); viz `INSTALL.cs.md` v `/opt/sentinel-dashboard/`. Sentinel starší než 2026.12.202 potřebuje klíč `read` a **ukradený klíč `read` čte všechny nálezy a stroje.**

## Kde je obrazovka

| Cesta | Jak |
|---|---|
| Raspberry Pi s televizí přes HDMI | služba i prohlížeč na jednom Pi: `cage` s Chromiem v kioskovém režimu (`INSTALL.cs.md`) |
| Tablety, počítače, další obrazovky | adresa dashboardu, přímo nebo za HTTPS proxy |
| Android TV | stránku ukazuje malá aplikace, viz níže |

## Aplikace pro Android TV

APK je v <https://repo.foxik-iot.cz/sentinel/apk-tv/>. Dashboard si najde v místní síti (nebo zadáte adresu). U vlastního certifikátu dashboardu ukáže jeho otisk SHA-256; porovnejte ho na serveru dashboardu a jednou potvrďte:

```bash
sudo openssl x509 -in /var/lib/sentinel-dashboard/tls-cert.pem -noout -fingerprint -sha256
```

Změněný certifikát odmítne a znovu se zeptá. Aplikace se aktualizuje sama: zkontroluje to po spuštění a jednou denně, novější verzi nabídne a před instalací se Android zeptá. Vyzkoušená je na televizi (jedna televize s Androidem 14); párovací obrazovka na televizi zatím vyzkoušená není.

## Nastavení ze Sentinelu

Od sentinel-dashboard 2026.12.005 a Sentinelu Commander 2026.12.204 se jazyk, velikost textu, animace, úsporný režim, zobrazené panely, veřejný režim, noční hodiny a zvuk nastavují v [okně Displeje](../admin/access.md#okno-displeje) v Sentinelu. Změna se projeví s dalším dotazem; displej dál jen čte. Veřejný režim zapnutý odtud displej jen zpřísní a vydrží i restart. S více Sentinely platí ten, který displej přidal jako první; starší Sentinel nemění nic.

## Další obrazovky

Další obrazovka ukáže kód platný 10 minut. Schvalte ho v Sentinelu (`/dashboard/approve`) nebo na serveru dashboardu:

```bash
sudo sentinel-dashboard pair ABCD-EFGH --name "TV v kanceláři" --mode full
sudo sentinel-dashboard displays
sudo sentinel-dashboard revoke <id>
```

`--mode public` je pro obrazovku, kterou vidí návštěvy: žádná jména ani adresy, jen závažnosti, obecný druh nálezu a počty.

## Bezpečnost

- Obrazovka jen čte, a jen to, co dostala při spárování.
- Klíč zůstává na serveru dashboardu v souboru čitelném pro službu a roota; obrazovka ho nikdy nedostane.
- Dashboard nechte uvnitř své sítě nebo VPN a myslete na to, kdo chodí kolem obrazovky.
