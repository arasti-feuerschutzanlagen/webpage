# Rechtstexte, automatisch

GitHub holt jeden Montag Impressum und Datenschutz von eRecht24, setzt unsere Abschnitte (Turnstile, Kontaktformular) dazu und stellt sie online. Kein PHP.

| Datei | Funktion |
|---|---|
| `auto.py` | der Ablauf |
| `kern.py` | Holen, Erkennen, Einsetzen |
| `abruf/` | holt die Texte direkt bei eRecht24, mit dem Astro-Paket `@flokani.digital/erecht24-astro` |
| `bausteine.json` | unsere Texte und woran ein Dienst erkannt wird |
| `einstellungen.json` | was weggelassen wird und eigene Abschnitte |
| `stand/` | letzter Text von eRecht24, macht der Automatismus |

Dieser Ordner ist öffentlich. Hier nie Schlüssel ablegen. Der eRecht24-API-Schlüssel steht unter Settings, Secrets and variables, Actions als `ERECHT24_API_KEY`. Fehlt er, kommen die Texte von arasti.de, solange dort WordPress läuft.
