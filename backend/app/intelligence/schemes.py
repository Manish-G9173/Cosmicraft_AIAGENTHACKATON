"""Official Indian crop insurance scheme reference & category-specific guidance.

Only verified official channels (e.g., pmfby.gov.in, Kisan Call/Helpline 14447) are listed.
Deadlines ALWAYS advise verifying against the farmer's policy & state/season notification.
"""

from typing import Any

SCHEME_GUIDES: dict[str, dict[str, Any]] = {
    "PMFBY": {
        "code": "PMFBY",
        "name": "Pradhan Mantri Fasal Bima Yojana (PMFBY)",
        "official_portal": "https://pmfby.gov.in/",
        "helpline": "14447",
        "app_name": "Crop Insurance App (Official PMFBY App)",
        "summary_en": "Government-sponsored crop insurance covering yield losses, localized calamities, prevented sowing, and post-harvest losses for notified crops/areas.",
        "summary_hi": "अधिसूचित फसलों और क्षेत्रों के लिए प्राकृतिक आपदा, स्थानीय नुकसान, बुआई न हो पाने और कटाई के बाद के नुकसान का सरकारी फसल बीमा।",
        "steps_en": [
            "Note your exact incident date, time, crop, and affected area.",
            "Keep your policy number / bank debit receipt and land record (Khasra/Khatauni) ready.",
            "Capture clear dated photos of damaged crop (enable GPS only with your consent).",
            "Intimate loss via PMFBY portal, official Crop Insurance App, helpline 14447, or your bank/CSC.",
            "Save the official intimation docket/reference number and track survey inspection.",
        ],
        "steps_hi": [
            "नुकसान की सटीक तारीख, समय, फसल और प्रभावित क्षेत्र नोट करें।",
            "पॉलिसी नंबर / बैंक रसीद और जमीन का रिकॉर्ड (खसरा/खतौनी) तैयार रखें।",
            "खराब फसल की साफ तारीख वाली फोटो लें (अपनी अनुमति से GPS जोड़ें)।",
            "PMFBY पोर्टल, आधिकारिक Crop Insurance App, हेल्पलाइन 14447 या बैंक/CSC से सूचना दें।",
            "आधिकारिक डॉकेट/रेफरेंस नंबर संभालकर रखें और सर्वे निरीक्षण को ट्रैक करें।",
        ],
    },
    "RWBCIS": {
        "code": "RWBCIS",
        "name": "Restructured Weather Based Crop Insurance Scheme (RWBCIS)",
        "official_portal": "https://pmfby.gov.in/",
        "helpline": "14447",
        "app_name": "Crop Insurance App (Official Portal)",
        "summary_en": "Weather-index based scheme where payouts depend on notified weather station triggers (rainfall, temperature, wind, humidity).",
        "summary_hi": "मौसम आधारित बीमा योजना, जिसमें अधिकृत मौसम केंद्र के आंकड़ों (बारिश, तापमान, हवा) के आधार पर दावा आकलन होता है।",
        "steps_en": [
            "Verify your enrolled weather station/block and policy coverage dates.",
            "Keep enrolment receipt, bank passbook, and land record safe.",
            "Monitor official state/season notification triggers on pmfby.gov.in.",
            "Contact helpline 14447 or your bank/insurer for discrepancy grievances.",
        ],
        "steps_hi": [
            "अपने नामांकित मौसम केंद्र/ब्लॉक और पॉलिसी की तारीखों की पुष्टि करें।",
            "नामांकन रसीद, बैंक पासबुक और जमीन के कागज़ सुरक्षित रखें।",
            "pmfby.gov.in पर आधिकारिक राज्य/सीजन अधिसूचना देखें।",
            "किसी विसंगति के लिए हेल्पलाइन 14447 या बैंक/बीमा कंपनी से संपर्क करें।",
        ],
    },
    "OTHER": {
        "code": "OTHER",
        "name": "State / Private / Unspecified Crop Insurance Scheme",
        "official_portal": "https://pmfby.gov.in/",
        "helpline": "14447",
        "app_name": "Your Insurer Official Channel / Bank / CSC",
        "summary_en": "Scheme could not be definitively matched yet. Please verify your exact insurer, policy document, and reporting channel.",
        "summary_hi": "आपकी योजना अभी पक्की तरह पहचानी नहीं गई है। कृपया अपनी असली पॉलिसी और सही रिपोर्टिंग चैनल की जांच करें।",
        "steps_en": [
            "Upload your insurance policy copy or bank premium debit receipt.",
            "Check your insurer's official grievance email, portal, and toll-free number printed on the policy.",
            "Keep land records, sowing proof, and dated damage photographs ready.",
        ],
        "steps_hi": [
            "अपनी बीमा पॉलिसी की कॉपी या बैंक प्रीमियम रसीद अपलोड करें।",
            "पॉलिसी पर लिखे बीमा कंपनी के आधिकारिक पोर्टल/टोल-फ्री नंबर को देखें।",
            "जमीन के कागज़, बुआई प्रमाण और नुकसान की फोटो तैयार रखें।",
        ],
    },
}

