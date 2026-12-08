#!/usr/bin/env python3
"""Build factory_sound/sound_info.json: when FA plays each factory sound and music track.

Evidence comes from FA.EXE (radio subtitle table, '^'->'#' voice swap, hard-coded '&' names,
music mood table) and from the factory data files (PT/JT/NT/OT sound fields, campaign MC,
intro SEQ). Hand notes for '&' effects: sfx_desc.py.
Usage: python3 tools/snd_info/build_sound_info.py <unpacked FA_2.LIB folder>
       (python3 tools/falib.py unpack Lib_factory/FA_2.LIB /tmp/fa2)
"""
import json, os, re, struct, sys
sys.path.insert(0, os.path.dirname(__file__))
from sfx_desc import SFX

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
EXE = open(os.path.join(ROOT, "FA.EXE"), "rb").read()
EXEU = EXE.upper()
FA2 = sys.argv[1]
SND = os.path.join(ROOT, "factory_sound")

def va2off(v):
    v -= 0x400000
    return v - 0xEB000 + 0xE9600 if v >= 0xEB000 else v - 0x1000 + 0x400
def cstr(o):
    return EXE[o:EXE.index(b"\0", o)].decode("latin1")
def ptr_str(o):
    v = struct.unpack_from("<I", EXE, o)[0]
    if not 0x4EB000 <= v < 0x593000: return None
    try: s = cstr(va2off(v))
    except ValueError: return None
    return s if all(32 <= ord(c) < 127 for c in s) else None

# ---- radio subtitle table: (text ptr, name ptr) pairs in .data -----------------------------
TBL0, TBL1 = 0xFD510, 0xFE000
SECTIONS = [  # first name of a section in table order -> category id
    ("^NUM00", "awacs_words"), ("^BREAKRT", "commands"), ("^FOXONE", "weapon_calls"),
    ("^BULLS1", "hit_calls"), ("^ENGAGE", "engaging"), ("^IMHIT1", "damaged"),
    ("^APEXCHF", "missile_warning"), ("^AARRRGH", "shot_down"), ("^SAMLCH", "threat_calls"),
    ("^MISSACC", "mission_result"), ("^WHTHELL", "friendly_fire"), ("&SQACK2", "datalink"),
    ("^OUTGAS", "fuel"), ("^EASEUP", "high_g"), ("^FT_WETA", "navigation"),
    ("^ATUS", "dogfight_chatter"), ("^TAKOFF1", "takeoff"), ("^CLRDECK", "landing"),
    ("^NOBADET", "awacs_reply"), ("^FOXONE", "weapon_calls")]
radio = {}          # NAME -> {"text": [...], "cat": id}
cat = None; si = 0
for o in range(TBL0, TBL1, 8):
    text, name = ptr_str(o), ptr_str(o + 4)
    if not name or name[0] not in "^&": continue
    if si < len(SECTIONS) and name == SECTIONS[si][0]:
        cat = SECTIONS[si][1]; si += 1
    e = radio.setdefault(name.upper(), {"text": [], "cat": cat})
    t = (text or "").strip(" ,")
    if t and t not in e["text"]: e["text"].append(t)
# '#' voice table: (#NAME, #fallback) pairs
hashfb = {}
for o in range(0xFDFE8, 0xFE1C4, 8):
    a, b = ptr_str(o), ptr_str(o + 4)
    if a and b and a[0] == "#" and b[0] == "#": hashfb[a.split(".")[0].upper()] = b.split(".")[0].upper()

# ---- data file sound fields ------------------------------------------------------------------
FIELD = re.compile(rb":(\w*[sS]ound\w*)\s*\n\s*string\s+\"([^\"]+)\"")
uses = {}           # FILE.EXT -> [(datafile, field)]
other = {}          # NAME (no ext) -> [datafile]
for f in sorted(os.listdir(FA2)):
    ext = f.rsplit(".", 1)[-1].upper()
    if ext in ("5K", "8K", "11K", "PIC", "SH", "XMI", "MUS"): continue
    b = open(os.path.join(FA2, f), "rb").read()
    for fld, val in FIELD.findall(b):
        uses.setdefault(val.decode("latin1").upper(), []).append((f.upper(), fld.decode()))
    if ext in ("MC", "SEQ"):
        for t in set(re.findall(rb"[\^#&A-Z_][A-Z0-9_\-]{2,8}", b.upper())):
            other.setdefault(t.decode(), []).append(f.upper())

