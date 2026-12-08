def normalize_name(name):

    return " ".join(
        name.strip().casefold().split()
    )


def validate_required_spaces(
    programme,
    requested_spaces
):

    requested = {
        normalize_name(name)
        for name in requested_spaces
    }

    generated = [
        normalize_name(space.name)
        for space in programme.spaces
    ]

    generated_set = set(generated)

    # Required rooms that Gemini forgot
    missing_spaces = sorted(
        requested - generated_set
    )

    # Rooms suggested by Gemini
    additional_spaces = sorted(
        generated_set - requested
    )

    # Duplicate room detection
    duplicates = []

    seen = set()

    for name in generated:

        if name in seen and name not in duplicates:

            duplicates.append(name)

        seen.add(name)

    return {

        "missing_spaces": missing_spaces,

        "additional_spaces": additional_spaces,

        "duplicates": duplicates,

        "all_required_present": (
            len(missing_spaces) == 0
        ),

        "has_duplicates": (
            len(duplicates) > 0
        )
    }


def classify_programme(
    programme,
    requested_spaces
):

    requested = {
        normalize_name(name)
        for name in requested_spaces
    }

    for space in programme.spaces:

        if normalize_name(space.name) in requested:

            space.status = "Required"

            # Explicitly requested spaces are included
            space.approved = True

        else:

            space.status = "Suggested"

            # AI suggestions require architect approval
            space.approved = False

    return programme


def get_area_distribution(programme):

    distribution = {

        "Public": 0.0,

        "Private": 0.0,

        "Service": 0.0,

        "External": 0.0
    }

    for space in programme.approved_spaces:

        distribution[space.zone] += space.area

    total = programme.total_area

    percentages = {}

    for zone, area in distribution.items():

        if total > 0:

            percentages[zone] = (
                area / total
            ) * 100

        else:

            percentages[zone] = 0

    return {

        "areas": distribution,

        "percentages": percentages,

        "total": total
    }
