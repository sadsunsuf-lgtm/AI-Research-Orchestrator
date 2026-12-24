import os
import re
from pathlib import Path
from typing import Any, Dict, List

import yaml

ROOT = Path(__file__).resolve().parents[2]
MIN_TOPIC, MAX_TOPIC = 3, 300

# Words that say nothing about the subject of a text
STOPWORDS = set("""a about above after again against all also although am among an and any are around as at be became because
been before being below between both but by can could did do does doing down due during each either etc even ever every few
first for from further had has have having he her here hers him his how however i if in include includes including into is
it its itself just last less like made make makes many may me might more most much must my new no nor not now of off often
on once one only or other our out over own per same see several she should since so some such than that the their them then
there these they this those through to too two under until up upon use used uses using very via was we well were what when
where whether which while who whom why will with within without would yet you your""".split())


def load_config(path: Path = ROOT / "config" / "config.yaml") -> Dict[str, Any]:
    with open(path, encoding="utf-8") as file:
        return yaml.safe_load(file)


def env_value(name: str) -> str:
    """The setting, or "" if it is missing or still the placeholder of an example file."""
    value = os.getenv(name, "").strip()
    return "" if re.search(r"your[_-]|change[_-]", value.lower()) else value


def clean_topic(topic: str) -> str:
    """One tidy line. Raises ValueError if it can't be researched."""
    topic = re.sub(r"\s+", " ", topic or "").strip()
    if len(topic) < MIN_TOPIC or not key_words(topic):
        raise ValueError("Please enter a topic, for example: solar power in Pakistan.")
    if len(topic) > MAX_TOPIC:
        raise ValueError(f"Please shorten the topic to {MAX_TOPIC} characters.")
    return topic


def key_words(text: str) -> List[str]:
    """The meaningful words of a text in lower case, in order and with repeats."""
    return [word for word in re.findall(r"[^\W\d_][^\W_]+(?:-[^\W_]+)*", text.lower()) if word not in STOPWORDS]


def stem(word: str) -> str:
    """A rough stem, so that "accurate" and "accuracy" count as the same word."""
    return word[:5]


def overlap(text: str, other: str) -> float:
    """The share of the first text's meaningful words that the other text has too (0 to 1)."""
    words = {stem(word) for word in key_words(text)}
    return len(words & {stem(word) for word in key_words(other)}) / len(words) if words else 0.0


def numbers(text: str) -> set:
    """The numbers in a text, written one way: "1,200.50" and "1200.5" are the same."""
    found = set()
    for number in re.findall(r"\d[\d,]*(?:\.\d+)?", text):
        number = number.replace(",", "")
        found.add((number.rstrip("0").rstrip(".") if "." in number else number).lstrip("0") or "0")
    return found
