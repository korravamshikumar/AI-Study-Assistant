# 📚 AI Study Assistant

A Streamlit app that gives students instant explanations, answers, and PDF
summaries using the **Google Gemini API**, with chat history saved locally
so you can pick up where you left off.

## Features

- **Chat / Q&A** — ask any study question and get a clear, step-by-step
  explanation.
- **PDF Summarizer** — upload lecture notes, slides, or a textbook chapter
  (PDF) and generate:
  - a quick summary
  - structured revision notes
  - a self-test quiz with an answer key
- **Persistent chat history** — every conversation is saved to a local
  SQLite database (`chat_history.db`), organized into sessions you can
  rename, revisit, or delete from the sidebar.
- **Model picker** — switch between Gemini Flash (fast) and Gemini Pro
  (most capable) right from the sidebar.

## Setup

1. **Install dependencies** (Python 3.9+):

   ```bash
   pip install -r requirements.txt
   ```

2. **Get a free Gemini API key** from
   [Google AI Studio](https://aistudio.google.com/apikey).

3. **Run the app**:

   ```bash
   streamlit run app.py
   ```

4. **Paste your API key into the sidebar field** when the app opens. It's
   kept only for your current browser session — it's never written to
   disk or included in the chat history.

## Project structure

```
study_assistant/
├── app.py            # Streamlit UI and app logic
├── config.py          # Fixed model name lives here (API key is entered in the UI)
├── db.py             # SQLite chat history storage
├── gemini_helper.py  # Gemini API wrapper (chat + summarization)
├── pdf_utils.py       # PDF text extraction
├── requirements.txt
└── README.md
```

## Notes

- The PDF summarizer needs a text-based PDF — scanned/image-only PDFs
  will need OCR first (extraction will show a warning if no text is found).
- Chat history persists across restarts because it's stored in
  `chat_history.db` in the project folder. Delete that file to reset
  everything.
