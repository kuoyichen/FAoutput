JKP 601 (build v063)  -  library for Jane's Fighters Anthology  (2027-01-01)
=========================================================================

JKP continues JKPFA, the library created by Zephyr (jkpete106@yahoo.com),
versions 4.55 to 5.3 beta. JKP keeps his name and grows from there.
Thank you, Zephyr.

Page with what is new, the new shapes in 3D, and the download:
  https://fashion-hawke.vercel.app/tools/jkp601.html


INSTALL
-------
1. Keep the factory LIBs in your FA folder: FA_1.LIB, FA_2.LIB, FA_4B.LIB,
   FA_4D.LIB. _HUD.LIB is no longer needed: its HUD art is in JKP601_H.
2. Remove every older JKPFA / JKP LIB, for example JKP600_*.LIB,
   FA_JKPFA54_*.LIB, FA_JKPFA_B.LIB, _MAP.LIB, _MUSIC.LIB.
   Old and new copies must not be loaded together.
3. Copy the 9 JKP601_*.LIB files into the FA folder.


LARGE COCKPIT HUD ART (JKP601_H.LIB)
------------------------------------
The cockpit pictures (~*S.PIC) of 25 factory aircraft plus the F6F are the
large 2201x913 versions for high resolutions: the original art in the middle
with a painted instrument panel below. F29.HUD and ~F29_RS.PIC fix a
position error in the factory files. The rear-view mirrors of the F/A-18,
F-29 and Rafale are drawn full length again (they were cut at the old
800x600 bottom); F18.HUD, F29.HUD and the new mirror masks ~F18_LS/RS,
~F29_LS/RS and ~RAF_LS/RS make the whole glass show the view behind.
New in build v003: three brand-new cockpits, F-15C (F15C.HUD), F-15SE
Silent Eagle (F15SE.HUD) and F-35A/B/C (F35A.HUD; the F-35 has no HUD,
so the symbology floats where a HUD would be), each with its own art,
rear-view mirrors and MFD frame. F15.PT, F15SE.PT and F35A/B/C.PT use them.
Build v012: the Zero (ZERO21.HUD + ~ZERO*.PIC), its own cockpit with mirrors
and MFD frame.
Build v004: the F6F cockpit gets its own MFD frame colours (~F6F_P), a
working rear-view mirror on the canopy bow and its own low/H-res art.
They need the FAex launcher with
hudPatch, hudCenter, largerHUDpic and forceResolution (e.g. 1280x1024).
Without FAex (plain 800x600) leave JKP601_H.LIB out.


WITHOUT JKP601_H.LIB
--------------------
You can leave JKP601_H.LIB out; the game does not crash (tested). A plane
whose PT names its own cockpit .HUD that is then missing (F6F, F-15C,
F-15SE, F-35A/B/C, Zero) behaves like this:
- FAex launcher at high resolution: the plane falls back to the default
  F/A-18 cockpit. The screen looks a bit messy, but with the cockpit
  display turned off it is fully playable.
- Plain FA.EXE at 1024x768: no cockpit is drawn.
- Plain FA.EXE at 800x600: the built-in (factory) cockpit is used; a plane
  without one gets the F/A-18 cockpit.

WHAT IS IN EACH LIB
-------------------
JKP601_A.LIB  aircraft: flight data (PT), ECM, seekers (SEE), HUD, AI 515 files
JKP601_B.LIB  ground units and ships (NT), objects (OT)               331 files
JKP601_C.LIB  weapons (JT) and fuel tanks (GAS)                       241 files
JKP601_D.LIB  3D shapes (SH)                                          761 files
JKP601_E.LIB  pictures and textures (PIC), nose art                   682 files
JKP601_F.LIB  sound effects                                            30 files
JKP601_H.LIB  HUD: large cockpit HUD art (30 aircraft)  NEW            96 files
JKP601_M.LIB  maps (MM, T2; Pearl Harbor + Midway map pictures)  NEW MAPS 548 files
JKP601_S.LIB  music                                                    24 files
                                                             3,195 files


NEW IN JKP 601 (compared with JKP 600): 1,679 new files, 148 updated files, 5 removed
-------------------------------------------------------------------------------------
New aircraft
  F-22A Raptor (production shape F22.SH), F-35A / F-35B (STOVL) /
  F-35C, F/A-18E "Maverick" livery (F18M), F6F-5 Hellcat with its own HUD,
  KC-10 Extender tanker, SR-71 Blackbird, Space Shuttle, Su-30MKM,
  Su-57 camo (SU57A), Su-35 / Su-35B shapes, E-2C Hawkeye (real size),
  new F-14 wrecks (F14_A..D), Macchi M.33 flying boat (M33),
  Curtiss R3C-3 racing seaplane (R3C), Zero Fighter Type 21 A6M2b
  (ZERO21, with its own cockpit ZERO21.HUD, build v012),
  Bf 109F-4/Trop desert fighter (BF109F4) and B-17G Flying Fortress
  (B17, nine gun positions) (build v015).
  Build v016, 26 WWII aircraft, each with its own shadow, four real
  wrecks and real weights, engines, guns and loads:
    USA      P-51D Mustang (P51D), P-38 Lightning (P38), P-39 Airacobra
             (P39), P-40 Warhawk "Flying Tigers" (P40), P-47D Thunderbolt
             (P47), F4F-4 Wildcat (F4F4.PT - F4F.PT stays the F-4F Phantom
             ICE), F4U-1A Corsair (F4U), SBD-3 Dauntless (SBD), TBF Avenger
             (TBF), B-24J Liberator (B24), B-25J Mitchell (B25)
    Japan    A5M4 "Claude" (open cockpit, fixed gear), D3A2 "Val", B5N2
             "Kate" (torpedo), G4M1 "Betty" (two torpedoes)
    Germany  Bf 110D-3 (ME110), Fw 190A-8 (FW190A), Fw 190D-9 (FW190D),
             Ju 87B-2 Stuka (JU87), Me 262 (ME262), Me 163 Komet (ME163, skid),
             He 162 Spatz (HE162)
    UK       Spitfire Mk XIVe (SPIT), Mosquito FB.VI (MOSQ), Lancaster B.I
             in French Aeronavale colours (LANCA)
    USSR     I-16 Ishak (I16)
  Carrier planes (F4F4, F4U, SBD, TBF, A5M4, D3A, B5N) have a tail hook
  and can land on carriers. Zero, Bf 109F-4, F6F and B-17 also get their
  own shadows and wrecks (build v016).
  Build v017, 28 more WWII aircraft (second batch), same standard:
    UK       Hurricane Mk I (HURR), Typhoon Mk IA (TYPH, + RP-3 rockets),
             Beaufighter Mk IF (BEAU), Wellington Mk IC (WELL),
             Halifax B.II (HALI)
    USA      F8F-1 Bearcat (F8F.PT replaces the old JKP F8F.PT),
             B-29 Superfortress (B29), Douglas DC-3 (DC3)
    USSR     MiG-3 (MIG3), Yak-9D (YAK9.PT replaces the old JKP YAK9.PT),
             Il-2M3 Shturmovik (IL2)
    Germany  Bf 109G-6 (BF109G), He 219 Uhu (HE219, torpedo or bombs),
             Ju 88 A-4 (JU88), Do 217 E-2 (DO217), He 111 H-6 (HE111),
             Fw 200C-3 Condor (FW200, centre station takes a torpedo),
             He 177A-5 Greif (HE177), Do 335A-1 Pfeil (DO335),
             Ar 234B-2 Blitz jet (AR234)
    Japan    Ki-43-II Hayabusa (KI43), Ki-44-II Shoki (KI44), Ki-61-I Hien
             (KI61), Ki-100-I (KI100), J2M3 Raiden (J2M), N1K2-J
             Shiden-Kai (N1K), Ki-45 KAI Toryu (KI45), J7W1 Shinden (J7W1)
  Big airliners and bombers (DC-3, B-29, ...) have window-pane cockpits
  like the B-17 instead of a bubble canopy.
  Build v018: Zero Fighter Type 32 A6M3 (ZERO32, clipped square wingtips,
  no fold) and Type 52 A6M5 (ZERO52, folding tips, bombs), dark green /
  grey with black cowling, own shadows and wrecks, PTs from the real types.
