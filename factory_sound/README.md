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

`files.txt` lists every file: path, LIB, bytes, rate (Hz), length (s), kind. The Sound Editor
(`tools/snd_editor.html`, menu **🏭 Factory sound…**) reads it and opens any `.11K/.8K/.5K` file from here.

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
