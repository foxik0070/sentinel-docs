# Zprávy

Zprávy mezi lidmi, kteří Sentinel používají (od verze 2026.12.198). Otevře je tlačítko s obálkou v záhlaví, ukazuje i počet nepřečtených. Není to [chat s AI](chat.md): společný kanál ani soukromé zprávy AI nečte.

| Konverzace | Kdo ji čte | Jak dlouho zůstává |
|---|---|---|
| **Společný kanál** | všichni přihlášení | 30 dní |
| **Soukromá konverzace** | jen její dva účastníci, ani superadmin ne | 30 dní |
| **Diskuse u nálezu** | každý, kdo smí nález vidět; jsou to jeho komentáře a AI s nimi pracuje jako s částí nálezu | s nálezem |

!!! warning "Hesla sem nepatří"
    Kdo spravuje server, se technicky dostane k databázi a jejím zálohám.

## Psaní

- Zpráva má nejvýš 4000 znaků. Jeden člověk pošle nejvýš 20 zpráv a komentářů za minutu a 200 za hodinu.
- `@jméno` osloví konkrétního člověka, jména Sentinel při psaní nabízí. U nálezu se to dozví jen ten, kdo ho smí vidět.
- Odkazy ve zprávě jdou otevřít. Odkaz na nález ukazuje jen svou adresu a kdo nález vidět nesmí, ten se do něj nedostane.
- **Napsat** u toho, kdo má službu, začne soukromou konverzaci s ním.
- Vlastní zprávu můžete smazat. Text zmizí všem, zůstane jen poznámka, že byla smazána.
- Svoje zprávy si v okně můžete stáhnout.

V seznamu jsou i diskuse u nálezů, kde jste za posledních 30 dní psali nebo vás někdo zmínil.

Smazaný text se v databázi hned přepíše. V jejím pracovním logu (WAL) může zůstat, než se znovu použije, a zůstává ve starších zálohách.

## Když nejste u počítače

Každý přihlášený, i operátor nebo viewer, si může v [Moje notifikace](notifications.md#zpravy-od-lidi) zapnout upozornění na soukromou zprávu a na `@jméno`.

## Kdo vidí jen některé stroje

Soukromé zprávy a společný kanál jsou pro všechny. Diskuse u nálezu na stroji, který nesmíte vidět, není v seznamu, v počtu nepřečtených, v upozorněních ani ve staženém souboru. Viz [Oprávnění](../admin/permissions.md).
