import json
import math
import networkx as nx
import plotly.graph_objects as go


# ==========================================
# 1. VISUAL CONFIGURATION
# ==========================================

ZONE_COLORS = {
    "Public": "#8DB9D9",
    "Private": "#D8B5A5",
    "Service": "#B7B7B7",
    "External": "#A7C9A1"
}

RELATIONSHIP_STYLES = {
    "Strong": {
        "color": "#2878B5",
        "width": 4,
        "dash": "solid"
    },

    "Medium": {
        "color": "#D69E36",
        "width": 2.5,
        "dash": "dash"
    },

    "Weak": {
        "color": "#A5A5A5",
        "width": 1.2,
        "dash": "dot"
    },

    "Avoid": {
        "color": "#D65B5B",
        "width": 2,
        "dash": "dash"
    }
}


# ==========================================
# 2. LOAD PROJECT DATA
# ==========================================

def load_adjacency_data(filepath):

    with open(filepath, "r", encoding="utf-8") as file:
        return json.load(file)


# ==========================================
# 3. CREATE FORCE-DIRECTED GRAPH
# ==========================================

def create_graph(spaces, relationships):

    graph = nx.Graph()

    # Add rooms as graph nodes

    for space in spaces:

        graph.add_node(
            space["name"],
            area=space["area"],
            zone=space["zone"],
            description=space.get("description", "")
        )

    # Add attractive relationships
    # Avoid relationships are deliberately excluded
    # from attraction.

    weights = {
        "Strong": 3.0,
        "Medium": 2.0,
        "Weak": 0.5
    }

    for relationship in relationships:

        relationship_type = relationship["relationship"]

        if relationship_type == "Avoid":
            continue

        graph.add_edge(
            relationship["space_a"],
            relationship["space_b"],
            weight=weights[relationship_type]
        )

    return graph


# ==========================================
# 4. CALCULATE ROOM POSITIONS
# ==========================================

def calculate_positions(graph):

    positions = nx.spring_layout(
        graph,
        seed=42,
        k=1.3,
        iterations=250,
        weight="weight"
    )

    return positions


# ==========================================
# 5. GENERATE BUBBLE DIAGRAM
# ==========================================

def generate_bubble_diagram(filepath):

    data = load_adjacency_data(filepath)

    spaces = data["approved_spaces"]

    relationships = data["relationships"]

    # Build graph

    graph = create_graph(
        spaces,
        relationships
    )

    # Calculate positions

    positions = calculate_positions(graph)

    fig = go.Figure()


    # ======================================
    # DRAW RELATIONSHIP LINES
    # ======================================

    for relationship in relationships:

        name_a = relationship["space_a"]
        name_b = relationship["space_b"]

        relationship_type = relationship["relationship"]

        x1, y1 = positions[name_a]
        x2, y2 = positions[name_b]

        style = RELATIONSHIP_STYLES[relationship_type]

        fig.add_trace(

            go.Scatter(

                x=[x1, x2],
                y=[y1, y2],

                mode="lines",

                line=dict(
                    color=style["color"],
                    width=style["width"],
                    dash=style["dash"]
                ),

                hovertemplate=(
                    f"<b>{name_a} ↔ {name_b}</b>"
                    f"<br>Relationship: {relationship_type}"
                    f"<br>{relationship['reason']}"
                    "<extra></extra>"
                ),

                showlegend=False
            )
        )


    # ======================================
    # DRAW ROOM BUBBLES
    # ======================================

    for zone, color in ZONE_COLORS.items():

        zone_spaces = [
            space for space in spaces
            if space["zone"] == zone
        ]

        if not zone_spaces:
            continue

        x_values = []
        y_values = []
        sizes = []
        labels = []
        hover_data = []

        for space in zone_spaces:

            name = space["name"]

            x, y = positions[name]

            area = space["area"]

            x_values.append(x)
            y_values.append(y)

            # Bubble size based on room area

            sizes.append(
                max(25, math.sqrt(area) * 3.5)
            )

            labels.append(name)

            hover_data.append([
                area,
                space["zone"],
                space["status"],
                space.get("description", "")
            ])

        fig.add_trace(

            go.Scatter(

                x=x_values,
                y=y_values,

                mode="markers+text",

                name=zone,

                marker=dict(
                    size=sizes,
                    color=color,
                    opacity=0.88,
                    line=dict(
                        color="#FFFFFF",
                        width=2
                    )
                ),

                text=labels,

                textposition="middle center",

                textfont=dict(
                    size=10,
                    color="#263238"
                ),

                customdata=hover_data,

                hovertemplate=(
                    "<b>%{text}</b>"
                    "<br>Area: %{customdata[0]} m²"
                    "<br>Zone: %{customdata[1]}"
                    "<br>Status: %{customdata[2]}"
                    "<br>%{customdata[3]}"
                    "<extra></extra>"
                )
            )
        )


    # ======================================
    # 6. IMPROVED LAYOUT
    # ======================================

    fig.update_layout(

        title=dict(
            text="BRIEF2SPACE | Spatial Relationship Map",
            x=0.04,
            font=dict(
                size=22,
                color="#263238"
            )
        ),

        template="plotly_white",

        width=1150,
        height=800,

        paper_bgcolor="#F7F8FA",
        plot_bgcolor="#F7F8FA",

        legend=dict(
            title="Architectural Zones",
            orientation="h",
            yanchor="bottom",
            y=1.02,
            x=0.04
        ),

        xaxis=dict(
            visible=False,
            showgrid=False,
            zeroline=False
        ),

        yaxis=dict(
            visible=False,
            showgrid=False,
            zeroline=False,
            scaleanchor="x",
            scaleratio=1
        ),

        hovermode="closest",

        margin=dict(
            l=40,
            r=40,
            t=110,
            b=40
        )
    )

    return fig


# ==========================================
# 7. RUN VISUALISATION
# ==========================================

if __name__ == "__main__":

    figure = generate_bubble_diagram(
        "outputs/adjacency_results.json"
    )

    figure.show()