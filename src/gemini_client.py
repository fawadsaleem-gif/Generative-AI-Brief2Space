import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors


load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:

    raise ValueError(
        "GEMINI_API_KEY not found in .env"
    )


client = genai.Client(
    api_key=api_key
)


MODEL = "gemini-3.5-flash-lite"


def generate_with_retry(
    prompt,
    max_retries=3
):

    for attempt in range(max_retries):

        try:

            print("\nConnecting to Gemini...")

            response = client.models.generate_content(

                model=MODEL,

                contents=prompt,

                config={
                    "response_mime_type": "application/json"
                }
            )

            if not response.text:

                raise ValueError(
                    "Gemini returned an empty response."
                )

            print("Gemini response received!")

            return response.text

        except errors.ClientError as error:

            if error.code == 429:

                if attempt == max_retries - 1:

                    raise RuntimeError(
                        "Gemini rate limit exceeded."
                    ) from error

                wait_time = 15 * (attempt + 1)

                print(
                    f"Rate limit reached. "
                    f"Retrying in {wait_time} seconds..."
                )

                time.sleep(wait_time)

            else:

                raise

    raise RuntimeError(
        "Gemini request failed."
    )
