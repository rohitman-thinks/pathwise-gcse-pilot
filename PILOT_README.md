# Pathwise GCSE Pilot

## Start the website

From this folder, run:

```bash
python3 server.py
```

Then open `http://127.0.0.1:5175`.

The Tutor works immediately in curated curriculum mode. This mode covers common Year 8 and Year 9 questions across Maths, English, Science, Geography and GCSE choices.

## Enable the AI connection

Keep the API key on the server. Never add it to `script.js`, `pilot.js` or an HTML file.

```bash
export OPENAI_API_KEY="your-key"
python3 server.py
```

The server uses `gpt-5.4-mini` by default. To change the model:

```bash
export OPENAI_MODEL="gpt-5.4-mini"
```

If the AI service or network is unavailable, the student interface automatically returns to the curated Tutor.

For a remote student pilot, deploy this folder behind HTTPS on a managed host and set `HOST=0.0.0.0`. Do not expose the development server directly to the public internet. Add school-approved authentication and access controls before collecting any student data.

## Publish with Render

1. Create a new GitHub repository and upload this folder as the repository contents.
2. Create a Render account and choose **New > Blueprint**.
3. Connect the GitHub repository. Render will read `render.yaml` and create the web service.
4. When prompted for `OPENAI_API_KEY`, paste the key into Render's secret environment-variable field. Never add the key to GitHub or any project file.
5. Deploy the service. Render will provide a public HTTPS address ending in `.onrender.com`.

The included Blueprint sets the public host, start command, health check and Tutor model. The public address can be shared for an anonymous, supervised pilot. Add authentication before collecting student information or storing progress.

The pilot also limits AI Tutor traffic to 100 requests per hour across all visitors. Change `TUTOR_REQUESTS_PER_HOUR` in Render if the test group needs a different limit. This is a basic cost safeguard, not a replacement for authentication on a production service.

## Publish without an API key

The curated Tutor runs entirely in the browser, so the pilot can be published as a static GitHub Pages website without OpenAI billing or a Python server.

1. Create a public GitHub repository.
2. Upload the contents of this folder so that `index.html` is at the top level of the repository.
3. In the repository, open **Settings > Pages**.
4. Under **Build and deployment**, choose **Deploy from a branch**.
5. Select the `main` branch and the `/ (root)` folder, then save.
6. After publishing completes, open the public address shown on the Pages settings screen.

The `.nojekyll` file is included so GitHub publishes the existing files directly. The public version will use the curated Tutor. It will not call OpenAI unless the project is later moved to a server deployment and `OPENAI_API_KEY` is configured securely.

## Before inviting students

- Use anonymous pilot accounts or first names only.
- Obtain the school's approval and complete safeguarding and data-protection reviews.
- Ask teachers to validate the lesson and question content against the specification used by the school.
- Explain that Pathwise supports learning and does not replace teachers, careers advisers or official admissions guidance.
- Provide a visible route for reporting inaccurate, unsafe or confusing content.
- Review Tutor conversations only under an agreed school policy; do not collect them silently.

## Current pilot scope

- 64 checked practice questions across four subjects and four difficulty levels.
- Guided and student-selected difficulty modes.
- Curated Tutor answers for common topics, with optional AI expansion.
- No database or student authentication yet; progress resets when the page reloads.
