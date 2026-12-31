# Sentinel Beacon (hlídač v liště)

!!! warning "Zatím nevydáno"
    Nic ke stažení zveřejněno není a repozitář balíčků `sentinel-beacon` neobsahuje; existují jen zkušební sestavení.

Malý hlídač v oznamovací oblasti pro Windows a Linux. Ptá se vašich Sentinelů na otevřené nálezy, nejhorší stav ukazuje jednou ikonou a na nový vážný nález upozorní systémovým oznámením. Jen čte; z nabídky se otevře Sentinel v prohlížeči.

## Co říká ikona

| Ikona | Význam |
|---|---|
| červený osmiúhelník | kritický nález |
| oranžový trojúhelník | nejhorší nález je vysoký |
| žlutý kosočtverec | jen střední nebo nízké nálezy |
| zelený kruh | všechny servery odpověděly a nemají nálezy |
| šedý čtverec | některého serveru se nelze zeptat, nebo žádný není nastaven |

Ikona není nikdy zelená, dokud se některého serveru nelze zeptat. Ignorované, odložené a převzaté nálezy se nepočítají.

## API klíč

V Sentinelu jako správce vytvořte REST API klíč s rozsahem **`read`** (`read:root` jen pokud chcete i ROOT nálezy), viz [Přístup a role](../admin/access.md). Nikdy mu nedávejte klíč, který může něco měnit. Klíč se ukládá do systémové klíčenky, bez ní do souboru čitelného jen pro vás, a posílá se jen přes `https` s ověřeným certifikátem.

## Instalace

Na Linuxu ze souboru balíčku (během instalace je potřeba síť):

```bash
sudo apt install ./sentinel-beacon_<verze>_all.deb
sentinel-beacon                     # jako uživatel pracovní plochy; otevře se okno nastavení
mkdir -p ~/.config/autostart && cp /usr/share/applications/sentinel-beacon.desktop ~/.config/autostart/
```

Poslední řádek ho spouští po přihlášení. GNOME ukazuje ikony v liště jen s rozšířením *AppIndicator*.

Pro Windows zatím žádný soubor zveřejněn není: sestavuje se ze zdrojových kódů (`packaging\build-windows.ps1`) a soubor není podepsaný.

## Příkazový řádek

```bash
sentinel-beacon add Home https://sentinel.example.org    # zeptá se na klíč
sentinel-beacon check                                    # 0 klid, 1 nálezy, 3 nelze se zeptat
sentinel-beacon remove Home
```
