---
name: shorts-review-story
description: Story and explanation review of a Short - is every term explained before it is used, does each beat show what it says, and does the video end only after the explanation is complete. Use with shorts-review, written into judged.json as explanation and ending scores.
---
# Shorts story review

Read `script.json`, `scenes.json` (and the scene code if needed) alongside the frame sheets, then add two scores to `judged.json` `scores`:

- `explanation` (0-100): every term and number is explained in plain words the first time it appears; each step of the argument has its own beat; a first-time viewer could repeat the idea; no step is skipped to save time. Penalise: jargon with no definition, a number with no comparison, a visual that shows something other than the sentence being spoken, two ideas crammed into one beat.
- `ending` (0-100): the payoff sentence is spoken, the visual that proves it is on screen WHILE it is spoken and stays for the closing silence, nothing new is introduced in the last second, and the last frame is complete (not mid-animation).

Also list as issues (source judged): the first beat where a viewer would be lost; any beat where the picture lags the words by more than about a second; a final scene whose last milestone comes after the last word.
Too long is a problem only when a beat repeats itself; length itself is never a reason to cut. Never ask for the voice to be sped up.
