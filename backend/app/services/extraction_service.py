"""Rule based field extraction from the English translation.

Principles: never invent a value; anything inferred, ambiguous or malformed is marked
needs_review; information about relatives is not attributed to the speaker.
"""
import re
import unicodedata
from datetime import date

from app.core.privacy import mask_aadhaar
from app.schemas.submission import normalize_phone, normalize_pin
from app.schemas.voice import ExtractedField, ExtractionResult
from app.services.gazetteer import CITIES, CROPS, OCCUPATIONS, STATES

RELATIVE = re.compile(
    r"\b(father|mother|husband|wife|brother|sister|son|daughter|friend|parents?|uncle|aunt|"
    r"grandfather|grandmother|guardian|spouse)\b(?!\s+of\b)", re.I)
MONTHS = {m: i for i, m in enumerate(
    "january february march april may june july august september october november december".split(), 1)}
MONTHS |= {m[:3]: i for m, i in list(MONTHS.items())}
DIGIT_WORDS = dict(zip("zero one two three four five six seven eight nine".split(), "0123456789")) | {"oh": "0"}
MONTH_RE = "|".join(sorted(MONTHS, key=len, reverse=True))

ONES = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
    "sixteen seventeen eighteen nineteen".split())}
TENS = {w: i * 10 for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
NUMBER = (rf"(?:\d+(?:\.\d+)?|(?:{'|'.join(TENS)})(?:[ \-](?:{'|'.join(list(ONES)[1:10])}))?|"
          rf"(?:{'|'.join(sorted(ONES, key=len, reverse=True))}))")
FRACTIONS = {"a half": 0.5, "half": 0.5, "a quarter": 0.25, "three quarters": 0.75}
AMOUNT = (rf"(?:{NUMBER} and (?:a half|half|a quarter|three quarters)|(?:\d+ )?\d/\d|three quarters of an|"
          rf"(?:a )?quarter(?: of an| an)?|(?:a )?half(?: an| a)?|{NUMBER}|an|a)")
GUNTAS_PER_ACRE = 40


def amount_value(words: str) -> float:
    words = words.lower().strip()
    if "/" in words:
        whole, _, fraction = words.rpartition(" ")
        top, bottom = fraction.split("/")
        return float(whole or 0) + int(top) / int(bottom)
    if words.startswith("three quarters"):
        return 0.75
    if re.match(r"(a )?quarter", words):
        return 0.25
    if re.match(r"(a )?half", words):
        return 0.5
    base, _, fraction = words.partition(" and ")
    if base in ("a", "an"):
        value = 1.0
    elif base[0].isdigit():
        value = float(base)
    else:
        value = float(sum(TENS.get(w, ONES.get(w, 0)) for w in re.split(r"[ \-]", base)))
    return value + FRACTIONS.get(fraction, 0)


def confident(value: str) -> ExtractedField:
    return ExtractedField(value=value, status="confident")


def review(value: str, note: str) -> ExtractedField:
    return ExtractedField(value=value, status="needs_review", note=note)


def ascii_digits(text: str) -> str:
    return "".join(str(unicodedata.digit(c)) if c.isdigit() and unicodedata.digit(c, None) is not None else c for c in text)


def spoken_numbers(text: str) -> str:
    """'nine eight double seven ...' -> digits. Only runs of 4+ digits are converted."""
    word = rf"(?:(?:double|triple)\s+)?(?:{'|'.join(DIGIT_WORDS)}|\d)\b"

    def convert(match: re.Match) -> str:
        out, repeat = "", 1
        for token in re.findall(r"[a-z]+|\d", match.group(0).lower()):
            if token in ("double", "triple"):
                repeat = 2 if token == "double" else 3
            else:
                out += DIGIT_WORDS.get(token, token) * repeat
                repeat = 1
        return out if len(out) >= 4 else match.group(0)

    return re.sub(rf"\b{word}(?:[\s,\-]+{word})+", convert, text, flags=re.I)


def prepare(text: str) -> str:
    text = spoken_numbers(ascii_digits(text)).replace("’", "'")
    # Drop periods of abbreviations and initials so they do not end sentences.
    text = re.sub(r"\b(No|Dr|Mr|Mrs|Ms|St|Rd|Sri|Smt|[A-Z])\.(?=\s*[\w#])", r"\1 ", text)
    return re.sub(r"[ \t]+", " ", text).strip()


def clause_before(text: str, position: int) -> str:
    """The words leading up to a match, back to the previous clause boundary."""
    return re.split(r"[.!?;](?=\s|$)|,|\band\b|\bbut\b", text[:position], flags=re.I)[-1]


def about_someone_else(text: str, position: int) -> bool:
    return bool(RELATIVE.search(clause_before(text, position)))


def own_matches(pattern: str, text: str, flags: int = re.I) -> list[re.Match]:
    return [m for m in re.finditer(pattern, text, flags) if not about_someone_else(text, m.start())]


def choose(candidates: list[ExtractedField], label: str) -> ExtractedField:
    if not candidates:
        return ExtractedField()
    if len({c.value.lower() for c in candidates}) > 1:  # e.g. a spoken correction
        return review(candidates[-1].value, f"More than one {label} was mentioned. Check this one.")
    return next((c for c in candidates if c.status == "confident"), candidates[0])


class ExtractionService:
    def extract(self, english: str, transcription: str = "") -> ExtractionResult:
        text = mask_aadhaar(prepare(english))
        dob, without_dates = self._date_of_birth(text)
        email, without_email = self._email(without_dates)
        address = self._address(text)
        result = ExtractionResult(
            full_name=self._name(text),
            date_of_birth=dob,
            gender=self._gender(text),
            phone_number=self._phone(without_email),
            email=email,
            address=address,
            city=self._city(text),
            state=self._state(text),
            pin_code=self._pin(without_email),
            occupation=self._occupation(text),
            land_area_acres=self._land_area(text),
            crop=self._crop(text),
            survey_number=self._survey_number(text),
        )
        self._cross_check(result, transcription)
        return result

    def _name(self, text: str) -> ExtractedField:
        stop = {"and", "i", "my", "from", "aged", "age", "am", "is", "also", "but", "a", "an", "the",
                "here", "living", "working", "born", "not", "years", "male", "female", "in", "at"}

        def take(rest: str, capitalised_only: bool) -> str:
            words = []
            for token in re.match(r"[^,.;:!?\d]*", rest).group(0).split():
                if token.lower() in stop or (capitalised_only and not token[0].isupper()):
                    break
                words.append(token)
            name = " ".join(words[:5])
            return name if re.fullmatch(r"[^\W\d_][\w '\-]{0,80}", name) else ""

        found = []
        for m in own_matches(r"\b(?:my (?:full )?name is|my (?:full )?name's|i am called|call me)\s+", text):
            if name := take(text[m.end():], capitalised_only=False):
                found.append(review(name.title() if name.islower() else name, "Check the spelling of the name."))
        if not found:
            blocked = {w.lower() for k in [*STATES, *CITIES, *OCCUPATIONS] for w in k.split()}
            blocked |= {"male", "female", "indian", "fine", "living", "working", "currently", "married", "single"}
            for m in own_matches(r"\b(?:I am|I'm|This is)\s+(?=[A-Z])", text, flags=0):
                name = take(text[m.end():], capitalised_only=True)
                if name and name.split()[0].lower() not in blocked:
                    found.append(review(name, "Name inferred from 'I am'. Please confirm."))
        return choose(found, "name")

    def _date_of_birth(self, text: str) -> tuple[ExtractedField, str]:
        forms = (
            (rf"(\d{{1,2}})(?:st|nd|rd|th)?(?:\s+of)?[\s\-]+({MONTH_RE})\b\.?,?[\s\-]+(\d{{4}})", "dmy"),
            (rf"\b({MONTH_RE})\b\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+(\d{{4}})", "mdy"),
            (r"\b(\d{1,2})\s?[/\-.]\s?(\d{1,2})\s?[/\-.]\s?(\d{4})\b", "num"),
            (r"\b(\d{4})-(\d{2})-(\d{2})\b", "iso"),
        )
        cue = re.compile(r"\b(date of birth|born|d\.?o\.?b|birth ?date|birthday)\b", re.I)
        found, spans, invalid = [], [], False
        for pattern, kind in forms:
            for m in re.finditer(pattern, text, re.I):
                if any(m.start() < end and m.end() > start for start, end in spans):
                    continue
                spans.append(m.span())
                sentence = re.split(r"[.!?](?=\s)", text[:m.start()])[-1]
                if not cue.search(sentence) or about_someone_else(text, m.start()):
                    continue
                a, b, c = m.groups()
                try:
                    if kind == "dmy":
                        value = date(int(c), MONTHS[b.lower()], int(a))
                    elif kind == "mdy":
                        value = date(int(c), MONTHS[a.lower()], int(b))
                    elif kind == "iso":
                        value = date(int(a), int(b), int(c))
                    else:
                        value = date(int(c), int(b), int(a))
                    if not date(1900, 1, 1) <= value <= date.today():
                        raise ValueError
                except ValueError:
                    invalid = True
                    continue
                ambiguous = kind == "num" and int(a) <= 12 and int(b) <= 12 and a != b
                found.append(review(value.isoformat(), "Read as day/month/year. Please confirm.")
                             if ambiguous else confident(value.isoformat()))
        chars = list(text)
        for start, end in spans:
            chars[start:end] = " " * (end - start)
        result = choose(found, "date of birth")
        if not found and invalid:
            result = review("", "The date of birth mentioned is not a valid date.")
        elif not found and own_matches(cue.pattern, text):
            result = review("", "Birth details were mentioned without a full date.")
        return result, "".join(chars)

    def _email(self, text: str) -> tuple[ExtractedField, str]:
        pattern = r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}"
        found = [confident(m.group(0).lower()) for m in own_matches(pattern, text)]
        cleaned = re.sub(pattern, " ", text)
        if not found:  # spoken form: "ravi dot kumar at gmail dot com"
            spoken = (r"\b([a-z0-9]+(?:\s*(?:dot|underscore|\.|_)\s*[a-z0-9]+)*)\s+(?:at the rate(?: of)?|at)\s+"
                      r"(gmail|yahoo|outlook|hotmail|rediffmail)\s*(?:dot|\.)\s*(com|in|co\.in)\b")
            for m in own_matches(spoken, text):
                local = re.sub(r"\s*\bdot\b\s*", ".", m.group(1), flags=re.I)
                local = re.sub(r"\s*\bunderscore\b\s*", "_", local, flags=re.I).replace(" ", "")
                found.append(review(f"{local}@{m.group(2)}.{m.group(3)}".lower(), "Built from spoken words. Check it."))
                cleaned = cleaned.replace(m.group(0), " ")
        return choose(found, "email address"), cleaned

    def _phone(self, text: str) -> ExtractedField:
        found = []
        for m in re.finditer(r"(?<![\w@])\+?\d(?:[\d\s\-()]{5,}\d)", text):
            digits = re.sub(r"\D", "", m.group(0))
            sentence = re.split(r"[.!?](?=\s)", text[:m.start()])[-1].lower()
            cue = re.search(r"\b(phone|mobile|contact|number|call|whatsapp)\b", sentence[-60:])
            if len(digits) < 7 or (len(digits) < 10 and not cue) or about_someone_else(text, m.start()):
                continue
            try:
                number = normalize_phone(m.group(0))
                found.append(confident(number) if cue else review(number, "Assumed to be your phone number."))
            except ValueError:
                if cue and not re.search(r"\b(house|flat|door|pin|aadhaar)\b", sentence[-30:]):
                    found.append(review(digits, "This is not a valid 10 digit mobile number."))
        valid = [f for f in found if re.fullmatch(r"[6-9]\d{9}", f.value)]
        return choose(valid or found, "phone number")

    def _pin(self, text: str) -> ExtractedField:
        found = []
        for m in own_matches(r"(?<![\d+])(?<!\d[\s\-])([1-9]\d{2}[\s\-]?\d{3})(?![\s\-]?\d)", text):
            pin = normalize_pin(m.group(1))
            lead = text[max(0, m.start() - 40):m.start()].lower()
            if re.search(r"\b(pin|pincode|postal|zip)\b", lead):
                found.append(confident(pin))
            elif not re.search(r"\b(phone|mobile|number|rupees|salary|rs)\b", lead):
                found.append(review(pin, "Looks like a PIN code. Please confirm."))
        strong = [f for f in found if f.status == "confident"]
        if strong:
            return choose(strong, "PIN code")
        cued = re.search(r"\b(?:pin ?code|pin|postal code)\s*(?:number)?\s*(?:is|:)?\s*(\d[\d\s\-]*\d)", text, re.I)
        if not found and cued:
            return review(re.sub(r"\D", "", cued.group(1)), "A PIN code needs exactly 6 digits.")
        return choose(found, "PIN code")

    def _gender(self, text: str) -> ExtractedField:
        words = {"male": "Male", "man": "Male", "boy": "Male", "female": "Female", "woman": "Female",
                 "girl": "Female", "lady": "Female", "transgender": "Other"}
        group = "|".join(words)
        pattern = rf"\b(?:my gender is|gender\s*(?:is|:)|i am|i'm)\s+(?:an? )?({group})\b(?!\s+(?:friend|child))"
        return choose([confident(words[m.group(1).lower()]) for m in own_matches(pattern, text)], "gender")

    def _address(self, text: str) -> ExtractedField:
        cues = (r"\b(?:my (?:home |residential |permanent |current )?address is|address\s*:|"
                r"i (?:live|reside|stay) at|i am (?:living|residing|staying) at|residing at)\s*")
        street = (r"\b(road|street|cross|main|nagar|layout|colony|lane|apartments?|flat|house|door|block|"
                  r"village|taluk|post|near|circle|puram|palya|halli)\b")
        matches = own_matches(cues, text)
        if not matches:
            matches = [m for m in own_matches(r"\bi (?:live|reside|stay) (?:in|on|near)\s+", text)
                       if re.match(rf"(?:\d|[^.!?]*{street})", text[m.end():], re.I)]
        found = []
        for m in matches:
            value = re.split(
                r"[.!?](?=\s|$)|;|,?\s*(?:\band\s+)?\b(?:my|i am|i'm|i work)\b|,?\s*\bpin ?code\b|,?\s*\bpin\b",
                text[m.end():], flags=re.I)[0].strip(" ,:-")
            if len(value) > 2:
                found.append(review(value[:500], "Check the address for spelling and completeness."))
        return choose(found, "address")

    def _place(self, text: str, names, label: str) -> ExtractedField:
        found: list[tuple[int, ExtractedField]] = []
        pattern = r"\b(" + "|".join(sorted(map(re.escape, names), key=len, reverse=True)) + r")\b"
        for m in own_matches(pattern, text):
            before = clause_before(text, m.start()).lower()
            after = text[m.end():m.end() + 12].lower()
            if re.match(r"\s*(road|rd|street|main|cross|bank|university)\b", after) or re.search(r"\bborn\b", before):
                continue
            spoken = m.group(1)
            value = names[spoken] if isinstance(names, dict) else spoken
            if re.search(r"\b(from|work|working|office|native)\b", before):
                found.append((0, review(value, f"Confirm this is the {label} where you live.")))
            else:
                found.append((1, confident(value)))
        if not found:
            return ExtractedField()
        best = max(rank for rank, _ in found)  # where the speaker lives beats where they are from
        return choose([f for rank, f in found if rank == best], label)

    def _city(self, text: str) -> ExtractedField:
        canonical = {c.lower(): c for c in CITIES}
        explicit = own_matches(r"\b(?:my city is|city\s*(?:is|:))\s+([A-Za-z]+)", text)
        if explicit:
            word = explicit[-1].group(1)
            return confident(canonical.get(word.lower(), word.title()))
        return self._place(text, {c: c for c in CITIES}, "city")

    def _state(self, text: str) -> ExtractedField:
        return self._place(text, STATES, "state")

    def _occupation(self, text: str) -> ExtractedField:
        jobs = "|".join(sorted(map(re.escape, OCCUPATIONS), key=len, reverse=True))
        found = [confident(m.group(1).capitalize()) for m in own_matches(
            rf"\b(?:i am|i'm|by profession,?(?: i am)?|i work as|i am working as)\s+(?:an? )?(?:currently )?({jobs})\b", text)]
        if not found:
            explicit = (r"\b(?:my (?:occupation|profession|job) is|occupation\s*:|i work as|i am working as)\s+"
                        r"(?:an? )?([A-Za-z][A-Za-z \-]{1,60}?)(?=\s+(?:at|in|for|and)\b|[.,;!?]|$)")
            found = [review(m.group(1).strip().capitalize(), "Please confirm your occupation.")
                     for m in own_matches(explicit, text)]
        return choose(found, "occupation")

    def _land_area(self, text: str) -> ExtractedField:
        pattern = (rf"(?<![\w./])({AMOUNT})[ \-]acres?\b(?:,? (?:and )?({NUMBER}) (?:guntas?|gunthas?)\b)?"
                   rf"|(?<![\w./])({NUMBER}) (?:guntas?|gunthas?)\b")
        found, unclear = [], False
        for m in own_matches(pattern, text):
            # "two to three acres" or "a hundred and five acres" must not become a single small number.
            lead = text[max(0, m.start() - 30):m.start()].lower()
            if re.search(rf"(?:\b(?:to|or|point|hundred|thousand|lakh)|\b(?:hundred|thousand|lakh) and|\d,|{NUMBER} -)\s*$", lead):
                unclear = True
                continue
            acres, extra, only_guntas = m.groups()
            try:
                value = amount_value(acres) if acres else 0.0
            except ZeroDivisionError:
                unclear = True
                continue
            guntas = extra or only_guntas
            if guntas:
                value += amount_value(guntas) / GUNTAS_PER_ACRE
            if value > 0:
                found.append(review(f"{round(value, 3):g}", "Check the land area in acres."))
        if unclear:
            return review("", "The land area was not clear. Please enter it in acres.")
        return choose(found, "land area")

    def _crop(self, text: str) -> ExtractedField:
        names = "|".join(sorted(map(re.escape, CROPS), key=len, reverse=True))
        crops: list[str] = []
        for m in own_matches(rf"\b({names})\b", text):
            sentence = re.split(r"[.!?](?=\s)", text[:m.start()])[-1].lower()
            farming = (re.search(r"\b(grow\w*|grown|cultivat\w*|sow\w*|plant\w*|crops?)\b", sentence)
                       or re.match(r"\s+(crop|farm|field|plantation)\b", text[m.end():], re.I))
            if farming and not re.search(r"\b(not|no longer|stopped|never|don't|do not)\b", sentence):
                crop = CROPS[m.group(1).lower()]
                if crop not in crops:
                    crops.append(crop)
        return review(", ".join(crops), "Check the crop name.") if crops else ExtractedField()

    def _survey_number(self, text: str) -> ExtractedField:
        part = r"\d+[A-Za-z]?\b"
        pattern = (rf"\bsurvey (?:number|no\b\.?)\s*(?:is|:)?\s*"
                   rf"({part}(?:\s*(?:/|-|\bby\b|\bslash\b)\s*(?:{part}|[A-Za-z]\b))*)")
        found = [review(re.sub(r"\s*(?:/|\bby\b|\bslash\b)\s*", "/", m.group(1), flags=re.I).upper(),
                        "Compare the survey number with your land record.")
                 for m in own_matches(pattern, text)]
        return choose(found, "survey number")

    def _cross_check(self, result: ExtractionResult, transcription: str) -> None:
        """Flag numbers that do not match the digits recognised in the original speech."""
        original = re.sub(r"(?<=\d)[\s\-]+(?=\d)", "", ascii_digits(transcription))
        if not re.search(r"\d{6,}", original):
            return  # numbers were written as words, nothing to compare against
        for item in (result.phone_number, result.pin_code):
            if item.value and item.value not in original:
                item.status = "needs_review"
                item.note = "Differs from the digits in the transcription. Please check."
