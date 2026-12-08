<div align="center">

# Brief2Space
### Generative AI for early-stage architectural programming

**From natural-language design brief to a reviewable space programme and an explorable spatial network.**

<p>
  <a href="https://brief2space.onrender.com/"><img src="https://img.shields.io/badge/LAUNCH%20APP-Brief2Space-2F806D?style=for-the-badge&logo=render&logoColor=white" alt="Launch Brief2Space"></a>
  <a href="https://github.com/fawadsaleem-gif/Generative-AI-Brief2Space"><img src="https://img.shields.io/badge/SOURCE-GitHub-20232A?style=for-the-badge&logo=github&logoColor=white" alt="GitHub repository"></a>
</p>

<p>
  <img src="https://img.shields.io/badge/Python-3.11-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.11">
  <img src="https://img.shields.io/badge/AI-Google%20Gemini-4285F4?style=flat-square&logo=googlegemini&logoColor=white" alt="Google Gemini">
  <img src="https://img.shields.io/badge/UI-Dash-119DFF?style=flat-square" alt="Dash">
  <img src="https://img.shields.io/badge/Graph-Dash%20Cytoscape-2F806D?style=flat-square" alt="Dash Cytoscape">
  <img src="https://img.shields.io/badge/Deploy-Render-46E3B7?style=flat-square&logo=render&logoColor=111" alt="Render">
  <img src="https://img.shields.io/badge/License-MIT-7C8C9A?style=flat-square" alt="MIT License">
</p>

<br>

<a href="https://brief2space.onrender.com/">
  <img src="assets/readme/brief2space-tour.gif" alt="Brief2Space product walkthrough: conversation, programme, spatial editor and insights" width="96%">
</a>

<sub>Explore the live application · The walkthrough above is an animated sequence of application screenshots.</sub>

</div>

---

## The idea

Architectural briefs usually begin as unstructured descriptions: a building type, users, activities, spaces, and a set of design intentions. Turning that information into a coherent room schedule—and then understanding how those rooms should relate—takes time and repeated iteration.

**Brief2Space is an AI-assisted early-design workspace** that helps an architect move from a written brief to a structured, reviewable spatial programme. It combines Gemini's language understanding with Python validation and interactive visualisation.

> **Design-support tool, not a compliance engine.** Generated room areas and adjacency recommendations are preliminary suggestions. They are not verified building-code, accessibility, fire-safety, structural, or engineering determinations. An architect must review all outputs.

## Explore the workflow

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>01 · Describe</h3>
      Start a project in the conversational architectural assistant. Explain the building, location, approximate capacity, activities and required spaces in natural language.
    </td>
    <td width="50%" valign="top">
      <h3>02 · Generate</h3>
      Gemini interprets the brief and proposes a structured draft programme with room names, estimated areas, functional zones and descriptions.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>03 · Review & approve</h3>
      Inspect the proposed spaces in the Programme workspace. Approval is an explicit architect action—not an automatic model decision.
    </td>
    <td width="50%" valign="top">
      <h3>04 · Explore relationships</h3>
      Generate adjacency recommendations for unique room pairs. Explore the spatial network and inspect each room's connections and rationales.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>05 · Understand the areas</h3>
      Review total, internal and external areas, zone distribution and adjacency category counts in the Insights workspace.
    </td>
    <td width="50%" valign="top">
      <h3>06 · Save & continue</h3>
      Export the project as JSON and reopen a saved project to continue reviewing the design programme.
    </td>
  </tr>
</table>

## Interface highlights

### Conversational architectural assistant

Ask for a new project, request an explanation, or describe a programme modification in everyday language. The application distinguishes questions from changes to the current programme.

### Spatial Editor v2

Explore the generated room network as an interactive graph. Filter relationship categories, change the graph layout, select a room and inspect its room-to-room connections.

<p align="center">
  <img src="assets/readme/spatial-editor.gif" alt="Brief2Space spatial relationship graph" width="88%">
</p>

### Programme review and insights

Review room areas and functional zones before approval. After adjacency generation, use the analytics view to understand area distribution and relationship categories.

## How adjacency is represented

Gemini proposes a relationship category and a short architectural rationale for each unique pair of approved spaces. Python checks that the referenced rooms exist and converts the categories into numeric values for the matrix and visualisation.

| Relationship | Encoded value | Interpretation |
|:--|--:|:--|
| **Strong** | `3` | A close functional connection is desirable |
| **Medium** | `2` | Convenient proximity may be useful |
| **Weak** | `1` | No strong proximity requirement |
| **Avoid** | `-1` | Direct adjacency may be undesirable |

**These values are categorical encodings, not measured architectural scores or distances.** The model proposes the categories; the numbers simply make them easier to display and process.

## System overview

