# 09: Tables, figures and files

28 December 2026. People want to give the app a table or a Markdown file and get a video that shows the numbers in the right figure.

## What others found

| Source | What we take from it |
|---|---|
| [DATAREEL](https://arxiv.org/abs/2604.25220) | A test of AI models that make videos about data. A 7B model got 0.97 points and 40 percent of its programs failed, the best large model got 4.28. Common faults: pictures that stand still, text that is cut off or overlaps, sentences that come too late |
| [Doc2Chart](https://arxiv.org/abs/2507.14819) | From long documents to a chart. An 8B model got 42 percent of the values right, large ones 69 to 75. Rules for the figure: a line for time, bars for few points, a pie only for few parts |
| [Data Director](https://arxiv.org/abs/2408.03876) | Looks for the highest and lowest value, trends and shares. Bars grow, lines draw themselves, and what the sentence names stands out while the rest fades |
| [DataMagic](https://arxiv.org/abs/2606.20388) | Links each sentence to the part of the picture it talks about. Their test with and without a planned story: 11.6 percent better with it |

All of them use large online models. Ours has 4 billion parameters.

## What we decided

**The program does the numbers, not the AI.** It reads the file, copies every value, chooses the figure, works out what the numbers say, and writes the sentences.
So the numbers in the video are the ones in the file, and planning a table takes no time at all.

| Data | Figure |
|---|---|
| 4 or more years, months, days or times | A line that draws itself, up to 3 of them |
| 2 or 3 columns with the same unit, up to 6 rows | Bars side by side |
| Up to 6 parts that add up to 100 percent | A pie |
| Everything else with one number for each row | Bars. With more than 8 rows, the 8 largest, and the sentence says so |
| Only words | A table in which one row after the other stands out |

- First the table comes, row by row, then the figure, then one to three findings: the highest and lowest value, the change from start to end, the largest gap.
- What a sentence names stands out: a row, a cell, a bar, a line or a slice.
- A row called "Total" is not drawn as one more bar. Columns such as "Rank" or "ID" are no data.
- If the file is in another language, the AI translates the sentences. A sentence in which a number or a name changed stays as it was.

**Files:** Markdown, text and CSV, or a table copied from a spreadsheet and pasted into the message box. Headings, texts and tables are taken apart with
[markdown-it-py](https://github.com/executablebooks/markdown-it-py) (MIT), which came with Manim already. The app shows at once what is in the file and what a video
could show. For a text, the AI plans from the parts that fit the wish, at most about 2,600 letters. If the document also has a table, the video ends with its figure.

## Tried with real files

| File | Result |
|---|---|
| An English note about bees with a table | A video of 2:20 minutes of work: how pollen travels, then the harvest with and without bees |
| A German note with monthly electricity | At first only half of the sentences were in German, and "2 percent more" said little about a year that goes down and up. Both are fixed |
| The long README of this project | A plain summary in five steps. Two boxes overlapped, and the app said so |

## Limits

- Pictures inside a Markdown file are not shown, because the app only gets the text.
- "1.200" is read as 1.2 if nothing else tells that it means 1200.
- The sentences are correct but plain. They always follow the same patterns.
- A summary of a long text by a small AI can miss the point. Tables are safe, explanations have to be checked.
