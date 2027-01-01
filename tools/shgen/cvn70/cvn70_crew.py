# CVN70 deck crew (ship_crew.py), stock Nimitz hull units: bow cats x 46 / -23 (planes at f ~200..240), waist cat aft end
# (-50, -78), wires f -185..-85 (port ends x -61..-77), island (spawned) x 47..128 f -118..-3, starboard elevators f 140..14
CREW = [  # job, (x0, f0), (x1, f1), phase ticks   (Yw = director waving)
    ('Yw', (66, 222), (80, 222), 0),       ('Yw', (-42, 215), (-42, 200), 700),     # catapult 1 / 2 directors
    ('Yw', (-30, -55), (-16, -65), 300),   ('Y', (30, 60), (54, 60), 1500),         # waist catapult director, taxi director
    ('G', (46, 250), (46, 250), 0),        ('G', (-66, -70), (-66, -70), 0),        # catapult hook-up crew
    ('G', (-92, -200), (-92, -213), 900),  ('G', (-86, -160), (-86, -160), 0),      # arresting gear crew (port edge)
    ('N', (104, 100), (104, 120), 200),    ('N', (80, 92), (80, 112), 1100),        # parking row crew
    ('R', (112, 70), (96, 70), 400),       ('R', (-44, 232), (-44, 222), 0),        # ordnance
    ('B', (84, 130), (84, 96), 600),       ('B', (62, 30), (78, 30), 1800),         # tractor / chock crew
    ('W', (12, 290), (12, 290), 0),        ('W', (-118, -170), (-118, -150), 2500), # safety, LSO
    ('N', (60, 262), (60, 262), 0),        ('N', (-48, 248), (-48, 248), 0),        # plane captains
]
