# API Keys Setup

This guide explains how to get each optional API key used by SignalBrief and where to put it in `.env`.

## Overview

SignalBrief can run with Ollama only, but these optional integrations unlock extra functionality:

- `GEMINI_API_KEY` for faster cloud LLM responses
- `TAVILY_API_KEY` for live web search and competitor signals
- `NOTION_API_KEY` and `NOTION_DATABASE_ID` for writing briefs to Notion
- `LANGCHAIN_API_KEY` for LangSmith tracing

## Ollama

Ollama does **not** require an API key.

You only need:

- Ollama installed
- the configured models pulled locally

Example `.env` values:

```bash
OLLAMA_CHAT_MODEL=qwen2.5:7b-instruct
OLLAMA_EMBED_MODEL=nomic-embed-text
OLLAMA_BASE_URL=http://localhost:11434
```

## Gemini

Use Gemini if you want faster LLM responses than Ollama for chat generation.

### Steps

1. Go to [Google AI Studio](https://aistudio.google.com/).
2. Sign in with the Google account you want to use.
3. Open the API keys page.
4. Click **Create API key**.
5. Copy the generated key.

### `.env`

```bash
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-2.0-flash
```

## Tavily

Use Tavily for live web search and competitor-signal retrieval.

### Steps

1. Go to [Tavily](https://tavily.com/).
2. Create an account or sign in.
3. Open the dashboard.
4. Generate an API key.
5. Copy the key.

### `.env`

```bash
ENABLE_TAVILY=true
TAVILY_API_KEY=your_key_here
```

If no Tavily key is set, SignalBrief falls back to the local competitor signals dataset.

## Notion

Use Notion if you want the frontend button to publish the current brief directly into a Notion database.

### Part 1: Create the integration key

1. Go to [Notion Integrations](https://www.notion.so/profile/integrations).
2. Click **New integration**.
3. Name it something like `SignalBrief`.
4. Choose the workspace where you want to publish briefs.
5. Save the integration.
6. Copy the **Internal Integration Secret**.

### Part 2: Create or choose a target database

1. In Notion, create a database page or open an existing one.
2. Share that database with the new integration:
   - click **Share**
   - invite the integration you created

### Part 3: Get the database ID

1. Open the database page in Notion.
2. Copy the page URL.
3. The database ID is the long identifier in the URL.

### `.env`

```bash
ENABLE_NOTION=true
NOTION_API_KEY=your_integration_secret
NOTION_DATABASE_ID=your_database_id
```

## LangSmith

Use LangSmith if you want prompt and trace observability for debugging.

### Steps

1. Go to [LangSmith](https://smith.langchain.com/).
2. Sign in or create an account.
3. Open **Settings**.
4. Generate an API key.
5. Copy the key.
6. Choose or create a project name.

### `.env`

```bash
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your_key_here
LANGCHAIN_PROJECT=signalbrief
```

## Recommended Minimal Config

If you want the simplest working setup:

- required: Ollama
- optional: Tavily

If you want the smoothest demo setup:

- Ollama for embeddings
- Gemini for chat generation
- Tavily for live search
- Notion for publishing

## Example Optional Block

```bash
GEMINI_API_KEY=
GEMINI_MODEL=gemini-2.0-flash

ENABLE_TAVILY=false
TAVILY_API_KEY=

ENABLE_NOTION=false
NOTION_API_KEY=
NOTION_DATABASE_ID=

LANGCHAIN_TRACING_V2=false
LANGCHAIN_API_KEY=
LANGCHAIN_PROJECT=signalbrief
```