FIELD_TXT = {
 "PT": {"loopSound": ("engine sound", "引擎聲"), "secondSound": ("afterburner / second engine sound", "後燃器或第二引擎聲"),
        "engineOnSound": ("engine start", "引擎啟動"), "engineOffSound": ("engine stop", "引擎關閉")},
 "JT": {"loopSound": ("sound while flying", "飛行中的聲音"), "fireSound": ("firing / launch sound", "射擊或發射聲")},
 "NT": {"loopSound": ("moving sound", "移動聲"), "secondSound": ("second sound (turret / machinery)", "第二聲音（砲塔或機械）")},
 "OT": {"loopSound": ("object sound", "物件聲音")},
}
CAT = {
 "awacs_words": ("AWACS / GCI report, built word by word", "AWACS／地面管制報告，逐字組合"),
 "commands": ("Radio command you give your wingmen", "你對僚機下的無線電指令"),
 "weapon_calls": ("Weapon launch call by a pilot of your side", "我方飛行員的武器發射呼叫"),
 "hit_calls": ("Hit / kill call", "命中、擊落呼叫"),
 "engaging": ("Wingman engaging a target", "僚機開始接戰"),
 "damaged": ("Wingman is hit", "僚機中彈"),
 "missile_warning": ("Missile warning to you", "對你的飛彈警告"),
 "shot_down": ("Pilot shot down / ejecting", "飛行員被擊落或彈射"),
 "threat_calls": ("Threat call (launch, in range, turning)", "威脅通報（發射、進入射程、轉向）"),
 "mission_result": ("Mission result", "任務結果"),
 "friendly_fire": ("Friendly fire: you shot at your own side", "誤擊友軍：你打到自己人"),
 "datalink": ("Data-link status", "資料鏈狀態"),
 "fuel": ("Fuel state call", "油量呼叫"),
 "high_g": ("High-G strain (crew under heavy G)", "高 G 負荷（機組承受大 G）"),
 "navigation": ("Navigation call", "導航呼叫"),
 "dogfight_chatter": ("Dogfight chatter (back-seater or wingman)", "纏鬥對話（後座或僚機）"),
 "takeoff": ("Tower / carrier: takeoff and launch", "塔台／航艦：起飛與彈射"),
 "landing": ("Tower / LSO: approach and landing", "塔台／LSO：進場與降落"),
 "awacs_reply": ("AWACS answer to your request", "AWACS 回覆你的詢問"),
}
GROUPS = [  # runtime-built names: regex -> (en, zh, evidence)
 (r"^\^AC", ("Aircraft type word for AWACS contact reports ('Contact, pair of MiG-29s'): FA.EXE builds '^AC' + the PT short name.",
             "AWACS 接觸報告裡的機型名稱（「Contact, pair of MiG-29s」）：FA.EXE 用 '^AC' + PT 簡稱組出檔名。", "FA.EXE '^AC' prefix")),
 (r"^\^MIG(17|19|21)S?$", ("MiG type word (Vietnam era) for contact reports.", "接觸報告的 MiG 機型（越戰時代）。", "FA.EXE")),
 (r"^\^CLOCK\d\d$", ("'N o'clock' in AWACS / wingman threat reports.", "AWACS 或僚機報告裡的「N 點鐘方向」。", "FA.EXE '^CLOCK%02d'")),
 (r"^\^CLCK\d\dD$", ("'N o'clock' said at the end of a sentence (falling tone).", "句尾的「N 點鐘方向」（語調下降）。", "FA.EXE '^CLCK%02dD'")),
 (r"^\^MILE\d\d$", ("Distance 'N miles' in reports.", "報告裡的距離「N 哩」。", "FA.EXE '^MILE%02d'")),
 (r"^\^NUM\d\dD$", ("Number said at the end of a sentence (falling tone).", "句尾的數字（語調下降）。", "FA.EXE adds 'D'")),
 (r"^\^MLTRY-[L-Z]$", ("Phonetic letter (Lima..Zulu); FA.EXE only names Alpha..Kilo, so these are not used.", "北約音標字母（Lima..Zulu）；FA.EXE 只用到 Alpha..Kilo，這些沒用到。", None)),
 (r"^\^WP", ("Weapon name word ('^WP' + weapon). Not named by FA.EXE or any factory file: probably unused.", "武器名稱（'^WP' + 武器）。FA.EXE 和原廠檔案都沒用到，可能是沒用的。", None)),
]

