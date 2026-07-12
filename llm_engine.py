import os
import time
from google import genai
from google.genai import types
import ollama
from dotenv import load_dotenv


# Load the secrets from the .env file
load_dotenv()

def ask_gemini(system_prompt, user_prompt):
    """Sends a prompt to the Gemini Cloud API with automatic rate-limit handling."""
    model_name = "gemini-2.0-flash-lite" 
    client = genai.Client()
    
    max_retries = 3
    
    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                ),
            )
            
            return {
                "text": response.text,
                "metadata": {
                    "environment": "Cloud",
                    "provider": "Google",
                    "model": model_name
                }
            }
            
        except Exception as e:
            error_message = str(e)
            
            # Check if it's a Rate Limit (429) Error
            if "429" in error_message or "RESOURCE_EXHAUSTED" in error_message:
                wait_time = 15 # seconds
                print(f"⚠️ Rate limit hit. Pausing for {wait_time} seconds before retrying (Attempt {attempt + 1}/{max_retries})...")
                time.sleep(wait_time)
            else:
                # If it's a different error, print it and stop trying
                print(f"❌ Gemini API Error: {error_message}")
                return None
                
    print("❌ Failed after multiple retries due to rate limits.")
    return None

def ask_ollama(system_prompt, user_prompt):
    """Sends a prompt to a local Ollama engine and returns text + metadata."""
    try: 
        # (e.g., "qwen3.5:9b", "gemma4:e4b", "lfm2.5-thinking:1.2b")
        local_model = "qwen3.5:9b" 
        
        response = ollama.chat(model=local_model, messages=[
            {
                'role': 'system',
                'content': system_prompt
            },
            {
                'role': 'user',
                'content': user_prompt
            }
        ])
        
        return {
            "text": response['message']['content'],
            "metadata": {
                "environment": "Local",
                "provider": "Ollama",
                "model": local_model
            }
        }
        
    except Exception as e:
        print(f"❌ Ollama Error: {e}")
        print("💡 Make sure the Ollama app is currently running on your computer!")
        return None

def draft_cover_letter(company_name, job_description, engine="gemini") -> dict | None:
    """The Router: Builds the prompt and sends it to the chosen LLM."""
    try:
        print(f"Routing application for {company_name} to {engine.upper()} engine...")
    
        system_prompt = """
        You are an expert technical recruiter and copywriter. 
        Your goal is to write highly tailored, professional, and concise cover letters.
        Do not use generic buzzwords. Keep it under 3 paragraphs.
        """
        
        user_prompt = f"""
        Please write a cover letter for the following job description at {company_name}:
        
        JOB DESCRIPTION:
        {job_description}
        """
    
        # The Routing Logic
        if engine == "gemini":
            result = ask_gemini(system_prompt, user_prompt)
        elif engine == "ollama":
            result = ask_ollama(system_prompt, user_prompt)
        else:
            print("Unknown engine choice.")
            return None
            
        return result
    except Exception as e:
        print(f"❌ Error in draft_cover_letter: {e}")
        return None
    
# --- Quick Test ---
if __name__ == '__main__':

    test_desc = """ABS is seeking an exceptional Junior Data Scientist to join us full-time on our Artificial Intelligence (AI) Practice Team,
      Europe. In this role, you will support AI consulting engagements focused on policy, data, and document-centric solutions by preparing,
        analyzing, and modeling client data as part of a multidisciplinary delivery team."""
    
    output = draft_cover_letter("ABS", test_desc, engine="ollama") 
    
    if output:
        print("\n" + "="*40)
        print("⚙️  EXECUTION METADATA")
        print("="*40)
        print(f"Environment : {output['metadata']['environment']}")
        print(f"Provider    : {output['metadata']['provider']}")
        print(f"Model       : {output['metadata']['model']}")
        print("="*40)
        
        print("\n--- GENERATED COVER LETTER ---")
        print(output['text'])