LOSS_CATEGORIES: dict[str, dict[str, Any]] = {
    "LOCALIZED_CALAMITY": {
        "label_en": "Localized Calamity (Heavy Rain / Hail / Landslide / Inundation)",
        "label_hi": "स्थानीय आपदा (भारी बारिश / ओलावृष्टि / जलभराव)",
        "typical_note_en": "Check your policy/notification for localized calamity intimation timeline (do not assume one universal rule across all schemes/states).",
        "typical_note_hi": "स्थानीय आपदा की सूचना समय-सीमा अपनी पॉलिसी/राज्य अधिसूचना में ज़रूर जांचें।",
    },
    "POST_HARVEST": {
        "label_en": "Post-Harvest Loss (Cyclone / Unseasonal Rain on Cut Crop)",
        "label_hi": "कटाई के बाद नुकसान (बेमौसम बारिश / चक्रवात)",
        "typical_note_en": "Post-harvest losses have distinct coverage windows (typically tied to days after harvest in the policy). Check your exact clause.",
        "typical_note_hi": "कटाई के बाद नुकसान के नियम अलग होते हैं — अपनी पॉलिसी क्लॉज़ जांचें।",
    },
    "PREVENTED_SOWING": {
        "label_en": "Prevented Sowing / Failed Germination",
        "label_hi": "बुआई न हो पाना / अंकुरण विफल",
        "typical_note_en": "Usually assessed at area/notified-unit level under state notifications rather than individual field intimation alone.",
        "typical_note_hi": "यह अक्सर राज्य अधिसूचना के अनुसार क्षेत्र स्तर पर तय होता है।",
    },
    "MID_SEASON_ADVERSITY": {
        "label_en": "Mid-Season Adversity (Flood / Drought / Dry Spell)",
        "label_hi": "मध्य-मौसम आपदा (बाढ़ / सूखा)",
        "typical_note_en": "Often requires official state/district notification triggers. Verify active notifications with your insurer/agriculture office.",
        "typical_note_hi": "इसके लिए अक्सर जिला/राज्य अधिसूचना लागू होती है।",
    },
    "PEST_DISEASE": {
        "label_en": "Pest / Disease Damage",
        "label_hi": "कीट / रोग से नुकसान",
        "typical_note_en": "Verify whether your policy explicitly covers pest/disease risks or treats them under exclusions.",
        "typical_note_hi": "जांचें कि आपकी पॉलिसी में कीट/रोग शामिल है या अपवाद (exclusion) में है।",
    },
}


def infer_loss_category(damage_cause: str, description: str = "") -> str:
    text = f"{damage_cause} {description}".lower()
    if any(k in text for k in ["post-harvest", "post harvest", "after harvest", "cut crop", "कटाई के बाद"]):
        return "POST_HARVEST"
    if any(k in text for k in ["prevented", "not sown", "germinat", "बुआई नहीं"]):
        return "PREVENTED_SOWING"
    if any(k in text for k in ["pest", "locust", "disease", "insect", "कीट", "रोग"]):
        return "PEST_DISEASE"
    if any(k in text for k in ["drought", "dry spell", "famine", "सूखा"]):
        return "MID_SEASON_ADVERSITY"
    return "LOCALIZED_CALAMITY"


