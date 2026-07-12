from pymongo import MongoClient


# first clean the text from job_description_raw, then update the job_description_clean field in the database

# --- Cleaning Function ---
def clean_extracted_text(raw_text: str) -> str:
    """Slices the raw text between known markers to extract just the job details."""
    clean_text = raw_text
    
    start_marker = "Join now"
    if start_marker in clean_text:
        clean_text = clean_text.split(start_marker, 1)[1]
    
    # Using end marker to slice the text and remove any content after it
    end_marker = "Seniority level"
    if end_marker in clean_text:
        clean_text = clean_text.split(end_marker, 1)[0]
        
    return clean_text.strip()

# --- 2. Database Connection ---
client = MongoClient('mongodb://localhost:27017/')
db = client['job_automation_db']
jobs_collection = db['linkedin_jobs']

def run_backfill():
    print("Starting data backfill...")
    
    # Find every job in the database that has raw text
    jobs_to_update = list(jobs_collection.find({"job_description_raw": {"$ne": None}})) # {"$ne": None} means "Not Equal to None"
    
    if not jobs_to_update:
        print("No jobs found with raw text to clean.")
        return

    updated_count = 0
    
    # Loop through the raw descriptions, clean the text, and update the database
    for job in jobs_to_update:
        job_id = job['_id']
        raw_text = job['job_description_raw']
        
        # Pass it through cleaning function
        new_clean_text = clean_extracted_text(raw_text)
        
        # Update ONLY the clean text field in MongoDB
        jobs_collection.update_one(
            {"_id": job_id},
            {"$set": {"job_description_clean": new_clean_text}}
        )
        updated_count += 1
        print(f"Reprocessed Job ID: {job_id}")

    print(f"\n✅ Successfully backfilled {updated_count} jobs with the new clean text!")

if __name__ == '__main__':
    run_backfill()