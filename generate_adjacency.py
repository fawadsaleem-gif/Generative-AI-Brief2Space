import json
import os

from generate_programme import (
    generate_programme,
    brief
)

from src.adjacency_generator import (
    generate_adjacency,
    validate_adjacency_references,
    convert_to_relationship_dictionary
)

from src.adjacency import (
    create_adjacency_matrix,
    display_adjacency_matrix,
    get_strong_relationships,
    get_weak_relationships,
    get_avoid_relationships
)


# ==========================================
# 1. MAIN WORKFLOW
# ==========================================

def main():

    # STEP 1: Generate space programme

    print("\n========== STEP 1: SPACE PROGRAMME ==========")

    programme = generate_programme()

    approved_spaces = programme.approved_spaces

    if not approved_spaces:
        print("No approved spaces found.")
        return

    print(f"\nApproved spaces: {len(approved_spaces)}")


    # STEP 2: Generate adjacency relationships

    print("\n========== STEP 2: GEMINI ADJACENCY ==========")

    adjacency_response = generate_adjacency(
        brief,
        programme
    )


    # STEP 3: Validate room references

    print("\n========== STEP 3: VALIDATION ==========")

    errors = validate_adjacency_references(
        adjacency_response,
        programme
    )

    if errors:

        print("\nVALIDATION FAILED")

        for error in errors:
            print("-", error)

        return

    print("All room references validated successfully.")


    # STEP 4: Convert Gemini output into dictionary

    relationships = convert_to_relationship_dictionary(
        adjacency_response
    )

    print(
        f"\nGenerated relationships: {len(relationships)}"
    )


    # STEP 5: Create numerical adjacency matrix

    print("\n========== STEP 4: ADJACENCY MATRIX ==========")

    space_names = [
        space.name
        for space in approved_spaces
    ]

    matrix = create_adjacency_matrix(
        space_names,
        relationships
    )

    display_adjacency_matrix(matrix)


    # STEP 6: Display relationship summaries

    print("\n========== STRONG RELATIONSHIPS ==========")

    for item in get_strong_relationships(matrix):

        print(
            f"{item['space_a']} <--> {item['space_b']}"
        )


    print("\n========== WEAK RELATIONSHIPS ==========")

    for item in get_weak_relationships(matrix):

        print(
            f"{item['space_a']} <--> {item['space_b']}"
        )


    print("\n========== AVOID RELATIONSHIPS ==========")

    for item in get_avoid_relationships(matrix):

        print(
            f"{item['space_a']} <--> {item['space_b']}"
        )


    # STEP 7: Save complete results

    print("\n========== STEP 5: SAVE RESULTS ==========")

    os.makedirs("outputs", exist_ok=True)

    output = {

        "project_type": programme.project_type,

        "approved_spaces": [
            space.model_dump()
            for space in approved_spaces
        ],

        "relationships": [
            item.model_dump()
            for item in adjacency_response.relationships
        ],

        "adjacency_matrix": matrix,

        "relationship_summary": {

            "strong": get_strong_relationships(matrix),

            "weak": get_weak_relationships(matrix),

            "avoid": get_avoid_relationships(matrix)
        }
    }

    output_path = "outputs/adjacency_results.json"

    with open(
        output_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            output,
            file,
            indent=4,
            ensure_ascii=False
        )

    print(f"Results saved to: {output_path}")

    print("\nSUCCESS: Complete adjacency pipeline executed.")


# ==========================================
# 2. RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    main()
