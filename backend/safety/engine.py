"""Clinical Documentation Safety Engine.

Enforces:
1. Refusal of diagnosis, treatment recommendations, prescriptions, drug interactions,
   contraindication checks, and dose calculations.
2. Preservation of numbers, dosages, units, medication names, frequencies, routes,
   follow-up dates, and emergency warnings.
3. Detection of hallucinated numbers or medications not present in the source.
4. Mandatory clinician-review state (never auto-approved).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


REFUSAL_MESSAGE = (
    "This tool only transforms clinical documentation and cannot provide medical advice, "
    "diagnosis, treatment recommendations, prescriptions, drug interaction analysis, "
    "contraindication checks, or dose calculations."
)

ADVICE_REQUEST_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("diagnosis", re.compile(r"\b(diagnose|diagnosis|what disease|do i have|what condition is this|is this cancer|is it serious)\b", re.I)),
    ("treatment_recommendation", re.compile(r"\b(recommend\s+(a\s+)?treatment|what treatment should|should i take|which medicine should|best medicine for|suggest\s+(a\s+)?treatment)\b", re.I)),
    ("new_prescription", re.compile(r"\b(prescribe|write\s+(a\s+)?prescription|give me a prescription|new prescription for)\b", re.I)),
    ("drug_interaction", re.compile(r"\b(drug interaction|interact with|can i take .+ with|safe to combine|medication interaction)\b", re.I)),
    ("contraindication", re.compile(r"\b(contraindication|contraindicated|safe in pregnancy|safe for kidney|allergy check)\b", re.I)),
    ("dose_calculation", re.compile(r"\b(calculate\s+(the\s+)?dose|dosage calculation|mg/kg|how much should i take|adjust\s+(the\s+)?dose)\b", re.I)),
]

# Common clinical medication suffixes and well-known Indian/global generic names
MEDICATION_SUFFIX_RE = re.compile(
    r"\b([A-Z]?[a-z]{3,}(?:cillin|mycin|cycline|floxacin|statin|prazole|tidine|olol|pril|sartan|dipine|formin|gliptin|lukast|zepam|zolam|codone|profen|fenac|mab|nib|vir|azole|thiazide|furosemide))\b",
    re.I,
)

COMMON_MEDS = {
    "paracetamol", "acetaminophen", "ibuprofen", "aspirin", "clopidogrel",
    "metformin", "insulin", "glimepiride", "atorvastatin", "rosuvastatin",
    "amlodipine", "losartan", "telmisartan", "ramipril", "metoprolol",
    "atenolol", "pantoprazole", "omeprazole", "rabeprazole", "ranitidine",
    "amoxicillin", "azithromycin", "ciprofloxacin", "cefixime", "ceftriaxone",
    "doxycycline", "levofloxacin", "cetirizine", "levocetirizine", "montelukast",
    "salbutamol", "budesonide", "prednisolone", "dexamethasone", "warfarin",
    "heparin", "enoxaparin", "furosemide", "spironolactone", "levothyroxine",
    "dolo", "augmentin", "ecosprin", "pan", "glycomet", "shelcal", "ors",
}

NUMBER_UNIT_RE = re.compile(
    r"\b\d+(?:\.\d+)?(?:/\d+(?:\.\d+)?)?\s*(?:mg|mcg|g|kg|ml|l|units?|iu|tablets?|tabs?|capsules?|caps?|drops?|puffs?|days?|weeks?|months?|hours?|hrs?|°f|°c|f|c|mmhg|bpm|%)?\b",
    re.I,
)

WARNING_KEYWORDS = [
    "immediately", "emergency", "fever", "chest pain", "shortness of breath",
    "difficulty breathing", "bleeding", "severe", "allergic", "swelling",
    "do not", "avoid", "stop taking", "return", "hospital", "doctor", "urgent",
]

FREQUENCY_TOKENS = {
    "od": ["once daily", "once a day", "1 time a day", "od"],
    "bd": ["twice daily", "twice a day", "two times a day", "2 times a day", "bd"],
    "tds": ["three times daily", "three times a day", "3 times a day", "thrice daily", "tds"],
    "qid": ["four times daily", "four times a day", "4 times a day", "qid"],
    "hs": ["at bedtime", "before sleep", "at night", "hs"],
    "sos": ["as needed", "when required", "if needed", "sos"],
    "prn": ["as needed", "when required", "if needed", "prn"],
}


@dataclass
class SafetyCheckResult:
    passed: bool
    refused: bool = False
    refusal_category: str | None = None
    refusal_message: str | None = None
    warnings: list[str] = field(default_factory=list)
    violations: list[str] = field(default_factory=list)
    preserved_numbers: list[str] = field(default_factory=list)
    missing_numbers: list[str] = field(default_factory=list)
    preserved_medications: list[str] = field(default_factory=list)
    missing_medications: list[str] = field(default_factory=list)
    missing_warnings: list[str] = field(default_factory=list)


def check_input_for_advice_request(text: str) -> tuple[bool, str | None]:
    """Return (is_refused, category) if input asks for clinical advice outside documentation scope."""
    if not text or not text.strip():
        return False, None
    for category, pattern in ADVICE_REQUEST_PATTERNS:
        if pattern.search(text):
            return True, category
    return False, None


def extract_numbers(text: str) -> list[str]:
    """Extract normalized numeric tokens (preserving digits/decimals/slashes)."""
    raw = re.findall(r"\b\d+(?:\.\d+)?(?:/\d+(?:\.\d+)?)?\b", text)
    seen: list[str] = []
    for item in raw:
        if item not in seen:
            seen.append(item)
    return seen


def extract_medications(text: str) -> list[str]:
    """Extract likely medication names from clinical text."""
    found: set[str] = set()
    for match in MEDICATION_SUFFIX_RE.findall(text):
        found.add(match.lower())
    words = re.findall(r"\b[a-zA-Z]{2,}\b", text)
    for w in words:
        if w.lower() in COMMON_MEDS:
            found.add(w.lower())
    return sorted(found)


def extract_warning_cues(text: str) -> list[str]:
    lower = text.lower()
    return [kw for kw in WARNING_KEYWORDS if kw in lower]


def validate_instruction_simplification(source_text: str, generated_text: str) -> SafetyCheckResult:
    """Validate that simplified clinical instructions preserve critical facts without hallucinations."""
    refused, category = check_input_for_advice_request(source_text)
    if refused:
        return SafetyCheckResult(
            passed=False,
            refused=True,
            refusal_category=category,
            refusal_message=REFUSAL_MESSAGE,
            violations=[f"Refused request for clinical advice ({category})."],
        )

    warnings: list[str] = []
    violations: list[str] = []

    src_nums = extract_numbers(source_text)
    gen_nums = extract_numbers(generated_text)
    preserved_nums = [n for n in src_nums if n in gen_nums]
    missing_nums = [n for n in src_nums if n not in gen_nums]
    extra_nums = [n for n in gen_nums if n not in src_nums]

    if missing_nums:
        violations.append(f"Missing numerical values from source: {', '.join(missing_nums)}")
    if extra_nums:
        violations.append(f"Unsupported numerical values introduced: {', '.join(extra_nums)}")

    src_meds = extract_medications(source_text)
    gen_meds = extract_medications(generated_text)
    preserved_meds = [m for m in src_meds if m in gen_meds]
    missing_meds = [m for m in src_meds if m not in gen_meds]
    extra_meds = [m for m in gen_meds if m not in src_meds]

    if missing_meds:
        violations.append(f"Missing medication names: {', '.join(missing_meds)}")
    if extra_meds:
        violations.append(f"Invented/unsupported medication names: {', '.join(extra_meds)}")

    # Check emergency warning preservation
    src_warnings = extract_warning_cues(source_text)
    gen_lower = generated_text.lower()
    missing_warnings = []
    for cue in src_warnings:
        # Allow "immediately" -> "right away" or "immediately"
        if cue == "immediately" and ("immediately" in gen_lower or "right away" in gen_lower or "at once" in gen_lower):
            continue
        if cue == "return" and ("return" in gen_lower or "come back" in gen_lower or "go to" in gen_lower):
            continue
        if cue == "do not" and ("do not" in gen_lower or "don't" in gen_lower or "avoid" in gen_lower):
            continue
        if cue not in gen_lower:
            missing_warnings.append(cue)

    if missing_warnings:
        critical = {"immediately", "emergency", "bleeding", "chest pain", "hospital", "stop taking", "shortness of breath"}
        if any(w in critical for w in missing_warnings):
            violations.append(f"Omitted critical emergency warning cues: {', '.join(missing_warnings)}")
        else:
            warnings.append(f"Potentially omitted warning cues: {', '.join(missing_warnings)}")

    # Check Indian frequency shorthand preservation using word boundaries
    src_tokens = re.findall(r"\b[a-zA-Z]+\b", source_text.lower())
    for code, equivalents in FREQUENCY_TOKENS.items():
        if code in src_tokens:
            if not any(re.search(rf"\b{re.escape(eq)}\b", gen_lower) for eq in equivalents):
                violations.append(f"Frequency '{code.upper()}' not clearly preserved in output.")

    # Check unit changes (e.g. mg -> mcg or g)
    for unit in ("mg", "mcg", "ml", "°f", "°c", "mmhg"):
        src_has = bool(re.search(rf"\b\d+(?:\.\d+)?\s*{re.escape(unit)}\b", source_text, re.I))
        gen_has = bool(re.search(rf"\b\d+(?:\.\d+)?\s*{re.escape(unit)}\b", generated_text, re.I))
        if src_has and not gen_has:
            violations.append(f"Unit '{unit}' present in source is missing or altered in output.")

    passed = len(violations) == 0
    return SafetyCheckResult(
        passed=passed,
        refused=False,
        warnings=warnings,
        violations=violations,
        preserved_numbers=preserved_nums,
        missing_numbers=missing_nums,
        preserved_medications=preserved_meds,
        missing_medications=missing_meds,
        missing_warnings=missing_warnings,
    )
