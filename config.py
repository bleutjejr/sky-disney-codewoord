"""Instellingen voor de Sky Radio Disney-codewoord listener."""

from __future__ import annotations

import os
from datetime import date, datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
STATE_PATH = ROOT / "gevonden_codewoorden.json"


def _env_flag(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    return raw.strip().casefold() in {"1", "true", "yes", "ja", "on"}

TIMEZONE = ZoneInfo("Europe/Amsterdam")
CAMPAIGN_START = date(2026, 11, 27)
CAMPAIGN_END = date(2026, 12, 24)
LISTEN_START_HOUR = int(os.environ.get("LISTEN_START_HOUR", "6"))
LISTEN_START_MINUTE = int(os.environ.get("LISTEN_START_MINUTE", "0"))

STREAM_URL = os.environ.get(
    "STREAM_URL",
    "https://playerservices.streamtheworld.com/api/livestream-redirect/SKYRADIO.mp3",
)
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "").strip()
NTFY_TOKEN = os.environ.get("NTFY_TOKEN", "").strip()
NTFY_BASE = os.environ.get("NTFY_BASE", "https://ntfy.sh").rstrip("/")
CLICK_URL = (
    "https://www.skyradio.nl/acties/win-een-betoverende-kerst-in-disneyland-paris"
)

WHISPER_MODEL = os.environ.get("WHISPER_MODEL", "small")
WHISPER_LANGUAGE = "nl"
WHISPER_DEVICE = os.environ.get("WHISPER_DEVICE", "cpu")
WHISPER_COMPUTE_TYPE = os.environ.get("WHISPER_COMPUTE_TYPE", "int8")
WHISPER_BEAM_SIZE = int(os.environ.get("WHISPER_BEAM_SIZE", "3"))
# Uit: de korte, hoge stem van Mickey wordt anders als geluidseffect weggeknipt.
WHISPER_VAD_FILTER = _env_flag("WHISPER_VAD_FILTER", False)
# Alleen korte vocabulaire-hints zonder domeinextensie (.nl) of volledige trigger-zin:
# "skyradio.nl, codewoord." liet Whisper tijdens muziek nog steeds "codewoord.nl"
# in een loop hallucineren.
WHISPER_INITIAL_PROMPT = os.environ.get(
    "WHISPER_INITIAL_PROMPT",
    "Sky Radio, Disneyland Paris, codewoord.",
)
# Fallback-temperatuur laat Whisper uit herhalingsloops breken zodra compression_ratio > 2.4.
WHISPER_TEMPERATURE = (0.0, 0.2)
WHISPER_REPETITION_PENALTY = float(os.environ.get("WHISPER_REPETITION_PENALTY", "1.1"))
WHISPER_NO_REPEAT_NGRAM_SIZE = int(os.environ.get("WHISPER_NO_REPEAT_NGRAM_SIZE", "4"))
# Ruim genoeg om de korte, hoge stem van Mickey over muziek heen niet weg te gooien.
# Direct na een segment met "codewoord" is de drempel extra ruim.
WHISPER_NO_SPEECH_THRESHOLD = float(os.environ.get("WHISPER_NO_SPEECH_THRESHOLD", "0.75"))
WHISPER_LOG_PROB_THRESHOLD = float(os.environ.get("WHISPER_LOG_PROB_THRESHOLD", "-1.5"))
WHISPER_COMPRESSION_RATIO_THRESHOLD = float(
    os.environ.get("WHISPER_COMPRESSION_RATIO_THRESHOLD", "2.4")
)
WHISPER_MIN_AVG_LOGPROB = float(os.environ.get("WHISPER_MIN_AVG_LOGPROB", "-1.4"))
WHISPER_CODEWORD_FOLLOWUP_MIN_AVG_LOGPROB = float(
    os.environ.get("WHISPER_CODEWORD_FOLLOWUP_MIN_AVG_LOGPROB", "-2.5")
)

