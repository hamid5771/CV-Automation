from pymongo import MongoClient

client = MongoClient('mongodb://localhost:27017/')
db = client['job_automation_db']

result = db['linkedin_jobs'].update_many(  # update_many(filter, update_operations, upsert=False)
    {"status": "scraped"}, # filter: only update jobs that are currently marked as "scraped"

    { "$set": { # update operations: set the status back to "new", clear out job_description fields, and remove the company field
            "status": "new", 
            "job_description": None,
            "job_description_raw": None,
            "job_description_clean": None
        },
        "$unset": {  # $unset means "remove this field from the document"
            "company": ""
        }
    }
)

print(f"✅ Successfully reset {result.modified_count} jobs back to 'new'!")