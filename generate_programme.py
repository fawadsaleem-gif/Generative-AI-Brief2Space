import json

from pathlib import Path

from pydantic import ValidationError

from src.gemini_client import generate_with_retry

from src.space_programmer import SpaceProgramme

from src.architectural_validator import (
    validate_required_spaces,
    classify_programme,
    get_area_distribution
)


# =====================================================
# 1. PROJECT CONFIGURATION
# =====================================================

OUTPUT_DIR = Path("outputs")

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)

OUTPUT_FILE = OUTPUT_DIR / "approved_programme.json"


# =====================================================
# 2. ARCHITECTURAL BRIEF
# =====================================================

brief = """
Design a community library in Barcelona
for approximately 200 people.

Include:

- Reading room
- Children's library
- Computer room
- Administration
- Toilets
- Cafe
- Outdoor reading space
"""


# =====================================================
# 3. EXPLICITLY REQUESTED SPACES
# =====================================================

requested_spaces = [

    "Reading Room",

    "Children's Library",

    "Computer Room",

    "Administration",

    "Toilets",

    "Cafe",

    "Outdoor Reading Space"
]


# =====================================================
# 4. GEMINI PROMPT
# =====================================================

def create_prompt(brief):

    return f"""
You are Brief2Space, an architectural
space programming assistant.

Analyse the architectural brief.

CLASSIFICATION RULES:

1. Every explicitly requested room must
   have status "Required".

2. Additional recommendations must
   have status "Suggested".

3. Never classify an unrequested room
   as Required.

4. Include every explicitly requested room.

5. Suggest preliminary room areas in m².

6. Areas must be positive numerical values.

7. Assign one zone:

   Public
   Private
   Service
   External

8. Provide a description for each room.

9. Clearly identify assumptions.

10. Do not claim regulatory compliance.

11. Set approved to false for Suggested rooms.

12. Set approved to true for Required rooms.

RETURN ONLY VALID JSON:

{{
    "project_type": "Community Library",

    "spaces": [

        {{
            "name": "Reading Room",
            "area": 120,
            "zone": "Public",
            "description": "Main reading area",
            "status": "Required",
            "approved": true
        }},

        {{
            "name": "Staff Break Room",
            "area": 20,
            "zone": "Private",
            "description": "Staff rest area",
            "status": "Suggested",
            "approved": false
        }}

    ],

    "assumptions": [
        "Areas are preliminary estimates"
    ]
}}

ARCHITECTURAL BRIEF:

{brief}
"""


# =====================================================
# 5. GET GEMINI RESPONSE
# =====================================================

def generate_programme():

    prompt = create_prompt(brief)

    response_text = generate_with_retry(prompt)

    try:

        programme_data = json.loads(
            response_text
        )

    except json.JSONDecodeError as error:

        raise ValueError(
            "Gemini returned invalid JSON."
        ) from error

    if not isinstance(programme_data, dict):

        raise ValueError(
            "Expected a JSON object."
        )

    try:

        programme = SpaceProgramme.model_validate(
            programme_data
        )

    except ValidationError:

        print("\nPYDANTIC VALIDATION ERROR")

        raise

    return programme


# =====================================================
# 6. DISPLAY ARCHITECTURAL VALIDATION
# =====================================================

def display_validation(report):

    print("\n========== ARCHITECTURAL VALIDATION ==========")

    print(
        "All required spaces present:",
        report["all_required_present"]
    )

    print("\nMISSING SPACES")

    if report["missing_spaces"]:

        for name in report["missing_spaces"]:

            print("-", name)

    else:

        print("None")

    print("\nADDITIONAL AI SUGGESTIONS")

    if report["additional_spaces"]:

        for name in report["additional_spaces"]:

            print("-", name)

    else:

        print("None")

    print("\nDUPLICATE SPACES")

    if report["duplicates"]:

        for name in report["duplicates"]:

            print("-", name)

    else:

        print("None")


# =====================================================
# 7. ARCHITECT APPROVAL INTERFACE
# =====================================================

