import json

from pydantic import BaseModel, Field, ConfigDict
from typing import Literal

from src.gemini_client import generate_with_retry


# ==========================================
# 1. PYDANTIC DATA MODELS
# ==========================================

class AdjacencyRelationship(BaseModel):

    model_config = ConfigDict(extra="forbid")

    space_a: str

    space_b: str

    relationship: Literal[
        "Strong",
        "Medium",
        "Weak",
        "Avoid"
    ]

    reason: str


class AdjacencyResponse(BaseModel):

    model_config = ConfigDict(extra="forbid")

    relationships: list[AdjacencyRelationship] = Field(
        min_length=1
    )


# ==========================================
# 2. CREATE GEMINI PROMPT
# ==========================================

def create_adjacency_prompt(brief, spaces):

    space_list = "\n".join(
        f"- {space.name} ({space.zone})"
        for space in spaces
    )

    prompt = f"""
You are an architectural spatial planning assistant.

Analyse the architectural brief and suggest
spatial adjacency relationships.

PROJECT BRIEF:
{brief}

AVAILABLE APPROVED SPACES:
{space_list}

INSTRUCTIONS:

1. Only use the provided spaces.
2. Do not invent additional spaces.
3. Consider functional relationships.
4. Consider circulation and visitor experience.
5. Consider privacy and noise.
6. Consider indoor-outdoor connections.
7. Consider operational requirements.
8. Return each pair only once.
9. Do not include a space paired with itself.
10. Provide a short architectural explanation.

RELATIONSHIP CATEGORIES:

Strong:
Close proximity or direct connection is desirable.

Medium:
Convenient proximity is useful.

Weak:
No significant proximity requirement.

Avoid:
Direct adjacency may be undesirable.

Return valid JSON in this exact structure:

{{
    "relationships": [
        {{
            "space_a": "Reading Room",
            "space_b": "Cafe",
            "relationship": "Avoid",
            "reason": "Cafe noise may disturb quiet reading activities."
        }}
    ]
}}

Return JSON only.
"""

    return prompt


# ==========================================
# 3. GENERATE ADJACENCY USING GEMINI
# ==========================================

def generate_adjacency(brief, programme):

    prompt = create_adjacency_prompt(
        brief,
        programme.approved_spaces
    )

    print("\nGenerating adjacency relationships...")

    response_text = generate_with_retry(prompt)

    response_data = json.loads(response_text)

    validated_response = AdjacencyResponse.model_validate(
        response_data
    )

    return validated_response


# ==========================================
# 4. VALIDATE ROOM REFERENCES
# ==========================================

def validate_adjacency_references(
    adjacency_response,
    programme
):

    approved_names = {
        space.name.strip().casefold()
        for space in programme.approved_spaces
    }

    errors = []

    seen_pairs = set()

    for item in adjacency_response.relationships:

        name_a = item.space_a.strip().casefold()
        name_b = item.space_b.strip().casefold()

        # Check whether rooms exist

        if name_a not in approved_names:

            errors.append(
                f"Unknown space: {item.space_a}"
            )

        if name_b not in approved_names:

            errors.append(
                f"Unknown space: {item.space_b}"
            )

        # Prevent a room from relating to itself

        if name_a == name_b:

            errors.append(
                f"Invalid self-relationship: {item.space_a}"
            )

        # Detect duplicate pairs

        pair = tuple(sorted([name_a, name_b]))

        if pair in seen_pairs:

            errors.append(
                f"Duplicate relationship: "
                f"{item.space_a} - {item.space_b}"
            )

        seen_pairs.add(pair)

    return errors


# ==========================================
# 5. CONVERT TO RELATIONSHIP DICTIONARY
# ==========================================

def convert_to_relationship_dictionary(adjacency_response):

    relationships = {}

    for item in adjacency_response.relationships:

        pair = tuple(
            sorted([
                item.space_a.strip(),
                item.space_b.strip()
            ])
        )

        relationships[pair] = item.relationship

    return relationships
