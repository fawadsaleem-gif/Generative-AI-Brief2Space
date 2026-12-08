# Brief2Space

**Conversational architectural programming and spatial relationship exploration.**

Brief2Space is an AI-assisted early-stage design tool. It turns a natural-language architectural brief into a preliminary space programme, lets an architect review and approve the proposed spaces, generates adjacency recommendations, and presents the result in an interactive workspace.

> **Important:** Brief2Space supports early-stage programming only. Areas, room lists and adjacency recommendations are AI-generated design suggestions. They are not verified building-code, accessibility, fire-safety or engineering determinations. An architect must review all outputs.

## Features

- **Architectural conversation:** describe a new project, ask questions about the current project, and request programme changes in natural language.
- **Draft space programme:** generate spaces with estimated areas, functional zones, status and descriptions.
- **Architect approval:** review and approve the draft before adjacency planning becomes available.
- **Adjacency planning:** generate one relationship for each unique pair of approved spaces, with a category and rationale.
- **Interactive spatial editor:** explore the room network, filter relationship categories, and inspect a selected room's connections.
- **Programme insights:** review total, internal and external areas, zone distribution and relationship distribution.
- **Project persistence:** export project JSON and reopen a saved project.
- **Loading and error handling:** show request status and preserve the existing project when an AI request fails.

## Technology

- Python 3.11
- Dash and Dash Cytoscape
- Plotly
- Google Gemini API (`google-genai`)
- Pydantic
- Pandas
- Gunicorn (production server)

## Project structure

```text
Brief2Space/
├── app.py
├── requirements.txt
├── render.yaml
├── .python-version
├── .env.example
├── .gitignore
├── README.md
├── assets/
│   └── style.css
├── data/
│   └── test_briefs.json
├── notebooks/
├── outputs/
├── src/
│   ├── conversation_engine.py
│   ├── gemini_client.py
│   ├── space_programmer.py
│   ├── adjacency.py
│   ├── adjacency_generator.py
│   ├── architectural_validator.py
│   └── bubble_diagram.py
└── tests/
```

## Run locally (Windows PowerShell)

1. Open the project folder in VS Code.
2. Create/activate a Python 3.11 environment. For the existing Conda environment:

   ```powershell
   conda activate openai-course
   ```

3. Install dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

4. Create your local environment file:

   ```powershell
   Copy-Item .env.example .env
   ```

5. Open `.env` and add your Gemini API key:

   ```env
   GEMINI_API_KEY=your_actual_gemini_api_key
   GEMINI_MODEL=gemini-3.5-flash-lite
   ```

6. Start the app:

   ```powershell
   python app.py
   ```

7. Open <http://127.0.0.1:8050> in your browser.

Never commit `.env` or expose the Gemini API key in source code, screenshots, notebooks or GitHub.

## Deploy to Render

This repository includes a `render.yaml` Blueprint configuration.

1. Push the project files to a GitHub repository (the contents of this folder should be at the repository root).
2. In Render, choose **New → Blueprint** and connect the GitHub repository.
3. Review the service named `brief2space` and deploy it.
4. In the Render service's **Environment** settings, add `GEMINI_API_KEY` with your Gemini API key. The Blueprint marks it as a secret that must be supplied in Render; do not put the key in `render.yaml`.
5. Deploy/redeploy and open the Render-provided URL.

Render uses the production command:

```bash
gunicorn app:server --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 120
```

If you already have a Render service, you can instead connect it to this GitHub repository and set the same build command, start command and environment variables in its settings. Keep the Render service's Python version aligned with `.python-version` / `render.yaml`.

## How the workflow works

1. Describe the building/project brief in **AI Conversation**.
2. Brief2Space creates a **draft** space programme.
3. Review the proposed rooms in **Programme**. Approval is an explicit architect action.
4. After approval, the app requests adjacency recommendations for every unique room pair.
5. Explore connections in **Spatial Editor** and inspect room-specific explanations.
6. Review area and relationship summaries in **Insights**.
7. Export the project JSON or reopen a previously saved project.

## Adjacency categories

The numeric matrix encoding is a display/computation convention, not a measured architectural score:

| Category | Encoded value |
|---|---:|
| Avoid | -1 |
| Weak | 1 |
| Medium | 2 |
| Strong | 3 |

The Gemini model proposes the categories and reasons. Python validates the room references and creates the symmetric matrix. The numeric values simply encode the categories for visualisation and downstream calculations.

## Project-state rules

- A question about the current project should not change its programme.
- A requested programme modification creates a new draft and invalidates the previous approval and adjacency output, which must be reviewed again.
- Approval belongs to the architect, not the model.
- If generation fails, the current project should remain unchanged.
- Internal area excludes spaces classified as `External`; total programme area includes them.

## Testing and verification

Run syntax compilation:

```powershell
python -m compileall app.py src
```

Run automated tests:

```powershell
pytest -q
```

Then perform a local end-to-end check using a valid Gemini API key: create a project, review and approve its programme, generate adjacencies, inspect the spatial editor, switch to Insights, export JSON, and reopen the saved project.

**Deployment note:** automated tests and live Gemini/browser behaviour should be verified in the target environment before presenting the hosted app as production-tested. Gemini availability and free-tier limits can affect request completion.

## License

Add a license before allowing reuse or redistribution. Until one is selected, all rights remain with the project author(s).
