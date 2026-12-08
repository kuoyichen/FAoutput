# factory_sound: factory Fighters Anthology sounds and music

Unpacked from the factory LIBs in `Lib_factory/` (2026-12-08) with `tools/falib.py unpack`, so the original
sound and music files can be taken directly, without unpacking a LIB. Do not edit these: they are the
reference copies. 1,082 files, 57 MB.

| folder | files | what | from |
|---|---|---|---|
| `sounds/` | 781 `.5K`, 114 `.11K`, 1 `.8K` | sound effects (`&` prefix, e.g. `&AFTBURN.11K`), voices and radio calls (`^` prefix, e.g. `^EJECT.5K`), other samples | `FA_2.LIB` |
| `music_midi/` | 78 `.XMI` | MIDI music tracks `AIR003.XMI` … `AIR127.XMI`, `VALK01.XMI` | `FA_2.LIB` |
| `music_midi/` | 9 `.MUS` | music mood scripts `M_AIR`, `M_DANGER`, `M_DECK`, `M_EJECT`, `M_HOME`, `M_LAUNCH`, `M_NORMAL`, `M_SUCC`, `M_VALK` | `FA_2.LIB` |
| `music_digital/` | 77 `.11K` | digital music `AIR003.11K` … `AIR127.11K`: the same track numbers as the `.XMI` files (all but `VALK01`), 17–82 s each, 53 min in all | `FA_4B.LIB` |
| `music_digital/` | 22 `.11K` | more digital music: `AIR02A`, `AIR14A` … (variants), `XFI104B` … `XFI526C`, `FINAL6`, 26–90 s each, 21 min in all | `FA_4D.LIB` |

`files.txt` lists every file: path, LIB, bytes, rate (Hz), length (s), kind.
`sound_info.json` says **when the game plays each file** (built by `tools/snd_info/build_sound_info.py`
from FA.EXE and the factory data files). The Sound Editor (`tools/snd_editor.html`) shows it in its
**Factory library** (tabs *Sound effects & voices* and *Music*) and opens any `.11K/.8K/.5K` from here.
Red ▶ buttons play a file at once; `.XMI` music plays through `tools/fa_xmi.js` (XMI reader, XMI -> .MID
converter, small Web Audio synth) and **⬇ .MID** saves a standard MIDI file.
Your own versions go in repo `music/`, named after the factory file (`AIR004_2.11K`, `&AFTBURN_1.11K`):
the library lists them next to the factory file.

## When the game plays them (decoded from FA.EXE, not yet checked in game)

- **Radio voices `^`**: FA.EXE has a subtitle table (text + file name) for 367 lines, grouped as wingman
  commands, weapon calls, hit/kill calls, damage, missile warnings, back-seater dogfight chatter, fuel,
  high-G grunts, tower/carrier takeoff, tower/LSO landing, AWACS reports (built word by word from
  `^NUM##`, `^MLTRY-*`, `^CLOCK##`, `^MILE##`, `^AC<PT name>` ...).
- **`#` voices**: the same lines, second voice set. FA.EXE swaps `^` for `#` when the speaker's
  nationality is North or South Vietnamese (FA.EXE 0x48D46D -> 0x490480).
- **`&` effects**: engine/afterburner/start/stop sounds come from PT fields (`loopSound`, `secondSound`,
  `engineOnSound`, `engineOffSound`), weapon sounds from JT (`fireSound`, `loopSound`), vehicles and ships
  from NT; cockpit, warning, explosion and menu sounds are named in FA.EXE.
- About 215 files are named nowhere (callsigns, `^WP*` weapon names, compass words, spare effects): the
  game probably never plays them.
- **Music moods** (FA.EXE 0x441C90, table 0x4F47A0, the highest that applies wins): 0 normal, 1 deck,
  2 home, 3 danger, 4 air combat, 5 launch, 6 eject, 7 success, 8 Valkyries (in-flight key code 0x2F02).
  The mood script `M_*.MUS` picks the `AIR###` tracks (ops: `FA pct off32` jump with chance, `FB pct trk`
  play, `FD n trk..` pick one, `F9` wait, `FE off32` loop, `FC` end).
- **Menu music** (FA.EXE 0x432F80, always `.11K`): the FA_4D tracks, 4 groups (title/main menu, menus
  between missions, debrief good, debrief bad). `FINAL6.11K` is named nowhere.

## Formats

**Sampled sound (`.11K`, `.8K`, `.5K`)**: no header, raw 8-bit unsigned mono PCM (128 = silence). The rate comes
from the extension only: `.11K` 11025 Hz, `.8K` 8010 Hz, `.5K` 5512 Hz. File size = number of samples.
15 factory `.5K` files are full RIFF WAVs (`kind = wav-header` in `files.txt`); the game plays the header as a
short click. Details: `skill/FA_sound_format.MD`.

**Music.** FA.EXE has two music paths, both built from a track number (`AIR%03d`):

- **MIDI**: `AIR###.XMI` = Miles XMIDI (`FORM XDIR` / `CAT XMID` IFF with `TIMB` and `EVNT` chunks), played
  through the Miles AIL MIDI driver (`_AIL_midiOutOpen`, `_AIL_set_XMIDI_master_volume`). Standard tools that
  read XMI (e.g. the Miles/`XMI2MID` converters) turn them into `.MID`; a new track has to be converted back to XMI.
- **Digital**: `AIR###.11K` = the same track as 11025 Hz 8-bit mono PCM (same format as the sound effects),
  so a new or replaced music track can be made in the Sound Editor from an MP3/WAV and saved as `.11K`.
  The FA_4D tracks with letter suffixes (`AIR02A`, `XFI…`) do not fit the `AIR%03d` pattern.
- **Mood scripts**: `M_*.MUS` (4,608 bytes each) are small compiled scripts in a PE container (a `CODE`
  section, like other FA compiled files). Each starts with the track base name (`air`, `valk`) and picks
  tracks for a game situation (in the air, danger, on deck, eject, going home, launch, normal, success);
  e.g. `M_AIR` names tracks 4, 6, 107, 108 … and `M_DANGER` tracks 5, 13, 100, 101 …. The byte code is not
  decoded yet. FA.EXE names them in lower case (`m_air.MUS` …) and has a `.music` / `.music_off` option.

To put a new or replaced file in the game, add it to a LIB with `tools/falib.py` (`skill/FA_LIB_build.MD`).