Updated aircraft
  F-14 family (F14, F14B, F14J, F14S, F14W, FIR, FBC): 72/76 deg sweep,
  moving tails; F/A-18 family (F18, C, E, F, G, T, U) and their PTs;
  ATF, F-5E (F5EV), Su-27F/G, Su-35C/G, PAKFA, U-2, AC-47, KC-130 / KC-135 PT.
New ships
  Balao class submarine (BALAO.NT / BALAO.SH): surfaces to attack and
  dives otherwise, fires MK14 torpedoes (build v016).
  Arleigh Burke Flight III (ARLE.NT / ARLE.SH), HMS Queen Elizabeth, HMS Invincible, JS Kaga,
  USS Essex (CV-9), IJN Shokaku (1942 carrier, SHOK.NT / SHOK.SH, build v011).
  Build v017, 12 WWII aircraft carriers, each with wake, own wreck and a
  white landing circle where the real deck had one:
    USA      Yorktown CV-5 (YORK), Enterprise CV-6 in Ms 33 dazzle (ENTE),
             Saratoga CV-3 (SARA), Ranger CV-4 (RANG), Independence
             CVL-22 (INDE)
    Japan    Akagi (AKAG, port island), Soryu (SORY), Hiryu (HIRY, port
             island), Ryujo (RYUJ), Shoho (SHOH), Taiho (TAIH), Shinano
             (SHIN, green camouflage)
  Build v019, WWII battleships, as detailed as FA allows: every turret
  turns to its target and the barrels elevate, teak wood decks, curved
  wakes, sinking wrecks:
    USA      USS Iowa BB-61 in 1944 (IOWA.SH / IOWA.NT replace the factory
             Iowa; IOWA_A.SH = its own burnt wreck)
    Japan    IJN Yamato in 1945 (YAMATO.NT / YAMATO.SH), pagoda bridge,
             46 cm, 15.5 cm and 12.7 cm turrets
  Build v020, 13 more WWII warships, same standard (rotating turrets,
  curved wakes, sinking wrecks; submarines dive and surface like Balao):
    USA      destroyers Fletcher (FLETCH.NT replaces the old JKP one) and
             Allen M. Sumner (ALLENMS.NT replaces the old JKP one, shape
             SUMN.SH), heavy cruiser New Orleans (NORL), light cruiser
             St. Louis CL-49 (STLOU)
    Japan    destroyer Yukikaze (YUKI), heavy cruiser Takao (TAKAO), light
             cruiser Nagara (NAGARA), battleship Nagato (NAGATO),
             submarine I-58 with kaiten (I58)
    Germany  Bismarck (BISM), heavy cruiser Prinz Eugen (PRINZ), Type VIIC
             U-boat (UBOAT)
    UK       battlecruiser HMS Hood (HOOD)
  Build v021, F-86F Sabre (F86F.SH, new shape: MiG-17 style canopy,
  all-moving tailplane, own shadow and wrecks; F86F.PT now uses it).
  Build v021, wingtip vapour trails: above about 4 G FA draws white
  lines from the wing tips (strongest at 7 G). They now start at the
  real wing tips and are drawn on all our WWII aircraft, the M.33 and
  R3C seaplanes, the F6F Hellcat, U-2, SR-71 and Space Shuttle (the
  shapes were missing the draw commands or had the points mid-wing).
  Not yet on the Zero Type 21/32/52.
  Build v022, white-line crash fix: in v021 the trail draw commands ran
  too early in the WWII/seaplane shapes and FA.EXE could crash in
  dogfights. They now run where the factory jets run them. The F6F
  Hellcat now really draws its white lines.
  Build v023, Korean War jets: MiG-15bis (MIG15.SH, MIG15BIS.PT), F-80C
  Shooting Star (F80), F-84E Thunderjet (F84.SH, F84E.PT), F9F-2 Panther
  (F9F), F9F-8 Cougar (F9F8) and F11F-1 Tiger (F11F), each with its own
  shadow and wrecks: MiG-17 style canopy, polished natural metal, wing
  tips that fold when parked on the Navy jets, landing flaps that lower
  when you select flaps, white wingtip lines; the F11F carries visible
  AIM-9B Sidewinders. The F-86F gets flaps too.
  Build v023, polished natural metal (no more white planes) on the
  P-51D, P-47, B-29, B-24, DC-3, Ki-44, Ki-45 and Ki-61 (and their
  wrecks); SBD and F4F undersides light grey like 1942 US Navy planes.
  Build v023, vne raised so the B-29, He 162, Me 163, Me 262 and the
  jets do not break up in level flight; DRNA3.PT bomb bays now load
  PAVEWAY.JT (it asked for a SLOT2.JT that does not exist).
  Build v024, PEARL HARBOR 1941 (new theater PHA, all in JKP601_M.LIB:
  PHA.MM, PHA.T2, editor map PHA.PIC, in-flight map IFMPHA.PIC and 200
  ground tiles PH*.PIC): true-scale Kauai to Maui, mostly open sea. The
  1941 Navy Yard, submarine base, oil farms, Army posts and 12 airfields,
  the Pacific Fleet at its berths (ships hold fire: Sunday morning), the
  destroyer Helm sailing out of the harbor, two manned AA guns on Ford
  Island, and a Japanese force south of Oahu (Akagi, Soryu, Shokaku,
  Yukikaze, Isokaze) steaming north. Missions add the aircraft. Pick map
  "pha" in the mission editor.
  Build v024, Zero Type 21/32/52: reshaped canopy and windscreen.
  Build v025, Pearl Harbor map: nothing that did not exist in 1941 -
  the container ships are now small cargo ships and Honolulu, Waikiki
  and Lihue have only low-rise blocks (no towers).
  Build v026, MIDWAY 4 JUNE 1942 (new theater MDW, all in JKP601_M.LIB:
  MDW.MM, MDW.T2, editor map MDW.PIC, in-flight map IFMMDW.PIC and 14
  ground tiles MW*.PIC): true-scale Kure, Midway and Pearl and Hermes
  atolls (reef, lagoon and islands from satellite images) in 640 km of
  open sea. Eastern Island's 1942 runway triangle, the Sand Island
  seaplane base, Cable Station, Pan Am hotel, radio station, barracks,
  command posts, power houses and fuel tanks; 56 manned guns of the 6th
  Defense Battalion; the Kido Butai (Akagi, Kaga, Soryu, Hiryu, two
  battleships, three cruisers, 12 destroyers) about 150 nm NW and Task
  Forces 16 and 17 (Enterprise, Hornet, Yorktown and their screens)
  about 150-200 nm NE, at their documented positions. Missions add the
  aircraft. Pick map "mdw" in the mission editor.
  Build v027, RABAUL / NEW GUINEA JULY 1942 (new theater RAB, all in
  JKP601_M.LIB: RAB.MM, RAB.T2, editor map RAB.PIC, in-flight map
  IFMRAB.PIC and 298 ground tiles RAB0..RAB297.PIC): 320 x 320 cells
  (800 km) at true scale from Rabaul to Port Moresby and Milne Bay, after
  the Japanese took Lae and Salamaua. Japanese Lakunai, Vunakanau, Lae,
  Salamaua and Gasmata; Allied Port Moresby dromes (Jackson, Kila, Wards,
  Berry, Schwimmer, Durand, Rogers), Milne Bay, Wau, Bulolo and Kokoda;
  the IJN force in Simpson Harbor, the Gona beachhead, AA guns, towns,
  wharves and stores. Coastline drawn like the factory maps (FA's own sea
  shows through), terrain 4x real height, every airfield on a flat
  plateau. Missions add the aircraft. Pick map "rab" in the mission editor.
  Build v027, RUNWAY-ONLY AIRFIELD: STRIP4M.OT / RNWY4M.SH "Main Runway",
  the factory Runway 4 with only its main runway (764 x 4,308 ft, no
  taxiways or apron) for small islands; fixed-wing aircraft use it (the
  factory DTSTRP small field takes only helicopters and VTOL).
  Build v027, Midway map v2: factory-style sea around the atolls (no
  edge lines) and Eastern Island's field is the runway-only airfield.
  Build v028, F-14 TOMCATS (all seven: F14, F14B, F14J, F14S, F14W, FIR,
  FBC; only JKP601_D changed): with the wings swept, the wing root now
  stays inside the glove from every angle (the SH picks the wing/body
  drawing order from where the eye is and redraws the glove top skin
  after the wing), and both horizontal tails sit 3 units (0.3 m)
  further forward so the gap to the 72-degree wing is thin and parallel.
  Build v029, F-82G TWIN MUSTANG (F82.PT, F82.SH + wrecks F82_A..D +
  shadow F82_S, _F82.PIC, _F82W.PIC): the Korean War night fighter, two
  fuselages, natural metal, working flaps. Midway map v005 (MDW.MM/T2:
  default time 08:00, 14 guns with two firing, no sinking on the runway)
  and Rabaul map v002 (RAB.T2: cells under ground objects are land).
  Build v030, F-14 TOMCATS (all seven; only JKP601_D changed): the
  cockpit rear view shows the horizontal tails in the right place again
  (the body-then-wing drawing order is used only when the eye is more
  than 24 units off the centreline). Every F-14 SH is now 64,512 bytes.
  Build v031, BOOM & ZOOM AI AGAINST BOMBERS (only JKP601_A changed):
  instead of sitting on a B-17's tail in front of its turrets, these
  fighters dive on a bomber at 45 degrees or steeper with gun lead, keep
  diving out of its guns, zoom back up and dive again; against fighters
  they fly FA's normal dogfight AI. FWW2BZ.BI (MK 108): ME262, ME163.
  FWW2BZF.BI (MG 151 class): BF109F4, BF109G, FW190A, FW190D, HE162,
  ME110, DO335, KI44, J2M, KI45, J7W1, TYPH. FWW2BZU.BI (US .50): P47,
  P38, F4U, F6F, P51D. F6F menu name "F6F Hellcat".
  Build v032, F-14 TOMCATS (all seven; only JKP601_D changed): seen from
  low on one side, the AIM-54 pylon on the far glove is no longer painted
  over the near intake (the SH draws that pylon before the body when the
  intake is between the eye and the pylon). Every F-14 SH is 65,024 bytes.
  Build v033, F-14 TOMCATS (all seven; JKP601_D and _E changed): with the
  wings swept, the wing root is no longer painted over the glove, intake
  and pylon when seen from slightly below (from about 7 degrees down the
  wing is drawn before the body), and the right glove AIM-9 stays visible
  from the right. F14J, F14S and F14W show the squadron badge on the
  outer side of each fin only (inner side black on J/S, grey on W).
  Build v035, KOREAN WAR CARRIER JETS (only JKP601_A changed): the F9F-2
  Panther (F9F), F9F-8 Cougar (F9F8) and F11F-1 Tiger (F11F) now have an
  arrestor hook (H key) and can take off from and land on carriers.
  Build v036, NEW NIMITZ: USS NIMITZ CVN-68 (CVN68.NT, CVN68.SH, island
  CVN68T.SH via ~CVN68T.OT, textures _CVN68/_CVN68H/_CVN68T.PIC, own
  sinking wreck CVN68_A.SH/_CVN68_A.PIC; JKP601_B, _D and _E changed):
  real-size hull (about 330 m) and angled deck, detailed island with turning
  SPS-48/SPS-49 radars, a hollow hangar with four working deck-edge
  elevators (stand still on one and it takes you down or up), JBDs that
  rise behind the plane on the catapult, a working FLOLS (meatball),
  four arresting wires that stretch to your hook, a trap that rolls out
  instead of stopping dead, sponsons with Phalanx guns, 18 deck crew in
  job colours walking their routes, tractors, ten parking spots, curved
  wake. The factory Nimitz (NIMZ) is unchanged. The hangar, elevators,
  trap roll-out and the island/crew/tractors need FA.EXE r15 (HJ21) from
  the FA.exe Rev list. Page: https://fashion-hawke.vercel.app/tools/cvn68.html
  Build v037, CARRIER DECKS AND ARRESTING WIRES (JKP601_D and _E changed):
  all 18 of our carriers (ESSEX, SHOK, KUZN, ELIZ, INVINC, KAGA and the 12
  WWII carriers YORK ENTE SARA RANG INDE AKAG SORY HIRY RYUJ SHOH TAIH
  SHIN) draw their deck textures in perspective like the CVN-68, so the
  deck markings no longer warp. Every carrier with arresting gear (the 12
  WWII carriers, Essex, Shokaku and Kuznetsov, angled deck) now has four
  real drawn arresting wires at the wire positions instead of painted
  ones; the caught wire stretches to your hook (needs FA.EXE r15 / HJ21,
  with an older FA.EXE the wires just stay straight). ELIZ, INVINC and
  KAGA are STOVL ships and have no wires.
  Build v038 (JKP601_A to _E changed):
    YF-23 BLACK WIDOW II (F23.PT, new F23.SH built from scratch + own
    shadow F23_S and wrecks F23_A..D, _F23.PIC, _F23W.PIC): diamond
    wing, canted all-moving ruddervators, belly weapon bay that opens,
    F-22 cockpit, F-22 style auto pitch thrust vectoring and high-G
    smoke, its own flight envelope (Mach 2.2, 65,000 ft, +7 G).
    E-2C HAWKEYE (E2C.SH): Sto-Wing wing fold when parked; the 4-blade
    props stop when the engines are off, also on parked AI aircraft.
    E-2D ADVANCED HAWKEYE (E2D.PT, E2D.SH, _E2D.PIC): 8-blade NP2000
    props.
    EXTRA 300L AEROBATIC PLANE (EX300.PT, EX300.SH + shadow/wrecks,
    _EX300.PIC, _EX300W.PIC): red show plane with grey chevrons, fixed
    spring-steel gear with wheel pants, bubble canopy with pilot,
    moving ailerons/elevators/rudder, 3-blade prop that stops when the
    engine is off, white wingtip lines, real Extra 300L performance
    (300 hp, 185 kt, 400 deg/s roll, +/-10 G), no weapons.
    USS ENTERPRISE CVN-65 (CVN65.NT, CVN65.SH, island CVN65T.SH via
    ~CVN65T.OT, _CVN65/_CVN65H/_CVN65T.PIC, own sinking wreck
    CVN65_A.SH/_CVN65_A.PIC): the CVN-68 carrier with Enterprise's own
    island and hull number 65; same hangar, elevators, wires, FLOLS and
    deck crew (needs FA.EXE r15 / HJ21 like the CVN-68).
    MIG-15BIS BOOM & ZOOM AGAINST BOMBERS (FWW2BZK.BI, MIG15BIS.PT,
    C_40.JT): the MiG-15bis dives on B-29s with range-scaled gun lead
    instead of sitting behind their turrets; N-37 cannon range 0.8 nm.
    GUN ROUNDS (BULLET.SH): a short .50 cal round (about 22 ft) instead
    of the factory 150 ft streak, for every gun that uses bullet.SH.
