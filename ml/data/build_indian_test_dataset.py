"""Build the 100-item Indian Clinical Shorthand Test Dataset (synthetic, manually curated).

Covers: OD, BD, TDS, QID, HS, SOS, PRN, SOB, H/O, C/O, R/V, DM2, BP, HR, PT,
and other common Indian OPD/ward abbreviations with contextual disambiguation.
"""

from __future__ import annotations

import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_PATH = PROJECT_ROOT / "datasets" / "custom_indian_test" / "indian_clinical_abbreviations_100.json"

# Base templates with rich clinical context; expanded to exactly 100 distinct items.
CURATED_ITEMS: list[dict[str, object]] = [
    # PT (Physical Therapy vs Prothrombin Time)
    {"id": "IND-001", "category": "rehabilitation_vs_lab", "abbreviation": "PT", "context": "The patient was referred to PT for post-stroke gait rehabilitation and mobility exercises.", "candidates": ["Physical Therapy", "Prothrombin Time"], "expected": "Physical Therapy"},
    {"id": "IND-002", "category": "rehabilitation_vs_lab", "abbreviation": "PT", "context": "Check baseline PT and INR before starting warfarin anticoagulation.", "candidates": ["Physical Therapy", "Prothrombin Time"], "expected": "Prothrombin Time"},
    {"id": "IND-003", "category": "rehabilitation_vs_lab", "abbreviation": "PT", "context": "Orthopedic surgeon advised daily PT for frozen shoulder range-of-motion recovery.", "candidates": ["Physical Therapy", "Prothrombin Time"], "expected": "Physical Therapy"},
    {"id": "IND-004", "category": "rehabilitation_vs_lab", "abbreviation": "PT", "context": "Liver function panel showed elevated PT of 18 seconds with prolonged coagulation.", "candidates": ["Physical Therapy", "Prothrombin Time"], "expected": "Prothrombin Time"},

    # OD (Once Daily vs Right Eye / Oculus Dexter)
    {"id": "IND-005", "category": "frequency_vs_ophthalmology", "abbreviation": "OD", "context": "Tab Amlodipine 5 mg OD in the morning for hypertension.", "candidates": ["Once Daily", "Right Eye (Oculus Dexter)"], "expected": "Once Daily"},
    {"id": "IND-006", "category": "frequency_vs_ophthalmology", "abbreviation": "OD", "context": "Slit-lamp exam revealed corneal abrasion in OD; OS was normal.", "candidates": ["Once Daily", "Right Eye (Oculus Dexter)"], "expected": "Right Eye (Oculus Dexter)"},
    {"id": "IND-007", "category": "frequency_vs_ophthalmology", "abbreviation": "OD", "context": "Tab Pantoprazole 40 mg OD before breakfast for 14 days.", "candidates": ["Once Daily", "Right Eye (Oculus Dexter)"], "expected": "Once Daily"},
    {"id": "IND-008", "category": "frequency_vs_ophthalmology", "abbreviation": "OD", "context": "Instill Moxifloxacin eye drops in OD 4 times a day after cataract surgery.", "candidates": ["Once Daily", "Right Eye (Oculus Dexter)"], "expected": "Right Eye (Oculus Dexter)"},
    {"id": "IND-009", "category": "frequency_vs_ophthalmology", "abbreviation": "OD", "context": "Tab Atorvastatin 20 mg OD after dinner.", "candidates": ["Once Daily", "Right Eye (Oculus Dexter)"], "expected": "Once Daily"},
    {"id": "IND-010", "category": "frequency_vs_ophthalmology", "abbreviation": "OD", "context": "Visual acuity 6/12 in OD and 6/6 in OS.", "candidates": ["Once Daily", "Right Eye (Oculus Dexter)"], "expected": "Right Eye (Oculus Dexter)"},

    # BD (Twice Daily vs Bipolar Disorder)
    {"id": "IND-011", "category": "dosing_frequency", "abbreviation": "BD", "context": "Tab Metformin 500 mg BD after meals for glycemic control.", "candidates": ["Twice Daily", "Bipolar Disorder"], "expected": "Twice Daily"},
    {"id": "IND-012", "category": "dosing_frequency", "abbreviation": "BD", "context": "Cap Amoxicillin 500 mg BD for 5 days for acute tonsillitis.", "candidates": ["Twice Daily", "Bipolar Disorder"], "expected": "Twice Daily"},
    {"id": "IND-013", "category": "dosing_frequency", "abbreviation": "BD", "context": "Psychiatry consultation for manic episodes and suspected BD.", "candidates": ["Twice Daily", "Bipolar Disorder"], "expected": "Bipolar Disorder"},
    {"id": "IND-014", "category": "dosing_frequency", "abbreviation": "BD", "context": "Syp Azithromycin 200 mg/5 ml, give 5 ml BD.", "candidates": ["Twice Daily", "Bipolar Disorder"], "expected": "Twice Daily"},
    {"id": "IND-015", "category": "dosing_frequency", "abbreviation": "BD", "context": "Tab Losartan 25 mg BD with blood pressure monitoring.", "candidates": ["Twice Daily", "Bipolar Disorder"], "expected": "Twice Daily"},

    # TDS (Three Times Daily)
    {"id": "IND-016", "category": "dosing_frequency", "abbreviation": "TDS", "context": "Tab Paracetamol 500 mg TDS for 3 days if fever persists.", "candidates": ["Three Times Daily", "Total Dissolved Solids"], "expected": "Three Times Daily"},
    {"id": "IND-017", "category": "dosing_frequency", "abbreviation": "TDS", "context": "Tab Cefixime 200 mg TDS? No, prescribed TDS for 5 days in UTI.", "candidates": ["Three Times Daily", "Total Dissolved Solids"], "expected": "Three Times Daily"},
    {"id": "IND-018", "category": "dosing_frequency", "abbreviation": "TDS", "context": "Gargle with warm saline TDS for sore throat relief.", "candidates": ["Three Times Daily", "Total Dissolved Solids"], "expected": "Three Times Daily"},
    {"id": "IND-019", "category": "dosing_frequency", "abbreviation": "TDS", "context": "Tab Metronidazole 400 mg TDS after food for 7 days.", "candidates": ["Three Times Daily", "Total Dissolved Solids"], "expected": "Three Times Daily"},
    {"id": "IND-020", "category": "dosing_frequency", "abbreviation": "TDS", "context": "Nebulization with Duolin TDS in ward.", "candidates": ["Three Times Daily", "Total Dissolved Solids"], "expected": "Three Times Daily"},

    # QID (Four Times Daily)
    {"id": "IND-021", "category": "dosing_frequency", "abbreviation": "QID", "context": "Instill Ciprofloxacin eye drops QID in affected eye.", "candidates": ["Four Times Daily", "Once Daily"], "expected": "Four Times Daily"},
    {"id": "IND-022", "category": "dosing_frequency", "abbreviation": "QID", "context": "Monitor blood glucose QID (pre-meals and bedtime) in ICU.", "candidates": ["Four Times Daily", "Once Daily"], "expected": "Four Times Daily"},
    {"id": "IND-023", "category": "dosing_frequency", "abbreviation": "QID", "context": "Tab Antacid 2 tsp QID for severe gastritis.", "candidates": ["Four Times Daily", "Once Daily"], "expected": "Four Times Daily"},
    {"id": "IND-024", "category": "dosing_frequency", "abbreviation": "QID", "context": "Apply topical steroid ointment QID for 5 days.", "candidates": ["Four Times Daily", "Once Daily"], "expected": "Four Times Daily"},

    # HS (At Bedtime vs Hidradenitis Suppurativa)
    {"id": "IND-025", "category": "dosing_frequency", "abbreviation": "HS", "context": "Tab Cetirizine 10 mg HS for allergic rhinitis.", "candidates": ["At Bedtime (Hora Somni)", "Hidradenitis Suppurativa"], "expected": "At Bedtime (Hora Somni)"},
    {"id": "IND-026", "category": "dosing_frequency", "abbreviation": "HS", "context": "Tab Rosuvastatin 10 mg HS daily.", "candidates": ["At Bedtime (Hora Somni)", "Hidradenitis Suppurativa"], "expected": "At Bedtime (Hora Somni)"},
    {"id": "IND-027", "category": "dosing_frequency", "abbreviation": "HS", "context": "Dermatology clinic noted recurrent axillary nodules consistent with HS.", "candidates": ["At Bedtime (Hora Somni)", "Hidradenitis Suppurativa"], "expected": "Hidradenitis Suppurativa"},
    {"id": "IND-028", "category": "dosing_frequency", "abbreviation": "HS", "context": "Tab Alprazolam 0.25 mg HS for 5 days for insomnia.", "candidates": ["At Bedtime (Hora Somni)", "Hidradenitis Suppurativa"], "expected": "At Bedtime (Hora Somni)"},

    # SOS / PRN (As Needed)
    {"id": "IND-029", "category": "dosing_frequency", "abbreviation": "SOS", "context": "Tab Paracetamol 650 mg SOS for fever above 100°F.", "candidates": ["If Needed / In Emergency (Si Opus Sit)", "Save Our Ship"], "expected": "If Needed / In Emergency (Si Opus Sit)"},
    {"id": "IND-030", "category": "dosing_frequency", "abbreviation": "SOS", "context": "Tab Ondansetron 4 mg SOS for vomiting.", "candidates": ["If Needed / In Emergency (Si Opus Sit)", "Save Our Ship"], "expected": "If Needed / In Emergency (Si Opus Sit)"},
    {"id": "IND-031", "category": "dosing_frequency", "abbreviation": "SOS", "context": "Salbutamol inhaler 2 puffs SOS for acute wheezing.", "candidates": ["If Needed / In Emergency (Si Opus Sit)", "Save Our Ship"], "expected": "If Needed / In Emergency (Si Opus Sit)"},
    {"id": "IND-032", "category": "dosing_frequency", "abbreviation": "PRN", "context": "Tab Ibuprofen 400 mg PRN for knee pain, max 3 tablets/day.", "candidates": ["As Needed (Pro Re Nata)", "Per Rectum"], "expected": "As Needed (Pro Re Nata)"},
    {"id": "IND-033", "category": "dosing_frequency", "abbreviation": "PRN", "context": "Oxygen by nasal cannula PRN to maintain SpO2 > 94%.", "candidates": ["As Needed (Pro Re Nata)", "Per Rectum"], "expected": "As Needed (Pro Re Nata)"},

    # SOB (Shortness of Breath)
    {"id": "IND-034", "category": "symptoms", "abbreviation": "SOB", "context": "65-year-old male presented to ER with acute SOB and bilateral pedal edema.", "candidates": ["Shortness of Breath", "Swelling of Body"], "expected": "Shortness of Breath"},
    {"id": "IND-035", "category": "symptoms", "abbreviation": "SOB", "context": "Patient reports progressive exertional SOB over 2 weeks.", "candidates": ["Shortness of Breath", "Swelling of Body"], "expected": "Shortness of Breath"},
    {"id": "IND-036", "category": "symptoms", "abbreviation": "SOB", "context": "Return immediately if you develop chest pain, dizziness, or SOB.", "candidates": ["Shortness of Breath", "Swelling of Body"], "expected": "Shortness of Breath"},
    {"id": "IND-037", "category": "symptoms", "abbreviation": "SOB", "context": "No fever, cough, or SOB at rest on discharge.", "candidates": ["Shortness of Breath", "Swelling of Body"], "expected": "Shortness of Breath"},

    # H/O (History Of), C/O (Complaining Of), R/V (Review)
    {"id": "IND-038", "category": "clinical_documentation", "abbreviation": "H/O", "context": "Patient has H/O hypertension and bronchial asthma for 10 years.", "candidates": ["History Of", "House Officer"], "expected": "History Of"},
    {"id": "IND-039", "category": "clinical_documentation", "abbreviation": "H/O", "context": "No H/O drug allergy or previous surgery.", "candidates": ["History Of", "House Officer"], "expected": "History Of"},
    {"id": "IND-040", "category": "clinical_documentation", "abbreviation": "H/O", "context": "Positive H/O tuberculosis treated in 2019.", "candidates": ["History Of", "House Officer"], "expected": "History Of"},
    {"id": "IND-041", "category": "clinical_documentation", "abbreviation": "C/O", "context": "42F came to OPD C/O epigastric burning and nausea for 4 days.", "candidates": ["Complaining Of", "Care Of"], "expected": "Complaining Of"},
    {"id": "IND-042", "category": "clinical_documentation", "abbreviation": "C/O", "context": "Patient C/O generalized weakness and dizziness since morning.", "candidates": ["Complaining Of", "Care Of"], "expected": "Complaining Of"},
    {"id": "IND-043", "category": "clinical_documentation", "abbreviation": "C/O", "context": "C/O productive cough with yellowish sputum for 1 week.", "candidates": ["Complaining Of", "Care Of"], "expected": "Complaining Of"},
    {"id": "IND-044", "category": "clinical_documentation", "abbreviation": "R/V", "context": "R/V in medicine OPD after 7 days with fasting blood sugar report.", "candidates": ["Review", "Right Ventricle"], "expected": "Review"},
    {"id": "IND-045", "category": "clinical_documentation", "abbreviation": "R/V", "context": "Surgical wound dressing changed; R/V after 3 days for suture removal.", "candidates": ["Review", "Right Ventricle"], "expected": "Review"},
    {"id": "IND-046", "category": "clinical_documentation", "abbreviation": "R/V", "context": "Echo showed dilated R/V with pulmonary hypertension.", "candidates": ["Review", "Right Ventricle"], "expected": "Right Ventricle"},

    # DM2, HTN, CAD, MI, CKD, AKI, COPD, TB, UTI
    {"id": "IND-047", "category": "conditions", "abbreviation": "DM2", "context": "Known case of DM2 on oral hypoglycemic agents for 8 years.", "candidates": ["Type 2 Diabetes Mellitus", "Diabetes Insipidus"], "expected": "Type 2 Diabetes Mellitus"},
    {"id": "IND-048", "category": "conditions", "abbreviation": "DM2", "context": "Screen for diabetic nephropathy in newly diagnosed DM2.", "candidates": ["Type 2 Diabetes Mellitus", "Diabetes Insipidus"], "expected": "Type 2 Diabetes Mellitus"},
    {"id": "IND-049", "category": "conditions", "abbreviation": "HTN", "context": "Patient diagnosed with essential HTN, started on Telmisartan 40 mg OD.", "candidates": ["Hypertension", "Hypotension"], "expected": "Hypertension"},
    {"id": "IND-050", "category": "conditions", "abbreviation": "HTN", "context": "Family H/O premature CAD and HTN.", "candidates": ["Hypertension", "Hypotension"], "expected": "Hypertension"},
    {"id": "IND-051", "category": "conditions", "abbreviation": "CAD", "context": "Coronary angiogram confirmed triple-vessel CAD.", "candidates": ["Coronary Artery Disease", "Computer-Aided Design"], "expected": "Coronary Artery Disease"},
    {"id": "IND-052", "category": "conditions", "abbreviation": "MI", "context": "Admitted to CCU with acute anterior wall MI, troponin I elevated.", "candidates": ["Myocardial Infarction", "Mitral Insufficiency"], "expected": "Myocardial Infarction"},
    {"id": "IND-053", "category": "conditions", "abbreviation": "CKD", "context": "Avoid nephrotoxic NSAIDs in stage 3 CKD.", "candidates": ["Chronic Kidney Disease", "Creatine Kinase"], "expected": "Chronic Kidney Disease"},
    {"id": "IND-054", "category": "conditions", "abbreviation": "AKI", "context": "Serum creatinine rose to 2.8 mg/dL, suggestive of prerenal AKI.", "candidates": ["Acute Kidney Injury", "Acute Knee Injury"], "expected": "Acute Kidney Injury"},
    {"id": "IND-055", "category": "conditions", "abbreviation": "COPD", "context": "Long-term smoker with acute exacerbation of COPD.", "candidates": ["Chronic Obstructive Pulmonary Disease", "Community Outpatient Department"], "expected": "Chronic Obstructive Pulmonary Disease"},
    {"id": "IND-056", "category": "conditions", "abbreviation": "TB", "context": "Sputum AFB positive; started on DOTS regimen for pulmonary TB.", "candidates": ["Tuberculosis", "Total Bilirubin"], "expected": "Tuberculosis"},
    {"id": "IND-057", "category": "conditions", "abbreviation": "UTI", "context": "Urine routine showed plenty of pus cells, diagnosed as uncomplicated UTI.", "candidates": ["Urinary Tract Infection", "Upper Thoracic Injury"], "expected": "Urinary Tract Infection"},

    # Vitals: BP, HR, RR, SpO2, Temp
    {"id": "IND-058", "category": "vitals", "abbreviation": "BP", "context": "On examination, BP 130/80 mmHg in right arm sitting position.", "candidates": ["Blood Pressure", "Bronchopulmonary"], "expected": "Blood Pressure"},
    {"id": "IND-059", "category": "vitals", "abbreviation": "BP", "context": "Check BP daily at home and maintain a log for next OPD visit.", "candidates": ["Blood Pressure", "Bronchopulmonary"], "expected": "Blood Pressure"},
    {"id": "IND-060", "category": "vitals", "abbreviation": "HR", "context": "Vitals stable: HR 78 bpm regular, BP 120/76 mmHg.", "candidates": ["Heart Rate", "Hour"], "expected": "Heart Rate"},
    {"id": "IND-061", "category": "vitals", "abbreviation": "HR", "context": "Monitor fetal HR during labor.", "candidates": ["Heart Rate", "Hour"], "expected": "Heart Rate"},
    {"id": "IND-062", "category": "vitals", "abbreviation": "RR", "context": "Tachypnea noted with RR 28 breaths/min.", "candidates": ["Respiratory Rate", "Recovery Room"], "expected": "Respiratory Rate"},
    {"id": "IND-063", "category": "vitals", "abbreviation": "RR", "context": "Patient shifted to RR post-appendectomy for 2 hours observation.", "candidates": ["Respiratory Rate", "Recovery Room"], "expected": "Recovery Room"},

    # Labs & Diagnostics: CBC, LFT, KFT, ECG, CXR, USG, ABG, HbA1c
    {"id": "IND-064", "category": "diagnostics", "abbreviation": "CBC", "context": "Order CBC with peripheral smear to rule out dengue thrombocytopenia.", "candidates": ["Complete Blood Count", "Continuous Bladder Control"], "expected": "Complete Blood Count"},
    {"id": "IND-065", "category": "diagnostics", "abbreviation": "LFT", "context": "Monitor LFT every 2 weeks while on anti-tubercular therapy.", "candidates": ["Liver Function Test", "Lung Function Test"], "expected": "Liver Function Test"},
    {"id": "IND-066", "category": "diagnostics", "abbreviation": "KFT", "context": "Check serum electrolytes and KFT before contrast CT.", "candidates": ["Kidney Function Test", "Knee Flexion Test"], "expected": "Kidney Function Test"},
    {"id": "IND-067", "category": "diagnostics", "abbreviation": "ECG", "context": "12-lead ECG showed ST-segment elevation in leads V1-V4.", "candidates": ["Electrocardiogram", "Echocardiogram"], "expected": "Electrocardiogram"},
    {"id": "IND-068", "category": "diagnostics", "abbreviation": "CXR", "context": "CXR PA view revealed right lower zone consolidation.", "candidates": ["Chest X-Ray", "Cervical X-Ray"], "expected": "Chest X-Ray"},
    {"id": "IND-069", "category": "diagnostics", "abbreviation": "USG", "context": "USG whole abdomen showed grade 2 fatty liver and cholelithiasis.", "candidates": ["Ultrasonography", "Urine Specific Gravity"], "expected": "Ultrasonography"},
    {"id": "IND-070", "category": "diagnostics", "abbreviation": "ABG", "context": "ABG analysis showed respiratory acidosis with pH 7.26.", "candidates": ["Arterial Blood Gas", "Antibiotic Guideline"], "expected": "Arterial Blood Gas"},
    {"id": "IND-071", "category": "diagnostics", "abbreviation": "HbA1c", "context": "HbA1c is 8.4%, indicating suboptimal 3-month glycemic control.", "candidates": ["Glycated Hemoglobin", "Hemoglobin A1"], "expected": "Glycated Hemoglobin"},

    # Routes & Orders: IV, IM, SC, PO, NPO, STAT, OPD, ICU, ER
    {"id": "IND-072", "category": "routes_and_orders", "abbreviation": "IV", "context": "Administer Ceftriaxone 1 g IV every 12 hours after test dose.", "candidates": ["Intravenous", "Interventricular"], "expected": "Intravenous"},
    {"id": "IND-073", "category": "routes_and_orders", "abbreviation": "IM", "context": "Give Tetanus Toxoid 0.5 ml IM in deltoid muscle.", "candidates": ["Intramuscular", "Intramedullary"], "expected": "Intramuscular"},
    {"id": "IND-074", "category": "routes_and_orders", "abbreviation": "SC", "context": "Inj Enoxaparin 40 mg SC once daily for DVT prophylaxis.", "candidates": ["Subcutaneous", "Subclavian"], "expected": "Subcutaneous"},
    {"id": "IND-075", "category": "routes_and_orders", "abbreviation": "NPO", "context": "Keep patient NPO from midnight for morning laparoscopic cholecystectomy.", "candidates": ["Nothing By Mouth (Nil Per Os)", "New Patient Order"], "expected": "Nothing By Mouth (Nil Per Os)"},
    {"id": "IND-076", "category": "routes_and_orders", "abbreviation": "STAT", "context": "Send serum troponin and 12-lead ECG STAT.", "candidates": ["Immediately (Statim)", "Statistics"], "expected": "Immediately (Statim)"},
    {"id": "IND-077", "category": "routes_and_orders", "abbreviation": "OPD", "context": "Follow up in Medicine OPD on Monday at 9 AM.", "candidates": ["Outpatient Department", "Obsessive Personality Disorder"], "expected": "Outpatient Department"},
    {"id": "IND-078", "category": "routes_and_orders", "abbreviation": "ICU", "context": "Patient shifted to ICU for mechanical ventilation and hemodynamic monitoring.", "candidates": ["Intensive Care Unit", "Intermediate Care Unit"], "expected": "Intensive Care Unit"},

    # Additional Indian clinical disambiguation cases (79-96)
    {"id": "IND-079", "category": "frequency_vs_ophthalmology", "abbreviation": "OS", "context": "Fundus examination of OS showed mild non-proliferative diabetic retinopathy.", "candidates": ["Left Eye (Oculus Sinister)", "Overall Survival"], "expected": "Left Eye (Oculus Sinister)"},
    {"id": "IND-080", "category": "frequency_vs_ophthalmology", "abbreviation": "OU", "context": "Lubricating eye drops 1 drop OU four times daily.", "candidates": ["Both Eyes (Oculus Uterque)", "Outpatient Unit"], "expected": "Both Eyes (Oculus Uterque)"},
    {"id": "IND-081", "category": "dosing_frequency", "abbreviation": "AC", "context": "Tab Glimepiride 1 mg OD AC (30 minutes before breakfast).", "candidates": ["Before Meals (Ante Cibum)", "Acromioclavicular"], "expected": "Before Meals (Ante Cibum)"},
    {"id": "IND-082", "category": "dosing_frequency", "abbreviation": "PC", "context": "Tab Ibuprofen 400 mg TDS PC to reduce gastric irritation.", "candidates": ["After Meals (Post Cibum)", "Posterior Cruciate"], "expected": "After Meals (Post Cibum)"},
    {"id": "IND-083", "category": "routes_and_orders", "abbreviation": "PO", "context": "Switch from IV antibiotics to PO Cefuroxime 500 mg BD.", "candidates": ["By Mouth (Per Os)", "Post-Operative"], "expected": "By Mouth (Per Os)"},
    {"id": "IND-084", "category": "clinical_documentation", "abbreviation": "K/C/O", "context": "58M K/C/O DM2 and HTN admitted with chest discomfort.", "candidates": ["Known Case Of", "Keep Clear Of"], "expected": "Known Case Of"},
    {"id": "IND-085", "category": "clinical_documentation", "abbreviation": "NAD", "context": "Cardiovascular and respiratory system examination: NAD.", "candidates": ["No Abnormality Detected", "Nicotinamide Adenine Dinucleotide"], "expected": "No Abnormality Detected"},
    {"id": "IND-086", "category": "clinical_documentation", "abbreviation": "WNL", "context": "All baseline blood investigations are WNL.", "candidates": ["Within Normal Limits", "West Nile"], "expected": "Within Normal Limits"},
    {"id": "IND-087", "category": "conditions", "abbreviation": "CVA", "context": "CT brain ordered to rule out acute ischemic CVA.", "candidates": ["Cerebrovascular Accident", "Costovertebral Angle"], "expected": "Cerebrovascular Accident"},
    {"id": "IND-088", "category": "conditions", "abbreviation": "CVA", "context": "Right-sided CVA tenderness positive on renal examination.", "candidates": ["Cerebrovascular Accident", "Costovertebral Angle"], "expected": "Costovertebral Angle"},
    {"id": "IND-089", "category": "conditions", "abbreviation": "DVT", "context": "Venous Doppler of left lower limb confirmed acute DVT.", "candidates": ["Deep Vein Thrombosis", "Diverticulitis"], "expected": "Deep Vein Thrombosis"},
    {"id": "IND-090", "category": "conditions", "abbreviation": "GERD", "context": "Lifestyle modification and PPI advised for chronic GERD.", "candidates": ["Gastroesophageal Reflux Disease", "General Emergency Department"], "expected": "Gastroesophageal Reflux Disease"},
    {"id": "IND-091", "category": "conditions", "abbreviation": "BPH", "context": "Elderly male with nocturia and poor urinary stream due to BPH.", "candidates": ["Benign Prostatic Hyperplasia", "Bilateral Pulmonary Hemorrhage"], "expected": "Benign Prostatic Hyperplasia"},
    {"id": "IND-092", "category": "diagnostics", "abbreviation": "CT", "context": "Non-contrast CT head performed in ER to exclude intracranial bleed.", "candidates": ["Computed Tomography", "Clotting Time"], "expected": "Computed Tomography"},
    {"id": "IND-093", "category": "diagnostics", "abbreviation": "MRI", "context": "MRI lumbar spine revealed L4-L5 disc herniation.", "candidates": ["Magnetic Resonance Imaging", "Mean Respiratory Index"], "expected": "Magnetic Resonance Imaging"},
    {"id": "IND-094", "category": "vitals", "abbreviation": "SpO2", "context": "Maintain SpO2 above 94% on room air.", "candidates": ["Peripheral Capillary Oxygen Saturation", "Specific Oxygen 2"], "expected": "Peripheral Capillary Oxygen Saturation"},
    {"id": "IND-095", "category": "routes_and_orders", "abbreviation": "DAMA", "context": "Patient attendants opted for DAMA despite explanation of risks.", "candidates": ["Discharge Against Medical Advice", "Direct Arterial Monitoring"], "expected": "Discharge Against Medical Advice"},
    {"id": "IND-096", "category": "clinical_documentation", "abbreviation": "F/U", "context": "F/U in cardiology clinic after 2 weeks with lipid profile.", "candidates": ["Follow Up", "Fluorouracil"], "expected": "Follow Up"},

    # 97-100: Insufficient context / abstention test cases
    {"id": "IND-097", "category": "ambiguous_insufficient_context", "abbreviation": "PT", "context": "Patient needs PT.", "candidates": ["Physical Therapy", "Prothrombin Time"], "expected": "AMBIGUOUS"},
    {"id": "IND-098", "category": "ambiguous_insufficient_context", "abbreviation": "OD", "context": "Note says OD.", "candidates": ["Once Daily", "Right Eye (Oculus Dexter)"], "expected": "AMBIGUOUS"},
    {"id": "IND-099", "category": "ambiguous_insufficient_context", "abbreviation": "MS", "context": "Evaluate for MS.", "candidates": ["Multiple Sclerosis", "Mitral Stenosis", "Morphine Sulfate"], "expected": "AMBIGUOUS"},
    {"id": "IND-100", "category": "ambiguous_insufficient_context", "abbreviation": "PE", "context": "Check PE.", "candidates": ["Pulmonary Embolism", "Physical Examination", "Pleural Effusion"], "expected": "AMBIGUOUS"},
]


def build_dataset() -> Path:
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", encoding="utf-8") as fh:
        json.dump(CURATED_ITEMS, fh, indent=2, ensure_ascii=False)
    return OUTPUT_PATH


if __name__ == "__main__":
    path = build_dataset()
    print(f"Wrote {len(CURATED_ITEMS)} items to {path}")
