# Sentinel Dashboard (nástěnný displej)

!!! note "Ještě nevyzkoušeno naživo"
    Proti skutečnému Sentinelu, na skutečném Raspberry Pi ani na televizi zatím neběžel.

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

## Klíč

V Sentinelu vytvořte pro dashboard klíč s rozsahem **`read:display`** a platností, viz [Přístup a role](../admin/access.md#klic-nastenne-obrazovky). Sentinel starší než 2026.12.202 potřebuje klíč `read`: **ukradený klíč `read` čte všechny nálezy a stroje.** Nikdy nepoužívejte `read:root`, `write` ani `admin`.

## Nastavení služby

Balíček je v [repozitáři balíčků](../admin/installation.md#1-pridejte-repozitar-balicku); repozitář přidejte na stroji dashboardu a pak:

```bash
sudo apt install sentinel-dashboard      # RHEL: sudo dnf install sentinel-dashboard
sudo install -m 640 -o root -g sentinel-dashboard /dev/null /etc/sentinel-dashboard/home.key
sudoedit /etc/sentinel-dashboard/home.key          # vložte klíč
sudoedit /etc/sentinel-dashboard/dashboard.conf
```

```ini
[sentinel:home]
name = Domov
public_name = Síť A
url = https://sentinel.example.org
key_file = /etc/sentinel-dashboard/home.key
```

```bash
sudo sentinel-dashboard check-config
sudo systemctl enable --now sentinel-dashboard
```

Služba poslouchá na `127.0.0.1:5059` a vlastní TLS nemá.

## Kde je obrazovka

| Cesta | Jak |
|---|---|
| Raspberry Pi s televizí přes HDMI | služba i prohlížeč na jednom Pi přes `http://localhost:5059`: `cage` s Chromiem v kioskovém režimu spuštěný po startu, bez pracovního prostředí; do sítě není nic vystaveno |
| Tablety, počítače, další obrazovky | služba na vlastním stroji za HTTPS proxy (nginx, Caddy), která nastavuje `X-Forwarded-For` |
| Android TV | malá aplikace ukazuje stránku; její APK je přiložené u [vydání](https://github.com/foxik0070/sentinel-dashboard/releases) (ne ve složce aktualizací aplikace). Na televizi **nevyzkoušeno**. Televize musí udržet cookies i po restartu a důvěřovat certifikátu |

Přesný postup (kiosková služba, nezhasínající obrazovka, příklad pro nginx) je v `INSTALL.cs.md` balíčku v `/opt/sentinel-dashboard/`.

## Spárování obrazovky

Nová obrazovka ukáže kód platný 10 minut. Schvalte ho na serveru dashboardu:

```bash
sudo sentinel-dashboard pair ABCD-EFGH --name "TV v kanceláři" --mode full
sudo sentinel-dashboard displays
sudo sentinel-dashboard revoke <id>
```

`--mode public` je pro obrazovku, kterou vidí návštěvy: žádná jména ani adresy, jen závažnosti, obecný druh nálezu a počty. Obrazovku může v prohlížeči schválit i správce Sentinelu, viz [Spárování nástěnného displeje](../admin/access.md#sparovani-nastenne-obrazovky).

## Bezpečnost

- Obrazovka jen čte, a jen to, co dostala při spárování.
- Klíč zůstává na serveru dashboardu v souboru čitelném pro službu a roota; obrazovka ho nikdy nedostane.
- Dashboard nechte uvnitř své sítě nebo VPN a myslete na to, kdo chodí kolem obrazovky.
