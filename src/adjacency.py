from itertools import combinations


# ==========================================
# 1. RELATIONSHIP WEIGHTS
# ==========================================

RELATIONSHIP_WEIGHTS = {
    "Avoid": -1,
    "Weak": 1,
    "Medium": 2,
    "Strong": 3
}


# ==========================================
# 2. CREATE ADJACENCY MATRIX
# ==========================================

def create_adjacency_matrix(spaces, relationships):

    matrix = {}

    for space_a in spaces:

        matrix[space_a] = {}

        for space_b in spaces:

            if space_a == space_b:

                matrix[space_a][space_b] = None

            else:

                pair = tuple(
                    sorted([space_a, space_b])
                )

                relationship = relationships.get(pair)

                if relationship is None:
                    value = None

                else:
                    value = RELATIONSHIP_WEIGHTS[relationship]

                matrix[space_a][space_b] = value

    return matrix


# ==========================================
# 3. DISPLAY ADJACENCY MATRIX
# ==========================================

def display_adjacency_matrix(matrix):

    spaces = list(matrix.keys())

    print("\n========== ADJACENCY MATRIX ==========")

    print(f"{'SPACE':25}", end="")

    for space in spaces:
        print(f"{space[:9]:>11}", end="")

    print()

    print("-" * (25 + len(spaces) * 11))

    for space_a in spaces:

        print(f"{space_a:25}", end="")

        for space_b in spaces:

            value = matrix[space_a][space_b]

            display_value = (
                "-" if value is None else str(value)
            )

            print(f"{display_value:>11}", end="")

        print()


# ==========================================
# 4. GET STRONG RELATIONSHIPS
# ==========================================

def get_strong_relationships(matrix):

    results = []

    for space_a, space_b in combinations(matrix.keys(), 2):

        if matrix[space_a][space_b] == 3:

            results.append({
                "space_a": space_a,
                "space_b": space_b,
                "relationship": "Strong"
            })

    return results


# ==========================================
# 5. GET WEAK RELATIONSHIPS
# ==========================================

def get_weak_relationships(matrix):

    results = []

    for space_a, space_b in combinations(matrix.keys(), 2):

        if matrix[space_a][space_b] == 1:

            results.append({
                "space_a": space_a,
                "space_b": space_b,
                "relationship": "Weak"
            })

    return results


# ==========================================
# 6. GET AVOID RELATIONSHIPS
# ==========================================

def get_avoid_relationships(matrix):

    results = []

    for space_a, space_b in combinations(matrix.keys(), 2):

        if matrix[space_a][space_b] == -1:

            results.append({
                "space_a": space_a,
                "space_b": space_b,
                "relationship": "Avoid"
            })

    return results
