import google.generativeai as genai
import tomllib
from pathlib import Path

secrets = tomllib.loads((Path(".streamlit/secrets.toml")).read_text())
genai.configure(api_key=secrets["gemini_api_key"])

for m in genai.list_models():
    if "generateContent" in m.supported_generation_methods:
        print(m.name)