```mermaid
flowchart LR
    A[Architectural brief] --> B[Dash conversation UI]
    B --> C[Google Gemini]
    C --> D[Structured programme JSON]
    D --> E[Pydantic validation]
    E --> F[Architect review & approval]
    F --> G[Gemini adjacency proposals]
    G --> H[Python reference validation]
    H --> I[Spatial Editor graph]
    H --> J[Area & relationship insights]
    I --> K[Project JSON export]
    J --> K
```

**Separation of responsibilities**

- **Gemini:** interprets natural language and proposes structured room and adjacency information.
- **Pydantic:** validates data shape, field types and allowed categories.
- **Python:** checks room references, derives area totals and prepares graph/analytics data.
- **Dash + Cytoscape + Plotly:** provide the interactive workspace and visual outputs.
- **Architect:** reviews the proposals and decides what belongs in the project.

## Technology

| Layer | Tools |
|:--|:--|
| Language | Python 3.11 |
| AI model | Google Gemini API (`google-genai`) |
| Application UI | Dash |
| Interactive network | Dash Cytoscape |
| Charts | Plotly |
| Data validation | Pydantic |
| Data handling | Pandas |
| Production server | Gunicorn |
| Deployment | Render Blueprint |

## Run locally

### 1. Clone the repository

```bash
git clone https://github.com/fawadsaleem-gif/Generative-AI-Brief2Space.git
cd Generative-AI-Brief2Space
```

### 2. Create and activate an environment

Python **3.11** is used by the Render Blueprint.

```powershell
conda create -n brief2space python=3.11 -y
conda activate brief2space
```

### 3. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 4. Configure Gemini

```powershell
Copy-Item .env.example .env
```

Add your own key to `.env`:

```dotenv
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
```

Keep `.env` private. Never commit API keys, paste them into public issues, or include them in screenshots.

### 5. Start the application

```powershell
python app.py
```

Open **http://127.0.0.1:8050** in your browser.

## Deploy on Render

The repository includes a `render.yaml` Blueprint. Connect the GitHub repository through **Render → New → Blueprint**, select the `main` branch, and review the service configuration.

The Blueprint configures:

- Python runtime `3.11.11`
- Build: `pip install -r requirements.txt`
- Start: `gunicorn app:server --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 120`
- Model: `gemini-3.5-flash-lite`
- Secret environment variable: `GEMINI_API_KEY` (must be supplied in Render)

Live application: **[brief2space.onrender.com](https://brief2space.onrender.com/)**

## Project structure

```text
Generative-AI-Brief2Space/
├── app.py                       # Dash application and callbacks
├── requirements.txt             # Python dependencies
├── render.yaml                  # Render deployment Blueprint
├── .python-version              # Runtime version
├── .env.example                 # Environment variable template
├── assets/
│   ├── style.css                # Application styling
│   └── readme/                  # README walkthrough GIFs
├── data/                        # Example architectural briefs
├── notebooks/                   # Learning and experiment notes
├── outputs/                     # Local project exports/state
├── src/
│   ├── conversation_engine.py   # Conversational project workflow
│   ├── gemini_client.py         # Gemini API connection
│   ├── space_programmer.py      # Space programme data models
│   ├── adjacency_generator.py   # AI adjacency generation
│   ├── adjacency.py             # Relationship matrix logic
│   ├── architectural_validator.py
│   ├── bubble_diagram.py
│   ├── classifier.py
│   ├── brief_parser.py
│   ├── report_generator.py
│   └── validator.py
└── tests/                       # Automated tests
```

## Validation

Run syntax compilation and the automated test suite:

```powershell
python -m compileall app.py src
pytest -q
```

For an end-to-end check, use a valid Gemini API key and verify the full workflow: create a project, review and approve its programme, generate adjacencies, inspect the spatial editor, open Insights, export JSON and reopen the saved project.

Gemini availability and API quotas can affect request completion. A successful local test does not guarantee uninterrupted third-party API availability.

## Current limitations

- Generated areas and adjacency recommendations require professional review.
- The relationship weights encode categories; they are not optimisation scores, distances or calibrated performance metrics.
- Results depend on the quality and completeness of the user brief and the model response.
- Gemini service availability and rate limits may temporarily interrupt generation.
- The application is intended for preliminary programming and exploration, not detailed design or regulatory approval.

## Contributing

Issues and suggestions are welcome. When reporting a problem, include the affected workflow step and a redacted error message. **Never include API keys, private project data or other secrets.**

## License

This project is distributed under the **MIT License**. See [`LICENSE`](LICENSE).

---

<div align="center">
  <strong>Brief2Space</strong><br>
  <sub>Turning architectural briefs into structured spatial thinking.</sub><br><br>
  <a href="https://brief2space.onrender.com/">Launch app</a> ·
  <a href="https://github.com/fawadsaleem-gif/Generative-AI-Brief2Space">View source</a>
</div>
