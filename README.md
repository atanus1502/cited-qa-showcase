# Cited question answering: code sample

Three small pieces from a larger private project: an AI agent that answers questions from a big collection of text,
cites the passage it used, and says "I don't know" when the source has no answer.

The full project works on show transcripts, so citations here are an episode and a time. For PDFs, the same idea
becomes a document and a page.

## What is here

| File | What it does |
| --- | --- |
| `search.py` | Finds the best passages with fast local keyword search, and reads the full text around them |
| `evidence.py` | Checks that a quote really appears in the source, and that a citation points at the right place |
| `scoring.py` | Scores answers so that a wrong guess costs more than "I don't know" |
| `demo.py` | Runs all three on a small invented example |

## Try it

Needs Python 3.10 or later. The demo has no other dependencies, needs no API key and costs nothing.

```
python demo.py
```

To run the tests:

```
pip install -r requirements-dev.txt
python -m pytest
```

## Design choices worth a look

- **Quotes are checked by code, not by AI.** An invented quote is rejected before it can be used as evidence.
- **Right words, wrong time.** If a quote is real but its timestamp is wrong, the check finds it and corrects the time.
- **Declining is a valid answer.** It scores zero when the answer was there and full marks when it was not.
- **Keyword search has limits.** It can miss a passage that uses different words from the question. Meaning-based
  (vector) search is the usual next step if testing shows that happening.

## What is not here

This is a simplified extract, not the full system. The agent, AI prompts, question building, AI grader, test results
and source transcripts stay private. PDF reading is not part of this sample. The sample data is invented.

## Use

Shared for review only. All rights reserved.
