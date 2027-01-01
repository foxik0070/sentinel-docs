# Slovníček

| Pojem | Co znamená |
|---|---|
| **Agent** | Malý program na sledovaném stroji. Každou minutu zkontroluje stav (disky, služby, bezpečnost…) a pošle ho Sentinelu. Sám se k Sentinelu připojuje. |
| **Detektor** | Pravidlo v Sentinelu, které čte jeden druh logu (monitoring, tikety, logy služeb) a hledá v něm problémy. Detektory se instalují balíčky. |
| **Nález (incident, issue)** | Jedna konkrétní věc, která není v pořádku — „disk plný“, „služba spadla“. Trvá, dokud ji zdroj hlásí; pak se sám vyřeší. |
| **Závažnost** | Jak je nález vážný: **kritická** (znamení útoku), **vysoká**, **střední**, **nízká** (údržba). Určuje, jestli přijde upozornění hned. |
| **Kategorie** | Druh nálezu: **Bezpečnost**, **Root** (přihlášení roota), **Agenti**, **Infrastruktura**, **Údržba** (aktualizace, restarty), **Predikce**, **Autonomie** (automatické zásahy). |
| **Potvrzení** | Agent posílá aktivní nález znovu každou minutu, aby Sentinel věděl, že pořád trvá. Proto se nález sám vyřeší, když přestane chodit. |
| **Opakovaný (#recurring)** | Nález, který se během 24 hodin vrátil poté, co byl aspoň dvakrát vyřešený. |
| **Ignorovat** | Nález se přestane zakládat i hlásit. Jednou měsíčně přijde připomínka, pokud se pořád objevuje. |
| **Planý poplach** | Označení, že hlášení bylo chybné. Pomáhá ladit detektory a AI. |
| **Denní souhrn** | Jedna zpráva denně (výchozí v 8:00) se vším, co nemuselo přijít hned. |
| **Predikce** | Odhad z dlouhodobých dat — kdy se zaplní disk, kdy dosluhuje SSD, co se mění. |
| **Běžný rozsah** | U senzorů rozsah hodnot, ve kterém se metrika obvykle pohybuje; počítá se z historie. |
| **Automatická reakce** | Volitelné zásahy agenta (blokace útočníka, ukončení procesu). Výchozí je jen „nanečisto“ — nic se neprovede, jen zapíše. |
| **Alert** | Samostatný bezpečnostní dashboard sítě (útoky, blokace, honeypot), který posílá hlášení Sentinelu. |
| **RT** | Tiketový systém; Sentinel umí ukazovat tikety po termínu. |
| **Home Assistant** | Domácí/firemní automatizace, přes kterou mohou chodit upozornění na telefon. |
| **Cesta** | Kam vám upozornění chodí: aplikace v telefonu, Home Assistant, e-mail, ntfy, Teams nebo webhook. Každá kategorie má hlavní cestu a může mít zálohu. |
| **Párování** | Připojení telefonu pro šifrovaná upozornění: QR kód a porovnání otisku. |
| **sentinel-notify** | Služba, která nosí šifrovaná upozornění do telefonů. Sama je nepřečte. |
| **Sentinel Proxy** | Služba, která předává hlášení agentů z oddělené sítě. Nad stroji nemá žádná práva. |
| **Doručeno později** | Hlášení, které při výpadku čekalo v proxy. Když stroj mezitím řekl něco novějšího, jde jen do jeho historie. |
| **Služba (dne)** | Kdo má dnes na starosti nálezy, čte se z tabulky Google. Kdo má službu, dostane kritické nálezy bez ohledu na vlastní nastavení. |
| **Čeká na schválení** | Stroj, který se zaregistroval sám. Sentinel od něj nic nepřijme, dokud ho superadmin neschválí. |
| **Honeypot** | Falešné služby Alertu, které nemá nikdo důvod používat. Kdo se připojí, skenuje síť nebo útočí. Viz [Pasti](../admin/traps.md). |
| **Bludiště** | Vymyšlená „obnova klíče“ v honeypotu, která nikdy nekončí a útočníka zaměstná. |
| **Návnadový soubor** | Soubor s vymyšlenými přístupovými údaji, který agent uloží na stroj. Jeho přečtení je kritický nález. |
