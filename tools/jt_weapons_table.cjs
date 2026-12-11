// node tools/jt_weapons_table.cjs [factoryJTdir]  ->  markdown table for skill/FA_JT_weapons.MD
// Reads every repo JT/*.JT, prints file name vs the weapon it really is (ot_names strings), with kind, year, weight,
// range, shape, the factory FA_2.LIB original of the same file name (if a dir of unpacked factory JTs is given),
// and a verdict: OK = name matches, ~ = same family but another variant/pack, X = a different weapon entirely.
// Unpack factory JTs with:  python3 tools/falib.py unpack Lib_factory/FA_2.LIB /tmp/fa2
const fs = require("fs"), path = require("path"), vm = require("vm");
const ctx = {}; ctx.globalThis = ctx;
for (const f of ["pt_core.js", "jt_core.js"]) vm.runInNewContext(fs.readFileSync(path.join(__dirname, f), "utf8"), ctx);
const P = ctx.PTCore, J = ctx.JTCore;
function load(dir) {
  const o = {}; if (!dir || !fs.existsSync(dir)) return o;
  for (const n of fs.readdirSync(dir).filter(n => /\.JT$/i.test(n))) {
    const jt = P.parse(fs.readFileSync(path.join(dir, n), "latin1")), g = k => J.getF(jt, k);
    o[n.toUpperCase()] = { n1: P.str(jt, "ot_names", 1), sh: P.str(jt, "shape").replace(/\.SH$/i, "").toUpperCase(),
      yr: g("year"), wt: g("weight"), type: g("ordType"), guid: g("guidance"), rMax: g("rMax") };
  }
  return o;
}
const R = load(path.join(__dirname, "..", "JT")), F = load(process.argv[2]);
const KIND = { 0: "Bomb", 8: "Bomb (Sov)", 4: "Gun/rocket", 12: "Air-to-air", 20: "Air-to-ground", 40: "Anti-ship" };
const GUID = { 0: "", 1: " laser", 2: " IR/TV", 3: " radar", 4: " anti-rad" };
// verdicts: [code, note]  (code: "~" variant, "X" different weapon). Not listed = OK.
const V = {
  "2S6.JT": ["X", "file = 2S6 Tunguska gun; is R-37 long-range AAM"],
  "AA10B.JT": ["X", "file = AA-10 (R-27); is R-77M1 (AA-12 family)"],
  "AA11B.JT": ["X", "file = AA-11 (R-73); is AIM-120C"],
  "AAA20.JT": ["~", "20 mm AAA -> M197 20 mm gun (visual, no radar)"],
  "AAA30.JT": ["~", "30 mm AAA -> GSh-6-30 30 mm gun"],
  "AAA30BAD.JT": ["X", "file = 30 mm visual AAA; is SA-10B S-300 SAM"],
  "AAML.JT": ["X", "file = AAM-L anti-AWACS; is PAC-3 (AIM-104F)"],
  "ADENIN.JT": ["X", "file = Aden 30 mm internal gun; is MICA IR AAM"],
  "AEMP1.JT": ["~", "EM pulse -> electronic attack, no damage"],
  "AGM130A.JT": ["X", "file = AGM-130; is AGM-142D Popeye"],
  "AGM157.JT": ["~", "is AGM-158 JASSM (anti-ship type)"],
  "AGM65A.JT": ["~", "AGM-65A x3 rack, unguided (guidance 0)"],
  "AGM84A.JT": ["~", "AGM-84D Harpoon"],
  "AGM84E.JT": ["~", "AGM-84K SLAM-ER"],
  "AIM4C.JT": ["~", "AIM-4F, Maverick shape"],
  "AIM4D.JT": ["~", "AIM-4G, Maverick shape"],
  "AIM7.JT": ["~", "AIM-7F"],
  "AIM9D.JT": ["~", "AIM-9J"],
  "AIM9M.JT": ["~", "AIM-9L (not M)"],
  "APACHE.JT": ["~", "Apache dispenser -> Storm Shadow (its successor)"],
  "AS13.JT": ["~", "Kh-59ME (AS-18 Kazoo), not AS-13 Kingbolt"],
  "AS15.JT": ["X", "file = AS-15 / AS.15TT; is AGM-154A JSOW"],
  "AS16.JT": ["X", "file = AS-16 Kickback; is M26 MLRS rocket"],
  "AS30.JT": ["X", "file = AS.30L; is AASM Hammer"],
  "AS7.JT": ["X", "file = AS-7 Kerry; is M75 40 mm grenade"],
  "ASROC.JT": ["X", "file = ASROC; is RIM-67B SM-2 MR SAM"],
  "AT12.JT": ["X", "file = AT-12 Swinger; is 9K120M (AT-9 Spiral-2) x6"],
  "AT2.JT": ["X", "file = AT-2 Swatter; is 9K114 (AT-6 Spiral) x2"],
  "B13.JT": ["X", "file = B-13L 122 mm pod; is UB-16 S-5 57 mm pod"],
  "BMP2.JT": ["X", "file = BMP-2 vehicle gun; is MK-83 bomb"],
  "BTR80.JT": ["X", "file = BTR-80 vehicle gun; is M60D 7.62 mm MG"],
  "C_25.JT": ["~", "25 mm -> M230 chain gun (30 mm)"],
  "C_40.JT": ["X", "file = 40 mm cannon; is N-37 37 mm"],
  "CBU87.JT": ["X", "file = CBU-87; is RBK-500U PTAB (Soviet)"],
  "CBU89.JT": ["X", "file = CBU-89 Gator; is CBU-97 SFW (factory too)"],
  "GAU13.JT": ["X", "file = GAU-13 30 mm pod; is GBU-39 SDB x4"],
  "GBU10.JT": ["X", "file = GBU-10 2000 lb; is GBU-16 1000 lb"],
  "GBU29.JT": ["~", "GBU-31 JDAM 2000 lb"],
  "GBU29P.JT": ["X", "file = GBU-29/P JDAM; is AIM-132 ASRAAM AAM"],
  "GBU30.JT": ["~", "GBU-32 JDAM 1000 lb"],
  "GSH23.JT": ["~", "UPK-23 23 mm gun pod (551 lb)"],
  "GSH30.JT": ["X", "file = GSh-30 30 mm; is M61A1 Vulcan 20 mm"],
  "GSH6_30.JT": ["X", "file = GSh-6-30 gun; is Kh-35 anti-ship missile"],
  "HQ61.JT": ["X", "file = HQ-61 SAM; is Kh-31P anti-radiation"],
  "M113.JT": ["X", "file = M113 vehicle gun; is Kh-22 Kitchen"],
  "M163.JT": ["X", "file = M163 VADS; is BLU-32 napalm"],
  "M1939.JT": ["X", "file = M1939 37 mm; is L-60 40 mm Bofors (37 mm = A_M1939.JT)"],
  "M2.JT": ["X", "file = M2 (.50 / Bradley); is BLU-107 Durandal x3"],
  "MIM23.JT": ["~", "HAWK -> AIM-23C Sedjil (air-launched HAWK)"],
  "MIS.JT": ["X", "file = Mistral; is 9K38 Igla x2"],
  "MK12.JT": ["X", "file = Mk 12 20 mm gun; is AIM-120D AAM"],
  "MK46.JT": ["~", "Mk-46 torpedo is right, but modern (1960s+) and STARS shape"],
  "MK82AIR.JT": ["~", "Mk-82 x6 rack"],
  "MK82HD.JT": ["X", "file = Mk-82 Snakeye; is Mk-82 slick x3"],
  "MK82P.JT": ["X", "file = Mk-82HD 6-pack; is SA-12A Gladiator SAM"],
  "MK82P3.JT": ["X", "file = Mk-82 3-pack; is Meteor AAM"],
  "PAVEWA3.JT": ["~", "GBU-24A/B Paveway III"],
  "PL10.JT": ["X", "file = PL-10; is Brimstone x3"],
  "PL7.JT": ["X", "file = PL-7; is PL-5B"],
  "PL8.JT": ["~", "Python 3 (= PL-8, same missile)"],
  "PLACE4.JT": ["X", "placeholder name; is SA-21 S-400 40N6 SAM"],
  "R440.JT": ["X", "file = R-440 Crotale SAM; is Mk 20 Rockeye x3"],
  "RBK250.JT": ["X", "file = RBK-250 cluster; is NR-30 30 mm gun"],
  "RBK500.JT": ["X", "file = RBK-500 cluster; is FAB-100 x6"],
  "ROLAND.JT": ["X", "file = Roland SAM; is RIM-7 Sea Sparrow"],
  "SA13.JT": ["X", "file = SA-13 Gopher SAM; is APKWS II rocket"],
  "SA14.JT": ["X", "file = SA-14 Gremlin SAM; is NCADE AAM"],
  "SA15.JT": ["X", "file = SA-15 Gauntlet; is KAB-500S bomb (SA-15 = SEA_SPAR.JT)"],
  "SA16.JT": ["X", "file = SA-16 Gimlet; is GBU-12D x2"],
  "SA9.JT": ["X", "file = SA-9 Gaskin; is KAB-1500L bomb"],
  "SAN11.JT": ["X", "file = SA-N-11; is Mk 20 Rockeye x6"],
  "SAN3.JT": ["X", "file = SA-N-3 Goblet; is Kh-25ML"],
  "SAN5.JT": ["X", "file = SA-N-5 Grail; is Kh-31A"],
  "SAN8.JT": ["X", "file = SA-N-8 Gremlin; is AGM-78B Standard ARM"],
  "SAN9.JT": ["X", "file = SA-N-9 Klinok; is YJ-82K"],
  "SEA_SPAR.JT": ["X", "file = Sea Sparrow; is SA-15 Gauntlet (Sea Sparrow = ROLAND.JT)"],
  "SMLARMS.JT": ["X", "file = small-arms fire; is AGM-71A TOW x4"],
  "SSN9.JT": ["X", "file = SS-N-9; is AGM-86C CALCM"],
  "SUU16.JT": ["~", "SUU-23/A 20 mm gun pod"],
  "T20_1.JT": ["X", "file = 20 mm turret; is Kh-38M missile"],
  "T23_1.JT": ["X", "file = 23 mm turret; is SA-20A S-300PMU-2 SAM"],
  "T30_1.JT": ["X", "file = 30 mm turret; is GAU-2B/A 7.62 mm Minigun (use as .30 cal MG)"],
  "T72.JT": ["X", "file = T-72 tank gun; is Kh-61 Yakhont"],
  "ZSU23.JT": ["~", "AZP-23 23 mm (Shilka gun)"],
  "~BLDR.JT": ["X", "joke Boulder; is B61 nuclear bomb"],
  "~MOOSE.JT": ["X", "joke Moose; is Kh-20M Kangaroo"],
};
const fmt = v => v == null ? "" : String(v);
const rows = ["| File | Real weapon (ot_names) | Kind | Year | Wt lb | Range nm | Shape | Factory FA_2 original | | Note |",
              "|---|---|---|---|---|---|---|---|---|---|"];
for (const n of Object.keys(R).sort()) {
  const r = R[n], f = F[n], [c, note] = V[n] || ["OK", ""];
  const fo = f ? (f.n1 === r.n1 ? "same" : f.n1) : "-";
  const mark = c === "X" ? "❌" : c === "~" ? "≈" : "✅";
  rows.push(`| ${n.replace(/~/g, "\\~")} | **${r.n1}** | ${KIND[r.type] || r.type}${GUID[r.guid] || ""} | ${r.yr} | ${r.wt} | ${r.rMax} | ${r.sh} | ${fo} | ${mark} | ${note} |`);
}
const fOnly = Object.keys(F).filter(n => !R[n]).sort();
console.log(rows.join("\n"));
if (fOnly.length) console.log("\nFactory-only JTs (not in repo JT/): " + fOnly.map(n => `${n} = ${F[n].n1}`).join("; "));
const cnt = c => Object.keys(R).filter(n => (V[n] || ["OK"])[0] === c).length;
console.error(`${Object.keys(R).length} JT: ${cnt("OK")} OK, ${cnt("~")} variant, ${cnt("X")} different weapon`);