def music_moods():
    """Parse the M_*.MUS mood scripts: which AIR### tracks each mood can pick."""
    out = {}
    for f in sorted(os.listdir(os.path.join(SND, "music_midi"))):
        if not f.upper().endswith(".MUS"): continue
        b = open(os.path.join(SND, "music_midi", f), "rb").read()[0x200:0x400]
        i = b.index(b"\0") + 1; base = b[1:i - 1].decode()
        tracks = []
        while i < len(b):
            op = b[i]
            if op == 0xFA: i += 6                         # FA pct off32: jump with chance
            elif op == 0xFB: tracks.append(b[i + 2]); i += 3  # FB pct track: play track
            elif op == 0xFD: n = b[i + 1]; tracks += list(b[i + 2:i + 2 + n]); i += 2 + n  # pick one of n
            elif op == 0xF9: i += 1                       # F9: wait for the track to end
            elif op == 0xFE: i += 5                       # FE off32: jump (loop)
            elif op == 0xFC: i += 1                       # FC: end
            elif b[i:i + 4] == b"\x01\x02\x03\x02": break  # code-end signature
            else: tracks.append(op); i += 1               # bare track number after F9
        out[f.upper()[:-4]] = {"base": base, "tracks": sorted(set(tracks))}
    return out

MOODS = {  # FA.EXE 0x441C90: index in the table at 0x4F47A0; a higher index wins
 "M_NORMAL": (0, "Flying, nothing else going on (default).", "一般飛行，沒有其他狀況（預設）。"),
 "M_DECK": (1, "On the ground / carrier deck before takeoff, or after landing (player state 1-7 or 22-26).", "起飛前或降落後在地面、甲板上（玩家狀態 1-7 或 22-26）。"),
 "M_HOME": (2, "Heading home after the mission goal is done (played once).", "任務目標完成後返航（只播一次）。"),
 "M_DANGER": (3, "Threats: a hostile target or a missile / radar warning is active.", "有威脅：有敵方目標，或飛彈／雷達警告中。"),
 "M_AIR": (4, "Air combat: hostile aircraft targeted within about 40,000 ft.", "空戰：鎖定的敵機在約 40,000 呎內。"),
 "M_LAUNCH": (5, "Takeoff / catapult launch (player state 8-18).", "起飛或彈射（玩家狀態 8-18）。"),
 "M_EJECT": (6, "You ejected or were shot down.", "你彈射或被擊落了。"),
 "M_SUCC": (7, "Mission success (played once).", "任務成功（只播一次）。"),
 "M_VALK": (8, "Easter egg: in-flight key code 0x2F02 (the V key with a modifier) toggles 'Ride of the Valkyries' (VALK01).", "彩蛋：飛行中按鍵碼 0x2F02（V 鍵加修飾鍵）切換《女武神的騎行》（VALK01）。"),
}

MENU = [  # FA.EXE 0x432F80: screen music, digital only (always '.11K'), cycles through its group
 ("Title / main menu (after the intro)", "標題與主選單（片頭之後）", 0x4F3C70, 8),
 ("Menus between missions (likely: mission select / briefing)", "任務之間的選單（應該是任務選擇、簡報）", 0x4F3C90, 6),
 ("Debriefing after a good mission (likely: score > 0)", "任務順利後的任務講評（應該是分數 > 0）", 0x4F3CA8, 3),
 ("Debriefing after a bad mission (likely)", "任務失敗後的任務講評（應該是）", 0x4F3CB8, 5),
]
def menu_groups():
    out = []
    for en, zh, v, n in MENU:
        names = [ptr_str(va2off(v) + 4 * k) for k in range(n)]
        out.append({"en": en, "zh": zh, "tracks": [x for x in names if x]})
    return out

def clean(t): return re.sub(r"\s*\(not named anywhere: unused\)", "", t)

