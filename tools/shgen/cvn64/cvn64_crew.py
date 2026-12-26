# CVN64 deck crew (ship_crew.py), stock Kitty Hawk hull units: bow cats x 46 / -17 (planes at f ~150..200), waist cat aft
# end (-55, -100), wires f -250..-139 (port ends x -46..-65), island (spawned) x 59..106 f -152..-41, elevators f 175..95, 55..-20
CREW = [  # job, (x0, f0), (x1, f1), phase ticks   (Yw = director waving)
    ('Yw', (66, 172), (80, 172), 0),       ('Yw', (-36, 165), (-36, 150), 700),     # catapult 1 / 2 directors
    ('Yw', (-35, -80), (-20, -90), 300),   ('Y', (30, 20), (54, 20), 1500),         # waist catapult director, taxi director
    ('G', (46, 200), (46, 200), 0),        ('G', (-70, -92), (-70, -92), 0),        # catapult hook-up crew
    ('G', (-80, -245), (-80, -232), 900),  ('G', (-82, -200), (-82, -200), 0),      # arresting gear crew (port edge)
    ('N', (92, 120), (92, 140), 200),      ('N', (70, 110), (70, 130), 1100),       # parking row crew
    ('R', (96, 30), (80, 30), 400),        ('R', (-38, 182), (-38, 172), 0),        # ordnance
    ('B', (76, 80), (76, 50), 600),        ('B', (50, 10), (66, 10), 1800),         # tractor / chock crew
    ('W', (14, 240), (14, 240), 0),        ('W', (-92, -215), (-92, -195), 2500),   # safety, LSO
    ('N', (62, 212), (62, 212), 0),        ('N', (-40, 196), (-40, 196), 0),        # plane captains
]
