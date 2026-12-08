# Sky Radio Disney-codewoord

GitHub Actions luistert elke ochtend naar de publieke livestream van Sky Radio en vangt het Disney-codewoord van de dag. De eerste treffer komt meteen als stille ntfy-melding binnen. Het woord telt pas als geverifieerd nadat het **twee keer onafhankelijk** is gehoord; dan volgt de melding met hoge prioriteit, wordt `gevonden_codewoorden.json` in de Actions-cache gezet, en stopt de estafette.

Actieperiode: **27 november 2026 00:00** t/m **24 december 2026 23:59** (Europe/Amsterdam).

Buiten dat venster stopt `main.py` direct, tenzij je `--test` gebruikt.

## Wat er draait

1. De workflow heeft een **24-uurs cron-rooster** (`05:53`, `06:18` en elke 2 uur rond de klok) met `--wait-until-start`. Omdat GitHub Actions-crons in december vaak 8–11 uur vertraging hebben, landen de avond-/nachtcrons bij vertraging precies rond **06:00–09:00 NL** de volgende ochtend. Op snelle dagen slaat `schedule_guard` triggers vóór 05:45 NL of na een afgeronde dag binnen ~5 seconden over. Voor een gegarandeerd stipte start om **05:55 → 06:00:00 NL** kun je een gratis externe scheduler (zoals `cron-job.org`) de `workflow_dispatch`-API laten aanroepen met `{"ref":"main","inputs":{"scheduled":true}}`.
2. ffmpeg neemt de stream op in stukken van **45 seconden** met **10 seconden overlap** (elke 35 seconden een nieuwe start). De overgang van ‘Vandaag is dat codewoord:’ naar Mickey valt daardoor niet precies op een knip. Elk bestand wordt na de transcriptie verwijderd.
3. faster-whisper (`small`, `language=nl`, `compute_type=int8`, `beam_size=3`, `temperature=(0.0, 0.2)`, `repetition_penalty=1.1`, `no_repeat_ngram_size=4`, `vad_filter=False`) maakt er Nederlandse tekst van. De initial prompt bevat alleen korte vocabulaire-hints zonder `.nl` (`Sky Radio, Disneyland Paris, codewoord.`), zodat `codewoord.nl`-herhalingsloops over muziek uitblijven. Segmenten onder `avg_logprob = -1.4` vallen weg; direct na een segment met `codewoord` geldt een extra ruime drempel (`-2.5`) zodat Mickey’s korte, hoge stem niet wegvalt. Het model blijft in de Hugging Face-cache van de workflow staan.
4. Na een promo-patroon (`vandaag is dat/het/dit codewoord`, `vul/veel daar dit codewoord in` inclusief samengesmolten `codewoording.` of `code woord`, `disney-codewoord`, `woord van vandaag`, optioneel met tussenwoorden zoals `is`/`een`) wordt het codewoord uitgelezen. Gesplitste woorden aan het einde van een uitroep (zoals `Sprook je!` → `Sprookje` of `Geerst vloo!` → `Geerstvloo`) worden samengevoegd. Alleen stopwoorden, herhalingsloops en overduidelijke Engelse songtekstwoorden vallen af; zeldzame of licht vervormde Nederlandse woorden blijven behouden voor hoge recall.
5. Varianten door spraak-naar-tekstfouten (zoals `Castile`/`Kastiel`/`Gastiel`/`Kostiel`/`Kasteel` en `Varkantie`/`Vorkalcie`/`Vakantie`) worden fonetisch samengevoegd (`SequenceMatcher` ratio ≥ 0.76 op ruwe, Nederlandse fonetische en Mickey-stem-sleutel). Dezelfde aankondiging in twee overlappende segmenten telt één keer: een nieuwe treffer moet minstens **60 seconden** na de vorige segmentstart vallen.
6. Elke nieuwe unieke kandidaat krijgt direct een **lage-prioriteit melding** (`Priority: low`, titel `🔎 Kandidaat (1/2): {WOORD}`, body de letterlijke zin). Bij de tweede onafhankelijke treffer kiest het script bij voorkeur de herkende Nederlandse spelling (en toont eventuele gehoorde varianten in de body) en gaat er een **hoge-prioriteit melding** naar `https://ntfy.sh/{NTFY_TOPIC}`:
   - Title: `🎄 Geverifieerd Codewoord (2/2): {WOORD}`
   - Priority: `high`
   - Tags: `sparkles,radio,white_check_mark`
   - Click: de Sky Radio-actiepagina
   - Body: het woord (plus eventuele gehoorde varianten) en de twee uitgeschreven zinnen