def approve_suggestions(programme):

    suggested_spaces = programme.suggested_spaces

    if not suggested_spaces:

        print("\nNo additional suggestions to review.")

        return programme

    print("\n========== ARCHITECT REVIEW ==========")

    print(
        "\nRequired spaces are automatically included."
    )

    print(
        "Review the additional AI suggestions below."
    )

    for space in suggested_spaces:

        print("\n-----------------------------------")

        print("Space:", space.name)

        print("Area:", space.area, "m²")

        print("Zone:", space.zone)

        print("Description:", space.description)

        while True:

            decision = input(
                "\nAccept this suggestion? (y/n): "
            ).strip().lower()

            if decision in ["y", "yes"]:

                space.approved = True

                print("Space accepted.")

                break

            elif decision in ["n", "no"]:

                space.approved = False

                print("Space rejected.")

                break

            else:

                print(
                    "Please enter y or n."
                )

    return programme


# =====================================================
# 8. DISPLAY FINAL SPACE PROGRAMME
# =====================================================

def display_programme(programme):

    print("\n========== FINAL SPACE PROGRAMME ==========")

    print("Project:", programme.project_type)

    print(
        "Approved spaces:",
        programme.space_count
    )

    print("\nROOM SCHEDULE")

    print("-" * 85)

    print(
        f"{'ROOM':30}"
        f"{'AREA':12}"
        f"{'ZONE':12}"
        f"{'STATUS':12}"
        f"{'APPROVED'}"
    )

    print("-" * 85)

    for space in programme.spaces:

        print(

            f"{space.name:30}"

            f"{space.area:8.2f} m² "

            f"{space.zone:12}"

            f"{space.status:12}"

            f"{'Yes' if space.approved else 'No'}"

        )

    print("-" * 85)

    print(
        f"\nAPPROVED PROGRAMME AREA: "
        f"{programme.total_area:.2f} m²"
    )

    print(
        "\nTotal generated rooms:",
        len(programme.spaces)
    )

    print(
        "Required rooms:",
        len(programme.required_spaces)
    )

    print(
        "AI suggestions:",
        len(programme.suggested_spaces)
    )


# =====================================================
# 9. AREA DISTRIBUTION
# =====================================================

def display_area_distribution(programme):

    result = get_area_distribution(
        programme
    )

    print("\n========== AREA DISTRIBUTION ==========")

    for zone, area in result["areas"].items():

        percentage = result["percentages"][zone]

        print(
            f"{zone:12}"
            f"{area:8.2f} m² "
            f"({percentage:.1f}%)"
        )

    print(
        "\nTotal approved area:",
        result["total"],
        "m²"
    )


# =====================================================
# 10. SAVE APPROVED PROGRAMME
# =====================================================

def save_programme(programme):

    output_data = programme.model_dump()

    output_data["calculated_total_area"] = (
        programme.total_area
    )

    output_data["approved_space_count"] = (
        programme.space_count
    )

    with open(
        OUTPUT_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            output_data,
            file,
            indent=4,
            ensure_ascii=False
        )

    print(
        "\nProgramme saved to:",
        OUTPUT_FILE
    )


# =====================================================
# 11. MAIN APPLICATION
# =====================================================

def main():

    try:

        # Generate programme using Gemini
        programme = generate_programme()

        # Compare generated rooms with brief
        report = validate_required_spaces(
            programme,
            requested_spaces
        )

        # Assign Required / Suggested classifications
        programme = classify_programme(
            programme,
            requested_spaces
        )

        # Display validation report
        display_validation(report)

        # Stop approval if mandatory rooms are missing
        if not report["all_required_present"]:

            print(
                "\nWARNING: Required spaces are missing."
            )

            print(
                "Please review the brief and regenerate "
                "the programme before approval."
            )

            return

        # Stop approval if duplicates are present
        if report["has_duplicates"]:

            print(
                "\nWARNING: Duplicate spaces detected."
            )

            print(
                "Resolve duplicates before approval."
            )

            return

        # Architect reviews additional spaces
        programme = approve_suggestions(
            programme
        )

        # Display final schedule
        display_programme(programme)

        # Calculate area distribution
        display_area_distribution(programme)

        # Save final result
        save_programme(programme)

        print(
            "\nSUCCESS: Programme generated, "
            "validated and saved."
        )

    except ValidationError as error:

        print("\nDATA VALIDATION FAILED")

        print(error)

    except Exception as error:

        print("\nAPPLICATION ERROR")

        print(type(error).__name__, error)


# =====================================================
# 12. RUN APPLICATION
# =====================================================

if __name__ == "__main__":

    main()
