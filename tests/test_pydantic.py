from pydantic import BaseModel, Field, ValidationError, ConfigDict


# ==========================================
# 1. DEFINE THE ARCHITECTURAL DATA STRUCTURE
# ==========================================

class ArchitecturalBrief(BaseModel):

    # Reject unexpected fields
    model_config = ConfigDict(extra="forbid")

    # Required fields
    project_type: str = Field(min_length=2)
    location: str = Field(min_length=2)
    capacity: int = Field(gt=0, le=10000)
    spaces: list[str] = Field(min_length=1)

    # Optional fields
    site_area: float | None = Field(default=None, gt=0)
    collection_size: int | None = Field(default=None, ge=0)

    # Missing information
    missing_information: list[str] = Field(default_factory=list)

    # Assumptions
    assumptions: list[str] = Field(default_factory=list)


# ==========================================
# 2. SIMULATE GEMINI-GENERATED JSON
# ==========================================

brief_data = {

    "project_type": "community library",
    "location": "Barcelona",
    "capacity": 200,

    "spaces": [
        "reading room",
        "children's library",
        "cafe"
    ],

    "site_area": 1200,

    "collection_size": None,

    "missing_information": [
        "Collection size",
        "Sustainability targets"
    ],

    "assumptions": [
        "Capacity represents simultaneous occupants"
    ]
}


# ==========================================
# 3. VALIDATE THE DATA
# ==========================================

try:

    validated_brief = ArchitecturalBrief.model_validate(brief_data)

    print("\n========== VALIDATION SUCCESSFUL ==========")

    print("Project:", validated_brief.project_type)
    print("Location:", validated_brief.location)
    print("Capacity:", validated_brief.capacity)
    print("Spaces:", validated_brief.spaces)

    print("Site area:", validated_brief.site_area)
    print("Collection size:", validated_brief.collection_size)

    print("Missing information:", validated_brief.missing_information)
    print("Assumptions:", validated_brief.assumptions)

    # Convert validated model back into a dictionary
    validated_data = validated_brief.model_dump()

    print("\nValidated data is ready for the next stage.")


except ValidationError as error:

    print("\n========== VALIDATION FAILED ==========")

    print(error)
