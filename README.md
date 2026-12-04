# Automated Website Article Publisher

Publishes 4 original articles daily across SmartTools Hub and TemplivoX, and cross-posts each article to DEV.to with the original website URL set as the canonical URL.

## Pakistan-time schedule
- 08:00 — SmartTools Hub
- 12:00 — TemplivoX
- 16:00 — SmartTools Hub
- 20:00 — TemplivoX

GitHub Actions scheduled workflows may start a little later than the cron time.

## Each run
1. Gemini checks which text-generation models are available to the API key, then tries supported models in priority order with automatic retries and fallbacks. It writes one original evergreen article.
2. The article is added to the selected website's `blog/` folder.
3. A custom vertical 2:3 cover graphic is uploaded.
4. The website blog index and sitemap are updated.
5. The article is published to DEV.to with `canonical_url` pointing to the original website article.
6. Successful titles and publishing slots are saved to reduce duplicates.

Existing homepages and current tools/templates are not overwritten.

## Required GitHub Actions secrets
In Settings > Secrets and variables > Actions, add:

- `GEMINI_API_KEY` — Google AI Studio API key used to generate articles.
- `GITHUB_CONTENT_TOKEN` — fine-grained GitHub token with Contents Read and write access to both `Smart-Tools-Hub` and `TemplivoX`.
- `DEVTO_API_KEY` — DEV.to API key from Settings > Extensions > DEV Community API Keys.

No Pinterest API credentials or Pinterest app approval are required for this DEV.to workflow. Gemini model selection is automatic: the script queries the models available to the supplied API key and falls back across supported text models if a model is unavailable or temporarily rate-limited. A valid Gemini API key and enabled API access are still required.

Never put API keys or tokens in source code, workflow files, screenshots, or commits.

## DEV.to publishing
The workflow verifies the DEV.to key using `GET /api/users/me`, then publishes each article through `POST /api/articles`. It uses up to four tags, a public cover-image URL, and the original website article URL as `canonical_url`. The original website remains the canonical source.

## Test
Open Actions > DEV.to Article Publisher > Run workflow. Choose a website and keep `dry_run` enabled for a preview. After checking the log, run again with `dry_run` disabled to publish one test article and its DEV.to cross-post.

## Important
Automated publishing does not guarantee search rankings or website traffic. Articles should be useful, accurate, distinct, and relevant to the target audience. Check the first few posts on DEV.to and your websites before leaving the schedule unattended.


## Pinterest OAuth demo (for Standard Access video)

A local personal-use demo is available in `pinterest_demo.py`. It demonstrates the real Pinterest OAuth authorization-code flow, lists the authenticated user's boards, and can publish a test Pin using a public 2:3 image URL.

### Setup
1. In the Pinterest app settings, register this exact redirect URI: `http://localhost:8765/callback`.
2. Install dependencies: `pip install -r requirements.txt`.
3. Set environment variables `PINTEREST_CLIENT_ID` and `PINTEREST_CLIENT_SECRET` (never put them in source code).
4. Run `python pinterest_demo.py` and click **Connect Pinterest account**.
5. Approve the requested `boards:read`, `boards:write`, `pins:read`, and `pins:write` scopes, select a board, and publish a test Pin with a public image URL.
6. Record the real authorization and publishing flow for the Standard Access review video. Do not fake or edit in a successful publish if the API rejects it.

The demo binds only to localhost and stores its token in `.pinterest_token.json`, which is excluded by `.gitignore`. Never commit or share this file. The GitHub Actions publishing workflow remains separate and continues to use repository Actions secrets.

## Pinterest Pins (optional)
After each article and DEV.to cross-post succeeds, the workflow can also create a standard Pinterest Pin using the same vertical 2:3 cover image and link it to the original article.

Add these repository Actions secrets to enable Pinterest:
- `PINTEREST_ACCESS_TOKEN` — a Pinterest user OAuth access token authorized with `pins:write`.
- `PINTEREST_BOARD_ID` — the ID of the Pinterest board where Pins should be published.

The Pinterest app's App ID and App Secret are not access tokens; they are used during OAuth authorization to obtain the user access token. Do not paste secrets into source code or chat. If either Pinterest secret is absent, Pinterest publishing is skipped and the existing website + DEV.to publishing continues normally.

Pinterest Trial access may limit created Pins to the app owner/test account; it does not guarantee public distribution. The access token expires, so it must be renewed through Pinterest OAuth when expired and the Actions secret updated. The workflow does not yet rotate or store OAuth refresh tokens automatically.
