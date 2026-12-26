# NewsBot (Prototype)

A chatbot that answers questions about current affairs, with source links.

## Features
- News from RSS feeds and NewsData.io, stored in ChromaDB
- Semantic search over recent articles
- Off-topic filtering and query rewriting
- Answer checking against the retrieved articles
- Full-article reading with trafilatura
- Streamlit chat UI with automatic refresh

## Setup
1. `pip install -r requirements.txt`
2. Create a `.env` file:
   ```
   GEMINI_API_KEY=your_key
   NEWSDATA_API_KEY=your_key   # optional
   ```
3. `python -m streamlit run app.py`