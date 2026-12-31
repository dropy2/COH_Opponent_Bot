# What changed in this fork

This describes the differences from the original program, version 5.3.1. It is still written in Python. The window looks the same, and the bot's built-in Twitch key is still there and works as before.

## How big the improvement is

The original and the new version ran the same test: an 8-player match, checked 5 times. A small program with 400 MB of data stood in for the game. [How it was tested](#how-it-was-tested) has the details and all results.

| | Original | New | Difference |
|---|---|---|---|
| Processor time for 5 checks in a match | 27 s | 0.3 s | about 85 times less |
| Longest single check | 9.6 s | 0.9 s | about 11 times faster |
| Peak memory of the monitoring part | 864 MB | 61 MB | 93% less |
| Requests to the stats server | 41 | 8 | 80% fewer |
| Handles to the game left open after 10 checks | 10 | 0 | no more leak |
| Overlay page reloads in 30 s without changes | 3 | 0 | no more flicker |
| Lines of code, without the tests | 7,752 | 5,194 | 33% fewer |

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
- There are 53 automatic tests, described below.

## How it was tested

The testing was done by Claude, on a Linux computer in the cloud without Company of Heroes, OBS or a Twitch login. That is why everything the program talks to was replaced by a stand-in, as described below. All of it was run again on the finished version on 31 December 2026, and the results here include that run.

### The setup

- **Windows on Linux.** The program ran on the Windows edition of Python 3.12, under Wine 9.0. Wine runs Windows programs on Linux, so the Windows parts of the program (reading another program's memory, the window) were really used. Only the overlay page and the Twitch connection were tested directly on Linux.
- **A stand-in for the game.** A small program named `RelicCOH.exe` keeps its data in the same places as the game: the same chains of memory addresses, a replay of the match, and a record with the Steam number and name of each player. The rest is 400 MB of meaningless numbers, so that there is a realistic amount to search. It can be told to go to the menu, start a match, start the next match or close.
- **A stand-in for the stats server.** It answers each request after 0.02 seconds with made-up results. Real requests usually take longer.
- **Made-up players and replays.** The names include difficult ones: `Bob` next to `Bobby`, `Åke`, `한국인`, and `<b>evil</b>`, which must not end up as code in the overlay.

### Speed and memory

The original and the new version went through the same steps, one version at a time:

1. 5 checks in the menu.
2. 5 checks in a match of 8 human players.
3. A new match with 2 players that starts between two checks, then 2 checks.
4. Back to the menu, then 1 check.
5. Another match, then 1 check.
6. The game closes in the middle of that match, then 2 checks.

The checks were started right after each other instead of every 10 seconds, so waiting time is not counted. For each step the test noted the processor time, the longest check, the number of stats requests, the highest memory use, and how many times the game was opened without being closed again. The new version keeps it open once while the game runs, and closes it when the game does.

These are all the results for step 2. The table at the top uses rounded, typical values from them.

| Run | Processor time | Longest check | Requests | Peak memory |
|---|---|---|---|---|
| Original 1 | 26.17 s | 8.91 s | 41 | 864 MB |
| Original 2 | 28.21 s | 9.60 s | 41 | 864 MB |
| Original 3 | 27.52 s | 10.13 s | 41 | 864 MB |
| New 1 | 0.27 s | 0.78 s | 8 | 61 MB |
| New 2 | 0.31 s | 0.83 s | 8 | 60 MB |
| New 3 | 0.32 s | 0.84 s | 8 | 60 MB |
| New 4 | 0.34 s | 0.89 s | 8 | 60 MB |
| New 5 | 0.37 s | 1.03 s | 8 | 61 MB |

The other steps showed whether the overlay was right:

| Step | Original | New |
|---|---|---|
| 8-player match | 8 players shown | 8 players shown |
| Next match, with 2 players | still the 8 old players | the 2 new players |
| Back to the menu | cleared | cleared |
| Game closed during a match | not cleared | cleared |

### The overlay

- **Same content.** Both versions wrote the overlay for the same 8 players. Apart from the way slashes, quotes, spaces and empty blocks are written, the only differences are the script that reloads the page and the link to the CSS file.
- **Reloading.** Both pages were opened in Chromium for 31 seconds while nothing changed. The original reloaded 3 times, the new one 0 times. When a player changed, the new page reloaded once and showed the new name. A change in the CSS file showed up too.

### The window

- **Same look.** The main window and the three option windows were opened in both versions with the same settings. Screenshots of 1600 x 1200 pixels were compared pixel by pixel, with 0 differences.
- **Same parts.** The size, position, text and options of all 192 parts of these windows were compared as well. Two things differ: the corrected faction names in one list, and how 13 text fields check what you type internally.
- **Using it.** A script used the real window like a person would, and all 24 checks passed. It changed the name and Steam number, tried an invalid number, used Mirror, the variable buttons and Test, opened the stats page, closed the options in the middle of an edit, turned the web server on and off, tried a port that was already in use, loaded a preferences file, tried to connect to a Twitch server that could not be reached, wrote 5,000 lines to the console and looked at the hover text. At the end, File > Exit closed the program in 2.1 seconds with nothing left running.

### Twitch

A local server played the part of Twitch, with the same kind of encryption. The bot logged in, joined the channel, received 3,000 messages in one go, answered the "are you still there" check, sent a message and closed properly. When the server had a certificate that could not be trusted, the bot refused to connect and did not send the key.

### Automatic tests

There are 53 small tests in the `tests` folder. All of them pass on Linux (Python 3.13) and on Windows Python 3.12 under Wine.

| File | Tests | What is checked |
|---|---|---|
| `test_game.py` | 13 | Finding players once per match, similar names, computer players, the end of a match, a crash, the next match, a stats server that is down or refuses, watching a replay, the messages to Twitch |
| `test_network.py` | 11 | Which files the web server gives out, ports in use, and Twitch: login, commands, messages that arrive in pieces, reconnecting, a refused login, closing |
| `test_pages.py` | 12 | The overlay and stats pages: teams, ranks, empty teams, player names with code in them, when the page has to reload |
| `test_replay_parser.py` | 5 | Reading a replay, 10 ways to write a date, replays cut off at many places, and 3,000 randomly damaged replays that must not hang or crash the program |
| `test_settings.py` | 12 | Damaged settings files and files from another version, saving, the Steam number, Steam folders, map names, and that the built-in Twitch key is still there |

To run them yourself, open a command prompt in the program's folder and type:

```
pip install -r requirements.txt
python -m unittest
```

The other tests used temporary scripts that are not part of this project.

### What these tests can't show

- The stand-in game was built from what the original code expects. If the real game stores something differently, these tests would not notice.
- The replays were made up as well. No replay file from a real match was used.
- Wine is not the same as Windows, so the times will be different on your PC.

## Not tested

I could not try these, so check them before you rely on this version:

- The real game. The memory addresses are the ones from the original.
- The real Twitch and stats servers. Local stand-ins were used.
- OBS, and building the `.exe` with `build.bat`.

## Left as it was

- The stats server still receives your computer name and Windows user name with each request. The original does this to identify users, and the server may refuse requests without it.
- The version number is still 5.3.1, because the stats server checks it.