7. Het script schrijft het woord naar `gevonden_codewoorden.json`. Als de bevestigde melding niet kan worden afgeleverd, blijft die als niet gemeld opgeslagen en probeert een latere run die opnieuw te versturen. De workflow bewaart het bestand in de Actions-cache en zet bij een bevestigd en gemeld woord **geen** volgende runner klaar.
8. Staat het woord voor vandaag al in dat bestand, dan stopt een nieuwe run meteen. Bij een valse treffer start je de workflow handmatig met **Wis de teller van vandaag**. Dat zet `--reset-today`: de telling van vandaag wordt leeggemaakt (zonder het oude woord in de log) en de run luistert opnieuw. De cache-stap daarna bewaart die lege teller, dus de volgende estafette erft hem.
9. Is het budget van **320 minuten** op en het woord nog niet bevestigd, dan bewaart de run de kandidaten in de cache en start via `workflow_dispatch` de volgende runner. Om **23:59** Nederlandse tijd stopt de dag zonder nieuwe runner; de volgende ochtend begint het schema opnieuw om 06:00.

Tussen twee runners zit een korte wisselpauze (checkout, pip, cache). Binnen één runner is de opname continu.

## Repository en minuten

De repository is **publiek**. GitHub Actions op de standaard runners is daar gratis, en een luisterdag kan meerdere runners van ruim vijf uur gebruiken. Het codewoord staat niet in git. Elke run herstelt `gevonden_codewoorden.json` uit de Actions-cache en schrijft daarna een nieuwe cache weg, vóór een eventuele estafette. Die cache is alleen beschikbaar voor workflows in deze repository, niet in de publieke code. GitHub bewaart een cache tot zeven dagen na het laatste gebruik; de dagelijkse cron houdt hem tijdens de actie in leven.

`GITHUB_TOKEN` mag een `workflow_dispatch` starten. Deze workflow heeft daarvoor `actions: write`. Inhoud van de repo schrijven is niet nodig (`contents: read`).

Onder **Settings → Actions → General** staat *Require approval for all external contributors*. Een fork kan daardoor geen workflow starten die het `NTFY_TOPIC`-secret zou kunnen uitlezen, tot jij die run zelf goedkeurt.

## Secret `NTFY_TOPIC`

1. Installeer de [ntfy-app](https://ntfy.sh) (of gebruik de website).
2. Kies een willekeurige topicnaam van minstens 16 tekens, bijvoorbeeld `sky-k9m2x8p4q7w1z5r9`. Wie de naam kent kan meelezen. Zet de naam nergens in de repository.
3. Abonneer je telefoon op dat topic.
4. Zet in de GitHub-repo onder **Settings → Secrets and variables → Actions** een secret:
   - Name: `NTFY_TOPIC`
   - Value: alleen de topicnaam, zonder `https://ntfy.sh/`

## Eenmalig opzetten

```bash
git add .
git commit -m "Start de Sky Radio codewoord-listener."
git branch -M main
```

Maak een publieke repo op GitHub, voeg `origin` toe en push `main`. Zet daarna het secret. Actions moet aan staan (bij een nieuwe repo gebeurt dat vanzelf na de eerste push van `.github/workflows`).

Handmatig starten: **Actions → Disney-codewoord Sky Radio → Run workflow**.

## Lokaal testen

Je hebt Python 3.11+ en ffmpeg op `PATH` nodig.

```powershell
pip install -r requirements.txt
$env:NTFY_TOPIC = "jouw-topic"
python main.py --test
```

`--test` slaat de datumcheck en de radio over en stuurt meteen één testmelding met het woord `TEST`. Dat is geen echt codewoord.

Een echte luisterrun lokaal is dezelfde opdracht zonder `--test`, binnen de actieperiode. Het JSON-bestand blijft dan alleen op je computer staan.

## JSON

`gevonden_codewoorden.json` begint als `{}` en staat in `.gitignore`. Per datum komen er kandidaten, tellingen, de twee zinnen, en na bevestiging `verified` plus `notified` bij. In GitHub Actions geeft de cache dat bestand door aan de volgende estafette-runner.

## Handig om te weten

- De stream is `https://playerservices.streamtheworld.com/api/livestream-redirect/SKYRADIO.mp3`.
- Whisper draait met `beam_size=3`, `compute_type=int8`, `condition_on_previous_text=False`, `no_speech_threshold=0.75`, `log_prob_threshold=-1.5`, `compression_ratio_threshold=2.4` en zonder VAD-filter, zodat de hoge stem van Mickey in de transcriptie blijft. `DEBUG_TRANSCRIPTS=true` (of het vinkje bij handmatig starten) zet elke zin met `disney` of `codewoord` (inclusief afgewezen segmenten) in de Actions-log. Standaard staat die optie uit.
- De emoji in de ntfy-titel wordt als UTF-8 verstuurd. `requests` kan alleen latin-1-headers aan; `main.py` zet de titel daarom om voor verzending.