Updated ships
  Admiral Kuznetsov (angled deck, ski jump), USS Ticonderoga.
  Every carrier and warship above now leaves a curved wake that stays on
  the water and follows the ship's real path through turns; it grows
  longer with speed (shared texture _WAKE.PIC, new in build v011).
  Each ship NT has exactly one primary weapon and all other guns are
  secondary, so with FA.EXE r09 (MT7, multi-target) the turrets engage
  different targets at once (build v011).
  SHIPS FIGHT AIRCRAFT AND SHIPS (build v019): FA's AI picks what a ship
  attacks from its one primary weapon: a gun that can only hit aircraft
  (the 5" KS19 stand-in) made our carriers ignore enemy ships, a gun that
  can only hit ground targets made a battleship ignore aircraft. The
  primary weapon of every ship we built is now a gun that hits both
  (40 mm / 25 mm / 20 mm / 5" C_105 / Phalanx): Iowa, Yamato, Essex,
  Shokaku, Kaga, Kuznetsov, Arleigh Burke, Ticonderoga and the WWII
  carriers. All other guns stay secondary and pick their own targets.
  SHIPS SINK (build v017): when one of our ships is destroyed it no longer
  just switches to a burnt hull. The wreck (_A.SH) settles slowly into the
  sea over about 100 s, listing to one side and going down by the bow or
  the stern, until only the top is left. Aircraft parked on its deck go
  with it. Carriers have their own burnt wreck texture (scorched deck
  areas). Done for all ships built for JKP: Essex, Shokaku, Kaga,
  Invincible, Queen Elizabeth, Kuznetsov, Arleigh Burke, Ticonderoga, the
  Balao submarine, the 12 WWII carriers and the battleships Iowa and
  Yamato (build v019) and the 13 warships of build v020. Other factory
  ships are unchanged.
Removed
  ASTOVL.PT, ASTOVLF.PT, ASTOVLV.PT and F22N.PT (an old F-35C stand-in):
  use F35A.PT, F35B.PT, F35C.PT; the game falls back to its own factory files. ARLEIGHB.NT (old Arleigh
  Burke; the new one is ARLE.NT).
Other
  NOSE18.PIC nose art with a clean background, AA-10C (AA10C.JT).
  Full-length rear-view mirrors in the F/A-18, F-29 and Rafale cockpits.
  New cockpits: F-15C, F-15SE, F-35A/B/C (build v003); F6F mirror and MFD frame (v004).
  F6F Hellcat: folding wings and elevators now sit exactly on the body
  when spread, folded or neutral, no more gaps (build v005).
  USS Essex and HMS Queen Elizabeth fire their guns again: their main
  guns are primary weapons in ESSE.NT / ELIZ.NT (build v006).
  F-15C, F-15SE, F-35A/B/C and F6F cockpits: MFD-safe colours, so the
  target camera title bar and MFD text show in white (build v011).
  F-35A/B/C cockpit: a small see-through hole above the left MFD is
  closed (build v013).
  Zero (ZERO21) and F6F Hellcat: thin and bent faces split into triangles,
  which fixes a rare crash in outside views (build v014).
  F6F Hellcat: US 1942 stars (white star on a blue disc) on the wings and
  both fuselage sides instead of FA's generic national insignia (build v015).
  B-17G: the nine gun positions are secondary weapons, so with FA.EXE r10
  (MT8, aircraft multi-target) each gunner picks its own target (build v015).
  Build v044 (JKP601_A, _D and _E changed):
    F-4 PHANTOM II FAMILY: every F-4 now has drawn pylons and stores
    (AIM-7 in the belly wells, AIM-9 on the inboard pylon rails, bombs,
    GBUs, AGMs and tanks on the pylons and centreline, as many as are
    loaded), an animated afterburner, 3D gear with the factory wheel art
    and moving stabilators.
    Short nose (US Navy / RAF): F4J.SH (wing fold when parked) and the
    reskins F4X.SH (black), F4B.SH (Vietnam camo), F4D.SH (desert),
    F4G.SH (grey) with their own _F4X/_F4B/_F4D/_F4G.PIC.
    Long nose (USAF): new F-4E shape (longer nose with the M61 gun
    fairing underneath, no wing fold) as F4E.SH (grey, own _F4E.PIC)
    and the reskins F4EG.SH (grey), F4ED.SH (desert) and F4EB.SH (jungle).
    PTs on the right shape with era loadouts: F4.PT (F-4G Wild Weasel,
    four HARMs), F4E.PT, F4EE.PT, F4EV.PT, F4F.PT (F-4F ICE, AIM-120),
    F4B.PT, F4M.PT, F4X.PT, F4J.PT, and new F4DV.PT (F-4D USAF), F4DI.PT
    (F-4D Iran) and F4S.PT (F-4S USN). Stations: centreline heavy (big
    bombs, tanks), four belly wells radar missiles, inboard pylon bombs
    and missiles (no tanks), outboard pylon anything incl. tanks; weight
    limits fit the stores; landing speed feel like the other jets.
    F-15 EAGLE FAMILY: F15.SH (F-15C, light blue-grey top camouflage),
    F15E.SH (F-15E Strike Eagle, new shape with conformal tanks) and
    F15I.SH (F-15I Ra'am, IAF camouflage) with drawn pylons and stores,
    animated afterburner, 3D gear and moving surfaces; own textures
    _F15/_F15E/_F15I.PIC; F15.PT, F15E.PT, F15I.PT stations. New F-15A
    (F15A.PT, F15A.SH, _F15A.PIC: AIM-9B, AIM-7E, tanks) and F-15C Gold
    Eagle F15G.SH/_F15G.PIC (dark camo) used by F15H.PT and F15M.PT.
    F15J.PT is now named F-15CJ Eagle.
  Build v063 (JKP601_A and _B changed):
    Crash fix: FA.EXE copies the short name of an aircraft into a 16-byte
    buffer when a wingman or AWACS calls it out on the radio ("bandit ...
    He's at your ..."), adding an "s" for a group. A short name of 15 or
    more characters overwrote the return address and crashed the game.
    Short names shortened to 14 characters or fewer: N1K.PT "Shiden-Kai",
    HAR7.PT "Harrier GR.7", HAR3.PT "Harrier GR.3", G4.PT "Super Galeb",
    the carriers CVN64.NT "Constellation", CVN65.NT "USS Enterprise",
    CVN70.NT "Carl Vinson", ELIZ.NT "Q. Elizabeth" and ALLENMS.NT
    "Allen M Sumner". Every PT and NT in JKP601 and every factory PT now
    has a short name of 14 characters or fewer.
  Build v062 (JKP601_A, _C, _D and _E changed):
    New C-47A Skytrain (C47.PT, C47.SH with shadow C47_S and wrecks
    C47_A..D, _C47.PIC/_C47W.PIC, D-Day stripes) carrying 28 paratroopers
    (PARA.JT, PARA.SH = the factory ejected pilot under an open chute).
    Airwolf AW-27: white vapour lines from the guns; hawke's AIRWOLF.PT
    with the high-speed turn.
    Tankers keep the hose / boom stowed on the runway or carrier deck:
    KC130.SH, KC135.SH, KC10.SH, KA6D.SH, MQ25.SH.
    No more gaps at the hinges: moving parts are drawn fixed on the body
    when they are at rest and only move as separate parts while they
    deflect: F-14 family stabilators (F14, F14B, F14J, F14S, F14W, FIR,
    FBC), F/A-18 family folding wings spread and folded (F18, F18C, F18E,
    F18F, F18G, F18M, F18T, F18U), WWII B24, B29, C47, DC3, FW200, HALI,
    HE177, JU88, LANCA ailerons (and B29/LANCA elevators, B29/FW200
    rudders), F22/ATF thrust-vector paddles, F35B swivel nozzle.
  Build v061 (JKP601_C, _D and _E changed):
    Airwolf: the main and tail rotors stop when the engine is off and spin
    faster as you open the throttle (real two-blade rotors at low speed,
    the blur disc at high speed); white blades with red tip bands.
    New nuclear weapons set (hawke's old _NUKE6 library, fixed to history):
    B43.JT (B43, 1 Mt), B6120.JT (B61 Mod 10), MK53.JT (Mk 53, 9 Mt),
    SRAM.JT (AGM-69A SRAM), ASMP.JT (French ASMP), BSTEEL.JT (Blue Steel)
    and new ALCM.JT (AGM-86B), each with a $NAME.PIC loadout icon. The
    test library _NUKE7.LIB is no longer needed: delete it (and any old
    _NUKE6.LIB, whose 2S6.JT replaces the R-37 missile).
  Build v060 (JKP601_A and _D changed):
    Airwolf: the wheels now touch the ground (main wheels 1 ft lower and
    the collision floor moved up to the wheel bottoms), so it sits on
    runways and carrier decks instead of floating; hawke's updated
    AIRWOLF.PT.
  Build v059 (JKP601_A, _D and _E changed):
    New Airwolf helicopter (AIRWOLF.PT, AIRWOLF.SH, _AIRWOLF.PIC), built
    from the Ka-52 shape with hawke's hand edits and his own black/white
    skin: spinning F/A-18 wheel hubs on the retractable gear and two
    animated afterburner flames. Flies twice as well as a normal helicopter
    and reaches F-16 speed with the afterburner on.
  Build v058 (only JKP601_D changed):
    F16I.SH and F16DPL.SH: one face of the MK-84 store (the yellow band)
    was a bent five-corner face that crashed FA in the external view (the
    F-16I parked on the ground). It is now a flat four-corner face. FA.exe
    Rev r18 (FL1) also stops this kind of crash for every shape.
  Build v057 (only JKP601_A changed):
    F-16 intake pods as on the real aircraft (PT hardpoint 9, AEMP1: one
    = right pod, two = both). None: F16AN Netz, F16N aggressor, F2A,
    F16XL, F16XLE. One: F16B, F16DBK, F16DGR, F16DPL, F16I, F16C52,
    F16V70, F16V20. Two: F16C, F16D52, F16TI, and F16E (Blk 40 LANTIRN),
    which now uses the JKP F-16 hardpoint layout like F16C.
  Build v055 (JKP601_A, _D and _E changed):
    THE F-16 FAMILY, every F-16 on the new shape (story and film on
    https://fashion-hawke.vercel.app/tools/f16.html ):
    All F-16 PTs tuned to the real aircraft: engine thrust (F100-PW-200,
    -220, -229, F110-GE-100, -129), empty weight, internal fuel, ceiling
    (55,000 / 53,000 / 50,000 ft), the jet landing feel (touch down at
    170 kt, the flight path sinks from 220 kt) and the F-16 cockpit
    (f16c.HUD).
    Factory names stay: F16 (F-16A Blk 15), F16C (F-16CJ Blk 50), F16E
    (F-16C Blk 40), F16F (F-16C Blk 30), all on the new F16.SH. F31E, F31F and F31V are the factory X-31 again (JKP
    had put F-16s there); those F-16s got their own names:
      F16AN  F-16A Netz (Israeli desert camo, F16AN.SH, _F16AN.PIC)
      F16B   F-16B Blk 20 ROCAF (two-seat F16D.SH)
      F16D52 F-16D Blk 52 (was F16D.PT)
      F16DBK F-16D Blk 40 Israeli camo (spine, Israeli camo, F16DBK.SH)
      F16DGR F-16D Blk 50 Hellenic AF (spine, F16DSP.SH)
      F16DPL F-16D Blk 52+ Polish AF (spine + CFT, F16DPL.SH)
      F16I   F-16I Sufa (spine + CFT, desert camo; was F16IS/F16U)
      F16C52 F-16C Blk 52+ (conformal tanks, F16CFT.SH; was F31F)
      F16V70 F-16V Blk 70 ROCAF (conformal tanks, F16CFT.SH)
      F16V20 F-16V ROCAF Apollo livery (was F16T)
      F16TB / F16N / F16TI  Thunderbirds, F-16N aggressor, tiger stripes
      F16CCV YF-16 CCV with moving canards (was F16X)
      F2A    Mitsubishi F-2A, blue digital camo (F2A.SH, _F2A.PIC; was F31V)
    MK-83 fuze crash fix in F16.SH, F16D.SH, F16XL.SH, F16XLE.SH, and the
    thin store face fix in 50 other jets (F-14, F-15, F/A-18, F-4 ...).
  Build v054 (JKP601_A, _D and _E changed):
    F-16C (F16.SH) and F-16D (F16D.SH): Kuoyi's bigger squadron badge
    on the fin; the F-16D now lowers its flaps too.
    F-16XL (F16XL.SH): flaps and the same fin badge.
    F-16XL BLACK LIVERY (F16XLE.SH, _F16XLE.PIC, F16XLE.PT, new): the
    F-16XL in black with an off-white nose and a yellow edge line, the
    black faces lit so the shape still reads.
  Build v053 (JKP601_A, _D and _E changed):
    F-16 FIGHTING FALCON FAMILY, all on one new texture _F16.PIC:
    F-16C (F16.SH, F16C.PT): Kuoyi's hand-tuned F-16 shape (stock fin)
    with moving stabilators, flaperons and rudder, 3D gear with the
    factory wheel art, an animated afterburner, speed brakes drawn in
    the right order, F-14 style canopy glare, and drawn pylons and
    stores: Mk-83/84 (Mk-82 drawn as Mk-83), GBU-12 and JDAM, AGM-65
    Maverick, AIM-9, AIM-120 (AIM-7 and HARM use its shape with their
    own colour band), Harpoon, rocket pods, tanks and the intake-side
    targeting pods.
    F16C.PT is Kuoyi's own loadout. The other PTs on f16.SH (F16, F16E,
    F16F) show the new shape too.
    F-16D (F16D.SH, F16D.PT, new): the two-seater, with the F/A-18
    two-seat cockpit, canopy glare and the same stores.
    F-16XL (F16XL.SH, F16XL.PT, new): the cranked-arrow wing prototype,
    curved leading edge, fuselage plug, elevons split into flap and
    aileron, wingtip missiles, and A-6 style Mk-82 six-pack / three-pack
    racks on the wing (dropped one bomb at a time).
    S-3B VIKING (S3.PT): landing feel like the other slow planes (the
    flight path starts to sink from 1.3 x stall speed).
  Build v052 (JKP601_A, _D and _E changed):
    S-3B VIKING (S3VIK.SH, new _S3V.PIC, S3.PT): the old S-3 was an E-2
    without its radar dome. The new one is rebuilt from the E-2C to the
    real S-3B, with Kuoyi's own vertex edits: TF34 engines on pylons under
    the wings (A310 nacelles) with a spinning fan, F/A-18 style main gear
    from the fuselage, a longer nose leg, wings that fold UP when parked,
    wing pylons with drawn Harpoons, a split weapons bay under the
    fuselage that opens, and moving elevators, rudder and ailerons.
    Own texture _S3V.PIC (the E-2C art plus the fan and nacelle pictures).
    S3.PT (Kuoyi's): two MK46 torpedoes in the bay (not drawn, the bay
    opens), an AGM-84A Harpoon pair on the wing pylons, weapons-bay flag.
    B-17G (B17.PT): carpet bombing switched on (NPC_TYPE $2) and the bays
    carry MK82X2.JT x3 each (still 12 bombs), so the AI drops the whole
    load in one pass.
    F/A-18F (F18F2.PT): no AEMP-1 pod; the stations are laid out like
    F18F.PT so F18F.SH draws the stores on the right pylons.
  Build v051 (JKP601_A, _D and _E changed):
    KA-6D INTRUDER TANKER (KA6D.SH, KA6D.PT, new): the A-6 with four
    wing drop tanks on drawn pylons and a buddy refueling pod built into
    the centreline. The pod's ram-air turbine spins, the hose and drogue
    reel out slowly like the KC-130's when a receiver closes from behind,
    and the pod and its tail ring turn green while fuel flows.
    MQ-25A STINGRAY (MQ25.SH, MQ25.PT, _MQ25.PIC, new): the Navy tanker
    drone, built from the 3-view: chined body, V tail, hook, 3D gear and
    up-and-over wing fold. The KA-6D buddy pod hangs under the left wing,
    a pylon and drop tank under the right. Own shadow MQ25_S.SH, wrecks
    MQ25_A..D.SH and _MQ25W.PIC.
    F-14 TOMCAT RADOME (F14, F14B, F14J, F14S, F14W, FIR, FBC .SH;
    _F14B, _F14J, _F14S, _F14W .PIC): the radome is rebuilt like the
    F/A-18's nose, a few long rings of faces in one smooth lit grey, so it
    no longer looks faceted or brighter than the rest of the nose. Painted
    noses keep their paint; on the black-nosed F14J / F14S the black is
    cut along the paint edge into unlit black faces (no light cracks),
    with a straight, symmetric edge, and the cockpit side band is gone.
  Build v050 (JKP601_A and _D changed):
    A-6E / A-6A INTRUDER (A6.SH, A8.SH, A6.PT, A6V.PT): small white TRAM
    turret with a grey band under the nose; wing Mk-82s half a bomb
    further aft; the outboard pylons now carry MK82X2.JT x6 (each round
    drops a pair and the drawn six-pack loses two bombs), all four wing
    pylons take 6 x MK82X2 (7,200 lb); carpet bombing switched on, so
    the AI drops the whole load in one pass like the B-52D.
    A-7E CORSAIR II (A7.SH, A7.PT): the same Mk-82 six-pack on the
    middle wing pylons (MK82X2.JT x6 default), carpet bombing on, maximum
    weight 50,000 lb.
    CARPET BOMBING in a PT is the first value of NPC_TYPE (bit $2), not
    the plane flag $200 (FA.EXE never reads that one). With it the AI
    fires the JT's 'carpet burst' rounds per pass instead of the normal
    burst: MK82X2.JT has 30, MK82.JT only 3.
  Build v049 (JKP601_A, _B, _D and _E changed):
    A-6E INTRUDER (A6.PT, A6.SH, _A6.PIC): Kuoyi's hand-tuned A-6E shape
    with 3D gear, moving stabilators and wing-top spoilers (the A-6 has
    no ailerons), wingtip speed brakes, wings that fold when parked, and
    drawn pylons and stores: a real six-pack Mk-82 rack (MK82.JT x12 is
    dropped one bomb at a time), Mk-84, GBU-12 and GBU-10 laser guided
    bombs, Maverick and rocket pods. Real A-6E data (18,600 lb class,
    42,400 ft, +6/-2 G) with extra take-off thrust for the jet landing
    feel.
    A-6A INTRUDER (A6V.PT, A8.SH, _A8.PIC): the same shape in the A-6A
    colours, rocket pods inboard and a Mk-82 six-pack on each outboard
    pylon.
    A-7 CORSAIR II (A7.PT A-7E, A7D.PT A-7D, A7V.PT A-7A, A7.SH,
    _A7.PIC): Kuoyi's hand-tuned shape with 3D gear, moving surfaces,
    wing fold, drawn pylons and stores (AIM-9 rails, Mk-82/84, Maverick,
    HARM, rocket pods with tube holes, tanks); PTs follow each version's
    engine, ceiling and loadout.
    A-4 SKYHAWK (A4.SH = A-4M with the hump, new A4E.SH = early A-4E
    without it, _A4.PIC, _A4E.PIC, A4M.PT, A4E.PT): shorter 3D gear with
    a slight nose-up sit, moving surfaces, drawn pylons and stores with
    X fins, tanks and LAU-61 pods with tube holes.
    F-100C SUPER SABRE (Century Series #2: F100C.PT, F100C.SH + shadow
    F100C_S and wrecks F100C_A..D, _F100C.PIC, _F100CW.PIC): polished
    natural metal, red nose ring and tail bands, animated afterburner,
    tanks, AIM-9B and Mk-84/Mk-82 on drawn pylons. F100D.PT is unchanged.
    CV-64 CONSTELLATION (CVN64.NT "Kitty Hawk Class CV-64", CVN64.SH,
    island CVN64T.SH via ~CVN64T.OT, sinking wreck CVN64_A.SH, _CVN64/
    _CVN64T/_CVN64TD/_CVN64_A.PIC): the factory Kitty Hawk with hull
    number 64, drawn arresting wires, rough-sea motion and deck crew.
    Needs FA.EXE r15 or later.
    CVN-70 CARL VINSON: deck crew added (CVN70.SH, _CVN70.PIC).
  Build v048 (JKP601_B, _D and _E changed):
    CVN-70 CARL VINSON: new CVN70.NT, CVN70.SH, island CVN70T.SH (via
    ~CVN70T.OT), sinking wreck CVN70_A.SH and _CVN70/_CVN70T/_CVN70TA/
    _CVN70_A.PIC. The factory Nimitz shape with only two additions:
    drawn arresting wires that pull into a V on the caught wire, and
    rough-sea pitch and roll set by the mission wind. Hull number 70 on
    the bow deck and the island. Needs FA.EXE r15 or later.
    CVN-68 NIMITZ and CVN-65 ENTERPRISE: new island hull numbers
    (_CVN68T.PIC, _CVN65T.PIC) drawn from Kuoyi's number sheet.
  Build v047 (JKP601_A, _D and _E changed):
    F-101A VOODOO (Century Series #1): new F101A.PT, F101A.SH and
    _F101A.PIC. Built from the factory Buccaneer shape (BUC.SH) with
    Kuoyi's hand edits: grey skin, black radome and anti-glare panel,
    US star-and-bar on the nose, 3D gear, animated afterburner, black
    intakes with grey rims, F350 tanks and a MK-82 drawn against the
    belly (no pylons). Real F-101A envelope (Mach 1.52, 50,300 ft,
    +6/-2 G) and landing feel. Uses the factory buc_s.SH shadow.
  Build v046 (JKP601_A, _D and _E changed):
    F-15EX EAGLE II: new F15EX.PT, F15EX.SH and _F15X.PIC. The F-15E
    shape with the simple F-15C camouflage pattern in the EX colours
    (blue-grey patches over light grey, grey nose cone). No tanks:
    GBU-31 JDAM, GBU-39 SDB x4 racks on the conformal tanks, AIM-9X,
    AIM-120D. F-15E flight model.
  Build v045 (JKP601_A, _D and _E changed):
    F-15CJ FLAME LIVERY: new F15J.SH (navy with flames on top, navy fins,
    no hinomaru) + _F15J.PIC; F15J.PT (F-15CJ Eagle) now uses f15j.SH.
    F-4E LONG NOSE RAISED: F4E.SH, F4EG.SH, F4ED.SH and F4EB.SH get the
    nose 1 unit higher (all detail levels), matching the real F-4E line.
  Build v043 (JKP601_D and _E changed):
    ROUGH SEAS ON THE NIMITZ AND ENTERPRISE (CVN68.SH, CVN68T.SH,
    CVN65.SH, CVN65T.SH): the carrier pitches and rolls with the mission
    wind speed (wind 10 or less: calm sea; 10 to 45: grows evenly; 45 and
    more: pitch +-3 and roll +-5 degrees), so landing gets harder. Parked
    planes, the deck crew, the jet blast deflectors and the tractors stay on
    the moving deck, catapult launches follow the deck, and the wake lies
    flat on the sea (seen from the deck it follows the ship). No FA.EXE change.
    F-14 (7 SHs): main wheels are drawn after the ventral fins, so they no
    longer disappear behind them; F14J/S/W: no line under the afterburner flame.
    F-22 (F22.SH, ATF.SH) and YF-23 (F23.SH): thrust vectoring moves the
    nozzles only in the last quarter of stick travel; YF-23 black wing
    leading-edge triangle fixed, wrecks F23_A/B/C rebuilt to match.
    Bf 109F-4 and B-17G: thin bent faces split into triangles (rare crash
    in outside views).
  Build v042 (JKP601_A, _D and _E changed):
    F-8 CRUSADER UPGRADE (F8.SH, F8J.PT, F8EFN.PT): the variable-incidence
    wing rises 7 degrees for landing and the catapult with the red root
    face showing, the outer wings fold when parked, all-moving
    stabilators, ailerons and rudder follow the stick (AI too), 3D gear
    with the factory wheel art and a kneeling nose on the catapult, an
    animated afterburner, and drawn AIM-9s on the cheek rails plus wing tanks,
    bombs and rocket pods. F8J/F8EFN PTs carry the new stations.
  Build v041 (JKP601_A, _D and _E changed; needs FA.EXE r17):
    TCS TIGER'S CLAW CV-07, A FLYING CARRIER (TCLAW.PT): take off from a
    runway, fly it from the bridge, and other planes land on it, park
    and launch from its catapult while it flies. Own wrecks TCLAW_A..D,
    shadow TCLAW_S, textures _TCLAW/_TCLAW_A. Needs FA.EXE r17 (FC3) or
    later, which is in the FAshion download pack.
    F-14 (7 SHs), F/A-18 (8 SHs), E-2C and E-2D: the nose gear shortens
    while hooked to the catapult and comes back over 1 s after launch;
    F-14/F-18 gear struts use the factory gear art.
    YF-23: sharper nose (Kuoyi's edit), wrecks to match, F-14 grey paint.
    F-86F: the yellow band leans like the real aircraft.
  Build v039 (only JKP601_D changed):
    YF-23 SHOOT-DOWN CRASH FIXED: the wrecks F23_A, F23_B and F23_C.SH
    carried the FA insignia op, which FA cannot draw on a wreck piece
    (it has no owner aircraft), so FA crashed when a YF-23 was shot
    down. The insignia is removed from the wrecks; the flying YF-23
    keeps it.

  WWII weapons (build v016): real guns, one JT per gun type and count
  (M2_50X6 = six .50 Browning, MG151X4, MK108X4, HISPX4, T99X2 ...),
  rail rockets HVAR, RP3 (RP-3), RS82 (RS-82), R4M, torpedoes MK13
  (aircraft, drop low, about 60 ft) and MK14 (submarine), MK46 now drawn as
  a torpedo and lockable; loadout pictures borrowed from similar weapons.
  30 PTs fixed that could crash FA when returning to the debrief (flight
  envelope divide by zero) (build v016).
  F/A-18F Block II (F18F2.PT) and B-17 PT edits (build v016).

  AERIAL TORPEDOES (build v017): FA itself flies a dropped torpedo
  straight to the ship like a slow missile. TORP.SH now draws what you
  expect to see: the torpedo leaves the plane on a falling arc like a
  bomb (grey body, black nose, fins, spinning propeller), enters the water
  with a burst of white spray and then runs on the surface with a wake
  that grows behind it. MK13 runs at 60 kt so it can catch a ship.
  Torpedo bombers (B5N, TBF, G4M1) use the new AI program TB.BI: they
  come down to about 100 ft and drop low instead of from high altitude.
  F6F Hellcat: one more face fixed that could crash FA in outside views
  (build v017). The 12 x .303 Browning JT is now BR3X12.JT (the old name
  BR303X12.JT made the loadout screen overflow - delete it if you have it).
  PILOT GUNS DO NOT FIRE BY THEMSELVES (build v018): since FA.EXE r10 (MT8)
  a gun hardpoint marked Secondary fires on its own like a gunner. Fixed
  guns the pilot fires are now Primary in ZERO21, MIG15BIS, MIG17F, MIG19,
  TU16 and TU16C (the Zero's 20 mm used to fire on its own); gunner
  positions (Secondary + automatic slewing) still pick their own targets.

FA.EXE NEEDED FOR THE FILE COUNT (build v020)
  With the 4 factory LIBs, JKP601 v063 has 10,753 files. The original
  FA.EXE indexes at most 9,950; FA.exe Rev r01 (FA_BIG) and every later
  build (the one in the FAshion download pack) take 100,000.

FA.EXE NEEDED FOR DROP TANKS (build v016)
  FA's loadout screen lists at most 250 weapon files (JT, SEE, GAS, ECM).
  JKP601 v016 has more JT/SEE than that, so with an older FA.EXE the drop
  tanks and ECM pods are missing from the loadout screen. FA.exe Rev r13
  (LD2_2) raises the list to 500; it is in the FAshion download pack and
  on the FA.exe Rev list on the home page.

Full list of new and updated files: see the page above.


VERSION NUMBERS
---------------
The zip and this README carry a build mark (.v001 ... .v006, then .v011, .v012, .v013, .v014, .v015, .v016, .v017, .v018, .v019, .v020, .v021, .v022, .v023, .v024, .v025, .v026, .v027, .v028, .v029, .v030, .v031, .v032, .v033, .v035, .v036, .v037, .v038, .v039, .v041, .v042, .v043 ... .v051, .v052, .v053, .v054, .v055, .v057, .v058, .v059, .v060, .v061, .v062, .v063) that goes up
every time the same JKP version is rebuilt, so you can tell an old download.
Since build v011 this mark is the same number as the FAshion download
pack (FA_JKP.vNNN.zip) that carries it; builds v007-v010 were skipped.
Every build gets the next number: JKP600, JKP601, JKP602 ... JKP699, JKP700.
A higher number is always newer. Install only one JKP version at a time.


IF A FILE OF YOURS DOES NOT SHOW UP
-----------------------------------
For a file that exists in several places, FA uses the copy whose file
(LIB or loose file in the FA folder) has the newest date. A loose file
you edited after installing JKP wins over the copy in JKP.


FOR LIB MAKERS
--------------
Rules every LIB must follow, and a LIB checker:
  https://fashion-hawke.vercel.app/tools/lib_release.html
Built with falib: https://github.com/kuoyichen/FAoutput (tools/falib.py)


Fighters Anthology is a trademark of Electronic Arts. Fan project by hawke.
