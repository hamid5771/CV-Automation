# 🤖 AI-Powered CV & Cover Letter Automation Pipeline

A fully automated, end-to-end data pipeline that extracts LinkedIn job alerts from Gmail, securely scrapes full job descriptions using headless browsers, and leverages Large Language Models (Cloud or Local) to generate highly tailored cover letters.

---

## 🏗️ System Architecture

This project is built using a decoupled, modular architecture with MongoDB serving as the central state manager. It follows the **ELT (Extract, Load, Transform)** data pattern and implements the **Router Pattern** for AI model selection.

The pipeline consists of three distinct phases:

### Phase 1: The Extractor (`gmail_reader.py`)
* Authenticates with the Google Gmail API via OAuth.
* Scans the inbox for unread LinkedIn job alert emails.
* Parses the HTML to extract unique Job IDs, Titles, and URLs.
* Loads the initial data into MongoDB with a `new` status, using strict idempotency (`$setOnInsert`) to prevent duplicate job entries.

### Phase 2: The Scraper (`scraper.py`)
* Queries MongoDB for jobs marked as `new`.
* Uses **Playwright** (Chromium) to bypass anti-bot login walls by scraping public, logged-out LinkedIn pages.
* Employs robust text-slicing (ELT) to capture both `job_description_raw` and `job_description_clean`.
* Extracts metadata (e.g., number of applicants) using Regular Expressions.
* Updates the MongoDB record to `scraped` and logs execution timestamps.

### Phase 3: The AI Engine (`llm_engine.py`)
* Acts as the "Recruiter and Writer."
* Implements a **Router Pattern** allowing seamless switching between Cloud AI (Google Gemini 2.0 Flash) and Local AI (Ollama/Llama3).
* Handles Cloud API rate limits via Exponential Backoff.
* Generates a concise, 3-paragraph tailored cover letter comparing the scraped job description against a master candidate profile.
* Returns structured execution telemetry (Environment, Provider, Model).

---

## 🛠️ Tech Stack & Prerequisites

* **Language:** Python 3.x
* **Package Manager:** `uv`
* **Database:** MongoDB (Local instance running on `mongodb://localhost:27017/`)
* **Browser Automation:** Playwright
* **AI Integrations:** `google-genai` SDK, `ollama` SDK
* **Secrets Management:** `python-dotenv`

### External Requirements
1. **Google Cloud Console:** A project with the Gmail API enabled and an OAuth `credentials.json` file.
2. **Gemini API Key:** (Optional) For cloud-based generation.
3. **Ollama:** (Optional) Installed and running locally for private, rate-limit-free AI generation.

---

## 🚀 Installation & Setup

### 1. Clone the repository and install dependencies

```bash
# Using uv for ultra-fast dependency resolution
uv pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib playwright pymongo python-dotenv google-genai ollama

# Install the Playwright browser binaries
uv run playwright install chromium
```

### 2. Configure Secrets

Create a `.env` file in the root directory and add your API keys:

```
GEMINI_API_KEY=your_gemini_api_key_here
```

### 3. Configure Google OAuth

Place your downloaded Google OAuth file into the `credentials/` folder.
Rename it to `credentials.json`.

### 4. Secure the Environment

Ensure your `.gitignore` file includes the following to prevent secret leaks:

```
.env
credentials/
token.json
__pycache__/
```

---

## 🏃‍♂️ How to Run the Pipeline

The pipeline is designed to be run sequentially as new job alerts arrive.

### Step 1: Fetch New Emails

```bash
uv run python gmail_reader.py
```

**Expected output:** Authenticates with Gmail, parses emails, and logs `✅ New Job Added` to the database.

### Step 2: Scrape Job Descriptions

```bash
uv run python scraper.py
```

**Expected output:** Launches Chromium, navigates to URLs, expands job details, slices text, and updates database to `scraped`.

### Step 3: Generate Applications

```bash
uv run python llm_engine.py
```

**Expected output:** Routes the scraped job data to the chosen LLM and generates a tailored cover letter with execution metadata.

---

## 🗄️ Database Schema

Data is stored in the `job_automation_db` database under the `linkedin_jobs` collection.

| Field | Type | Description |
|---|---|---|
| `_id` | String | The unique 10-digit LinkedIn Job ID. |
| `title` | String | The job title. |
| `company` | String | The hiring company. |
| `url` | String | The direct URL to the job posting. |
| `status` | String | Pipeline state: `new`, `scraped`, or `failed_scraping`. |
| `job_description_raw` | String | The complete, unsliced text of the webpage. |
| `job_description_clean` | String | The parsed, relevant job description. |
| `number_of_applicants` | Integer | Extracted applicant count. |
| `time_of_generation` | Datetime | When the job was added to the DB. |
| `time_of_scrape` | Datetime | When the scraper successfully ran. |
| `llm_decision` | String | Placeholder for future UI feedback loop. |

---

## 🔧 Database Utilities

* **`backfill_text.py`**: Retroactively applies new text-cleaning logic to existing raw data in the database without needing to re-scrape URLs.
* **`reset_db.py`**: Bulk-updates jobs from `scraped` back to `new` for testing and debugging purposes.