# Hugging Face Space Deployment Note

MigrationLens can be deployed as a Streamlit Space.

Use `app.py` as the Streamlit entrypoint and install `requirements.txt`. The included Dockerfile runs:

```bash
streamlit run app.py --server.address 0.0.0.0 --server.port 7860
```

Do not configure `GEMINI_API_KEY` unless optional LLM explanation enhancement is desired.
