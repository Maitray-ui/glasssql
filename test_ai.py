import os
import time
from google import genai

client = genai.Client()

models = ["gemini-3.8-flash", "gemini-3.7-flash", "gemini-2.5-flash", "gemini-3.5-flash-lite"]

for model in models:
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=model,
                contents="Say hello in one short sentence."
            )
            print(f"WORKED with {model}: {response.text}")
            raise SystemExit
        except SystemExit:
            raise
        except Exception as e:
            print(f"{model}, attempt {attempt + 1} failed: {str(e)[:120]}")
            time.sleep(2 * (attempt + 1))
print("All models failed.")
