# Deploy Mini Courier Planner to Vercel

This project keeps `python app.py` for local use and also provides Vercel's file-based Python Functions:

- `GET /api/sample` → `api/sample.py`
- `POST /api/plan` → `api/plan.py`
- `/` → static `web/index.html`, routed by `vercel.json`

Each API file exposes a `handler` subclass of `BaseHTTPRequestHandler` for Vercel's file-based function detection. The serverless handlers call the same validation, planning algorithms and sample dataset as the local server. Python 3.13 is selected in `.python-version`. The API uses the Python standard library, so no third-party packages or `requirements.txt` are needed.

## Deploy using GitHub and the Vercel dashboard

1. Push the entire project folder to a GitHub repository.
2. Sign in to Vercel and choose **Add New → Project**.
3. Import the project repository. If the project is inside a larger repository, set **Root Directory** to `Mini_Courier-Planner`.
4. Choose **Other** as the framework preset if Vercel does not select it automatically.
5. Leave **Build Command** and **Output Directory** unset; this project has no frontend build step.
6. Deploy. Vercel reads `vercel.json`, detects the Python files in `api/`, and routes `/` to the dashboard.
7. Test the deployed page and API:
   - Open your deployment URL.
   - Open `<deployment-url>/api/sample` and confirm sample JSON appears.
   - Use the dashboard's **Run route planner** button to verify the plan request works.

## Deploy using the Vercel CLI

Install Node.js first, then from the project directory:

```powershell
npx vercel
```

Follow the prompts to link or create a Vercel project. When the preview deployment works, publish production with:

```powershell
npx vercel --prod
```

## Local development and tests

The normal local server still works:

```powershell
python app.py
```

Run the test suite, including the Vercel endpoint tests, with:

```powershell
python -m unittest discover -s tests -v
```

## Notes

- Each browser request sends the parcel list in its JSON body; the functions do not rely on process memory or a database.
- The functions are stateless, so browser edits are not saved after a page reload.
- The sample road network and distances are illustrative, not live maps.
- Vercel Python functions have hosting-plan execution and resource limits. The included sample benchmarks are small; keep uploaded requests within the validation limits.
- Do not add secrets to the repository. This project currently needs no environment variables.

See Vercel's current documentation for [Python Functions](https://vercel.com/docs/functions/runtimes/python) and [file-based Python functions in `/api`](https://vercel.com/docs/functions/runtimes/python/api-directory).
