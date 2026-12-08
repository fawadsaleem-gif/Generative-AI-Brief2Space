<div align="center">

# Brief2Space
### Generative AI for early-stage architectural programming

**Turn a natural-language architectural brief into a structured, reviewable space programme and an explorable spatial network.**

<p>
  <a href="https://brief2space.onrender.com/"><img src="https://img.shields.io/badge/LAUNCH%20APP-Brief2Space-2F806D?style=for-the-badge&logo=render&logoColor=white" alt="Launch Brief2Space"></a>
  <a href="https://github.com/fawadsaleem-gif/Generative-AI-Brief2Space"><img src="https://img.shields.io/badge/GitHub-Source%20Code-263746?style=for-the-badge&logo=github" alt="GitHub repository"></a>
</p>

<p>
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white">
  <img src="https://img.shields.io/badge/LLM-Google%20Gemini-4285F4?logo=google">
  <img src="https://img.shields.io/badge/UI-Dash-119DFF">
  <img src="https://img.shields.io/badge/Data-Pydantic-E92063">
  <img src="https://img.shields.io/badge/Deployment-Render-46E3B7?logo=render&logoColor=black">
</p>

<p><em>AI-assisted early-stage planning · Human-reviewed outputs · Exportable project data</em></p>

</div>

---

## What is Brief2Space?

Brief2Space is a conversational architectural programming assistant. It helps transform an early design brief into a preliminary schedule of accommodation, review room requirements, explore adjacency recommendations and understand area distribution.

Describe a project in everyday language — for example, a community library in Barcelona for approximately 200 people — and Brief2Space prepares a structured draft for architectural review.

**The application is intended for early-stage exploration. Generated areas and spatial relationships are recommendations, not verified building-code compliance or construction documentation.**

## Explore the application

<p align="center">
  <a href="https://brief2space.onrender.com/">
    <img src="assets/readme/brief2space-tour.gif" alt="Brief2Space application walkthrough" width="900">
  </a>
</p>

<p align="center"><strong><a href="https://brief2space.onrender.com/">Open the live Brief2Space application →</a></strong></p>

## Explore the workflow

<p align="center">
  <img src="assets/readme/brief2space-workflow.gif" alt="Six-stage Brief2Space workflow" width="900">
</p>

| Stage | What happens |
|---|---|
| **01 · Describe** | The user describes the building, location, capacity, activities and required spaces in natural language. |
| **02 · Generate** | Gemini interprets the brief and proposes rooms, estimated areas, functional zones and descriptions. |
| **03 · Review & approve** | The architect inspects the proposed programme and explicitly approves the draft spaces. |
| **04 · Explore relationships** | The system generates adjacency recommendations for unique room pairs and explains the rationale. |
| **05 · Understand the areas** | The workspace presents total, internal and external areas, zone distribution and relationship counts. |
| **06 · Save & continue** | The project can be exported as JSON and reopened for further review. |

## Spatial relationship intelligence

The adjacency matrix expresses the recommended relationship between every pair of spaces. It provides a compact view of the spatial logic behind the network diagram.

<p align="center">
  <img src="assets/readme/adjacency-matrix-explainer.gif" alt="Animated adjacency matrix highlighting each room's relationships" width="900">
</p>

### Example relationship matrix

The example below uses seven spaces from a community library scenario. Each cell represents the recommendation for the row space in relation to the column space.

<p align="center">
  <img src="assets/readme/adjacency-matrix-example.png" alt="Seven-space adjacency relationship matrix" width="900">
</p>

| Relationship | Numeric encoding | Interpretation |
|---|---:|---|
| Strong | `3` | Close or direct connection is desirable. |
| Medium | `2` | Convenient proximity may be useful. |
| Weak | `1` | No strong proximity requirement. |
| Avoid | `-1` | Direct adjacency may be undesirable. |
| Same space | `—` | Diagonal cells represent a space compared with itself. |

The values are categorical encodings of the model's relationship labels. They are **not measured distances, probabilities or optimisation scores**. They make the relationships easier to display, filter and analyse.

### Spatial editor

<p align="center">
  <img src="assets/readme/spatial-editor.gif" alt="Brief2Space spatial editor" width="900">
</p>

