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

The demo runs on your own computer. It needs no API key or account, and costs nothing.

**1. Check that you have Python 3.10 or later**

| Mac or Linux | Windows |
| --- | --- |
| `python3 --version` | `py --version` |

If the command is not found or the version is older, install Python from
[python.org](https://www.python.org/downloads/), then open a new terminal window.

**2. Get the code**

On the GitHub page, choose **Code**, then **Download ZIP**, and unzip it. Or, if you use git:

```
git clone https://github.com/atanus1502/cited-qa-showcase.git
```

**3. Open a terminal in the folder**

Type `cd`, a space, then drag the unzipped folder into the terminal window and press Enter. If you used git:

```
cd cited-qa-showcase
```

**4. Run the demo**

| Mac or Linux | Windows |
| --- | --- |
| `python3 demo.py` | `py demo.py` |

There is nothing else to install. You should see this:

```
Indexed 6 passages from 2 episodes

1. SEARCH
   Question: How much did flour costs rise, and what did the bakery do about it?
   Best passage: Opening a second bakery, from 24s
   The biggest surprise was [flour.] [Flour] [costs] rose eighteen percent in one year, so we moved to a six month contract with the mill.

2. CHECK THE EVIDENCE
   Real quote: accepted (match 1.00)
   Invented quote: rejected (match 0.22)
   Citation points at the evidence: yes

3. SCORE FOUR POSSIBLE ANSWERS
   Correct and cited                       +1.2
   Declined, though the answer was there   +0.0
   Declined, and the source had no answer  +1.0
   Confident but wrong                     -1.0
```

The answers being scored are written in advance, so this shows how the checks work. It is not a live chatbot.

### If something goes wrong

| Message | What to do |
| --- | --- |
| `command not found: python` | Use `python3` instead of `python` |
| `can't open file ... demo.py` | The terminal is in the wrong folder. Repeat step 3 |
| `no such module: fts5` | Your Python lacks SQLite text search. Install Python from python.org |

### Run the tests (optional)

The tests need one extra package, `pytest`. These commands keep it inside this folder.

Mac or Linux:

```
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest
```

Windows:

```
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
```

All 13 tests should pass.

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
