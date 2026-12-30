# Kunst & Kinkerlitzchen

Website: https://basteltante.github.io/kunst-und-kinkerlitzchen/

## Bilder am Handy ändern

1. https://app.pagescms.org öffnen, mit GitHub anmelden und dieses Repository auswählen (nur beim ersten Mal einrichten).
2. **Meine Werke** antippen.
   - Neues Stück: **Neues Werk**, Titel und Foto eintragen, Bereich wählen, speichern.
   - Foto tauschen: Stück öffnen, altes Foto entfernen, neues hochladen, speichern.
   - Verstecken: **Auf der Seite sichtbar** ausschalten.
   - Schmuck und Beton: Bereich „Handgefertigter Schmuck“ oder „Design aus Beton“ wählen, dann erscheint das Stück auf der eigenen Seite und in der Galerie.
3. Nach ein paar Minuten ist die Änderung online.

Tipp: Handyfotos können den Aufnahmeort enthalten. Die Website entfernt ihn, das Originalfoto liegt aber öffentlich in diesem Repository. Schalte beim Auswählen des Fotos unter „Optionen“ den Standort aus oder nimm Fotos, die über WhatsApp verschickt wurden.

## Weihnachtslook

Er läuft vom 15. November bis 6. Januar von selbst. Ändern lässt sich das unter **Einstellungen**.
Vorschau: `?saison=weihnachten` oder `?saison=schlicht` an die Adresse hängen.

## Technik

`bauen.py` baut aus `inhalt/` und `bilder/` die Seite nach `_site/`. GitHub Actions macht das bei jeder Änderung auf `main`.
Lokal: `pip install pillow pillow-heif && python bauen.py`
