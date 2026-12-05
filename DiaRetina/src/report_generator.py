
"""
DiaRetina - Patient Report Generator

Purpose:
Select the approved patient-facing explanation based on
the predicted ICDR grade.

Source:
Diabetic Retinal Screening Report:
Plain-Language Comments by Grade

This module does not generate medical advice.
It retrieves fixed content for the predicted grade.
"""

GRADE_REPORTS = {
    0: {
        "name": "No diabetic retinopathy",
        "comment": (
            "Good news. The scan of your {eye} eye shows no signs of "
            "diabetes damage in the blood vessels of the retina "
            "(the light-sensing layer at the back of the eye). "
            "Please keep it this way. Early eye damage from diabetes "
            "usually causes no pain and no change in vision, so a "
            "normal scan today does not replace a yearly check."
        ),
        "what_to_do": [
            "Repeat the retina scan in 12 months. "
            "Some screening programmes allow up to 24 months after "
            "repeated normal scans; your doctor will decide.",
            "Show this report to your doctor or diabetes specialist.",
            "Keep blood sugar (HbA1c around or below 7%), blood "
            "pressure (near 120/80 mmHg) and cholesterol under control."
        ]
    },

    1: {
        "name": "Mild non-proliferative diabetic retinopathy (NPDR)",
        "comment": (
            "The scan of your {eye} eye shows very early diabetes "
            "changes: tiny swellings (microaneurysms) in the smallest "
            "blood vessels of the retina. This is the mildest stage. "
            "You do not need eye injections, laser or surgery now. "
            "Good control of your diabetes, blood pressure and "
            "cholesterol is the main treatment at this stage."
        ),
        "what_to_do": [
            "Repeat the scan in 6 to 12 months.",
            "Get your routine tests done: HbA1c, cholesterol "
            "(lipid profile) and kidney urine test (microalbumin).",
            "Bring sugar levels down gradually. Sudden, very large "
            "drops in sugar can temporarily cause leaking from "
            "the vessels.",
            "Stop smoking and tobacco completely."
        ]
    },

    2: {
        "name": "Moderate NPDR",
        "comment": (
            "The scan of your {eye} eye shows more diabetes changes "
            "than the mild stage: more tiny swellings, small bleeds, "
            "or minor blocked vessels. Your vision may still feel "
            "normal, but this stage needs closer watching. It is also "
            "the stage at which screening programmes usually ask "
            "for review by an eye specialist."
        ),
        "what_to_do": [
            "Come back every 3 to 6 months. Your doctor "
            "may allow longer gaps (up to 6 to 8 months) if the "
            "changes are not moving quickly.",
            "Get an OCT macula scan to check for hidden fluid in "
            "the centre of your vision.",
            "Keep blood pressure below 130/80 mmHg. High pressure "
            "pushes fluid out of weak vessels.",
            "Once a week, cover one eye at a time and look for "
            "any new blur."
        ]
    },

    3: {
        "name": "Severe NPDR",
        "comment": (
            "The scan of your {eye} eye shows many blocked blood "
            "vessels, so parts of the retina are not getting enough "
            "oxygen. This is the stage just before new, fragile "
            "vessels start to grow, so it needs a retina specialist's "
            "care soon. Your doctor may discuss laser treatment or "
            "eye injections to lower the chance of getting worse."
        ),
        "what_to_do": [
            "See a retina specialist within 2 to 4 weeks "
            "[appointment: ____].",
            "Expect check-ups every 3 to 4 months.",
            "Avoid heavy lifting and straining (heavy gym weights, "
            "forceful coughing or straining, head-down yoga poses).",
            "If you plan a pregnancy, tell your doctor first, "
            "because pregnancy can speed up retinal changes."
        ]
    },

    4: {
        "name": "Proliferative diabetic retinopathy (PDR)",
        "comment": (
            "The scan of your {eye} eye shows fragile new blood "
            "vessels growing on the surface of the retina. These can "
            "bleed or form scar tissue and can cause serious vision "
            "loss, so this needs treatment promptly. Please see a "
            "vitreo-retinal (retina surgery) specialist without "
            "delay. Treatment options include scatter laser, eye "
            "injections (anti-VEGF), or surgery (vitrectomy) if there "
            "is bleeding or retinal detachment."
        ),
        "what_to_do": [
            "Go to a vitreo-retinal specialist urgently "
            "[appointment: ____].",
            "Attend every follow-up after treatment.",
            "If bleeding is suspected: rest, avoid bending suddenly, "
            "heavy effort and straining at the toilet; sleep with "
            "your head slightly raised on two pillows; do not drive "
            "until a doctor clears you."
        ]
    }
}

DISCLAIMER = (
    "These comments are for information and do not replace "
    "a doctor's examination or advice."
)

SCREENING_LIMITATION = (
    "This photo screening is a very useful first check, but it is "
    "not a full eye examination. It can miss some changes, "
    "especially at the edges of the retina."
)


def get_report(grade, eye="right"):
    """
    Retrieve the patient-facing report for a predicted grade.

    Parameters:
        grade (int): Predicted ICDR grade (0 to 4).
        eye (str): 'right' or 'left'.

    Returns:
        dict: Grade name, patient comment, action points,
              screening limitation and disclaimer.
    """

    if grade not in GRADE_REPORTS:
        raise ValueError("Grade must be an integer from 0 to 4.")

    eye = eye.strip().lower()

    if eye not in ("right", "left"):
        raise ValueError("Eye must be 'right' or 'left'.")

    report = GRADE_REPORTS[grade]

    return {
        "grade": grade,
        "grade_name": report["name"],
        "comment": report["comment"].format(eye=eye),
        "what_to_do": report["what_to_do"],
        "screening_limitation": SCREENING_LIMITATION,
        "disclaimer": DISCLAIMER
    }
