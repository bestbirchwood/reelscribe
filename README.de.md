# ReelScribe

Du speicherst Reels auf Instagram, weil sie ein nützliches Tool, einen Trick oder eine Liste zeigen, und findest sie danach nie wieder. ReelScribe macht aus diesen gespeicherten Reels durchsuchbaren Text. Es schreibt auf, was gesagt wird, und liest den Text, der im Video gezeigt wird. Das passiert auf deinem eigenen Rechner, ohne Cloud-KI und ohne API-Schlüssel.

[English README](README.md)

![ReelScribe-Oberfläche mit zwei Sammlungen und einem Reel, dessen eingeblendete Liste ausgelesen wurde](docs/screenshot-de.png)
*Screenshot mit Beispieldaten.*

## Was es kann

- Prüft die gespeicherten Sammlungen, die du auswählst, jeden Tag auf neue Reels. Alternativ liest es eine Sammlung einmal komplett ein.
- Schreibt Gesprochenes mit [whisper.cpp](https://github.com/ggml-org/whisper.cpp) auf, auf Deutsch und Englisch.
- Liest eingeblendeten Text mit [Tesseract](https://github.com/tesseract-ocr/tesseract). So landen auch stumme „5 Tools, die du kennen musst“-Listen im Text. Karussell-Bilder werden ebenfalls gelesen.
- Du kannst alles durchsuchen, Reels als Merken, Umgesetzt oder Verworfen markieren und Notizen anlegen.
- Kopiert alle gemerkten Reels als fertigen Auftrag für deinen KI-Assistenten.
- Claude und andere Agenten können deine Reels über MCP oder eine REST-Schnittstelle direkt durchsuchen und lesen.
- Speichert jedes Reel nur einmal. Liegt ein Reel in zwei Sammlungen, gehört es zu beiden und wird nie doppelt geladen.
- Löscht Videos direkt nach dem Auslesen. Nur der Text bleibt.

## Schnellstart

Du brauchst [Docker](https://docs.docker.com/get-docker/) auf einem Rechner, der oft läuft: ein Raspberry Pi 4 oder 5, ein NAS, ein Mac oder ein PC.

1. Ordner anlegen und zwei Dateien hineinladen:
   ```bash
   mkdir reelscribe && cd reelscribe
   curl -O https://raw.githubusercontent.com/bestbirchwood/reelscribe/main/docker-compose.yml
   curl -o .env https://raw.githubusercontent.com/bestbirchwood/reelscribe/main/.env.example
   chmod 600 .env
   ```
2. Dein Instagram-Session-Cookie in `.env` hinter `IG_SESSIONID=` eintragen (siehe nächster Abschnitt). Für deutsche Push-Nachrichten zusätzlich `RS_LANG=de`.
3. Starten:
   ```bash
   docker compose up -d
   ```
4. http://localhost:8140 öffnen und den Link einer gespeicherten Sammlung einfügen. Er sieht so aus: `https://www.instagram.com/deinname/saved/tech/1234567890123456/`. Du findest ihn auf instagram.com im Browser unter Gespeichert: Sammlung öffnen und die Adresse kopieren.

Beim ersten Start lädt ReelScribe einmal das Sprachmodell herunter (etwa 550 MB für `turbo`, 140 MB für `base`). Die Statuszeile zeigt den Fortschritt.

## Session-Cookie holen

ReelScribe liest deine gespeicherten Beiträge so, wie dein Browser es tut. Dafür braucht es dein Anmelde-Cookie.

1. instagram.com in Chrome, Edge oder Firefox öffnen und anmelden.
2. Entwicklertools öffnen: Cmd+Option+I auf dem Mac, F12 unter Windows und Linux.
3. Chrome und Edge: Reiter **Application**, dann **Cookies → https://www.instagram.com**. Firefox: Reiter **Web-Speicher**, dann **Cookies**.
4. Den Wert von `sessionid` in `.env` hinter `IG_SESSIONID` eintragen. Wahlweise auch `csrftoken` und `ds_user_id`.
5. Danach in diesem Browser nicht bei Instagram abmelden, sonst endet die Sitzung.

Das Cookie ist ein Vollzugang zu deinem Instagram-Konto. Halte `.env` privat und gib die Datei nie weiter. ReelScribe schreibt das Cookie nie ins Log und zeigt es nie in der Oberfläche.

Läuft die Sitzung ab, steht das in der Statuszeile. Ist `NTFY_URL` gesetzt, kommt zusätzlich eine Push-Nachricht. Neue `sessionid` in `.env` eintragen und `docker compose up -d` ausführen.

## Von anderen Geräten nutzen

Ab Werk antwortet ReelScribe nur auf dem Rechner, auf dem es läuft. So öffnest du es vom Handy oder Laptop:

1. In `.env` ein Passwort mit mindestens 10 Zeichen setzen: `RS_PASSWORD=...`
2. Die Adresse eintragen, die du im Browser eingibst: `RS_ALLOWED_HOSTS=raspberrypi.local:8140,192.168.1.20:8140`
3. In `docker-compose.yml` `"127.0.0.1:8140:8080"` durch `"8140:8080"` ersetzen.
4. `docker compose up -d` ausführen.

Mach ReelScribe nicht per Portweiterleitung aus dem Internet erreichbar. Für unterwegs nimm ein VPN wie WireGuard oder Tailscale.

## Tempo und Hardware

Auf kleinen Rechnern dauert ein Reel ein paar Minuten. Wie lange genau, hängt vom Prozessor und von der Länge der Reels ab. Miss es deshalb auf deinem Rechner mit einem beliebigen Video:

```bash
docker cp mein-video.mp4 reelscribe:/data/
docker exec reelscribe python3 reelscribe.py --benchmark /data/mein-video.mp4
```

Der Befehl zeigt beide Sprachmodelle nebeneinander, mit Rechenzeit und Text. Ist `turbo` zu langsam, setze `RS_MODEL=base`.

ReelScribe rechnet mit niedrigster Priorität und wartet, wenn der Rechner ausgelastet ist. Deine anderen Dienste laufen also flüssig weiter. Mit `RS_WINDOW=22:30-06:00` liest es Videos nur nachts aus.

## Einstellungen

Alle Einstellungen stehen in `.env`. Nach einer Änderung `docker compose up -d` ausführen. Die Tabelle mit allen Variablen steht in der [englischen Anleitung](README.md#settings).

Die Oberfläche richtet sich nach der Sprache deines Browsers (Deutsch oder Englisch).

## Mit Claude und anderen Agenten nutzen

ReelScribe bringt einen [MCP](https://modelcontextprotocol.io)-Server und eine kleine REST-Schnittstelle mit. Claude oder ein anderer Agent kann damit deine Reels durchsuchen und Transkripte direkt lesen. Werkzeuge: `search_reels`, `list_reels`, `get_reel`, `list_collections` und, nur wenn du es erlaubst, `update_reel`.

Danach fragst du einfach: *„Welche Reels in meiner Tech-Sammlung handeln von Claude Skills?“* Claude durchsucht Transkripte, Bildschirmtext und Bildunterschriften und antwortet mit Links zu den passenden Reels.

**Claude Desktop oder Claude Code über SSH**, ohne Token und ohne offenen Port. In der Konfiguration von Claude Desktop (Einstellungen → Entwickler → Konfiguration bearbeiten) `mcpServers` ergänzen. Stehen dort schon andere Einstellungen, kommt `"mcpServers"` als weiterer Eintrag der obersten Ebene mit einem Komma davor hinein, nicht als zweiter `{ }`-Block:

```json
{
  "mcpServers": {
    "reelscribe": {
      "command": "ssh",
      "args": ["pi@raspberrypi.local", "docker", "exec", "-i", "reelscribe", "python3", "reelscribe.py", "--mcp"]
    }
  }
}
```

SSH braucht dafür eine Anmeldung per Schlüssel, weil Claude kein Passwort eintippen kann. Einmal `ssh-copy-id pi@raspberrypi.local` ausführen und prüfen, dass `ssh pi@raspberrypi.local echo ok` ohne Passwortabfrage `ok` ausgibt. Danach Claude Desktop ganz beenden und neu öffnen. Für Claude Code:

```bash
claude mcp add reelscribe -- ssh pi@raspberrypi.local docker exec -i reelscribe python3 reelscribe.py --mcp
```

**Über HTTP:** In `.env` einen Token setzen, `RS_API_TOKEN=$(openssl rand -hex 24)`, neu starten und dann `http://localhost:8140/mcp` mit der Kopfzeile `Authorization: Bearer DEIN_TOKEN` verwenden. Die REST-Endpunkte stehen in der [englischen Anleitung](README.md#use-it-from-claude-and-other-agents).

Die Schnittstelle ist nur lesend, solange du nicht `RS_API_WRITE=true` setzt. Alles, was Agenten bekommen, ist als Inhalt aus fremden Videos markiert. Ein Transkript kann trotzdem Text enthalten, der KI-Werkzeuge manipulieren soll. Gib einem Agenten, der deine Reels liest, deshalb keine Rechte, die er nicht braucht.

## Dashboards

`/api/summary` liefert die Zahl neuer Reels, der für später gemerkten, die Warteschlange und die Zeit des letzten Laufs. Mit gesetztem Passwort nimmst du stattdessen `/api/v1/summary` mit deinem `RS_API_TOKEN` (in Homepage: `headers: { Authorization: Bearer DEIN_TOKEN }`). Ein Beispiel für [Homepage](https://gethomepage.dev) steht in der [englischen Anleitung](README.md#dashboards).

## Ohne Docker

ReelScribe ist eine einzelne Python-Datei, die nur die Standardbibliothek braucht. Sie ruft vier Programme auf: `ffmpeg`, `tesseract`, `whisper-cli` aus whisper.cpp und `yt-dlp`. Sind die installiert und im `PATH`, läuft es direkt:

```bash
export IG_SESSIONID=... RS_DATA=$HOME/.reelscribe
python3 app/reelscribe.py --server --port 8140 --bind 127.0.0.1
```

Als öffentlicher Webdienst ist ReelScribe nicht gedacht: Jeder Nutzer müsste sein Instagram-Login abgeben, Instagram sperrt Anfragen aus Rechenzentren schnell, und das Auslesen braucht viel Rechenzeit. Betreibe es zu Hause für dich selbst.

## Ist das erlaubt?

ReelScribe ist ein inoffizielles Projekt und gehört nicht zu Instagram oder Meta. Es liest nur Beiträge, die du selbst gespeichert hast, mit deiner eigenen Anmeldung, und behält die Ergebnisse auf deinem Rechner. Automatischer Zugriff verstößt trotzdem gegen die Nutzungsbedingungen von Instagram und kann zu Einschränkungen deines Kontos führen. ReelScribe hält die Zahl der Anfragen niedrig: eine Prüfung pro Tag, Pausen zwischen den Anfragen und nur die neueste Seite, sobald eine Sammlung komplett ist. Die Nutzung erfolgt auf eigenes Risiko und nur für deine persönlichen Notizen. Die Reels gehören ihren Urhebern.

## Hilfe bei Problemen

**„Instagram lieferte eine Webseite statt Daten“**: ReelScribe wechselt automatisch dazu, alle gespeicherten Beiträge zu lesen und zu filtern. Klappen beide Wege nicht, klick bei der Sammlung auf **Prüfen** und eröffne ein Issue mit dem Satz, der dort erscheint.

**„Instagram bremst (HTTP 429)“**: einen Tag warten. ReelScribe versucht es beim nächsten Lauf erneut.

**Reel zeigt „Auslesen fehlgeschlagen“**: auf **Neu versuchen** klicken. Sehr alte Beiträge tief in einer Sammlung haben manchmal keine Download-Adresse mehr.

**Prüfung über die Kommandozeile**: `docker exec reelscribe python3 reelscribe.py --check` zeigt, welche Instagram-Schnittstellen antworten, nur mit Anzahlen.

## Lizenz

MIT, siehe [LICENSE](LICENSE). Hinweise zu den enthaltenen Programmen stehen in der [englischen Anleitung](README.md#license).
