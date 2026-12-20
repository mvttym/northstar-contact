# Audio QA

`audio/` holds the exact audio of each final video (extracted from the MP4s) so it can be
transcribed by an outside speech-to-text service and compared with the scripts.

Checks run before delivery (see `tools/qa/`):
- `precheck.py` – every cut between narration takes sits in a real pause.
- `final_check.py` – on the final MP4s: every word present and in place, phrase starts line up with speech, no clicks at joins.
- `snr.py` – the voice stays well above music and sound effects on every word.
