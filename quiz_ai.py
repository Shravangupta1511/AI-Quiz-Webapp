import os
from dotenv import load_dotenv
from groq import Groq
import json
import re

# Load environment variables
load_dotenv()

# Get API key from .env
api_key = os.getenv("GROQ_API_KEY")

# Initialize client
client = Groq(api_key=api_key)


def generate_quiz(topic, noOfQues):

    prompt = f"""
Generate {noOfQues} MCQ questions on topic '{topic}'.

Return ONLY JSON array like this:

[
 {{
  "question": "Question text",
  "options": ["A","B","C","D"],
  "answer": 0
 }}
]

Rules:
- options must be 4
- answer = index of correct option (0-3)
- return JSON only
"""

    response = client.chat.completions.create(
        messages=[{"role": "user", "content": prompt}],
        model="llama-3.3-70b-versatile"
    )

    quiz_text = response.choices[0].message.content

    # Extract JSON safely
    match = re.search(r"\[.*\]", quiz_text, re.DOTALL)

    if not match:
        print("AI Response:", quiz_text)
        return []

    json_text = match.group()

    quiz_data = json.loads(json_text)

    return quiz_data