The spatial editor visualises rooms as nodes and their relationships as connections. Node colour indicates the functional zone; connection styling communicates the adjacency category. The graph is an exploratory diagram, not a dimensionally accurate floor plan.

## System architecture

<p align="center">
  <img src="assets/readme/system-architecture.png" alt="Brief2Space system architecture" width="900">
</p>

```mermaid
flowchart LR
    A[Architectural brief] --> B[System instruction]
    B --> C[Gemini interpretation]
    C --> D[Structured JSON]
    D --> E[Pydantic schema validation]
    E --> F[Python application logic]
    F --> G[Space programme]
    F --> H[Adjacency relationships]
    G --> I[Dash workspace]
    H --> I
    I --> J[Review, visualise and export]
```

**Responsibility split**

- **Gemini:** interprets natural-language input, proposes structured room data and generates explanatory adjacency recommendations.
- **Pydantic:** validates the shape and declared types of structured responses.
- **Python:** performs deterministic calculations, checks references, prepares relationship data and creates exportable project state.
- **Dash and Plotly:** provide the conversational interface, programme views, spatial network and analytics.
- **Architect:** reviews and approves the generated programme and remains responsible for design decisions.

## AI concepts and application logic

### 1. System instruction

The system instruction defines the assistant's role, task boundaries and response expectations. It frames Brief2Space as an architectural programming assistant rather than a general-purpose chatbot.

Its responsibilities include:
- Interpret briefs in an architectural planning context.
- Extract project type, location, capacity and requested spaces when present.
- Distinguish explicit user requirements from additional suggestions.
- Return structured information in the format expected by the application.
- Explain assumptions and avoid presenting preliminary suggestions as verified compliance.

### 2. Prompt design and prompt chaining

The application separates the overall task into stages rather than asking the model to produce every output in one unstructured response.

```text
Natural-language brief
        ↓
Brief interpretation
        ↓
Space programme generation
        ↓
Structured response
        ↓
Validation and architect review
        ↓
Adjacency generation
        ↓
Spatial visualisation and insights
```

This staged approach makes the generated data easier to inspect and helps isolate errors between interpretation, programme generation and relationship generation.

### 3. Structured JSON generation

The model is asked to return machine-readable JSON for programme and adjacency data. This allows the application to pass model output into Python functions instead of relying on free-form text parsing.

Example programme object:

```json
{
  "project_type": "Community Library",
  "spaces": [
    {
      "name": "Reading Room",
      "area": 120,
      "zone": "Public",
      "description": "Main area for reading and quiet study",
      "status": "Required",
      "approved": false
    }
  ],
  "assumptions": [
    "Areas are preliminary planning estimates."
  ]
}
```

### 4. Pydantic schema validation

Pydantic models define the expected structure and types of the programme and adjacency responses.

Validation can check:
- Required fields and declared data types.
- Positive area values.
- Allowed functional-zone values.
- Allowed adjacency labels.
- Unexpected fields when strict model configuration is used.

**Schema validation is not architectural validation.** A structurally valid response can still contain unsuitable areas, incomplete requirements or poor design recommendations.

### 5. Input and output safeguards

The application separates model interpretation from deterministic checks. Structured outputs are validated before they are used by downstream application logic. Required spaces, room references and duplicate names can be checked in Python.

A production deployment should also apply provider-supported moderation and additional server-side input/output controls appropriate to its intended users. These safeguards should not be confused with building-code verification.

### 6. Deterministic calculations

Python is responsible for arithmetic and data operations that should not depend on generative model judgement, including:
- Approved programme area totals.
- Internal and external area separation.
- Functional-zone area distribution.
- Adjacency pair counts.
- Room-reference and duplicate checks.
- JSON project export.

### 7. Adjacency modelling

The model proposes a categorical relationship and a reason for each unique pair of spaces. The application maps the category to a numeric encoding for matrix and graph visualisation.

For `n` spaces, a complete set of unique unordered pairs contains:

```text
n × (n - 1) / 2
```

For seven spaces, that produces 21 unique relationships.

### 8. Evaluation and regression testing

A reliable evaluation workflow can use:
- A test dataset of architectural briefs with expected key requirements.
- Prompt iteration based on observed omissions or incorrect classifications.
- Regression tests to check that prompt or code changes do not break previous cases.
- Set comparison for room lists and relationships where order is not meaningful.
- Evaluation scores for requirement coverage and structured-output validity.