def identify_scheme_guide(policy: dict[str, Any] | None, claim: dict[str, Any]) -> dict[str, Any]:
    scheme_name = (policy or {}).get("scheme_name", "").lower()
    if "rwbcis" in scheme_name or "weather based" in scheme_name:
        guide = dict(SCHEME_GUIDES["RWBCIS"])
        guide["match_confidence"] = "MATCHED_FROM_POLICY"
    elif "pmfby" in scheme_name or "fasal bima" in scheme_name:
        guide = dict(SCHEME_GUIDES["PMFBY"])
        guide["match_confidence"] = "MATCHED_FROM_POLICY"
    elif policy:
        guide = dict(SCHEME_GUIDES["OTHER"])
        guide["name"] = policy.get("scheme_name") or guide["name"]
        guide["match_confidence"] = "CUSTOM_POLICY_LINKED"
    else:
        guide = dict(SCHEME_GUIDES["OTHER"])
        guide["match_confidence"] = "UNVERIFIED_NO_POLICY_LINKED"

    loss_cat = claim.get("loss_category") or infer_loss_category(
        claim.get("damage_cause", ""), claim.get("description") or ""
    )
    guide["loss_category"] = loss_cat
    guide["loss_category_info"] = LOSS_CATEGORIES.get(loss_cat, LOSS_CATEGORIES["LOCALIZED_CALAMITY"])
    return guide


def generate_intimation_letter(
    profile: dict[str, Any],
    farm: dict[str, Any] | None,
    policy: dict[str, Any] | None,
    claim: dict[str, Any],
    guide: dict[str, Any],
) -> str:
    farm_loc = ", ".join(
        filter(
            None,
            [
                (farm or {}).get("village") or profile.get("village"),
                (farm or {}).get("district") or profile.get("district"),
                (farm or {}).get("state") or profile.get("state"),
            ],
        )
    ) or "[Village, District, State]"
    return (
        f"DRAFT CROP-LOSS INTIMATION LETTER\n"
        f"{'(SYNTHETIC DEMO DATA)' if claim.get('is_demo_data') else '(FOR FARMER REVIEW — NOT SUBMITTED YET)'}\n"
        f"============================================================\n"
        f"To,\n"
        f"The Branch Manager / District Claims Officer\n"
        f"{(policy or {}).get('insurer_name') or '[Insurance Company / Bank Name]'}\n"
        f"Scheme: {guide['name']}\n\n"
        f"Subject: Intimation of Crop Loss — {claim.get('crop_name')} | Ref: {claim.get('claim_reference')}\n\n"
        f"Respected Sir/Madam,\n\n"
        f"I, {profile.get('full_name') or '[Farmer Name]'}, phone {profile.get('phone_number') or '[Phone]'}, "
        f"residing at {farm_loc}, hereby intimate damage to my insured crop as detailed below:\n\n"
        f"  • Policy Number: {(policy or {}).get('policy_number') or '[Enter Policy Number]'}\n"
        f"  • Farm / Khasra No.: {(farm or {}).get('farm_name') or '[Farm Name]'} ({(farm or {}).get('survey_or_khasra_number') or '[Khasra No.]'})\n"
        f"  • Crop & Season: {claim.get('crop_name')} ({claim.get('crop_season') or (policy or {}).get('season') or 'Unspecified'})\n"
        f"  • Incident Category: {guide['loss_category_info']['label_en']}\n"
        f"  • Date & Time of Incident: {claim.get('damage_date') or '[Date]'} {claim.get('incident_time') or ''}\n"
        f"  • Cause of Damage: {claim.get('damage_cause')}\n"
        f"  • Estimated Affected Area: {claim.get('affected_area_hectares') or '[Area]'} hectares\n"
        f"  • Summary: {claim.get('description') or '[Add brief description]'}\n\n"
        f"I request field verification/survey as per the applicable policy guidelines. "
        f"Supporting documents are organized in the attached Claim Readiness Report.\n\n"
        f"Sincerely,\n"
        f"{profile.get('full_name') or '[Farmer Signature / Name]'}\n"
        f"Date: {claim.get('reported_date') or '[Today]'}\n\n"
        f"NOTE: Official submission MUST be completed via {guide['official_portal']} or Helpline {guide['helpline']} / Bank / CSC."
    )
