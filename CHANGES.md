# What changed in this fork

This describes the differences from the original program, version 5.3.1. It is still written in Python. The window looks the same, and the bot's built-in Twitch key is still there and works as before.

## How big the improvement is

The original and the new version ran the same test: an 8-player match, checked 5 times. A small program with 400 MB of data stood in for the game.

| | Original | New | Difference |
|---|---|---|---|
| Processor time for 5 checks in a match | 27 s | 0.3 s | about 85 times less |
| Longest single check | 9.6 s | 0.9 s | about 11 times faster |
| Peak memory of the monitoring part | 864 MB | 61 MB | 93% less |
| Requests to the stats server | 41 | 8 | 80% fewer |
| Handles to the game left open after 10 checks | 10 | 0 | no more leak |
| Overlay page reloads in 30 s without changes | 3 | 0 | no more flicker |
| Lines of code | 7,752 | 5,194 | 33% fewer |

The original repeats its work on every check, so its cost grows with the length of the match. The new version does it once, and later checks take a few milliseconds. By that measure, a 30-minute match (180 checks) goes from roughly 16 minutes of processor time to about 1 second. That last figure is calculated, not measured.

The numbers come from Windows Python running under Wine on Linux, where reading another program's memory is slower than on real Windows. Expect different times on your PC, but a similar ratio.

## Why it is faster

- **Players are looked up once per match.** The original searched all of the game's memory again for each player, including computer players, every 10 seconds for the whole match. Now one search finds everyone, and chat commands reuse the result.
- **Memory is read in 4 MB pieces** instead of loading whole regions at once.
- **The game is opened once** and kept open while it runs, instead of being opened again on every check and never closed.
- **Failed lookups are retried less and less often**, up to 2 minutes apart, instead of at full speed.
- **Twitch chat waits for messages** instead of checking for them 20 times a second and creating a new thread every 3 seconds.
- **Settings are saved half a second after you stop typing**, not on every key press.
- **Only the start of a replay file is read**, not the whole recording.
- **The console and the log no longer grow without limit.** The console keeps 2,000 lines, and the log keeps 1 MB plus one older file.
- **Two libraries are no longer needed:** `mem_edit` and `requests`.

## Bugs that are fixed

### Finding the game

- If the first lookup of a match failed, the overlay stayed empty for the whole match.
- If a new match started within 10 seconds of the last one, the overlay kept showing the old players.
- If the game crashed or was closed during a match, the overlay was never cleared.
- One unexpected error stopped the monitoring until the program was restarted.
- A player whose name is the start of another name, such as Bob and Bobby, could be mixed up with that player.
- Computer players were never counted, so the "Game with ... computer AI" message never appeared.
- Damaged or incomplete replay data could make the program hang.
- Dates at 12 AM and 12 PM were wrong or rejected, and some US dates were read as European ones.
- The start time sent to the bot's channel was not converted to UTC correctly.

### Overlay

- The page reloaded about every 10 seconds, which caused flicker. It now reloads only when something changed. Edits to the CSS file still show up by themselves.
- A player without a rank could get the rank icon of the player before them.
- The overlay was not written at all if the left team was empty.
- The Test button for Custom showed the Default format.

### Settings

- "Load Preferences" had no effect.
- Changes in the options did not reach the running monitor until a restart.
- The program could crash at the start if Steam had never run, or if the settings file came from another version.
- Settings from another version could be thrown away completely.
- If nobody was signed in to Steam, an invalid Steam number was filled in.
- Windows user names with letters such as Å or 한 broke all requests for stats.
- "Automatic Trigger" and "Log Errors To File" were ignored at the start. **Both now do what they say.** If "Log Errors To File" is off, no log is written, so turn it on if you need to look into a problem.
- Choosing "Custom" or "US" for the stats page showed "All" the next time.
- Choosing a CSS file on another drive failed and left buttons disabled.

### Twitch

- A failed connection could close the whole program.
- A lost connection was never noticed. The bot now connects again by itself.
- Answers to Twitch's "are you still there" check were wrong.
- Messages with letters outside English could get lost.
- A refused login is now reported in the console, with the reason.
- `!gameinfo` never showed the name of the map.

### Window

- File > Exit left the program running in the background.
- Closing could hang, using a full processor core.
- The window froze while waiting for the stats server. This now happens in the background, and requests stop after 10 seconds.
- Closing the options in the middle of an edit left the main window's buttons disabled.
- Cut, Copy and Paste in the Edit menu did not reach the field you were in.

## Security

- **The local web server shared the whole program folder**, including `data.json` with your own Twitch OAuth key, with anyone on your network. It now only serves web pages, styles, scripts, images and fonts.
- **The Twitch connection is encrypted now** (port 6697 instead of 6667). The key was sent as readable text before.
- Certificate checks were turned off for the whole program. Now only a request to the stats server is repeated without the check, and only if its certificate is not valid.

## Changes you can see

You approved these three:

- **Mirror** copies your left layout, flipped, to the right. It used to flip the right side onto itself, and could put the line break in the wrong place.
- **Hover text** shows on the three big buttons. It was an empty box.
- **Misspelled words** are corrected: Wehrmacht, Commonwealth, Invalid, and two sentences.

Screenshots of all four windows before and after are identical, pixel for pixel.

## Cleaner code

- `oppbot_game_data.py`, with 1,618 lines, is split up. Reading memory, filling in formats and writing pages each have their own file.
- All parts share one set of settings. There used to be several copies that overwrote each other.
- The six nearly identical blocks for the overlay formats are now one.
- Code that was unused or commented out is gone.
- There are 53 automatic tests. Run them with `python -m unittest`.

## Not tested

I could not try these, so check them before you rely on this version:

- The real game. The memory addresses are the ones from the original.
- The real Twitch and stats servers. Local stand-ins were used.
- OBS, and building the `.exe` with `build.bat`.

## Left as it was

- The stats server still receives your computer name and Windows user name with each request. The original does this to identify users, and the server may refuse requests without it.
- The version number is still 5.3.1, because the stats server checks it.