def main():
    rows = [l.rstrip("\n").split("\t") for l in open(os.path.join(SND, "files.txt")) if l[0] != "#"]
    info = {"sfx": {}, "music": {}, "moods": {}, "categories": {k: {"en": a, "zh": b} for k, (a, b) in CAT.items()}}
    mm = music_moods()
    info["menus"] = menu_groups()
    for k, m in mm.items():
        n, en, zh = MOODS[k]
        info["moods"][k] = {"priority": n, "en": en, "zh": zh, "tracks": m["tracks"], "base": m["base"]}
    for path, lib, size, rate, sec, kind in rows:
        fn = path.split("/")[-1]; name, ext = fn.rsplit(".", 1); N = name.upper()
        if path.startswith("sounds/"):
            e = {"path": path, "sec": sec, "wav": kind == "wav-header", "used": []}
            if fn.upper().encode() + b"\0" in EXEU or (N[0] in "^#" and N.encode() + b"\0" in EXEU):
                e["used"].append("FA.EXE")
            for df, fld in uses.get(fn.upper(), []):
                ft = FIELD_TXT.get(df.rsplit(".", 1)[-1], {}).get(fld)
                e["used"].append(f"{df} {fld}")
                if ft: e.setdefault("fields", {}).setdefault(f"{ft[0]}|{ft[1]}", []).append(df[:-3])
            for df in other.get(N, []): e["used"].append(df)
            if N[0] == "&":
                d = SFX.get(N[1:])
                if d: e["en"], e["zh"] = clean(d[0]), clean(d[1])
                e["kind"] = "effect"
            elif N[0] in "^#":
                e["kind"] = "voice"
                key = "^" + N[1:]
                r = radio.get(key) or radio.get(N)
                if r:
                    e["text"] = r["text"]; e["cat"] = r["cat"]
                    if "FA.EXE" not in e["used"] and N[0] == "^": e["used"].append("FA.EXE")
                if N[0] == "#":
                    e["en"] = "Same line in the second voice set: FA.EXE turns '^' into '#' when the speaker's nationality is North or South Vietnamese (Vietnam-era missions)."
                    e["zh"] = "同一句話的第二套聲音：說話者國籍是北越或南越時（越戰任務），FA.EXE 把 '^' 換成 '#'。"
                    if N in hashfb and hashfb[N] != N: e["fallback"] = hashfb[N]
                for rx, (en, zh, ev) in GROUPS:
                    if re.match(rx, N):
                        e["en"], e["zh"] = en, zh
                        if ev and "FA.EXE" not in e["used"]: e["used"].append(ev)
            else:
                e["kind"] = "intro"
                e["en"] = "Narration / sound of the intro movie (" + ", ".join(other.get(N, [])) + ")."
                e["zh"] = "片頭動畫的旁白或聲音（" + ", ".join(other.get(N, [])) + "）。"
            e["used"] = sorted(set(e["used"]))
            info["sfx"][fn] = e
        else:
            e = {"path": path, "lib": lib, "sec": sec}
            m = re.match(r"AIR(\d{3})$", N)
            if m:
                t = int(m.group(1)); e["track"] = t
                e["moods"] = [k for k, v in info["moods"].items() if t in v["tracks"] and v["base"] == "air"]
            elif N == "VALK01":
                e["track"] = 1; e["moods"] = ["M_VALK"]
            elif any(N in g["tracks"] for g in info["menus"]):
                e["moods"] = []; e["menus"] = [i for i, g in enumerate(info["menus"]) if N in g["tracks"]]
            else:
                e["moods"] = []
                e["en"] = "Name is not named by FA.EXE (not an AIR%03d track and not in the menu music lists), so the game never plays it."
                e["zh"] = "FA.EXE 沒有用到這個檔名（不是 AIR%03d 曲目，也不在選單音樂清單裡），遊戲不會播放。"
            e["format"] = "XMI" if ext.upper() == "XMI" else ("MUS" if ext.upper() == "MUS" else "11K")
            if ext.upper() == "MUS":
                e["moods"] = [N]; e["en"], e["zh"] = MOODS[N][1], MOODS[N][2]; e.pop("track", None)
            info["music"][fn] = e
    for fn, e in info["sfx"].items():   # '#' twin is spoken whenever its '^' line is (nation swap)
        if fn[0] == "#" and not e["used"]:
            twin = info["sfx"].get("^" + fn[1:])
            if twin and twin["used"]: e["used"] = ["FA.EXE ('^' -> '#' swap of " + "^" + fn[1:] + ")"]
    json.dump(info, open(os.path.join(SND, "sound_info.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    s = info["sfx"]
    print(len(s), "sounds,", sum(1 for v in s.values() if v["used"]), "with evidence,",
          sum(1 for v in s.values() if v.get("text")), "with subtitles;", len(info["music"]), "music files")

if __name__ == "__main__":
    main()
