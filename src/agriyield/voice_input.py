"""Understand a farmer who speaks Twi.

   Twi speech --(Khaya speech recognition)--> Twi text --(Khaya translation)--> English text
   --(this module)--> farm conditions (crop, rainfall, temperature, fertiliser, irrigation)

The conditions are read from the English text with simple, transparent rules. The app always shows what was heard and
lets the farmer (or an officer) correct the values before the prediction runs, because speech recognition and translation
of Twi can make mistakes.
"""
import re

from . import config as C
from . import speech

UNITS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
                                     "sixteen seventeen eighteen nineteen".split())}
TENS = {w: 10 * (i + 2) for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split())}

CROP_WORDS = {"maize": "Maize", "corn": "Maize", "rice": "Rice", "cotton": "Cotton", "soybean": "Soybean", "soybeans": "Soybean",
              "soya": "Soybean", "soy": "Soybean", "wheat": "Wheat", "barley": "Barley"}
UNSUPPORTED_CROPS = {"cassava", "yam", "yams", "cocoa", "cocoyam", "plantain", "tomato", "tomatoes", "pepper", "millet", "sorghum",
                     "groundnut", "groundnuts", "peanut", "peanuts", "cowpea", "beans", "banana", "okra", "onion", "oil palm"}
NEGATIONS = {"no", "not", "never", "without", "none", "nothing", "cannot", "didn", "don", "haven", "hasn", "wasn", "isn", "doesn", "couldn", "wouldn"}

# qualitative rainfall and temperature words -> a typical value (shown to the user as an estimate)
QUALITATIVE_RAIN = {"dry": 200.0, "normal": 550.0, "heavy": 850.0}
QUALITATIVE_TEMP = {"hot": 34.0, "warm": 28.0, "cool": 20.0}


def number_words_to_digits(text: str) -> str:
    """'three hundred and fifty' -> '350' (so numbers spoken as words can be read like digits)."""
    toks = re.findall(r"[A-Za-z]+|\d+(?:\.\d+)?|\s+|[^\sA-Za-z\d]", text)
    out, i = [], 0
    while i < len(toks):
        w = toks[i].lower()
        if w in UNITS or w in TENS or w in ("hundred", "thousand"):
            cur = total = 0
            last, k = i, i
            while k < len(toks):
                x = toks[k].lower()
                if x in UNITS: cur += UNITS[x]; last = k
                elif x in TENS: cur += TENS[x]; last = k
                elif x == "hundred": cur = (cur or 1) * 100; last = k
                elif x == "thousand": total += (cur or 1) * 1000; cur = 0; last = k
                elif x in ("and", "-") or x.isspace(): pass
                else: break
                k += 1
            out.append(str(total + cur)); i = last + 1
        else:
            out.append(toks[i]); i += 1
    return "".join(out)


def _normalise(text: str) -> str:
    t = text.lower().replace("’", "'")
    t = re.sub(r"n't\b", " not", t)
    t = number_words_to_digits(t)
    return re.sub(r"\s+", " ", t)


def _mentioned(text: str, keyword: str):
    """True if the keyword is mentioned as used, False if mentioned only as not used, None if never mentioned."""
    result = None
    for clause in re.split(r"[.;!?,]| but | however ", text):
        for m in re.finditer(keyword, clause):
            before = re.findall(r"[a-z]+", clause[:m.start()])[-5:]
            after = re.findall(r"[a-z]+", clause[m.end():])[:3]
            result = not (set(before) | set(after)) & NEGATIONS
    return result


def parse_farm_text(english: str):
    """Read farm conditions from English text. Returns (farm, estimated, notes):
    farm = only the values that were found; estimated = names of values guessed from words like 'hot' or 'dry'."""
    t = _normalise(english)
    farm, estimated, notes = {}, [], []

    words = re.findall(r"[a-z]+", t)
    crops = [CROP_WORDS[w] for w in words if w in CROP_WORDS]
    if crops:
        farm["crop"] = crops[0]
    elif any(w in UNSUPPORTED_CROPS for w in words):
        notes.append("The crop you mentioned is not one the model knows (Maize, Rice, Cotton, Soybean, Wheat, Barley). Please choose a crop.")

    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:mm|millimet(?:er|re)s?)", t)
    if m:
        farm["rainfall_mm"] = float(m.group(1))
    else:
        level = None
        if re.search(r"\b(no rain|little rain|too little rain|low rain\w*|not rain\w*|not enough rain|hardly any rain|drought|dry spell|dry season|very dry|dry weather|scarce)\b", t):
            level = "dry"
        elif re.search(r"\b(heavy rain\w*|a lot of rain|too much rain|rained a lot|plenty of rain|lots of rain|much rain|flood\w*|rain\w* heavily|very wet)\b", t):
            level = "heavy"
        elif re.search(r"\b(enough rain|moderate rain|some rain|good rain|normal rain|rained well)\b", t):
            level = "normal"
        if level:
            farm["rainfall_mm"] = QUALITATIVE_RAIN[level]; estimated.append("rainfall_mm")

    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:°|degrees?\b|deg\b|celsius|c\b)", t)
    if m:
        farm["temperature_celsius"] = float(m.group(1))
    else:
        level = ("hot" if re.search(r"\b(very hot|hot|scorching|heat)\b", t) else "warm" if re.search(r"\bwarm\b", t)
                 else "cool" if re.search(r"\b(cool|cold|chilly)\b", t) else None)
        if level:
            farm["temperature_celsius"] = QUALITATIVE_TEMP[level]; estimated.append("temperature_celsius")

    fert = _mentioned(t, r"fertili[sz]er\w*")
    if fert is not None: farm["fertilizer_used"] = fert
    irr = _mentioned(t, r"irrigat\w*|watering|watered|water (?:the )?(?:farm|field|crops?|plants?)|sprinkler\w*|drip")
    if irr is not None: farm["irrigation_used"] = irr
    return farm, estimated, notes


def fit_to_model_range(farm: dict):
    """Keep values inside the ranges the model was trained on (the form's sliders use the same ranges)."""
    farm, notes = dict(farm), []
    for key, rng, label in (("rainfall_mm", C.TRAIN_RANGES["Rainfall_mm"], "Rainfall"), ("temperature_celsius", C.TRAIN_RANGES["Temperature_Celsius"], "Temperature")):
        if key in farm and not rng[0] <= farm[key] <= rng[1]:
            new = min(max(farm[key], rng[0]), rng[1])
            notes.append(f"{label} {farm[key]:g} is outside the range the model knows ({rng[0]:g} to {rng[1]:g}); it was set to {new:g}.")
            farm[key] = new
    return farm, notes


def understand_speech(wav_bytes: bytes) -> dict:
    """The whole chain: Twi audio -> Twi text -> English text -> farm conditions. Raises speech.SpeechError if a step fails."""
    twi = speech.transcribe_twi(wav_bytes)
    english = speech.translate_twi_to_english(twi)
    farm, estimated, notes = parse_farm_text(english)
    return {"twi": twi, "english": english, "farm": farm, "estimated": estimated, "notes": notes}