Generated design recommendations still require qualitative architectural review; a single numeric score cannot establish design quality.

## Key capabilities

| Capability | Description |
|---|---|
| Conversational brief input | Describe an architectural project in natural language. |
| Space programme generation | Generate rooms with areas, zones and descriptions. |
| Required and suggested spaces | Separate requested spaces from additional model suggestions. |
| Architect approval | Keep approval as an explicit user action. |
| Adjacency recommendations | Generate categorical relationships and rationales for room pairs. |
| Spatial editor | Explore the relationship network visually. |
| Area insights | Review total, internal, external and zone-based areas. |
| Project persistence | Export and reopen project JSON. |

## Technology stack

| Layer | Technology |
|---|---|
| Language | Python |
| Generative AI | Google Gemini API (`google-genai`) |
| Application interface | Plotly Dash |
| Visualisation | Plotly |
| Data validation | Pydantic |
| Data exchange | JSON |
| Environment configuration | `python-dotenv` |
| Application server | Gunicorn |
| Hosting | Render |

## Run locally

### 1. Clone the repository

```bash
git clone https://github.com/fawadsaleem-gif/Generative-AI-Brief2Space.git
cd Generative-AI-Brief2Space
```

### 2. Create and activate an environment

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure the API key

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key
```

Do not commit `.env` or expose API keys in source code, screenshots or public logs. The repository's `.env.example` is a template only.

### 5. Start the application

```bash
python app.py
```

Open the local address printed in the terminal.

## Deployment

The application is configured for deployment on Render. The repository includes a `render.yaml` Blueprint configuration.

Live application: **[brief2space.onrender.com](https://brief2space.onrender.com/)**

Set `GEMINI_API_KEY` as a secret environment variable in the Render service dashboard. Never store the key in `render.yaml` or Git.

## Repository structure

```text
Generative-AI-Brief2Space/
├── app.py
├── generate_programme.py
├── generate_adjacency.py
├── render.yaml
├── requirements.txt
├── .env.example
├── assets/
│   ├── style.css
│   └── readme/
│       ├── brief2space-tour.gif
│       ├── brief2space-workflow.gif
│       ├── adjacency-matrix-explainer.gif
│       ├── adjacency-matrix-example.png
│       ├── spatial-editor.gif
│       └── system-architecture.png
├── data/
├── outputs/
├── notebooks/
├── src/
│   ├── adjacency.py
│   ├── adjacency_generator.py
│   ├── architectural_validator.py
│   ├── brief_parser.py
│   ├── classifier.py
│   ├── conversation_engine.py
│   ├── gemini_client.py
│   ├── report_generator.py
│   ├── space_programmer.py
│   └── validator.py
└── tests/
```

## Scope and limitations

- Space areas are preliminary estimates and depend on brief completeness and model output.
- Adjacency categories are qualitative recommendations, not measured spatial distances.
- A relationship matrix or network graph does not determine a floor plan or guarantee circulation quality.
- Schema validation checks data structure and declared constraints, not building regulations.
- Generated content must be reviewed by a qualified architect and checked against applicable local requirements.
- Availability and response speed depend on the Gemini API model, quotas and hosting resources.

## Roadmap

- [x] Conversational architectural brief interface
- [x] Gemini-powered programme generation
- [x] Structured JSON response handling
- [x] Pydantic schema validation
- [x] Required and suggested space distinction
- [x] Explicit programme approval
- [x] Adjacency relationship generation
- [x] Spatial relationship visualisation
- [x] Area and relationship insights
- [x] JSON project export and reopening
- [ ] Expanded benchmark dataset and automated evaluation suite
- [ ] More extensive moderation and production safety controls
- [ ] Deeper architectural constraints and code-aware checking

## License

See the [LICENSE](LICENSE) file in this repository.

---

<div align="center">

**Brief2Space**  
*An AI-assisted bridge between architectural briefs and spatial thinking.*

[Launch application](https://brief2space.onrender.com/) · [View source code](https://github.com/fawadsaleem-gif/Generative-AI-Brief2Space)

</div>
