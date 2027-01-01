# TTN WorldView HA

**v5.0.1** · Planetarium · Querschnitte · Präsentation · Tropische Wirbelstürme · Seenrelief · Katastrophenarchiv · Tierwanderungen · Webcams · Monde in Großansicht · Europäische Stromflüsse und Frequenzquellen · Erde und Mond, Planetensysteme, geschützte Diagnose, Kontinentstatistik, Regionen in Deutschland, Sonnensystem, Katastrophen und Tierwanderungen.

[**Im Browser öffnen · TTN WorldView**](https://starbase64.github.io/TTN-Stromnetz-Live-HA/)

**Deutschland · Europa · Nachrichten · Wetter** — ein lokales Stromnetz-Dashboard für Home Assistant mit automatischen GitHub-Updates.

[Stabile Versionen](https://github.com/starbase64/TTN-Stromnetz-Live-HA/releases) · [Quellen](#quellen) · [Android-App](https://github.com/starbase64/TTN-Stromnetz-DE-Live)

Die Darstellung von **Europe Live Grid** (@europelivegrid) war die visuelle Anregung für die Europakarte. TTN hat daraus ein eigenständiges Web-Dashboard mit lokalen Datendiensten, Themenfiltern und Quellenlinks gebaut. Keine offizielle Anwendung der genannten Anbieter.

## Astronomie und Sturmarchiv

Über die Himmelskörperauswahl lassen sich Planetarium und Querschnitte aufrufen. Die Präsentation startet oben links auf der Weltkarte. Das Planetarium zeigt geometrische Positionen ohne Lichtlaufzeit, Refraktion, Gelände und Eigenbewegung der Katalogsterne. Die Himmelskörper sind zur besseren Sichtbarkeit vergrößert, bis die Winkelgröße auf maßstäblich gestellt wird. Die Querschnitte zeigen vereinfachte Modelle.

Unter Katastrophen oder Wind & Gewitter → Tropische Wirbelstürme ein Jahr nach dem ersten Punkt der Zugbahn auswählen. Der Regler springt zwischen Meldungen mit variablen Zeitabständen. NASA EONET liefert zeitverzögerte offene Ereignisse, keine amtliche Warnung. IBTrACS umfasst auch schwache Systeme und vorläufige Spuren. Frühe Jahre sind unvollständig. Windwerte stammen bevorzugt von der zuständigen Stelle, ersatzweise aus USA_WIND. Mittelungszeiten können abweichen.

- [NOAA NCEI IBTrACS v04r01](https://doi.org/10.25921/82ty-9e16), Gahtan et al. und Knapp et al. · [NASA EONET](https://eonet.gsfc.nasa.gov/)
- [Astronomy Engine](https://github.com/cosinekitty/astronomy) MIT · [d3-celestial](https://github.com/ofrohn/d3-celestial) BSD
- [HYG](https://github.com/astronexus/HYG-Database) und [OpenNGC](https://github.com/mattiaverga/OpenNGC), bearbeitete Auszüge unter [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) in atlas-data/solar/skycatalog.json

## Regionalansicht und Bedienung

Ein Bundesland anklicken oder über „Regionen“ bzw. „Deutschland“ einsteigen. Die Suche findet Länder, Kreise und Gemeinden nach Name oder amtlichem Schlüssel. Mit dem Mausrad am Zeiger zoomen, mit gedrückter Maustaste verschieben oder die Tasten +, − und ⤢ nutzen. Der Pfeil am Designschalter liest den Datenstand der aktiven Rubrik neu ein. In Home Assistant liefern die lokalen Dienste die Hauptdaten weiterhin im gewohnten Takt.

Die Regionalkarten laden bei Bedarf vereinfachte Grenzen des BKG und nach Gemeindeschlüssel zugeordnete Bestandsdaten des Marktstammdatenregisters von GitHub Pages. Der Registerstand ist in der Ansicht angegeben. Installierte Bruttoleistung ist keine momentane Erzeugung. Standorte ab 1 MW mit veröffentlichten Koordinaten erscheinen einzeln. Für NRW gibt es zusätzlich Jahresverbrauchsdaten des LANUK und eine aktuelle Hochrechnung von Strommarktmonitoring NRW. Die Wetteransicht fragt Open-Meteo mit den Koordinaten der Referenzpunkte oder des angeklickten Kartenpunktes ab. Diese Zusatzfunktionen benötigen Internetzugang.

Der Zweig `regional-data` enthält den Datenimport und die daraus erzeugten JSON-Dateien. Die Seitenveröffentlichung übernimmt den jeweils letzten erfolgreichen Datenstand.

## Einwohner und Sprache

Unter dem Ortsnamen und der Temperatur steht die Bevölkerung des jeweiligen Gebiets. Die europäische Übersicht nutzt die [Weltbank](https://data.worldbank.org/indicator/SP.POP.TOTL) für 2025, Deutschland auf allen Ebenen [VG250-EW](https://gdz.bkg.bund.de/index.php/default/verwaltungsgebiete-1-250-000-mit-einwohnerzahlen-stand-31-12-vg250-ew-31-12.html) vom 31.12.2025 (© BKG 2026, Daten bearbeitet, dl-de/by-2-0). Außerhalb Deutschlands ergänzen GeoNames und Wikidata die regionalen Angaben mit unterschiedlichen Bezugsjahren. Ein Strich kennzeichnet fehlende Angaben. Gleiche Verwaltungssitze verschiedener Gebiete sind getrennt beschriftet.

DE/EN speichert die Sprache lokal im Browser. Der Pages-Build übersetzt die öffentlichen RSS-Überschriften mit Argos Translate DE–EN 1.3, CTranslate2 und SentencePiece. Originaltexte, Quellen und Zieladressen bleiben erhalten. Die lokale HA-Seite lädt den öffentlichen Übersetzungsindex erst bei englischer Anzeige. Für neue oder fehlende Übersetzungen bleibt der Originaltitel sichtbar.

## Temperaturen an Verwaltungssitzen

Der Globus zeigt je nach Platz die Modelltemperaturen an Hauptstädten und Verwaltungssitzen in °C. Beim Hineinzoomen werden die Ortsnamen neu angeordnet. Ein Strich bedeutet, dass kein aktueller Wert vorliegt. In Deutschland stammen die Zuordnungen aus dem Verwaltungssitz-Schlüssel SDV_ARS und die Ortskoordinaten aus VG250_PK (© BKG 2026, Daten verändert, [dl-de/by-2-0](https://www.govdata.de/dl-de/by-2-0), [Datenquellen](https://sgx.geodatenzentrum.de/web_public/gdz/datenquellen/datenquellen_vg_nuts.pdf)). Landkreis und kreisfreie Stadt können denselben Verwaltungssitz haben.

Außerhalb Deutschlands verwenden die Regionalkarten zugeordnete Hauptorte und Verwaltungssitze aus [Wikidata](https://www.wikidata.org/wiki/Property:P36) und [GeoNames](https://www.geonames.org/) (CC BY 4.0, bearbeitet). Die Verwaltungsebenen variieren je nach Land. Ohne eindeutige Zuordnung bleibt der Referenzpunkt für die Flächenfarbe erhalten. Bei wenig Platz zeigt die Karte beim Zoomen weitere Namen. Die Temperaturen sind Open-Meteo-Modellwerte am jeweiligen Ort.

## Wetter weltweit

Das Menü links oben wechselt zwischen Übersicht und animierten Wetterebenen. Die Schaltfläche daneben kombiniert Wolken, Wind und Nachtseite und regelt die Deckkraft. „Aa“ zeigt Ortsnamen mit aktuellen Werten. Die Zeitleiste steuert ausschließlich die Kartenebenen. Die Prognose im Wetterpanel und die Ortsnamen behalten ihren eigenen Zeitbezug. Die Wiedergabe pausiert in ausgeblendeten Tabs.

Die Pages-Aktion erzeugt mit `weather_layers.py` vereinfachte Raster für Browser und Home Assistant. Die Ansicht zeigt die Gültigkeitszeit des Bildes in Berliner Zeit und bei Vorhersagen den Modellstart. Modellwerte sind interpoliert und werden beim Zoomen nicht genauer. Die Radarhistorie kann Lücken haben. Modellzeitpunkte liegen in der Regel drei Stunden auseinander. Die Zeitsteuerung spielt die vorhandenen Bilder ab. Das Kartenangebot dient der Orientierung und ersetzt keine amtlichen Warnungen.


Die Länderauswahl rechts wechselt nur den angezeigten Referenzort. Ein Kartenklick zoomt direkt ins Land. Wetter und Gebietsliste bleiben neben der Karte oder auf kleinen Bildschirmen darunter. Für Länder dient zunächst die Hauptstadt als Referenz. Die Vorhersage zeigt die nächsten 8 oder 24 vollen Stunden oder ab morgen 3, 7 oder 14 Tage (Berliner Zeit). Tagesdaten ruft der Browser für die ausgewählten Koordinaten direkt bei Open-Meteo ab und speichert sie für 30 Minuten im Arbeitsspeicher.

Zum Drehen die Karte ziehen. Das Mausrad oder zwei Finger ändern den Zoom. Mit ◎ zurück zur Weltansicht. In Deutschland sind Bundesländer, Kreise und Gemeinden auswählbar. In weiteren Ländern stehen Regionsgrenzen und Orte zur Verfügung. Einwohnerzahlen außerhalb der europäischen Datenbestände sind Schätzungen von Natural Earth und GeoNames und können älter sein.

Die Dateien in `wetterkarten` enthalten vereinfachte Grenzen aus [Natural Earth Admin 1](https://www.naturalearthdata.com/) 5.1.1 und eine bearbeitete Auswahl aus [GeoNames cities5000](https://download.geonames.org/export/dump/) unter [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Die Grenzen sind zur Orientierung gedacht und können von aktuellen Verwaltungsgrenzen abweichen. Russland ist auf den europäischen Ausschnitt begrenzt. Außerhalb Deutschlands ergänzt die Online-Ortssuche die lokale Auswahl und übermittelt Suchtext und Land an Open-Meteo. Karten und Ortswetter werden bei Bedarf über GitHub Pages bzw. Open-Meteo geladen.

## Obsidian und Pearl

Der Schalter mit Mond oder Sonne zeigt das aktuelle Design. Ein Klick wechselt zwischen **Obsidian** (dunkel) und **Pearl** (hell). Die Startauswahl folgt dem System. Die manuelle Auswahl gilt für alle Rubriken und den Bildschirmschoner und bleibt im jeweiligen Browser pro Website gespeichert. Die öffentliche Seite und die lokale HA-Seite können unabhängig eingestellt werden.

Die gemeinsame Vorlage ist in den drei ausgelieferten HTML-Dateien bereits enthalten.

## Was wird angezeigt?

- **Deutschland** – Verbrauch, Börsenpreis, Strommix, Netzfrequenz, DWD-Warnungen und wechselnde Karten und Diagramme.
- **Europa** – bis zu 28 Länder. Land anklicken, um Last, Erzeugung und Preise einzusehen. Das Dreieck startet den Wechsel der Kartenebenen.
- **Nachrichten** – stündlich aktualisierte Überschriften, Suche und Themenfilter für Steckersolar, Photovoltaik, Stromnetz, Speicher, Markt und Gesetzgebung. Titel führen zum Original. Die automatische Zuordnung ersetzt keine Prüfung des Gesetzesstands.

- **Wetter** – 84 Orte in 43 Ländern. Die Karte zeigt das Modellwetter eines Referenzorts je Land. Land anklicken und, wo vorhanden, weitere Städte vergleichen. Ebenen für Temperatur und Wettersymbole, Wolken, Niederschlag, Wind und Sonnenstrahlung. Der Verlauf zeigt die nächsten 24 Stunden in Berliner Zeit. Niederschlag und Schnee beziehen sich auf die letzten 15 Minuten, die Globalstrahlung auf die letzte volle Stunde. Kein Niederschlagsradar.

Der Europa-Dienst holt Wetterdaten in vier Gruppen etwa alle 30 Minuten. Nach dem Update ab v4.3.0 dauert es bei erreichbarer API etwa vier Minuten, bis alle Gruppen geladen sind. Messzeiten und Verfügbarkeit können voneinander abweichen.

## Installation

Für Debian 12 oder neuer mit Python ab 3.11, systemd, Git und Home Assistant Container mit einem auf dem Host zugänglichen Konfigurationsverzeichnis. Für Home Assistant OS ist dieses Installationsskript nicht vorgesehen. Alle Befehle auf dem Linux-Host ausführen. Vor dem Installieren den Code und die Update-Hinweise unten prüfen.

```bash
git clone --depth 1 --branch v5.0.1 https://github.com/starbase64/TTN-Stromnetz-Live-HA.git
cd TTN-Stromnetz-Live-HA
sudo python3 -I install.py
```

Der Installer erkennt den Docker-Container `homeassistant` über dessen Mount `/config`. Bei anderem Namen `--container NAME` oder alternativ `--config /absoluter/pfad/zur/konfiguration` angeben. Kein Leerzeichen im Pfad. Der Container muss die Dateien unter www lesen können.

In Home Assistant unter **Einstellungen → Dashboards** eine Webseite hinzufügen oder die vorhandene Webseitenkarte bearbeiten. Als **Webseitenadresse** verwenden:

```text
/local/stromnetz-live/index.html
```

Der separate URL-Name der Seitenleiste kann z. B. `stromnetz-live` bleiben. Kein Versionsparameter nötig. Beim ersten Anlegen von www kann ein Neustart von Home Assistant erforderlich sein. Die Europadaten füllen sich über etwa 25–35 Minuten. Quellen können verzögert oder zeitweise nicht verfügbar sein.

### Umstieg ab 4.2

Der Installer belässt die bisherige Webseite unter `www/stromnetz-de`. Erkennt er dort die Markierungsdatei `.news42`, stoppt und deaktiviert er die aktiven alten Timer stromnetz-de, stromnetz-europa und stromnetz-news. Er speichert deren Namen unter `/usr/local/lib/ttn-stromnetz/previous-timers`. Der neue Datenspeicher startet leer. Den bestehenden Menüeintrag nur einmal auf die oben genannte Webseitenadresse umstellen. Den Installer nicht erneut als Updater verwenden.

## Update-Button

Ab v4.22.0 öffnet die Versionsnummer in der lokalen Stromnetz-Ansicht die Info mit **TTN WorldView jetzt aktualisieren**. Die Aktion startet nur den Dienst `ttn-stromnetz-update.service` auf dem Debian-Host. Home Assistant Core, Container-Images und andere Integrationen bleiben unverändert. Der stündliche Timer arbeitet unabhängig davon. Der Schalter respektiert den Zustand `hold` nach einem Rollback.

### Einmalige Einrichtung auf Debian mit Home Assistant Container

Erst nach laufenden Backups und Wartungsarbeiten ausführen. Die bestehende Stromnetz-Installation mit dem lokalen Manager ist Voraussetzung. Den Installer für eine Neuinstallation nicht erneut ausführen. Das [Einrichtungsskript](enable_update.py) prüfen und aus dem ausgecheckten Release im Projektordner starten.

```bash
sudo python3 -I enable_update.py
```

Der Containername ist standardmäßig `homeassistant` und mit `--container NAME` anpassbar. Das Skript startet zuerst die normale Stromnetz-Aktualisierung und zeigt die lokale Versionsdatei. Es sichert die configuration.yaml vor der Änderung, ergänzt eine feste Aktion, prüft die Konfiguration im Container und stellt bei einer fehlgeschlagenen Prüfung die ursprüngliche Datei wieder her. Es richtet eine systemd-Path-Unit für die Signaldatei außerhalb von www ein. Es öffnet keinen Netzwerkport und benötigt keinen API-Schlüssel.

Bei einer ausgelagerten `shell_command: !include ...`-Datei diese Zeile in der eingebundenen Datei ergänzen und das Skript mit `--configured` starten.

```yaml
ttn_stromnetz_update: touch -c /config/.ttn-stromnetz-update
```

Die Aktion `shell_command.reload` in den Entwicklerwerkzeugen ausführen, sofern verfügbar. Andernfalls Home Assistant nach der Einrichtung einmal neu starten. Anschließend die Stromnetz-Ansicht im angemeldeten Dashboard auf demselben Ursprung öffnen. Bei einem isolierten oder extern geöffneten Fenster ist nur ein Versionsvergleich möglich. Nach erfolgreicher Installation öffnet die Ansicht die bisherige Rubrik der neuen Version. Bei Problemen den lokalen Stand und die Dienstprotokolle prüfen.

```bash
systemctl status ttn-stromnetz-update.path --no-pager
sudo journalctl -u ttn-stromnetz-update.service -n 25 --no-pager
```

Zum Abschalten der manuellen Funktion `sudo systemctl disable --now ttn-stromnetz-update.path` verwenden und nur den Eintrag `ttn_stromnetz_update` aus der Konfiguration entfernen. Anschließend die Aktion neu laden.

## Automatische Updates

Ein separater Timer prüft stündlich das [aktuelle stabile GitHub-Release](https://github.com/starbase64/TTN-Stromnetz-Live-HA/releases/latest). Ein Commit auf main reicht nicht. Die Anwendung lädt nur höhere Versionen im Format vX.Y.Z. Der lokale Manager prüft Manifest und SHA-256 der sechs Dateien, Python-Syntax und grundlegende HTML-Merkmale. Erst danach schaltet er die Versionsdatei atomar um. Eine offene Ansicht prüft diese Datei minütlich und lädt sich mit derselben Rubrik neu. Auf die Versionsanzeige klicken, um Status und Quellen zu sehen.

Die Installation aktiviert diese Updates automatisch. Sie vertraut den Herausgebern dieses GitHub-Repositories. Prüfsummen aus dem Release sind keine unabhängigen Signaturen. Updates enthalten JavaScript im Home-Assistant-Webkontext und Python-Code für den eingeschränkten Dienstbenutzer. Keine Zugangsdaten eintragen. Dateien unter /local können ohne Anmeldung erreichbar sein. Wer automatische Updates ausschalten will, nutzt `sudo systemctl disable --now ttn-stromnetz-update.timer`. Laufende Prüfungen können noch abschließen.

Die Datendienste laufen als eigener Benutzer ohne Docker-Zugriff. Sie schreiben lokale JSON-Dateien. Es wird kein zusätzlicher Netzwerkport geöffnet. Die Dienstverwaltung, der Starter und der Updater bleiben bei automatischen Updates unverändert. Neue Installer-Formate erfordern eine manuelle Migration. Alte Versionen bleiben auf der Platte. Bei Laufzeitfehlern nach einem erfolgreichen Wechsel muss die Rückkehr manuell ausgelöst werden.

```bash
systemctl list-timers 'ttn-stromnetz-*'
sudo journalctl -u ttn-stromnetz-update.service -n 25 --no-pager
sudo systemctl start ttn-stromnetz-update.service
```

Nach mindestens einem Update mit `sudo systemctl start ttn-stromnetz-rollback.service` auf die vorherige Version zurückgehen und Updates pausieren. Mit `sudo systemctl start ttn-stromnetz-resume.service` fortsetzen. Einen deaktivierten Timer zusätzlich mit `sudo systemctl enable --now ttn-stromnetz-update.timer` einschalten.

### Bei Bedarf zurück zur alten 4.2-Installation

Nur für übernommene Installationen mit gesicherten alten Timern. Zuerst die neuen vier Timer und Dienste anhalten. Danach die alten Timer aktivieren und die Webseite wieder auf `/local/stromnetz-de/index.html?v=42` setzen.

```bash
sudo systemctl disable --now ttn-stromnetz-{de,eu,news,update}.timer
sudo systemctl stop ttn-stromnetz-{de,eu,news,update}.service
sudo xargs -r systemctl enable --now < /usr/local/lib/ttn-stromnetz/previous-timers
```

## Quellen

| Anbieter | Verwendung |
|---|---|
| [StromLive DE](https://stromnetz-live.de/) · [Daten](https://stromnetz-live.de/api/live) · [Methodik](https://stromnetz-live.de/info) | Zusatzdaten zu Regelzonen, Pumpspeichern, Prognosen und Gas. Diese Schnittstelle kann sich ändern. |
| [Fraunhofer ISE Energy-Charts](https://www.energy-charts.info/) · [API](https://api.energy-charts.info/) | Öffentliche Nettoerzeugung, Last, Frequenz, physikalische Flüsse, Handel und Day-Ahead-Preise. Daten gruppiert, Einheiten umgerechnet und Länder aggregiert. |
| [ENTSO-E](https://transparency.entsoe.eu/) · [Bundesnetzagentur / SMARD](https://www.smard.de/) | Vorgelagerte Strommarktdaten über die genannten Dienste. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) soweit im Datensatz ausgewiesen. |
| [ECMWF Open Data · IFS](https://www.ecmwf.int/en/forecasts/datasets/open-data) | © ECMWF, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Durch TTN zugeschnittene und quantisierte 0,25°-Felder. Wind in 10 und 100 m, Druck, Temperatur, Wolken, Böen und Niederschlag. Globalstrahlung als 3-h-Mittel. Schneefall in mm Wasseräquivalent, Schneehöhe aus Schneewasser und Dichte geschätzt. Nebelpotenzial aus Taupunktabstand und Wind, CAPE als Hinweis auf Gewitterpotenzial. |
| [EUMETNET OPERA](https://www.eumetnet.eu/data-access/) · MeteoGate | CIRRUS, maximale Radarreflektivität in dBZ. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), von TTN reprojiziert und eingefärbt. Grau weist im Radarraster auf fehlende Abdeckung hin. |
| [DWD RV](https://opendata.dwd.de/weather/radar/composite/rv/) · [DWD GeoServer](https://maps.dwd.de/) | RV-Radar und Kurzfristprognose für Deutschland (auf mm/h umgerechnet), NowCastMIX-Blitzdichte, METEOSAT-Bilder (EUMETSAT). Durch TTN bearbeitet. [Nutzungsbedingungen](https://www.dwd.de/copyright). |
| [Open-Meteo](https://open-meteo.com/) · [Forecast API](https://open-meteo.com/en/docs) | Wettermodelle und Vorhersage, gruppiert, gerundet und visualisiert. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Die kostenlose API ist für [nicht kommerzielle Nutzung](https://open-meteo.com/en/terms) vorgesehen. |
| [DWD](https://www.dwd.de/DWD/warnungen/warnapp/json/warnings.json) | Wetterwarnungen für Deutschland. |
| [GIE](https://www.gie.eu/) · [ENTSOG](https://www.entsog.eu/) | Gasinfrastruktur über StromLive DE. |
| [deutschlandGeoJSON](https://github.com/isellsoap/deutschlandGeoJSON) / DIVA-GIS · [Natural Earth](https://www.naturalearthdata.com/) | Vereinfachte Kartengrenzen für Deutschland und Europa. |
| [pv magazine](https://www.pv-magazine.de/feed/) · [Solarserver](https://www.solarserver.de/feed/) · [Balkon.Solar](https://balkon.solar/feed/) · [Erneuerbare Energien](https://www.erneuerbareenergien.de/rss_feed/ere-rss-feed-meldungen) · [Bundesnetzagentur](https://www.bundesnetzagentur.de/DE/Service/RSSNewsfeed/rssnewsfeed_node.html) | RSS-Meldungen einschließlich Pressemitteilungen und Großer Beschlusskammer Energie. Rechte bei den jeweiligen Herausgebern. |

Zeitangaben in Europe/Berlin. Die Länderwerte können verschiedene Messzeiten haben. Preiszonen sind teilweise nur stellvertretend für ein Land. Für einige Preisreihen gestattet der Anbieter nur private und interne Nutzung. Das öffentliche Repository enthält Programmcode, keine laufend abgerufenen Marktdaten oder Nachrichtenarchive. Vor öffentlicher Anzeige oder Weiterverwendung die jeweiligen Nutzungsbedingungen prüfen.

## Neue Version veröffentlichen

Das private Build erzeugt die fertigen Laufzeitdateien und das Manifest. Vor der Veröffentlichung prüft der Updater-Test die Prüfsummen aller sechs Dateien. Die Release-Beschreibung enthält den SHA-256-Wert des Manifests. Bestehende Tags bleiben unverändert.

## English

TTN WorldView HA is an independent German-language electricity dashboard inspired by Europe Live Grid. Home Assistant displays a local webpage. Debian systemd jobs refresh grid data, headlines and stable GitHub releases. The source table above documents providers and map credits. Installation enables automatic code updates from this repository. Only use it if you trust its maintainers. Market data may be restricted to private use.

## Öffentliche Webversion

[Stromnetz Live im Browser](https://starbase64.github.io/TTN-Stromnetz-Live-HA/) funktioniert ohne Anmeldung und unabhängig von einer Home-Assistant-Installation. GitHub Actions baut die Seite bei Änderungen auf main und planmäßig alle 15 Minuten. Der Zeitplan kann sich verzögern. Der Button „Web · Info“ zeigt den letzten Aufbau. Die Daten haben eigene Zeitstempel. Nachrichten werden etwa stündlich, Wetterdaten etwa halbstündlich abgerufen. Die Frequenz ist eine Momentaufnahme. Die Europadaten werden schrittweise aktualisiert. Die Länderabdeckung kann anfangs und bei Abruflimits geringer ausfallen.

Die Webversion zeigt nur als CC BY 4.0 ausgewiesene Börsenpreise und verzichtet auf die Zusatzdaten von StromLive DE zu Regelzonen und Prognosen. Die lokale Version bleibt davon unabhängig. Die öffentlich gehostete Seite ist ein nicht kommerzielles Informationsangebot. GitHub Pages verarbeitet die Seitenaufrufe gemäß der [GitHub-Datenschutzerklärung](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement). Einstellungen für die Kartenauswahl werden im Browser gespeichert.

## Speicher auf der Deutschlandkarte

Über **Netz / Speicher** in der DE-Karte bleibt die gewählte Ebene stehen, während die übrigen Auswertungen weiterlaufen. Die Standortliste zeigt auch Anlagen außerhalb der acht Kartenbeschriftungen. Auf einen Punkt oder ein Schild klicken, um die Anlage oben in der Liste zu sehen.

- **Gasspeicher** – Deutschland gesamt mit Datum aus der [Bundesnetzagentur / AGSI+](https://www.bundesnetzagentur.de/DE/Gasversorgung/aktuelle_gasversorgung/_svg/Gasspeicher_Fuellstand/Speicherfuellstand.html). Für ausgewählte Standortgruppen kommen Füllstand, gespeicherte Energie, Kapazität und jeweiliger Gastag über [StromLive DE](https://stromnetz-live.de/info) aus GIE AGSI+. Die Gruppen sind keine vollständige Deutschlandbilanz.
- **Pumpspeicher** – Deutschlandweiter Modellwert nach StromLive DE auf Basis der SMARD-Bilanz mit rund 40 GWh angenommener Kapazität. Keine gemessenen Beckenpegel. Die Karte nennt die elektrische Leistung je Standort.
- **Batterien** – installierte Gesamtleistung und Energieinhalt bei voller Ladung einschließlich Heimspeichern gemäß Energy-Charts.info. Keine aktuelle Ladung. Die Karte zeigt eine Auswahl großer Anlagen.
- **Biomasse** – Erzeugung im letzten verfügbaren Intervall und installierte Leistung aus Energy-Charts.info. Biomasseanlagen sind hier als Erzeuger aufgeführt.

Standorte für Batterien, Biomasse und Pumpspeicher nach Bundesnetzagentur, Marktstammdatenregister und Kraftwerksliste, aufbereitet durch [StromLive DE](https://stromnetz-live.de/static/plants_de.json), Stand 13.12.2026. [Datenlizenz Deutschland – Namensnennung – Version 2.0](https://www.govdata.de/dl-de/by-2-0). Auswahl und Darstellung verändert, Namen gekürzt, Koordinaten teils angenähert. Die Standortauswahl wird mit der Software ausgeliefert. Leistungs- und Füllstandsmeldungen werden getrennt aktualisiert.

## Bildschirmschoner

**Bildschirmschoner → Vollbild starten** zeigt die aktuelle Seite an. Auf der DE-Karte wechseln im Vollbild zusätzlich die Speicherebenen. Maus bewegen oder eine Taste drücken, um zurückzukehren. Falls ein eingebetteter Browser Vollbild blockiert, die [Webseite](https://starbase64.github.io/TTN-Stromnetz-Live-HA/) direkt öffnen. Nur im aktiven Bildschirmschoner bewegt sich der Inhalt sanft um bis zu 5 Pixel horizontal und 2,5 Pixel vertikal. Beim Beenden ruht die normale Ansicht sofort. Der Schalter im Dialog speichert die Einstellung je Browser. Kein garantierter Einbrennschutz.

### Automatischer Start in Chrome, Chromium und Edge ab Version 116

Für Windows, Linux und macOS bei geöffnetem Browser. Dies ist ein Browser-Vollbild, kein Systembildschirmschoner. Es ersetzt weder die Sperre noch die Energiesparfunktionen. Der Browser muss laufen. Verwende nur ein Browserprofil für den automatischen Start.

1. [Erweiterung herunterladen](https://starbase64.github.io/TTN-Stromnetz-Live-HA/Stromnetz-Bildschirmschoner.zip) und dauerhaft in einen eigenen Ordner entpacken.
2. In Chrome oder Chromium `chrome://extensions`, in Edge `edge://extensions` aufrufen. Entwicklermodus aktivieren und **Entpackte Erweiterung laden** wählen. Den Ordner mit manifest.json auswählen.
3. Über das Erweiterungssymbol **TTN Stromnetz · Bildschirmschoner** öffnen. **Jetzt testen** wählen und die Wartezeit einstellen. Die Automatik ist anfangs aus. Eine Wartezeit vor der Systemsperre und dem Ruhezustand wählen.
4. Zum Abschalten die Wartezeit auf **Aus** stellen oder die Erweiterung entfernen.

Die Erweiterung verwendet nur Inaktivitätsstatus und lokale Einstellungen. Sie lädt die öffentliche GitHub-Seite in einem separaten Fenster. Die Webseite wird automatisch aktualisiert. Die entpackte Erweiterung selbst bei Änderungen neu herunterladen und auf der Erweiterungsseite neu laden.

### Wetterglobus ab 4.13
Die gemeinsame Wetteransicht lädt den Atlas, aktuelle METAR-Meldungen und IFS-Felder von GitHub Pages. Der Globus lässt sich drehen und in eine flache Karte umschalten. Ein Klick zoomt direkt in ein Gebiet. Die Länderauswahl oben rechts ändert nur die Vorhersage. Die Ortssuche verwendet Open-Meteo. Zeitangaben beziehen sich auf Berlin.
 
Die Grundkarte kombiniert NASA Blue Marble mit älteren Sentinel-2-Aufnahmen von EOX. Sie zeigt keine Live-Aufnahme. Die Wetterebene Satellit liefert europäische Meteosat-Bilder. Modelltemperaturen der Beschriftungen beziehen sich auf den aktuellen Modellzeitpunkt. METAR-Messungen werden maximal drei Stunden angezeigt. Abdeckung und regionale Verwaltungsebenen variieren je nach Land. Die Stationsdetails und die Prognose für diesen Standort stehen getrennt im Wetterbereich.

### Wetter im Browser

Die öffentliche Europa-Seite bringt den letzten Wetterstand direkt mit. Beim erneuten Öffnen verwendet sie auch neuere, im Browser gespeicherte Werte. Sind einzelne Orte noch nicht verfügbar oder mindestens eine Stunde alt, fragt der Browser die fehlenden Wetterdaten direkt bei [Open-Meteo](https://open-meteo.com/) ab. Vorrang hat das ausgewählte Land. Bei einem Ausfall bleiben Daten bis zu zwei Stunden sichtbar. Die Seite kennzeichnet ältere Werte und versucht es erneut. Sie benötigt keine Standortfreigabe. Beim Direktabruf erhält Open-Meteo die IP-Adresse und die Koordinaten der hinterlegten Modellorte. Die lokale Home-Assistant-Version verwendet weiterhin ihren eigenen Datendienst.

### Direkte Aktualisierung der deutschen Webansicht

Bei sichtbarer Seite prüft der Browser alle fünf Minuten den veröffentlichten Datenstand. Sind die Warnungen mindestens fünf Minuten alt, fragt er den [Deutschen Wetterdienst](https://www.dwd.de/) direkt ab. Nach 30 Minuten ohne aktuellen Stand wird keine Entwarnung angezeigt. Die Zahl umfasst aktive Meldungen ab Stufe 2. Warnungen ohne Endzeit erscheinen mit „Ende offen“, bis sie im nächsten aktuellen DWD-Datensatz entfallen oder eine Endzeit erhalten.

Bei mehr als 20 Minuten seit dem letzten Abruf von Last und Erzeugung, Grenzflüssen oder Handel nutzt der Browser für die jeweilige Gruppe [Bundesnetzagentur | SMARD.de](https://www.smard.de/home/datennutzung) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Für den Börsenpreis geschieht das bei fehlender aktueller Viertelstunde. Viertelstundenenergie in MWh geteilt durch 250 ergibt GW, €/MWh geteilt durch 10 ergibt ct/kWh. Die Erneuerbarenquote bezieht sich auf die Summe der dargestellten Erzeugung. Last und Erzeugung können je nach Datenquelle voneinander abweichen.

Die Direktabfragen übermitteln die IP-Adresse an die jeweilige Quelle. Der Browser speichert erfolgreiche Ersatzwerte lokal und verwendet sie für höchstens 24 Stunden nach Abruf erneut. Ältere Messungen überschreiben keine neueren. Netzfrequenz und Speicher bleiben Momentaufnahmen des veröffentlichten Datenstands.

### Zusatzebenen im Wetterglobus ab 4.15

Die Zusatzebenen funktionieren auch auf der 2D-Karte. Die Zusatzebene hat einen eigenen Datenstand und folgt nicht der Wetter-Zeitleiste. „×“ kennzeichnet mehrere Punkte. Antippen vergrößert den Ausschnitt, Einzelpunkte zeigen Details. Mit „Aus“ kehren die Ortsbeschriftungen zurück.

* [WSV PEGELONLINE](https://www.pegelonline.wsv.de/) zeigt Wasserstand relativ zum Pegelnullpunkt, Durchfluss und Wassertemperatur je nach Messstelle an Bundeswasserstraßen. Durchfluss ist keine Fließgeschwindigkeit. Messzeiten stehen am Einzelpunkt.
* [NASA GRACE / NDMC](https://nasagrace.unl.edu/) liefert wöchentliche Modellperzentile für Grundwasser und Wurzelzone. Ein Perzentil von 10 bedeutet einen sehr niedrigen Wert gegenüber der historischen Verteilung. Dieser Wert gibt weder die Tiefe noch den Füllstand in Prozent an.
* „Ausschnitt laden“ übermittelt bis zu 25 Rasterkoordinaten der Karte an [Open-Meteo](https://open-meteo.com/) für Modellwerte aus Luftqualität (Copernicus CAMS), Meer (Copernicus Marine) oder Bodenwasser. Nach dem Verschieben neu laden. Küsten und kleine Gewässer können im Modell abweichen. Bodenwasser ist der volumetrische Anteil im obersten Zentimeter.
* NASA GIBS VIIRS City Lights 2012 zeigt Lichtquellen als Hinweis auf Lichtverschmutzung. Die Aufnahme misst keine aktuelle Himmelshelligkeit oder Bortle-Klasse.
* [CelesTrak](https://celestrak.org/NORAD/elements/) liefert Bahnelemente. Die Seite interpoliert die mit SGP4 vorausberechneten Bodenpunkte zwischen Minutenschritten. Nach zwei Stunden ohne neue Vorhersage blendet sie die Positionen aus. Die Anzeige macht keine Aussage zur optischen Sichtbarkeit.

### Wetterglobus ab 4.16

Der 3D-Globus startet bei jedem Laden bei 31,3° Ost und 23° Nord. Eine Umdrehung dauert rund vier Minuten. Die Pausentaste, Verschieben, Zoomen und Ortsauswahl halten die Drehung für diesen Besuch an. „▶ Drehen“ kehrt zur Weltansicht zurück. Im Hintergrund und außerhalb des sichtbaren Bereichs pausiert die Bewegung.

Die Beschriftung wählt Städte aus dem gesamten sichtbaren Kartenausschnitt. Die Zahl unter einem Ortsnamen stammt aus dem [GeoNames-Ortsdatensatz](https://www.geonames.org/) (CC BY 4.0). Angaben können je nach Erhebungsjahr und örtlicher Abgrenzung abweichen. Bei fehlender Ortsbevölkerung entfällt die Zeile. Landes- und Regionswerte bleiben in der Gebietsliste. Hellblaue Werte mit „≈“ zeigen zusätzliche Temperaturen aus dem aktuellen IFS-Modellraster (0,5°). Antippen öffnet die Ortsvorhersage für die Koordinaten.

### Tag und Nacht ab 4.17

Die Wetterseite startet mit dem aktuellen Sonnenstand. Der Zeitregler verändert die Beleuchtung. Die UTC-Uhr, die Ortszeitbeschriftungen und die Satellitenpositionen bleiben bei der tatsächlichen Zeit. Die Wiedergabe bietet 1×, 2×, 4×, 8×, 12×, 16× und 20×. Die automatische Globusdrehung hat eine eigene Steuerung.

Die Zusatzoptionen im Menü neben der Wetterebene schalten Zeitzonen, Stadtlichter und Satellitenbahnen getrennt. „Aa“ tauscht Ortszeitfelder gegen Ortsnamen und Temperaturen. Bei aktiver Zusatzebene machen die Ortszeitfelder Platz für ihre Daten.

* Die Zeitgrenzen sind für die Übersicht auf ein Raster von 0,1° vereinfacht und können in Grenznähe abweichen. Die Zeitberechnung folgt der Zeitzonendatenbank des Geräts. [Timezone Boundary Builder](https://github.com/evansiroky/timezone-boundary-builder) mit Ozeanen und zusammengefassten Zeitregeln, © [OpenStreetMap-Mitwirkende](https://www.openstreetmap.org/copyright). Die abgeleitete [Rasterdatenbank](https://starbase64.github.io/TTN-Stromnetz-Live-HA/globe/zones.gz) steht unter [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Auf die gzip-komprimierte JSON-Kopfzeile mit Zonennamen, Breite, Höhe und Quellenhinweis folgen ein Zeilenumbruch und die Zonenindizes als Bytes von Nordwest nach Südost.
* Für die Nachtseite werden die Lichtquellen von NASA GIBS VIIRS City Lights 2012 abhängig vom Sonnenstand eingeblendet. Das ist eine historische Aufnahme.
* Die gestrichelten Linien sind Abschnitte der berechneten Bodenspuren aus CelesTrak/SGP4. Bei vielen Objekten wird eine Auswahl gezeigt. Ein Tipp auf eine Gruppe zoomt hinein. Ein einzelnes Objekt lässt sich antippen, um seine Spur hervorzuheben. Die Zeitspanne ist durch die jeweils geladene Bahnberechnung begrenzt.

Ab 4.17.1 bleiben die Uhrzeitfelder entlang des Äquators verankert. Bei beengtem Platz erscheint eine feste Auswahl, die am Kartenrand sanft ausblendet. Zeitzonen ohne Schnittpunkt mit dem Äquator behalten ihre Grenzlinien. Wenn der Äquator außerhalb der Karte liegt, bleibt die UTC-Uhr über dem Globus sichtbar.

### Darstellung ab 4.18.0

In der Satellitenansicht zeichnet WebGL 2 den Globus in der Übersicht mit einer NASA-Blue-Marble-Textur von bis zu 4096 × 2048 Pixeln. Gefilterte Auflösungsstufen reduzieren Flimmern in der Bewegung. Die Zeichenfläche ist auf drei Millionen Pixel begrenzt. Ohne WebGL 2 und beim Heranzoomen zeichnet Canvas die Karte mit bilinearer Filterung.

Die [Vektorlinien der Zeitzonen](https://starbase64.github.io/TTN-Stromnetz-Live-HA/globe/zone-lines.gz) sind für die Anzeige vereinfacht und werden getrennt von der Erdoberfläche gezeichnet. Quelle ist [Timezone Boundary Builder](https://github.com/evansiroky/timezone-boundary-builder), © [OpenStreetMap-Mitwirkende](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Das bisherige Raster bleibt als Ersatz verfügbar.

### Kartenauswahl ab 4.19.0

Das erste Feld wählt eine Kategorie, das zweite die Ebene. Bei mehreren Varianten erscheint ein drittes Feld, etwa bei „Niederschlag → Schnee → Schneehöhe · Modell“. Auf großen Bildschirmen stehen die Felder nebeneinander. In der Android-App und im mobilen Browser stehen sie untereinander.

„Erde → Tag und Nacht“ bleibt die Startansicht. Die Kategorien „Licht & Luft“, „Wasser & Boden“ und „Weltraum“ zeigen die gewählte Zusatzebene darüber. Für Kombinationen mit anderen Wetterkarten zuerst die Wetterebene auswählen und im Menü „Ebenen kombinieren“ die Zusatzebene einstellen. Beim Wechsel der Hauptauswahl wird diese Kombination zurückgesetzt.

Die Uhrzeitfelder orientieren sich an den Schnittpunkten der Zeitzonengrenzen mit dem Äquator. Bei zu wenig Platz bleiben einzelne Felder ausgeblendet.

### Wetteransicht ab 4.20.0

Eine Pause gilt bis zum nächsten Laden der Wetterseite. Die Uhrzeitfelder verwenden eine gemeinsame Breite und einen kontrastreichen Hintergrund. Bis 820 CSS-Pixel Breite sowie auf Touchgeräten im Querformat bis 1024 × 600 CSS-Pixel wechselt die Wetteransicht automatisch zum kompakten Layout.

Lange Wettermeldungen laufen dreimal vollständig durch. Kurze Meldungen bleiben für einen Durchgang stehen. Während einer laufenden Meldung eingehende Aktualisierungen warten bis zum Ende der Anzeige.

### Ortszeiten am Äquator ab 4.21.0

Jedes Feld sitzt in der Mitte des zugehörigen Zeitzonenabschnitts am Äquator. Bei mehreren Abschnitten mit gleichem UTC-Versatz zählt der breiteste zusammenhängende Abschnitt. Die Linien zeigen weiterhin die geografischen Grenzen. Bei der Drehung bleiben die Felder geografisch verankert. Auf der Kugel blendet ein Feld aus, bevor es über den Horizont ragt oder ein weiter innen liegendes Feld verdeckt. Kleine Ansichten zeigen eine feste Auswahl.

### Weltglobus ab 4.23.0

Die bisherige Wetteransicht öffnet mit Stromnetz → Stromfluss. Pfeile zeigen gemeldete Nettoflüsse zwischen Regionen, schematisch und mit dem Zeitstempel der jeweiligen Meldung. Die Übersicht priorisiert starke Verbindungen. Europa verwendet Energy-Charts (CC BY 4.0), Australien AEMO NEMWeb DispatchIS (METEREDMWFLOW, je Regionspaar zusammengefasst). Ohne Daten oder nach acht Stunden entfällt der Pfeil.

Ozeane zeigt Oberflächentemperatur und Strömung aus HYCOM Consortium ESPC-D-V02 (sst, ssu, ssv). Die Animation ist beschleunigt. Die Modellzeit steht über der Karte. Die Daten werden auf GitHub Pages gemeinsam vorbereitet und nach spätestens 72 Stunden ausgeblendet. Unter Erde bleibt Tag und Nacht verfügbar.

### Infrastruktur auf dem Weltglobus

Die unabhängigen Datenebenen unter `globe/infra-*.gz` enthalten gzip-komprimiertes JSON mit Quelle, Abrufzeit, Gültigkeitsdauer, Punkten und Linien. Die Ansicht reduziert Linien nach Zoom und gruppiert nahe Punkte. Installierte Leistung ist kein Messwert der aktuellen Erzeugung. Netzanimationen illustrieren Verläufe und zeigen keine Fahrpläne, aktuellen Fahrten oder realen Fließrichtungen. Die gesonderten GPS- und AIS-Ebenen zeigen zeitgestempelte Meldungen aus Finnland.

- [WRI Global Power Plant Database](https://github.com/wri/global-power-plant-database) und [JRC Hydro-power plants database](https://github.com/energy-modelling-toolkit/hydro-power-database), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Bearbeitung durch TTN, Auswahl, Rundung und Gruppierung.
- Bundesnetzagentur.de, [Ladesäulenregister](https://www.bundesnetzagentur.de/DE/Fachthemen/ElektrizitaetundGas/E-Mobilitaet/Ladesaeulenkarte/start.html) und [Marktstammdatenregister](https://www.marktstammdatenregister.de/), ausgewählte Felder. [SciGRID_gas IGGIELGNC 3](https://github.com/Netizine/SciGRID_gas-IGGIELGNC-3) modellierte Gasinfrastruktur, kein aktueller Speicherstand.
- [Natural Earth](https://www.naturalearthdata.com/) und [Gent Halili, searoute-py](https://github.com/genthalili/searoute-py), generalisierte Linien zur Illustration, ungeeignet für Navigation.
- [OpenFlights](https://openflights.org/data) und [Trainline EU](https://github.com/trainline-eu/stations). Die daraus abgeleiteten Datenbanken [Flughäfen](https://starbase64.github.io/TTN-Stromnetz-Live-HA/globe/infra-airports.gz), [historische Flugverbindungen](https://starbase64.github.io/TTN-Stromnetz-Live-HA/globe/infra-flights.gz) und [Bahnstationen](https://starbase64.github.io/TTN-Stromnetz-Live-HA/globe/infra-stations.gz) stehen jeweils unter [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
- [Fintraffic / digitraffic.fi](https://www.digitraffic.fi/en/), CC BY 4.0. Auszug mit gerundeten Koordinaten, Schiffe ohne Kennung.

### Stromnetz und Messwerte

Die Pfeile zeigen gemeldete Nettoflüsse an schematischen Positionen, keine Leitungsverfolgung. Messzeiten liegen teils auseinander. Unter einer Stunde gelb, ältere Werte violett. Standardgrenze 8 Stunden, Brasilien und USA 120 Stunden. Ausgefallene Quellen behalten ihren letzten gültigen Zeitstempel. Jeder Vergleich gilt nur für die angezeigten Verbindungen.

- [EIA-930](https://www.eia.gov/electricity/gridmonitor/), regionale Summen aus gemeldeten BA-Paaren für die jüngste ausreichend vollständige UTC-Stunde, zeitverzögert. [IESO](https://reports-public.ieso.ca/public/IntertieScheduleFlow/) tatsächliche Austauschwerte von Ontario, nach Nachbarregion zusammengefasst.
- [ONS Open Data](https://dados.ons.org.br/dataset/intercambio-nacional), Creative Commons Atribuição. Tatsächlicher Austausch in MW je Stunde, Intervallbeginn in Brasília-Zeit, Vorzeichen zur Darstellung der Richtung ausgewertet. Nur im Rückblick, ohne Einrechnung in die aktuelle Bilanz.
- [AEMO](https://www.aemo.com.au/privacy-and-legal-notices/copyright-permissions) · NEMWeb DispatchIS, gemessene australische Flüsse regional zusammengefasst.
- Jahresdaten aus [Our World in Data Energy](https://github.com/owid/energy-data) und Ember, CC BY 4.0, jüngstes vollständiges Jahr je Land ab 2020. [Länderpositionen](https://github.com/gavinr/world-countries-centroids).
- © [OpenStreetMap-Mitwirkende](https://www.openstreetmap.org/copyright), Auszug [graid-ch](https://huggingface.co/datasets/graid-ch/osm-power-grid) vom 1.12.2026, von TTN vereinfacht und gerundet. Abgeleitete Datenbanken unter [ODbL 1.0](https://opendatacommons.org/licenses/odbl/), gzip-JSON für [Leitungen ab 220 kV](https://starbase64.github.io/TTN-Stromnetz-Live-HA/globe/infra-highvolt.gz), [Gleichstrom](https://starbase64.github.io/TTN-Stromnetz-Live-HA/globe/infra-hvdc.gz), [Seekabel](https://starbase64.github.io/TTN-Stromnetz-Live-HA/globe/infra-seaPower.gz) und [Umspannwerke](https://starbase64.github.io/TTN-Stromnetz-Live-HA/globe/infra-switchyards.gz). Nur erfasste Knoten und entsprechend gekennzeichnete Segmente. Unvollständig, keine Betriebsdaten.


### Netzfrequenz und Diagnose

Unter Weltkarte öffnet die Netzfrequenz den Verlauf für 1, 6, 12, 24 Stunden oder 7 Tage. Das Menü im Diagramm erlaubt einen Quellenwechsel. Die Automatik verwendet die zeitlich jüngste verfügbare Reihe. Die Anzeige trennt Momentanwerte von Fünf-Minuten-Mitteln. Letztere können kurze Grenzüberschreitungen verdecken und sind keine Live-Messung. Bei den Zeitstempeln gilt der Intervallbeginn. Zusätzliche Frequenzreihen kommen über das gemeinsame Datenpaket, bei HA außerdem über den lokalen Abruf. Für ältere Tage bleiben Minima und Maxima je fünf Minuten erhalten. Unvollständige Reihen können fehlen. Bei EIA-930 gilt der Messzeitpunkt der Meldung. Bei einem Ausfall bleibt der letzte gültige Stand höchstens 120 Stunden sichtbar.

Unter Info sind nur die Anzahl der Ereignisse, Speicherstatus und Aktionen sichtbar. Bei einem Ausfall der Frequenzquelle kann die letzte lokal bekannte Messung bis zu sieben Tage mit Zeitstempel angezeigt werden. Bei Momentanwerten erscheint nach fünf Minuten „Veraltet“, bei den stündlich publizierten Fünf-Minuten-Mitteln nach zwei Stunden.

Ab 4.31.0 kann der öffentliche EIA Grid Monitor von der Webseite, Android und dem HA-Datensammler direkt abgefragt werden. Bei fehlenden oder älteren GitHub-Daten erfolgt der Abruf im Hintergrund. Nach Erfolg wird frühestens nach einer Stunde erneut abgefragt. Für den Monitor braucht das Gerät keinen API-Schlüssel. Persönliche API-Schlüssel bleiben auf dem Server. Der Monitor liefert gemeldete Werte mit Verzögerung. Die Anzeige nutzt nur gemeldete Netzbetreiberpaare und prüft auf unvollständige Stunden. Bei fehlgeschlagenem Abruf gilt die bisherige Altersgrenze von 120 Stunden.

## Geologie & Gebirge · Geology & mountains

Die kombinierte Ansicht zeigt Beben, Vulkane und Plattengrenzen. Zeitfilter und Wiedergabe reichen bis 30 Tage zurück. Pulsierende Ringe veranschaulichen Ereignisse und simulieren keine Wellenausbreitung. Der Ticker nennt bis zu zwei starke Beben ab M 5 der letzten 24 Stunden und bis zu zwei gemeldete Eruptionen aus dem Wochenbericht. Daten können verzögert und regional unvollständig sein. Keine Warnanwendung.

The combined view displays earthquakes, volcanoes and plate boundaries. Time filters and playback cover up to 30 days. Animated rings are symbolic. Reports are delayed and incomplete. This is not a warning service.

- [USGS earthquake feeds](https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php) · [Smithsonian Global Volcanism Program, Volcanoes of the World](https://volcano.si.edu/) · [Smithsonian / USGS Weekly Volcanic Activity Report](https://volcano.si.edu/reports_weekly.cfm). Refresh at dashboard data builds. Activity reports cover selected volcanoes.
- [Peter Bird (2003), PB2002 via fraxen](https://github.com/fraxen/tectonicplates) · [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). Simplified segments with modeled relative velocities.
- [GEM Global Active Faults Database](https://github.com/GEMScienceTools/gem-global-active-faults) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) · [reformatted fault data with selected fields](https://starbase64.github.io/TTN-Stromnetz-Live-HA/globe/geo/faults.gz) under the same license.
- Named summits with elevation © OpenStreetMap contributors via [Toposcope](https://github.com/Levan2002/toposcope), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Derived peak data under ODbL 1.0. [Download index](https://starbase64.github.io/TTN-Stromnetz-Live-HA/globe/geo/peaks.json) contains [latitude index, longitude index, count, first five points]. For counts above five, remaining points are at the same base URL under p/{latitude index}_{longitude index}.json. Points contain longitude, latitude, name, elevation in metres and optional German name. Above 8000 m only the 14 independent summits are included. Overview shows a selection, zoom in for detail.

## Statistik und Messdaten · Statistics and observations

- Bevölkerung, Fläche, Lebenserwartung, BIP, Arbeitslosigkeit, Mobilfunk, Internet, Stromzugang und Waldanteil stammen aus den [World Development Indicators](https://data.worldbank.org/) der Weltbank. Kontinentwerte zur Bevölkerung summieren die erfassten Gebiete 2024. Länder zeigen das letzte verfügbare Jahr. Bei Grenzfällen gilt die Einteilung von [mledoze/countries](https://github.com/mledoze/countries) (ODbL).
- Für Regionen verwenden wir [Countries States Cities](https://github.com/dr5hn/countries-states-cities-database) (ODbL, unterschiedliche Bezugsjahre), für Deutschland BKG VG250-EW 31.12.2025 © BKG 2026 (bearbeitet, dl-de/by-2-0), für Orte GeoNames (CC BY 4.0). Die abgeleiteten Tabellen stehen [hier](https://github.com/starbase64/TTN-Stromnetz-Live-HA/tree/main/atlas-data) einschließlich der [ODbL-Bedingungen](https://opendatacommons.org/licenses/odbl/1-0/) für stats.json und states.json bereit.
- [Our World in Data](https://ourworldindata.org/) verarbeitet die Daten zu [Süßwasserentnahmen](https://ourworldindata.org/grapher/annual-freshwater-withdrawals), [Strombedarf](https://ourworldindata.org/grapher/electricity-demand), [Gas](https://ourworldindata.org/grapher/gas-consumption-by-country), [Fleischangebot](https://ourworldindata.org/grapher/meat-supply-per-person) und [Produktion](https://ourworldindata.org/grapher/meat-production-tonnes) sowie [reinem Alkohol aus Bier ab 15 Jahren](https://ourworldindata.org/grapher/beer-consumption-per-person). Bier in Litern pro Person laut [Kirin 2024, Tabelle 4](https://www.kirinholdings.com/en/newsroom/release/2025/1222_01.html).
- Betriebszahlen 2025 für Deutschland nach bft (Straßentankstellen), Zentralverband des Deutschen Bäckerhandwerks (Handwerksbetriebe) und FFA (Spielstätten), für Österreich nach WKO (öffentliche Tankstellen und Kinos). Schweiz und optionale Länderabfragen zählen © OpenStreetMap-Mitwirkende, ODbL, über Overpass (amenity=fuel, shop=bakery, amenity=cinema). Je nach Erfassung sind Lücken und Mehrfachzählungen möglich. Stand der Tabellen 24.12.2026.
- [Umweltbundesamt](https://luftdaten.umweltbundesamt.de/) und Messnetze der Länder. [Hamburg Traffic Lights](https://suche.transparenz.hamburg.de/dataset/traffic-lights-data-hamburg5), Freie und Hansestadt Hamburg, dl-de/by-2-0. [NDW](https://opendata.ndw.nu/planningsfeed_brugopeningen.xml.gz) liefert niederländische Brückenmeldungen. Zeitfenster können sich ändern. Keine Navigationshilfe.
- Ozeane nach [Bongiovanni et al.](https://nora.nerc.ac.uk/id/eprint/530930/), Five Deeps, Fächerecholot. Seen nach Great Baikal Trail, FAO, IGKB, INRA und Environmental Fluid Mechanics 21 (2021), 305–316. Die Markierung ≈ bezeichnet eine ungefähre Lage.

## Regionale Statistik

In der Übersicht gilt pro Kontinent und Kennzahl das jüngste Jahr, das mindestens 95 % der besten Abdeckung in der verfügbaren Zeitreihe erreicht (Einwohner 2024). Die Summe umfasst nur Gebiete mit Daten. Bei Quoten und Pro-Kopf-Werten steht der ungewichtete Median der erfassten Länder und Gebiete. Bei Betriebszahlen zeigt die Übersicht, für wie viele Länder Zahlen vorliegen. Die Quellen der Länderwerte gelten auch für die daraus berechneten Kennzahlen. Die abgeleitete Übersicht summary37.json steht unter ODbL 1.0, Rechte an Einzelinhalten bleiben unberührt.

Ab Zoom 0,85 erscheinen Länder. Ab 3,3 folgen in Deutschland bei verfügbaren Indikatoren Bundesländer, ab 5 Kreise und ab 7,6 Gemeinden. Für Länder ohne Regionaldaten bleibt der nationale Wert am Landespunkt. Leerstellen bedeuten keine Nullwerte.

- © BKG 2026, [VG250-EW](https://gdz.bkg.bund.de/), 31.12.2025, [dl-de/by-2-0](https://www.govdata.de/dl-de/by-2-0), Ortskoordinaten und Flächen ausgewählt, mit Gemeindeschlüsseln verknüpft und gekürzt.
- Statistische Ämter des Bundes und der Länder, [Regionalatlas Deutschland](https://regionalatlas.statistikportal.de/) AI0109, AI0801 und AI1908, Auszug, [Quellenhinweis](https://www.statistikportal.de/de/impressum). Waldanteil 2024, Arbeitslosigkeit 2025, tägliche Wasserabgabe je Einwohner 2022. [UGRdL](https://www.statistikportal.de/de/ugrdl/ergebnisse/wasser-und-abwasser/h2o) Entnahme 2019 in m³. Die Kreiswerte zur Abgabe sind eine andere Kennzahl und lassen sich nicht mit den Entnahmen addieren.
- Quelle [Eurostat](https://ec.europa.eu/eurostat/help/copyright-notice), 2023, abgerufen am 24.12.2026. [BIP](https://doi.org/10.2908/NAMA_10R_3GDP), [Lebenserwartung](https://doi.org/10.2908/DEMO_R_MLIFEXP), [Internetnutzung](https://doi.org/10.2908/ISOC_R_IUSE_I). Deutsche Regionen ausgewählt und zugeordnet, BIP in EUR umgerechnet aus Mio. EUR. Keine GISCO-Geometrien übernommen.

## Astronomie

„Erde und Mond“ steht neben der normalen Startansicht Erde mit Stromfluss. Auf den Planeten tippen oder in der Systemansicht hineinzoomen, um die Detailansicht zu öffnen. Mars, Jupiter, Saturn, Uranus und Neptun zeigen die großen Monde zuerst. Weitere Monde sind über das Menü und „Alle Monde“ erreichbar.

Der Katalog enthält 455 unterschiedliche Monde aus [JPL Mean Elements](https://ssd.jpl.nasa.gov/sats/elem/). Er ist keine Zählung aller bekannten Monde. Die Darstellung verwendet Umlaufzeiten, schematische Kreisbahnen, komprimierte Abstände und illustrative Positionen. Keine präzisen Ephemeriden. [Physikalische Monddaten](https://ssd.jpl.nasa.gov/sats/phys_par/) und [Planetendaten](https://ssd.jpl.nasa.gov/planets/phys_par.html) von NASA/JPL. Mondmasse aus GM/G. Bei ausgewählten gebunden rotierenden Monden entspricht die Rotationsperiode der Umlaufzeit. Fehlende Größen bleiben offen.

- [NASA/JPL SSD](https://ssd.jpl.nasa.gov/planets/approx_pos.html), zeitabhängige Elemente für 1800–2050, [physikalische Größen](https://ssd.jpl.nasa.gov/planets/phys_par.html). Die Erde wird durch den Erde-Mond-Schwerpunkt angenähert. [Sonne](https://science.nasa.gov/sun/facts/), [Mond](https://science.nasa.gov/moon/facts/).
- [JPL Horizons](https://ssd.jpl.nasa.gov/horizons/) heliozentrische Ekliptikkoordinaten, aufbereitet am 24.12.2026. Voyager 1 und 2, Cassini, New Horizons, 1P/Halley und 67P. Gerundete Stützpunkte im Abstand von 3–10 Tagen, zwischen den Positionen linear interpoliert, TDB näherungsweise wie UTC. Keine Live-Telemetrie. Gestrichelte Abschnitte liegen nach der Anzeigezeit. Der Projektionswinkel passt sich an das gewählte Ziel an. Bahnen können verkürzt erscheinen. [API-Bedingungen](https://ssd-api.jpl.nasa.gov/doc/index.php), kein API-Aufruf im Client. Keine Navigationsdaten.
- [Solar System Scope](https://www.solarsystemscope.com/textures/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), verkleinerte Texturen via [GemB1123](https://github.com/GemB1123/gemb-planet-textures). Sphärisch projiziert mit illustrativer Beleuchtung, teils ergänzter Oberfläche und schematischem Saturnring. [IAU/USGS Gazetteer of Planetary Nomenclature](https://planetarynames.wr.usgs.gov/GIS_Downloads), Auswahl benannter Objekte, gerundete Zentren und Durchmesser. Kartenausrichtung näherungsweise.
- NASA, Apollo 11, 12, 14–17, Landestufen am Landeort. NASA/JPL-Caltech, Mars-Landestellen und einzelne historische Wegpunkte von [Perseverance](https://mars.nasa.gov/mmgis-maps/M20/Layers/json/M20_waypoints.json) und [Curiosity](https://mars.nasa.gov/mmgis-maps/MSL/Layers/json/MSL_waypoints.json). Sol bezeichnet den jeweiligen Missionstag.

## Seeboden und maximale Tiefe

[©swisstopo – swissBATHY3D](https://www.swisstopo.admin.ch/de/hoehenmodell-swissbathy3d). Generalisierte Höhenlinien aus Vermessungen (LV95, LN02), in 15-%-Schritten. Gold markiert das Minimum der erfassten Rasterzellen. Die Wassertiefe verwendet einen gerundeten Bezugspegel, am Lago Maggiore nur die Schweizer Teilfläche. Keine Navigationsgrundlage.
[Wikidata](https://www.wikidata.org/) · CC0 · P4511 mit Kriterium Maximum, P625 als Seeposition. Pegel und Temperatur, soweit verfügbar, von WSV PEGELONLINE mit Messzeit.

## Tierwanderungen

Zusätzliche historische, ausgedünnte Ortungen (Movebank, CC0). Linien zwischen Messpunkten dienen der Orientierung. GLS ist eine grobe Positionsschätzung. Afrikanische Elefanten sind auf 0,1° gerundet.

- Houstin · Aptenodytes forsteri · https://doi.org/10.5441/001/1.sg2s0f7q
- Brooke · Pterodroma externa · https://doi.org/10.5441/001/1.733
- Clay · Pterodroma longirostris · https://doi.org/10.5441/001/1.301
- Li · Falco tinnunculus · https://doi.org/10.5441/001/1.606
- Wall · Loxodonta africana · https://doi.org/10.5441/001/1.f321pf80/1
- Davenport · Neochen jubata · https://doi.org/10.5441/001/1.ct8sk835
- Irvine · Physeter macrocephalus · https://doi.org/10.5441/001/1.44cb3946


[Movebank Data Repository](https://datarepository.movebank.org/), [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Berthold et al., [Weißstorch](https://doi.org/10.5441/001/1.k29d81dh), Mate et al., [Blauwal](https://doi.org/10.5441/001/1.5ph88fk2) und [Finnwal](https://doi.org/10.5441/001/1.65h5s5p2). Historische GPS- und Argos-Ortungen ausgewählter Tiere, gefiltert, zeitlich ausgedünnt und auf 0,01° gerundet. Die Animation folgt Ortungen mit ungleichen Zeitabständen, Linien vereinfachen den Weg. Die Anzeige lässt keine Aussage über heutige Aufenthaltsorte zu.

## Katastrophen

Historische Auswahl, kein vollständiges Register. NOAA National Centers for Environmental Information / World Data Service, [Significant Earthquake Database](https://doi.org/10.7289/V5TD9V7K) und [Global Historical Tsunami Database](https://doi.org/10.7289/V5PN93H7), Stand 24.12.2026. Auszug mit Ortsangabe ab Jahr 1, für Tsunamis nur Gültigkeitsstufe 4. Verknüpfte Beben und Tsunamis sind getrennte Einträge. [NASA EONET](https://eonet.gsfc.nasa.gov/), ausgewählte abgeschlossene Ereignisse, bis zu 2.000 je Typ. Positionsangaben entsprechen dem letzten erfassten Punkt oder einem vereinfachten Gebietsmarker. Ergänzende Ortsmarken für historische Beispiele, darunter [IAEA](https://www.iaea.org/) und [NRC](https://www.nrc.gov/) zu Reaktorunfällen.

Aktualisierung mit dem Seitenaufbau. USGS ab M4 für 24 Stunden, NASA EONET bis zu 500 offene Meldungen mit einem Datenpunkt innerhalb von sieben Tagen. [NOAA/NWS](https://www.tsunami.gov/) PAAQ und PHEB, Bulletins der letzten 24 Stunden am Bebenort. Keine weltweite Warnabdeckung. Ein Bulletin ist kein Nachweis einer Welle. Für Warnungen die zuständigen Behörden nutzen.

## Ontario

Copyright © 2004-2026 Independent Electricity System Operator, all rights reserved. This information is subject to the Terms of Use set out in the IESO’s website ([www.ieso.ca](https://www.ieso.ca/Terms-of-Use)).

<a id="grid-437"></a>
### Stromdaten und Lizenzen · Grid licences

Die Freigabeliste in `grid_reports.py` bestimmt die zusätzlichen Stromflussquellen. Neue Quellen bleiben bis zur Prüfung gesperrt. Die Anzeige prüft die Liste auch bei lokalen Daten. Der Lizenztext von Energy-Charts muss CC BY 4.0 ausweisen. Meldungen werden aufbereitet, gerundet und nach Messzeit begrenzt. Lücken sind keine Nullwerte.

- [Elia Open Data](https://opendata.elia.be/pages/licence/) · [ODS160](https://opendata.elia.be/explore/dataset/ods160/) und [ODS057](https://opendata.elia.be/explore/dataset/ods057/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Physikalische Grenzflüsse (MW, abgeschlossene Viertelstunden, positiv aus Belgien). Frequenz im belgischen Netz, 10-Sekunden-Werte, letzter verfügbarer Messtag mit Publikationsverzug.
- Source: Energinet ([www.energidataservice.dk](https://www.energidataservice.dk/tso-electricity/ElectricityProdex5MinRealtime)) · [Nutzungsbedingungen](https://www.energidataservice.dk/terms-and-conditions) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Vorläufige Messwerte in MW je fünf Minuten. Positiv nach Dänemark. DK1 und DK2 für Schweden und Deutschland zeitgleich summiert. Bornholm bereits enthalten. Keine internen Flüsse über den Großen Belt.
- [Volton Technology OÜ (2026), Estonia grid frequency](https://public-data.volton.energy/grid-frequency/) · Elering via Volton · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Fünf-Minuten-Mittel im kontinentaleuropäischen Verbund, stündlich veröffentlicht. Bis sieben Tage Verlauf. Alle drei Quellen werden nach Messzeit gefiltert, formatiert und grafisch aufbereitet. Je Länderpaar gilt die neueste verfügbare Meldung.
- [Fraunhofer ISE Energy-Charts](https://energy-charts.info/) · ENTSO-E, SMARD · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · Europa einschließlich Georgien, soweit freigegeben.
- [U.S. Energy Information Administration](https://www.eia.gov/about/copyrights_reuse.php) · EIA-930 · regional aggregierte Stundenwerte, auch für verfügbare Grenzverbindungen.
- [AEMO](https://www.aemo.com.au/privacy-and-legal-notices/copyright-permissions) · DispatchIS · Australien.
- [ONS](https://dados.ons.org.br/dataset/intercambio-nacional) · Creative Commons Atribuição · Brasilien, gemessene Stundenmittel, verzögert.
- [IESO](https://www.ieso.ca/Terms-of-Use) · Ontario · Austausch und Erzeugung. Copyright © 2004-2026 Independent Electricity System Operator, all rights reserved. This information is subject to the Terms of Use set out in the IESO’s website (www.ieso.ca).

The dashboard uses an allowlist for international exchanges. ONS hourly measurements are historical and excluded from the current balance. Missing values are never inferred. Direct feeds from CAMMESA, BC Hydro, NS Power, PJM, NYISO, Transpower, HEPCO, Kyuden, SO UPS, REE, Elexon and ONS Energia Agora are disabled pending feed-specific clearance.


## Diagnose · 4.38.0

Info → Diagnoseprotokoll → Direktabruf testen prüft aus der Weltkarte die Energy-Charts-Frequenz und die deutschen physikalischen Grenzflüsse. Ältere Serverdaten bleiben während des Abrufs sichtbar. Das Protokoll trennt Browser, Android, HA-Web, HA und GitHub. Bei einem Fehler vor der HTTP-Antwort kann der Browser CORS und Netzwerkfehler oft nicht unterscheiden. Bei HTTP 429 wird pausiert. Das Alter bezieht sich auf den Messzeitpunkt.

Verschlüsselt exportieren speichert ein Paket mit Ereignissen, UTC-Zeiten, Versionsnummer, Fenstergröße sowie Verbindungs- und Speicherstatus. Keine automatische Übermittlung. Den nur beim Export angezeigten Code vor dem Schließen sichern. Code und Datei getrennt behandeln. Jeder mit beiden kann die Daten lesen. Der Code wird nach zwei Minuten oder beim Schließen ausgeblendet. Alte Einträge werden beim Start übernommen. Bis zu 500 Ereignisse liegen verschlüsselt in IndexedDB (AES-GCM, lokaler nicht exportierbarer Schlüssel). Ohne geeigneten Speicher oder Web Crypto bleiben sie nur für diese Sitzung verschlüsselt im Arbeitsspeicher. Skripte desselben Ursprungs können auf den lokalen Schlüssel zugreifen. Vorhandene CSV-Dateien außerhalb der App bleiben unverändert. Die Android-Datei endet auch beim verschlüsselten Export auf .csv.

Format TTNBOX1 · [TweetNaCl.js 1.0.3](https://tweetnacl.js.org/) · Public Domain. Textdatei in drei durch Punkte getrennten Feldern, Kennung, Base64-Nonce, Base64-SecretBox (XSalsa20-Poly1305). Der separate Code ist der zufällige 32-Byte-Schlüssel in Base64. Inhalt nach Entschlüsselung als UTF-8-JSON. Die Ereignisfelder sind UTC-Unixzeit, Version, Quelle, Status, Abrufweg mit technischen Details und Messzeit. Bei fehlender Messzeit steht dort 0.

[Bundesnetzagentur · SMARD](https://www.smard.de/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · physikalische Importe und Exporte für Deutschland, pro Grenze und abgeschlossener Viertelstunde saldiert und von MWh in mittlere MW umgerechnet. Zeitstempel bezeichnet den Intervallanfang. Pro Verbindung gewinnt der neueste Messwert.

### Monde in Großansicht · Moon close-ups

Unter Mars, Jupiter, Saturn, Uranus oder Neptun „Monde · Großansicht“ auswählen oder in der Systemansicht einen Mond antippen. Die Pfeile wechseln zum benachbarten Eintrag im Katalog. Alle Modelle verwenden eine Kugel und eine illustrative Drehgeschwindigkeit. Schwerkraft, Fluchtgeschwindigkeit und Dichte sind Näherungen aus GM und mittlerem Radius. Ohne Bildkarte zeigt die App ein Koordinatengitter. Fehlende Bildbereiche in den Mosaiken sind keine Aussagen über die Bodenfarbe.

- Courtesy NASA/JPL-Caltech/USGS · Viking and Voyager image mosaics from JPL Solar System Simulator, resized to 1024 × 512. [Mars](https://maps.jpl.nasa.gov/tmaps/mars.html) · [Jupiter](https://maps.jpl.nasa.gov/tmaps/jupiter.html) · [Saturn](https://maps.jpl.nasa.gov/tmaps/saturn.html) · [Uranus](https://maps.jpl.nasa.gov/tmaps/uranus.html) · [Neptune](https://maps.jpl.nasa.gov/tmaps/neptune.html) · [JPL Image Use Policy](https://www.jpl.nasa.gov/jpl-image-use-policy/).
- Titan · [PIA14908](https://science.nasa.gov/resource/map-of-titan-april-2011/) · NASA/JPL-Caltech/Space Science Institute · Cassini, cropped to map frame and resized.
- [JPL satellite physical parameters](https://ssd.jpl.nasa.gov/sats/phys_par/) · [JPL mean orbital elements](https://ssd.jpl.nasa.gov/sats/elem/).

### Webcams · Camera data

Kamerabilder werden erst nach Auswahl geladen. Externe Links führen zu den jeweiligen Anbietern. Die Zahlen in den Gruppen zählen Einträge, zu denen auch regionale Karten und aufgezeichnete Zugfahrten gehören. Die Kameraansichten können verzögert oder offline sein. Keine Gewähr für Aktualität oder Vollständigkeit.

Images are fetched on demand. Map clusters count entries including regional portals and recorded rail journeys. Images may be delayed or offline. Locations are approximate.

- Source: [Fintraffic / digitraffic.fi](https://www.digitraffic.fi/en/road-traffic/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Station records filtered by status, names reformatted, directions grouped. Images unchanged. [Terms and disclaimers](https://www.digitraffic.fi/en/terms-of-service/).
- Contains information from [LTA Traffic Images (API) · data.gov.sg](https://data.gov.sg/datasets/d_6cdb6b405b25aaaacbaf7689bcc6fae0/view) under the [Singapore Open Data Licence](https://data.gov.sg/open-data-licence). Camera times shown in UTC.
- [www.foto-webcam.eu](https://www.foto-webcam.eu/webcam/infos/) · Linked 16:9 images. Click each image to open its original page.