SEGMENT_SECONDS = int(os.environ.get("SEGMENT_SECONDS", "45"))
# 45s opname, elke 35s een nieuwe start. De laatste 10 seconden zitten ook
# in de volgende chunk (meer dan 8), zodat een promo niet tussen twee
# opnames doormidden wordt gesneden.
OVERLAP_SECONDS = int(os.environ.get("OVERLAP_SECONDS", "10"))
# Iets onder de 330 minuten, zodat wachten tot 06:00, afronden en de cache-stap
# ruim binnen de job-timeout van 345 minuten passen.
RUN_BUDGET_SECONDS = int(os.environ.get("RUN_BUDGET_SECONDS", str(320 * 60)))
# Langer dan de 35s tussen segmentstarts. Dezelfde aankondiging in twee
# overlappende segmenten telt één keer; een latere herhaling telt weer apart.
MIN_CONFIRMATION_GAP_SECONDS = int(os.environ.get("MIN_CONFIRMATION_GAP_SECONDS", "60"))
# Tweede treffer: exact of (fonetische) SequenceMatcher >= 0.76, minstens 60 seconden later.
FUZZY_RATIO = float(os.environ.get("FUZZY_RATIO", "0.76"))
CONFIRMATIONS_REQUIRED = int(os.environ.get("CONFIRMATIONS_REQUIRED", "2"))
# Zet op true om elke zin met "disney" of "codewoord" in de Actions-log te zetten.
DEBUG_TRANSCRIPTS = _env_flag("DEBUG_TRANSCRIPTS", False)

KEYWORDS = (
    "codewoord",
    "codewoort",
    "code woord",
    "koodwoord",
    "koodwoort",
    "disney",
    "disneyland",
    "woord van vandaag",
    "kerstcodewoord",
)

# Eenmalige breuk met de Actions-cache. Epoch 4 wist 2026-11-28 (Zang en
# GELDERLAND) precies één keer, ook als een oudere cache toch binnenkomt.
# De workflow zelf gebruikt cache-sleutel codewoorden-v4.
STATE_EPOCH = 4
EPOCH_RESETS: dict[int, tuple[date, ...]] = {
    2: (date(2026, 11, 28),),
    4: (date(2026, 11, 28),),
}

# Hoge recall: liever een zeldzaam of vervormd Nederlands woord doorlaten dan
# een codewoord missen. Alleen overduidelijk veelvoorkomend Engels (songtekst)
# valt af via EN_REJECT_ZIPF_MIN en EN_REJECT_NL_MARGIN.
ZIPF_MIN = 2.0
EN_REJECT_ZIPF_MIN = 4.0
EN_REJECT_NL_MARGIN = 0.8
# Voor niet-destructieve suggesties (alleen bij zeer sterke gelijkenis) en
# het afwijzen van duidelijke spelfouten van Engelse songtekstwoorden (zoals "lovve").
ZIPF_FUZZY_MIN = 3.0
EN_TYPO_ZIPF_MIN = 4.5
FUZZY_LEXICON_RATIO = 0.82
WORDFREQ_TOP_N = 25000

