from pydantic import BaseModel, Field, ConfigDict
from typing import Literal


class Space(BaseModel):

    model_config = ConfigDict(extra="forbid")

    name: str

    area: float = Field(gt=0)

    zone: Literal[
        "Public",
        "Private",
        "Service",
        "External"
    ]

    description: str = ""

    # Architect's original requirement or AI suggestion
    status: Literal[
        "Required",
        "Suggested"
    ]

    # Architect's approval decision
    approved: bool = False


class SpaceProgramme(BaseModel):

    model_config = ConfigDict(extra="forbid")

    project_type: str

    spaces: list[Space] = Field(min_length=1)

    assumptions: list[str] = Field(
        default_factory=list
    )

    @property
    def total_area(self):

        return sum(
            space.area
            for space in self.spaces
            if space.approved
        )

    @property
    def required_spaces(self):

        return [
            space for space in self.spaces
            if space.status == "Required"
        ]

    @property
    def suggested_spaces(self):

        return [
            space for space in self.spaces
            if space.status == "Suggested"
        ]

    @property
    def approved_spaces(self):

        return [
            space for space in self.spaces
            if space.approved
        ]

    @property
    def space_count(self):

        return len(self.approved_spaces)
