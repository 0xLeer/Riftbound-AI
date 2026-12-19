# Prüfset Top-Decks (Commit `a76294d`, Datenstand `c90b96218b79`)

Kennzahl der Stufe 1 (#87): Anteil der Kartenplätze der Top-Decks, deren Karte alle Verhaltenstests laut Kartentext besteht (`pruefset/karten.py`). Plätze ohne Test zählen als nicht korrekt. Top-Decks: S- und A-Tier des Meta-Radars (echte Turnierpartien), Kartenplätze aus den Konsens-Listen.

**Gesamt: 54/308 Plätze korrekt (17.5%), 93/308 geprüft; 13 von 113 Karten korrekt, 23 mit Test.**

| Deck | Legende | erwartete Siegquote | Meta-Anteil | Listen | geprüft | korrekt |
|---|---|---|---|---|---|---|
| Sett | Sett - The Boss | 56.6% | 3.0% | 7 | 44/44 | 24/44 |
| Draven | Draven - Glorious Executioner | 56.2% | 1.2% | 3 (wenige) | 0/44 | 0/44 |
| Fiora | Fiora - Grand Duelist | 54.8% | 3.8% | 8 | 24/44 | 13/44 |
| Reksai | Rek'Sai - Void Burrower | 54.2% | 4.2% | 7 | 2/44 | 0/44 |
| Vex | Vex - Gloomist | 53.5% | 6.6% | 21 | 0/44 | 0/44 |
| Irelia | Irelia - Blade Dancer | 53.2% | 5.5% | 10 | 1/44 | 1/44 |
| Rengar | Rengar - Pridestalker | 53.0% | 4.0% | 6 | 22/44 | 16/44 |

Konsens-Listen aus weniger als 5 Turnierlisten sind unsicher: Einzelne Plätze können sich mit dem nächsten Meta-Import verschieben.

## Karten

| Plätze | Karte | Status | Tests | Grund |
|---|---|---|---|---|
| 7 | Rampage | falsch | 2 | rampage_mit_zusatzkosten: Zusatzkosten (1 Body-Power) nicht bezahlt |
| 7 | Trifarian Captain | falsch | 2 | captain_sucht_in_den_obersten_vier: Hand ['Oben 1 zwei Power'] statt nur der passenden Einheit (Energie <= 3, Power <= 1) |
| 6 | Kinkou Initiate | falsch | 2 | kinkou_zieht_nicht_unter_5: gezogen, obwohl die anderen eigenen Einheiten nur Might 4 haben |
| 5 | Pillaged Armory | falsch | 4 | armory_deploy_an_jedes_schlachtfeld: Schlachtfeld nicht frei wählbar: erreichbar nur [0] (830.1.b.1) |
| 4 | Fiora - Victorious | falsch | 3 | fiora_mighty_ganking: kein GANKING als MIGHTY |
| 3 | Rengar - Trophy Hunter | falsch | 2 | rengar_an_schlachtfeld_mit_gegnern: im Showdown nicht an ein Schlachtfeld mit Gegnern spielbar (822.1.d) |
| 3 | Showstopper | falsch | 2 | showstopper_nur_aus_der_basis: Einheit am Schlachtfeld gebufft oder bewegt |
| 2 | Portable Portal | falsch | 3 | portal_ist_ausruestung_und_macht_bereit: als Einheit gespielt |
| 1 | Sett - Kingpin | falsch | 3 | kingpin_might_je_gebuffter_einheit_hier: Might 5 statt 5 + 2 |
| 1 | Valley of Idols | falsch | 1 | valley_einheit_hier_buffen: gespielte Einheit nicht gebufft |
| 9 | Punch First | korrekt | 2 |  |
| 8 | First Mate | korrekt | 1 |  |
| 8 | Pit Rookie | korrekt | 1 |  |
| 6 | Irresistible Faefolk | korrekt | 2 |  |
| 4 | Call to Glory | korrekt | 3 |  |
| 4 | Kayle - Justified | korrekt | 3 |  |
| 4 | Sunken Temple | korrekt | 2 |  |
| 3 | Nidalee - Cat Form | korrekt | 3 |  |
| 2 | Monastery of Hirana | korrekt | 2 |  |
| 2 | Sabotage | korrekt | 1 |  |
| 2 | Vi - Peacekeeper | korrekt | 2 |  |
| 1 | Ruin Runner | korrekt | 1 |  |
| 1 | Sett - The Boss | korrekt | 4 |  |
| 8 | Boots of Swiftness | ohne Test | 0 |  |
| 7 | Noxus Hopeful | ohne Test | 0 |  |
| 6 | Bedeviling Stranger | ohne Test | 0 |  |
| 6 | Defy | ohne Test | 0 |  |
| 6 | Discipline | ohne Test | 0 |  |
| 5 | Evelynn - Entrancing | ohne Test | 0 |  |
| 5 | Falling Star | ohne Test | 0 |  |
| 5 | Kai'Sa - Survivor | ohne Test | 0 |  |
| 5 | Reckless Innovator | ohne Test | 0 |  |
| 5 | Tideturner | ohne Test | 0 |  |
| 5 | Vex - Apathetic | ohne Test | 0 |  |
| 4 | Edge of Night | ohne Test | 0 |  |
| 4 | Ferrous Forerunner | ohne Test | 0 |  |
| 4 | Gust | ohne Test | 0 |  |
| 4 | Hunters' Circle | ohne Test | 0 |  |
| 4 | Inferna | ohne Test | 0 |  |
| 4 | Rebuke | ohne Test | 0 |  |
| 4 | Scuttle Crab | ohne Test | 0 |  |
| 4 | Switcheroo | ohne Test | 0 |  |
| 3 | Astral Heron | ohne Test | 0 |  |
| 3 | Bilgewater Tracker | ohne Test | 0 |  |
| 3 | Carrion Dredger | ohne Test | 0 |  |
| 3 | Charm | ohne Test | 0 |  |
| 3 | Cull the Weak | ohne Test | 0 |  |
| 3 | Defiant Dance | ohne Test | 0 |  |
| 3 | Faithful Manufactor | ohne Test | 0 |  |
| 3 | Grim Apothecary | ohne Test | 0 |  |
| 3 | Guardian Angel | ohne Test | 0 |  |
| 3 | Rift Herald | ohne Test | 0 |  |
| 3 | Riposte | ohne Test | 0 |  |
| 3 | Shepherd's Heirloom | ohne Test | 0 |  |
| 3 | Spinning Axe | ohne Test | 0 |  |
| 3 | The Good Stuff | ohne Test | 0 |  |
| 3 | Thrill of the Hunt | ohne Test | 0 |  |
| 2 | Bandle Scouts' Academy | ohne Test | 0 |  |
| 2 | Battle Preparations | ohne Test | 0 |  |
| 2 | Cleave | ohne Test | 0 |  |
| 2 | Concert Poster | ohne Test | 0 |  |
| 2 | Elder Dragon | ohne Test | 0 |  |
| 2 | Elnuk Herd | ohne Test | 0 |  |
| 2 | Find Your Center | ohne Test | 0 |  |
| 2 | Imperial Decree | ohne Test | 0 |  |
| 2 | Irelia - Fervent | ohne Test | 0 |  |
| 2 | Mordekaiser - Dominating | ohne Test | 0 |  |
| 2 | Pyke - Returned | ohne Test | 0 |  |
| 2 | Rengar - Pouncing | ohne Test | 0 |  |
| 2 | Sacrifice | ohne Test | 0 |  |
| 2 | Shimmering Swimmer | ohne Test | 0 |  |
| 2 | Sneaky Deckhand | ohne Test | 0 |  |
| 2 | Star-Crossed | ohne Test | 0 |  |
| 2 | Steel Paws | ohne Test | 0 |  |
| 2 | Tornado Warrior | ohne Test | 0 |  |
| 2 | Undertitan | ohne Test | 0 |  |
| 1 | Abandoned Hall | ohne Test | 0 |  |
| 1 | Back Off | ohne Test | 0 |  |
| 1 | Blood Rush | ohne Test | 0 |  |
| 1 | Draven - Glorious Executioner | ohne Test | 0 |  |
| 1 | Draven - Showboat | ohne Test | 0 |  |
| 1 | En Garde | ohne Test | 0 |  |
| 1 | Fiora - Grand Duelist | ohne Test | 0 |  |
| 1 | Forbidding Waste | ohne Test | 0 |  |
| 1 | Fortified Position | ohne Test | 0 |  |
| 1 | Gem Jammer | ohne Test | 0 |  |
| 1 | Hidden Blade | ohne Test | 0 |  |
| 1 | Honest Broker | ohne Test | 0 |  |
| 1 | Hunker Down | ohne Test | 0 |  |
| 1 | Hunting Blind | ohne Test | 0 |  |
| 1 | Hunting Dog | ohne Test | 0 |  |
| 1 | Irelia - Blade Dancer | ohne Test | 0 |  |
| 1 | Jhin - Murderous Artist | ohne Test | 0 |  |
| 1 | Life from Stone | ohne Test | 0 |  |
| 1 | Not So Fast | ohne Test | 0 |  |
| 1 | Noxian Emissary | ohne Test | 0 |  |
| 1 | Orianna - Exquisite | ohne Test | 0 |  |
| 1 | Overzealous Fan | ohne Test | 0 |  |
| 1 | Poppy - Paragon | ohne Test | 0 |  |
| 1 | Rek'Sai - Breacher | ohne Test | 0 |  |
| 1 | Rek'Sai - Void Burrower | ohne Test | 0 |  |
| 1 | Rengar - Pridestalker | ohne Test | 0 |  |
| 1 | Repulse | ohne Test | 0 |  |
| 1 | Ride the Wind | ohne Test | 0 |  |
| 1 | Risen Altar | ohne Test | 0 |  |
| 1 | Seat of Power | ohne Test | 0 |  |
| 1 | Shadow Fiend | ohne Test | 0 |  |
| 1 | Startipped Peak | ohne Test | 0 |  |
| 1 | Targon's Peak | ohne Test | 0 |  |
| 1 | The Candlelit Sanctum | ohne Test | 0 |  |
| 1 | Twilight Shroud | ohne Test | 0 |  |
| 1 | Vex - Gloomist | ohne Test | 0 |  |
| 1 | Void Rush | ohne Test | 0 |  |

## Fehlende Bausteine nach Kopien in den Top-Decks

Noch keine Effektdaten in `data/effekte/` (kommen mit #86).

## Überschneidung mit dem Gold-Set

7 Top-Deck-Karten stehen auch im Gold-Set (nur Namen aus `gold/auswahl.py`, die Gold-Tests werden hier nicht gelesen). Arbeit an diesen Karten verbessert auch ihren Gold-Test; für sie ist der Gold-Wert kein unabhängiger Prüfwert mehr.

- bekannte Sets (5): Find Your Center, Imperial Decree, Pit Rookie, Rebuke, Shadow Fiend
- zurückgehaltenes Set (2): Battle Preparations, The Good Stuff. Für diese Karten gilt die Regel, dass Parser-Runden nicht gezielt für zurückgehaltene Gold-Karten gebaut werden; wie Stufe 1 mit ihnen umgeht, entscheidet Kemal.
