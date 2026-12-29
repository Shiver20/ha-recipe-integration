# Rezeptsammlung für Home Assistant

## Ziel

Eine Custom Integration mit eigener Seite in der Seitenleiste. Rezepte lassen sich von Hand oder per Link anlegen, mit Bild ansehen und per Klick auf die Einkaufsliste setzen.

**Version 1 ist fertig, wenn:** Ich einen Chefkoch-Link einfüge, das Rezept prüfe und speichere, es als Kachel mit Bild sehe und die Zutaten für 6 statt 4 Personen auf meine Einkaufsliste setze.

## Nicht in Version 1

- Wochenplan
- Nährwerte
- Doppelte Zutaten zusammenfassen
- Rezepte teilen oder veröffentlichen

## Entscheidungen

| Thema         | Entscheidung                                                  | Warum                                                                   |
| ------------- | ------------------------------------------------------------- | ----------------------------------------------------------------------- |
| Typ           | Custom Integration, Domain `recipe_collection`                | Läuft direkt in Home Assistant                                          |
| Oberfläche    | Eigenes Panel in der Seitenleiste                             | Mehr Platz als eine Dashboard-Karte                                     |
| Daten         | Home Assistant `Store` (JSON)                                 | Reicht für eine private Sammlung, keine Datenbank nötig                 |
| Bilder        | Verkleinerte Dateien im Config-Ordner, nicht in `/config/www` | `/config/www` ist ohne Login abrufbar                                   |
| Import        | `recipe-scrapers`, Abruf mit eigenem Client                   | [Begründung](development/decisions/20261224-link-import-library.md)     |
| Einkaufsliste | Aktion `todo.add_item`, Zielliste einstellbar                 | Funktioniert mit verschiedenen To-do-Listen                             |
| Rechte        | Alle angemeldeten Nutzer dürfen Rezepte bearbeiten            | Nicht nur Admins sollen Rezepte pflegen                                 |
| Aufbau        | `logic/`, `storage/`, `web_api/`, `frontend/`                 | [Begründung](development/decisions/20261224-local-collection-layout.md) |
| Kategorien    | Mehrere je Rezept, Vorschläge und eigene, im Feld `tags`      | Eine Suppe kann Vorspeise und Hauptgericht sein                         |

Neue Entscheidungen hier ergänzen, damit sie nicht in jeder Sitzung neu diskutiert werden.

## Datenmodell

**Rezept:** id, titel, beschreibung, portionen, zeit_minuten, zutaten, schritte, bild, quelle_url, tags, erstellt_am, geaendert_am

**Zutat:** menge, einheit, name, originaltext

`originaltext` ist Pflicht. Die anderen Felder dürfen leer sein, wenn sich eine Zutat nicht sauber zerlegen lässt.

## Etappen

### 0. Grundgerüst

- [x] Repo aus der Vorlage erstellen, Domain festlegen
- [x] Test-Home-Assistant startet im Devcontainer
- [x] `CLAUDE.md` und Reviewer eingerichtet

**Fertig, wenn:** Die leere Integration lässt sich über die Oberfläche hinzufügen.

### 1. Rezepte speichern

- [x] Demo-Code der Vorlage entfernen, Einrichtung ohne Login
- [x] Datenmodell und Speicher
- [x] WebSocket-Befehle: auflisten, lesen, anlegen, ändern, löschen
- [x] Tests für alle Befehle

**Fertig, wenn:** Ein Rezept einen Neustart übersteht.

### 2. Oberfläche

- [x] Kachelansicht mit Suche
- [x] Detailseite
- [x] Formular zum Anlegen und Bearbeiten
- [x] Funktioniert auf dem Handy

**Fertig, wenn:** Ich ein Rezept komplett am Handy eintragen kann.

### 3. Einkaufsliste

- [x] Zielliste in den Einstellungen wählbar
- [x] Portionen umrechnen
- [x] Zutaten vor dem Hinzufügen abwählbar

**Fertig, wenn:** Ausgewählte Zutaten mit richtigen Mengen auf der Liste stehen.

### 4. Bilder

- [x] Hochladen und verkleinern
- [x] Nur für angemeldete Nutzer abrufbar
- [x] Bild wird mit dem Rezept gelöscht

**Fertig, wenn:** Ein Handyfoto als Kachelbild erscheint.

### 5. Link-Import

- [x] Chefkoch-Link auslesen, inklusive Bild
- [x] Vorschau im selben Formular wie bei der manuellen Eingabe
- [x] Verständliche Meldung, wenn der Import scheitert
- [x] Interne Netzwerkadressen gesperrt, auch nach Weiterleitungen
- [x] Tests mit gespeicherten Beispielseiten, ohne Internet

**Fertig, wenn:** Fünf verschiedene Chefkoch-Rezepte korrekt ankommen.

### 6. Kategorien

- [ ] Kategorien im Formular antippen, eigene dazuschreiben
- [ ] Rezepte in der Kachelansicht nach Kategorie filtern

**Fertig, wenn:** Ich mit einem Tippen nur die Nachspeisen sehe.

## Risiken

- **Chefkoch blockiert oder ändert die Seite:** Manuelle Eingabe funktioniert immer.
- **Zutaten lassen sich nicht zerlegen:** Originaltext anzeigen und unverändert auf die Liste setzen.
- **Home-Assistant-Update bricht etwas:** Tests vor jedem Update laufen lassen.

## Ideen für später

- Kochmodus mit großer Schrift und Timern
- Rezept des Tages auf dem Dashboard
- Rezepte per Sprachassistent suchen