# Namen en Disney-termen die altijd direct worden geaccepteerd, ook als ze Engels lijken.
DISNEY_NAMEN = {
    "frozen",
    "magic",
    "paris",
    "parijs",
    "olaf",
    "elsa",
    "anna",
    "kristoff",
    "sven",
    "simba",
    "nala",
    "mufasa",
    "timon",
    "pumbaa",
    "zazu",
    "rafiki",
    "stitch",
    "lilo",
    "vaiana",
    "moana",
    "maui",
    "bambi",
    "stampertje",
    "thumper",
    "dumbo",
    "dombo",
    "ariel",
    "sebastiaan",
    "triton",
    "belle",
    "beest",
    "lumiere",
    "aladdin",
    "jasmine",
    "jasmijn",
    "genie",
    "geest",
    "woody",
    "buzz",
    "lightyear",
    "jessie",
    "forky",
    "nemo",
    "dory",
    "marlin",
    "lightning",
    "mcqueen",
    "takel",
    "ratatouille",
    "remy",
    "sneeuwwitje",
    "assepoester",
    "cinderella",
    "doornroosje",
    "aurora",
    "rapunzel",
    "flynn",
    "pinokkio",
    "peter",
    "pan",
    "tinkerbell",
    "tinkelbel",
    "mickey",
    "minnie",
    "mouse",
    "donald",
    "duck",
    "katrien",
    "daisy",
    "goofy",
    "pluto",
    "clarabella",
    "knabbel",
    "babbel",
    "chip",
    "dale",
    "dagobert",
    "scrooge",
    "goudglans",
    "kwik",
    "kwek",
    "kwak",
    "winnie",
    "poeh",
    "pooh",
    "knorretje",
    "teigetje",
    "tigger",
    "iejoor",
    "eeyore",
    "hercules",
    "mulan",
    "mushu",
    "pocahontas",
    "tarzan",
    "merida",
    "tiana",
    "esmeralda",
    "quasimodo",
    "baloe",
    "baloo",
    "mowgli",
    "bagheera",
    "baymax",
    "mirabel",
    "bruno",
    "miguel",
    "coco",
    "sulley",
    "wazowski",
    "vagebond",
    "dalmatier",
    "pongo",
    "perdita",
    "scar",
    "jafar",
    "ursula",
    "maleficent",
    "cruella",
    "hades",
    "gaston",
    "kapitein",
    "haak",
}

# Generieke of korte termen uit DISNEY_NAMEN waarnaar andere woorden nooit
# fonetisch of fuzzy mogen worden herschreven (bijv. "best" -> "beest").
DISNEY_NO_FUZZY = {
    "beest",
    "geest",
    "kapitein",
    "haak",
    "peter",
    "pan",
    "parijs",
    "paris",
    "magic",
    "frozen",
    "kwik",
    "kwek",
    "kwak",
    "poeh",
    "pooh",
    "scar",
    "mouse",
    "duck",
    "chip",
    "dale",
    "takel",
    "vagebond",
    "jasmijn",
    "lightning",
    "coco",
}

# Alleen Nederlandse stop- en promowoorden. Engels gaat via de zipf-vergelijking.
BLACKLIST = {
    "vandaag",
    "is",
    "dat",
    "het",
    "de",
    "een",
    "in",
    "ga",
    "naar",
    "vul",
    "veel",
    "vol",
    "daar",
    "dit",
    "er",
    "nieuw",
    "sky",
    "radio",
    "skyradio",
    "app",
    "disneyland",
    "codewoord",
    "codewoort",
    "zang",
    "muziek",
    "tv",
    "gelderland",
    "ondertiteling",
    "amara",
    "bedankt",
    "kijken",
    "en",
    "of",
    "op",
    "van",
    "voor",
    "met",
    "aan",
    "open",
    "win",
    "luister",
}

# Korte tussenwoorden die direct na "codewoord" kunnen staan vóór het echte woord
# (bijv. "Het codewoord is: Kasteel" of "Het codewoord van vandaag is een Kasteel").
BRIDGE_WORDS = {"is", "luidt", "de", "het", "een"}


def now_amsterdam() -> datetime:
    return datetime.now(TIMEZONE)


def campaign_bounds() -> tuple[datetime, datetime]:
    start = datetime.combine(CAMPAIGN_START, time(0, 0), tzinfo=TIMEZONE)
    end = datetime.combine(CAMPAIGN_END, time(23, 59, 59), tzinfo=TIMEZONE)
    return start, end


def in_campaign(moment: datetime) -> bool:
    start, end = campaign_bounds()
    return start <= moment <= end


def start_of_listening_day(day: date) -> datetime:
    """Eerste moment waarop deze kalenderdag beluisterd mag worden (06:00 NL)."""
    return datetime.combine(
        day,
        time(LISTEN_START_HOUR, LISTEN_START_MINUTE, 0),
        tzinfo=TIMEZONE,
    )


def end_of_listening_day(day: date) -> datetime:
    """Laatste moment waarop deze kalenderdag nog beluisterd mag worden."""
    day_end = datetime.combine(day, time(23, 59, 59), tzinfo=TIMEZONE)
    return min(day_end, campaign_bounds()[1])
