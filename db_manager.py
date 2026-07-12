import re
from bs4 import BeautifulSoup
from pymongo import MongoClient
from datetime import datetime

client = MongoClient('mongodb://localhost:27017/')
db = client['job_automation_db']
jobs_collection = db['linkedin_jobs']

def extract_and_store_jobs(email_data_list):
    """
    Parses HTML email bodies, extracts LinkedIn job URLs, 
    groups them to find the best job title, and upserts them into MongoDB.
    """
    new_jobs_found = 0
    total_links_processed = 0
    
    print("\n--- Starting Database Extraction ---")
    
    for email in email_data_list:
        soup = BeautifulSoup(email['html_body'], 'html.parser')
        links = soup.find_all('a', href=True)
        
        jobs_dict = {}
        
        for link in links:
            url = link['href']
            
            if "/jobs/view/" in url:
                total_links_processed += 1
                match = re.search(r'/jobs/view/(\d+)', url)
                
                if match:
                    job_id = match.group(1)
                    raw_text = link.get_text(separator=" ", strip=True)
                    
                    # Initialize the job in dictionary if it haven't seen it yet
                    if job_id not in jobs_dict:
                        jobs_dict[job_id] = {
                            "title": "Title Pending - To be scraped",
                            "clean_url": f"https://www.linkedin.com/jobs/view/{job_id}/"
                        }
                    
                    #  ignore empty strings, massive paragraphs, or generic button text
                    if raw_text and len(raw_text) < 120 and raw_text.lower() not in ["view job", "apply", "see job", "view"]:
                        jobs_dict[job_id]["title"] = raw_text

        # Now that it has the titles, loop through dictionary and insert them
        for job_id, job_info in jobs_dict.items():
            job_document = {
                "$setOnInsert": {
                                "_id": job_id,
                                "title": job_info["title"],
                                "url": job_info["clean_url"],
                                "source_email_date": email['date'],
                                "status": "new",
                                "time_of_generation": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                "llm_decision": None
                                }
                            }
            
            result = jobs_collection.update_one(
                {"_id": job_id}, 
                job_document, 
                upsert=True
            )

            if result.upserted_id:
                new_jobs_found += 1
                # Truncate the title for a cleaner terminal output
                display_title = job_info['title'][:40] + "..." if len(job_info['title']) > 40 else job_info['title']
                print(f"✅ New Job Added: {job_id} | {display_title}")

    print("-" * 34)
    print(f"Total raw links processed: {total_links_processed}")
    print(f"Brand new unique jobs added to DB: {new_jobs_found}")