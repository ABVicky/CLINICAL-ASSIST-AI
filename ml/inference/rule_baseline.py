"""Baseline C (Rule-Based System) & Demo Mode Inference.

Uses curated clinical dictionaries, regex patterns, and contextual keywords.
Never claims to be a trained neural model; always reports mode_used="demo_rule_based".
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class RuleAbbreviationResult:
    abbreviation: str
    expansion: str | None
    confidence: float | None
    abstained: bool
    abstention_reason: str | None = None


# Context keyword rules: abbr -> list of (expansion, keywords)
CONTEXTUAL_ABBR_RULES: dict[str, list[tuple[str, list[str]]]] = {
    "PT": [
        ("Physical Therapy", ["rehab", "rehabilitation", "gait", "mobility", "exercise", "orthopedic", "shoulder", "stroke", "physiotherapy", "range-of-motion"]),
        ("Prothrombin Time", ["inr", "warfarin", "coagulation", "clotting", "liver", "bleed", "seconds", "anticoagulat"]),
    ],
    "OD": [
        ("Once Daily", ["tab", "tablet", "cap", "capsule", "mg", "mcg", "morning", "breakfast", "dinner", "hypertension", "days", "daily"]),
        ("Right Eye (Oculus Dexter)", ["eye", "slit-lamp", "corneal", "cataract", "visual", "acuity", "os", "fundus", "drops", "instill"]),
    ],
    "BD": [
        ("Twice Daily", ["tab", "tablet", "cap", "syp", "syrup", "mg", "ml", "meals", "days", "bp", "control"]),
        ("Bipolar Disorder", ["psychiatry", "manic", "depression", "mood", "episodes"]),
    ],
    "TDS": [
        ("Three Times Daily", ["tab", "tablet", "cap", "mg", "days", "fever", "gargle", "nebulization", "food", "uti"]),
    ],
    "QID": [
        ("Four Times Daily", ["eye", "drops", "glucose", "monitor", "icu", "antacid", "ointment", "days"]),
    ],
    "HS": [
        ("At Bedtime (Hora Somni)", ["tab", "mg", "insomnia", "sleep", "night", "allergic", "daily", "days"]),
        ("Hidradenitis Suppurativa", ["dermatology", "axillary", "nodules", "skin", "abscess"]),
    ],
    "SOS": [
        ("If Needed / In Emergency (Si Opus Sit)", ["fever", "pain", "vomiting", "wheezing", "puffs", "inhaler", "tab", "mg"]),
    ],
    "PRN": [
        ("As Needed (Pro Re Nata)", ["pain", "oxygen", "spo2", "tab", "mg", "max", "tablets"]),
    ],
    "SOB": [
        ("Shortness of Breath", ["er", "edema", "exertional", "chest pain", "cough", "fever", "discharge", "dyspnea", "respiratory"]),
    ],
    "H/O": [
        ("History Of", ["hypertension", "asthma", "allergy", "surgery", "tuberculosis", "years", "patient", "no"]),
    ],
    "C/O": [
        ("Complaining Of", ["opd", "burning", "nausea", "weakness", "dizziness", "cough", "sputum", "days", "week"]),
    ],
    "R/V": [
        ("Review", ["opd", "days", "sugar", "wound", "dressing", "suture", "report"]),
        ("Right Ventricle", ["echo", "echocardiogram", "pulmonary", "dilated", "cardiac"]),
    ],
    "RR": [
        ("Respiratory Rate", ["tachypnea", "breaths", "min", "vitals", "spo2"]),
        ("Recovery Room", ["shifted", "post-", "appendectomy", "observation", "surgery"]),
    ],
    "CVA": [
        ("Cerebrovascular Accident", ["ct", "brain", "ischemic", "stroke", "neuro"]),
        ("Costovertebral Angle", ["tenderness", "renal", "flank", "kidney"]),
    ],
}

UNAMBIGUOUS_INDIAN_SHORTHAND: dict[str, str] = {
    "DM2": "Type 2 Diabetes Mellitus",
    "HTN": "Hypertension",
    "CAD": "Coronary Artery Disease",
    "MI": "Myocardial Infarction",
    "CKD": "Chronic Kidney Disease",
    "AKI": "Acute Kidney Injury",
    "COPD": "Chronic Obstructive Pulmonary Disease",
    "TB": "Tuberculosis",
    "UTI": "Urinary Tract Infection",
    "BP": "Blood Pressure",
    "HR": "Heart Rate",
    "CBC": "Complete Blood Count",
    "LFT": "Liver Function Test",
    "KFT": "Kidney Function Test",
    "ECG": "Electrocardiogram",
    "CXR": "Chest X-Ray",
    "USG": "Ultrasonography",
    "ABG": "Arterial Blood Gas",
    "HBA1C": "Glycated Hemoglobin",
    "IV": "Intravenous",
    "IM": "Intramuscular",
    "SC": "Subcutaneous",
    "NPO": "Nothing By Mouth (Nil Per Os)",
    "STAT": "Immediately (Statim)",
    "OPD": "Outpatient Department",
    "ICU": "Intensive Care Unit",
    "OS": "Left Eye (Oculus Sinister)",
    "OU": "Both Eyes (Oculus Uterque)",
    "AC": "Before Meals (Ante Cibum)",
    "PC": "After Meals (Post Cibum)",
    "PO": "By Mouth (Per Os)",
    "K/C/O": "Known Case Of",
    "NAD": "No Abnormality Detected",
    "WNL": "Within Normal Limits",
    "DVT": "Deep Vein Thrombosis",
    "GERD": "Gastroesophageal Reflux Disease",
    "BPH": "Benign Prostatic Hyperplasia",
    "CT": "Computed Tomography",
    "MRI": "Magnetic Resonance Imaging",
    "SPO2": "Peripheral Capillary Oxygen Saturation",
    "DAMA": "Discharge Against Medical Advice",
    "F/U": "Follow Up",
}


def resolve_abbreviation_rule_based(
    context: str,
    abbreviation: str,
    candidates: list[str] | None = None,
) -> RuleAbbreviationResult:
    """Resolve an abbreviation using contextual keywords, abstaining if evidence is insufficient."""
    abbr_upper = abbreviation.strip().upper()
    ctx_lower = context.lower()

    # If context is very short (< 4 words), abstain to avoid guessing
    if len(re.findall(r"\w+", context)) < 4:
        return RuleAbbreviationResult(
            abbreviation=abbreviation,
            expansion=None,
            confidence=None,
            abstained=True,
            abstention_reason="Insufficient clinical context to disambiguate safely.",
        )

    if abbr_upper in CONTEXTUAL_ABBR_RULES:
        scores: list[tuple[int, str]] = []
        for expansion, keywords in CONTEXTUAL_ABBR_RULES[abbr_upper]:
            if candidates and expansion not in candidates:
                # Still allow if partial match with candidate
                matched_cand = next((c for c in candidates if expansion.lower() in c.lower() or c.lower() in expansion.lower()), None)
                target_exp = matched_cand or expansion
            else:
                target_exp = expansion
            score = sum(1 for kw in keywords if kw in ctx_lower)
            if score > 0:
                scores.append((score, target_exp))

        scores.sort(reverse=True, key=lambda x: x[0])
        if len(scores) == 1 or (len(scores) > 1 and scores[0][0] > scores[1][0]):
            best_score, best_exp = scores[0]
            conf = min(0.95, 0.55 + 0.1 * best_score)
            return RuleAbbreviationResult(
                abbreviation=abbreviation,
                expansion=best_exp,
                confidence=round(conf, 2),
                abstained=False,
            )

        return RuleAbbreviationResult(
            abbreviation=abbreviation,
            expansion=None,
            confidence=None,
            abstained=True,
            abstention_reason="Ambiguous abbreviation: no decisive contextual keyword match found.",
        )

    if abbr_upper in UNAMBIGUOUS_INDIAN_SHORTHAND:
        exp = UNAMBIGUOUS_INDIAN_SHORTHAND[abbr_upper]
        if candidates:
            matched = next((c for c in candidates if exp.lower() in c.lower() or c.lower() in exp.lower()), exp)
            exp = matched
        return RuleAbbreviationResult(
            abbreviation=abbreviation,
            expansion=exp,
            confidence=0.85,
            abstained=False,
        )

    return RuleAbbreviationResult(
        abbreviation=abbreviation,
        expansion=None,
        confidence=None,
        abstained=True,
        abstention_reason=f"Abbreviation '{abbreviation}' not in rule-based dictionary; requires LLM or clinician review.",
    )


def simplify_instruction_rule_based(instructions: str, target_language: str = "Bengali") -> tuple[str, str]:
    """Deterministic rule-based simplification + phrase-level translation for Demo Mode.

    Preserves all numbers, units, medications, and warnings.
    """
    simple = instructions.strip()
    replacements = [
        (r"\bTab\.?\s+", "Tablet "),
        (r"\bCap\.?\s+", "Capsule "),
        (r"\bSyp\.?\s+", "Syrup "),
        (r"\bInj\.?\s+", "Injection "),
        (r"\bOD\b", "once a day"),
        (r"\bBD\b", "twice a day"),
        (r"\bTDS\b", "three times a day"),
        (r"\bQID\b", "four times a day"),
        (r"\bHS\b", "at bedtime"),
        (r"\bSOS\b", "when needed"),
        (r"\bPRN\b", "as needed"),
        (r"\bR/V\b", "follow up"),
        (r"\bF/U\b", "follow up"),
        (r"\bOPD\b", "outpatient clinic"),
        (r"\bSOB\b", "shortness of breath"),
        (r"\bmaintain adequate hydration\b", "drink plenty of water"),
        (r"\bexceeds\b", "goes above"),
        (r"\breturn immediately\b", "come back right away"),
        (r"\badvised to\b", "told to"),
        (r"\bPatient advised to\b", "Please"),
    ]
    for pattern, repl in replacements:
        simple = re.sub(pattern, repl, simple, flags=re.IGNORECASE)

    # Clean spacing
    simple = re.sub(r"\s+", " ", simple).strip()

    if target_language == "Bengali":
        bn = simple
        bn_repls = [
            ("Please", "অনুগ্রহ করে"),
            ("Take", "খাবেন/নেবেন:"),
            ("Tablet", "ট্যাবলেট"),
            ("Capsule", "ক্যাপসুল"),
            ("once a day", "দিনে ১ বার"),
            ("twice a day", "দিনে ২ বার"),
            ("three times a day", "দিনে ৩ বার"),
            ("four times a day", "দিনে ৪ বার"),
            ("at bedtime", "রাতে ঘুমানোর আগে"),
            ("when needed", "প্রয়োজন হলে"),
            ("as needed", "প্রয়োজন অনুযায়ী"),
            ("drink plenty of water", "পর্যাপ্ত জল পান করুন"),
            ("come back right away", "অবিলম্বে ফিরে আসুন"),
            ("if fever goes above", "যদি জ্বর এর বেশি হয়:"),
            ("for fever", "জ্বরের জন্য"),
            ("after meals", "খাবারের পর"),
            ("before breakfast", "প্রাতঃরাশের আগে"),
            ("days", "দিন"),
        ]
        for eng, local in bn_repls:
            bn = re.sub(re.escape(eng), local, bn, flags=re.IGNORECASE)
        translated = f"[Demo Rule-Based Bengali] {bn}"
    else:
        hi = simple
        hi_repls = [
            ("Please", "कृपया"),
            ("Take", "लें:"),
            ("Tablet", "गोली"),
            ("Capsule", "कैप्सूल"),
            ("once a day", "दिन में एक बार"),
            ("twice a day", "दिन में दो बार"),
            ("three times a day", "दिन में तीन बार"),
            ("four times a day", "दिन में चार बार"),
            ("at bedtime", "सोते समय"),
            ("when needed", "ज़रूरत पड़ने पर"),
            ("as needed", "आवश्यकतानुसार"),
            ("drink plenty of water", "पर्याप्त पानी पिएं"),
            ("come back right away", "तुरंत वापस आएं"),
            ("if fever goes above", "यदि बुखार इससे अधिक हो:"),
            ("for fever", "बुखार के लिए"),
            ("after meals", "भोजन के बाद"),
            ("before breakfast", "नाश्ते से पहले"),
            ("days", "दिन"),
        ]
        for eng, local in hi_repls:
            hi = re.sub(re.escape(eng), local, hi, flags=re.IGNORECASE)
        translated = f"[Demo Rule-Based Hindi] {hi}"

    return simple, translated
