from datetime import datetime
import time
import re
from playwright.sync_api import sync_playwright
from pymongo import MongoClient

# --- Database Connection ---
client = MongoClient('mongodb://localhost:27017/')
db = client['job_automation_db']
jobs_collection = db['linkedin_jobs']

def clean_extracted_text(raw_text: str) -> str:
    """Slices the raw text between known markers to extract just the job details."""
    try:
        clean_text = raw_text
        
        # Slice off the top (Cookie banners, nav bars, etc.)
        start_marker = "Join now" # look for "Join now" and keep everything AFTER it.
        if start_marker in clean_text:
            
            clean_text = clean_text.split(start_marker, 1)[1]
        
        # Slice off the bottom (Footer, related jobs, etc.)  
        end_marker = "Seniority level" # look for "Seniority level" and keep everything BEFORE it.
        if end_marker in clean_text:
            # [0] grabs the first half.  ...... (0) split(0|Keyword|1)split .......(1)
            clean_text = clean_text.split(end_marker, 1)[0]
            
        return clean_text.strip()
    
    except Exception as e:
        print(f"Error cleaning extracted text: {e}")
        return raw_text  # Return the original text if something goes wrong

def number_of_applicant(text: str) -> int:
    """Extracts the number of applicants from the job description text."""
    try:
        # This regex looks for: 
        # ([\d,]+) -> One or more digits or commas (e.g., "157" or "1,200")
        # \s+      -> One or more spaces
        # applicant-> The word "applicant" (handles both singular and plural)
        match = re.search(r'([\d,]+)\s+applicant', text, re.IGNORECASE)
        
        if match:
            # Grab just the number part (Group 1)
            raw_number = match.group(1)
            
            # Remove commas if it's a big number (e.g., "1,200" -> "1200")
            clean_number = raw_number.replace(",", "")
            
            # Convert to an integer so can be sorted by it
            return int(clean_number)
            
    except Exception as e:
        print(f"Error extracting number of applicants: {e}")
        
    return None

def scrape_linkedin_jobs():
    """Finds 'new' jobs in DB, scrapes their full details, and updates the DB."""
    
    new_jobs = list(jobs_collection.find({"status": "new"}))
    
    if not new_jobs:
        print("No new jobs to scrape!")
        return

    print(f"Found {len(new_jobs)} new jobs to scrape. Starting Playwright...")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()

        for job in new_jobs:
            job_id = job['_id']
            url = job['url']
            print(f"\nScraping Job ID: {job_id}")

            try:
                page.goto(url, timeout=30000)
                page.wait_for_selector("h1", timeout=10000)
                time.sleep(2)

                # Exact Job Title & Company
                title_locator = page.locator("h1").first
                exact_title = title_locator.inner_text().strip() if title_locator.count() > 0 else job['title']

                company_locator = page.locator("a.topcard__org-name-link").first
                if company_locator.count() == 0:
                     company_locator = page.locator("a.topcard__flavor--black-link").first
                company_name = company_locator.inner_text().strip() if company_locator.count() > 0 else "Unknown Company"

                # Click the "Show more" button so the text physically loads on the page
                try:
                    more_button = page.locator("button.show-more-less-html__button").first
                    if more_button.is_visible(timeout=3000):
                        more_button.click(force=True)
                        time.sleep(1) 
                except Exception:
                    pass # Button not found, proceed anyway

                # Extract the RAW text and CLEAN it
                raw_text = page.locator("body").inner_text().strip()
                
                clean_text = clean_extracted_text(raw_text)

                #Save BOTH versions to MongoDB
                jobs_collection.update_one(
                    {"_id": job_id},
                    {
                        "$set": {
                            "title": exact_title,
                            "company": company_name,
                            "job_description_raw": raw_text,       # Keep for debugging/safety
                            "job_description_clean": clean_text,   # The one we will send to the LLM
                            "status": "scraped",
                            "number_of_applicants": number_of_applicant(raw_text),
                            "time_of_scrape": datetime.now().strftime("%Y-%m-%d %H:%M:%S") 
                        },
                        "$unset": {
                            "job_description": "" # remove the failed_scraping field if it exists
                        }
                    }
                )
                
                
                print(f"✅ Success! Updated DB: [{company_name}] - {exact_title}")

            except Exception as e:
                print(f"❌ Failed to scrape {job_id}. Reason: {e}")
                jobs_collection.update_one({"_id": job_id}, {"$set": {"status": "failed_scraping"}})

            time.sleep(5)

        browser.close()
        print("\n--- Scraping Complete ---")

if __name__ == '__main__':
    scrape_linkedin_jobs()