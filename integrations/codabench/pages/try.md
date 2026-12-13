# Try the five prompts

1. Download the starting kit. It includes five plain-text prompts, a local checker and a script that prepares the submission.
2. Send each prompt in its own fresh conversation. To reproduce the text task, use the same model and settings for all five, with no external tools. Give the model only the contents of the prompt file.
3. Save each complete, unedited reply as UTF-8 text under its matching filename in a separate folder. Use `single.txt`, `history.txt`, `reverse.txt`, `update.txt` and `exceptions.txt`. A missing reply means the run is incomplete.
4. From the starting kit directory, run `python3 check.py replies my-check`. Replace `replies` with your folder. Choose a new output directory for each run. Open `my-check/report.html`.
5. To share a practice result, submit only `my-check/submission.zip`. You can also zip the five files yourself, with no containing folder. Include the model version and settings in the submission form. Mention any changes, retries or tools used.

The local checker needs only Python 3.12 and its standard library. It makes no requests and uploads nothing. The example uses synthetic responses to check the workflow and should stay offline.
