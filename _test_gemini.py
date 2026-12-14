from google import genai
from google.genai import types
import tomllib
from pathlib import Path

secrets = tomllib.loads((Path(".streamlit/secrets.toml")).read_text())
client = genai.Client(
    api_key=secrets["gemini_api_key"],
    http_options={"api_version": "v1beta"},
)

# Test a simple call with gemini-3.5-flash-lite
response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents="Say hello in one sentence.",
)
print("Model response:", response.text)
print("Done.")
