from extras import bag, beanie, cap, glasses, headphones, round_, scarf, square
from patterns import apron, buttons, hood, lengthened, patch, shortened, skirt, ties
from sew import Cut
from shoes import sneakers, soled

OVER_SHOES = dict(foot=0.016, toes=0.016, shin=0.004)
OVER_TROUSERS = dict(pelvis=0.012, leg=0.012)
OVER_A_SHIRT = dict(pelvis=0.018, leg=0.014, waist=0.010, chest=0.009, collar=0.007, arm=0.010, fore=0.008)
JACKET = (8, 11, 10, 9, 0, 1, 2, 3, 4, 5)

WARDROBE = {
    "tee": Cut(
        "male_casualsuit04", (0,), dict(chest=0.010, waist=0.018, pelvis=0.016, arm=0.007, collar=0.004), longer=1.03, splits=2,
        pins=dict(neck=(1, 0.03)), under=OVER_TROUSERS, bend=6e-5,
    ),
    "shirt": Cut(
        "male_casualsuit03", (0,), dict(chest=0.012, waist=0.018, pelvis=0.016, arm=0.012, fore=0.010, collar=0.003), longer=1.03, splits=2,
        pins=dict(neck=(1, 0.05), cuff=(0.7, 0.05)), layered=0.5, under=OVER_TROUSERS, bend=2.5e-5, trims=(buttons(7, 0.10, 0.88),),
    ),
    "sweater": Cut(
        "toigo_fisherman_sweater", (0,), dict(chest=0.014, waist=0.020, pelvis=0.012, arm=0.016, fore=0.016, collar=0.004), longer=1.05, wider=1.01,
        pins=dict(neck=(1, 0.03), cuff=(0.8, 0.05), hem=(0.5, 0.05), waist=(0.5, 0.05)), under=OVER_TROUSERS, bend=6e-6,
    ),
    "hoodie": Cut(
        "toigo_fisherman_sweater", (0,), dict(chest=0.022, waist=0.034, pelvis=0.020, arm=0.024, fore=0.022, collar=0.006), longer=1.05, wider=1.02,
        pins=dict(neck=(1, 0.03), cuff=(0.8, 0.05), hem=(0.5, 0.05), waist=(0.5, 0.05)), under=OVER_TROUSERS, bend=1e-5, trims=(hood,),
    ),
    "jacket": Cut(
        "male_casualsuit05", (0, 1), dict(chest=0.016, waist=0.016, pelvis=0.014, arm=0.014, fore=0.012, collar=0.008), longer=1.02, splits=2,
        pins=dict(neck=(1, 0.05), cuff=(0.7, 0.04)), layered=0.6, under=OVER_A_SHIRT, bend=5e-6,
    ),
    "blazer": Cut(
        "toigo_male_suit_3", JACKET, dict(chest=0.008, waist=0.010, pelvis=0.010, arm=0.009, fore=0.008, collar=0.006), longer=1.01,
        pins=dict(neck=(1, 0.06), cuff=(0.6, 0.03)), layered=0.7, under=OVER_A_SHIRT, bend=2e-6,
    ),
    "coat": Cut(
        "toigo_male_suit_3", JACKET, dict(chest=0.014, waist=0.018, pelvis=0.020, arm=0.014, fore=0.012, collar=0.010), longer=1.01,
        pins=dict(neck=(1, 0.06), cuff=(0.6, 0.03)), layered=0.7, under=OVER_A_SHIRT, bend=3e-6, shape=lengthened(-0.03, 2.5, 0.08), hangs=1.0, peek=0.12,
    ),
    "dress": Cut(
        "toigo_shift_dress", (0,), dict(chest=0.004, waist=0.004, pelvis=0.008), splits=0,
        pins=dict(neck=(1, 0.03)), bend=5e-5, shape=lengthened(0.12, 1.15, 0.35), hangs=1.0, peek=0.12,
    ),
    "jeans": Cut(
        "male_casualsuit03", (1,), dict(pelvis=0.004, leg=0.006, shin=0.009, waist=0.003), longer=1.025, splits=2,
        pins=dict(waist=(1, 0.05), hem=(1, 0.05), ankle=(0.3, 0.02)), under=OVER_SHOES, bend=5e-6,
        trims=(patch((0.075, -0.045, -1), (0.13, 0.14), point=0.02), patch((-0.075, -0.045, -1), (0.13, 0.14), point=0.02)),
    ),
    "chinos": Cut(
        "toigo_male_suit_3", (12,), dict(pelvis=0.006, leg=0.012, shin=0.012, waist=0.003), longer=1.015,
        pins=dict(waist=(1, 0.05), hem=(1, 0.05), ankle=(0.3, 0.02)), under=OVER_SHOES, bend=1e-5,
    ),
    "shorts": Cut(
        "male_casualsuit03", (1,), dict(pelvis=0.006, leg=0.018, waist=0.003), longer=1.01, splits=2,
        pins=dict(waist=(1, 0.05), hem=(1, 0.05)), bend=8e-6, shape=shortened, peek=0.10,
    ),
    "skirt": Cut(skirt(1.02, 0.42), splits=0, pins=dict(waist=(1, 0.03)), bend=4e-5, hangs=1.0, peek=0.12),
    "overalls": Cut(
        "male_worksuit01", (2, 3, 4, 5), dict(pelvis=0.012, leg=0.012, shin=0.012, waist=0.010, chest=0.006), longer=1.02,
        pins=dict(neck=(1, 0.1), ankle=(0.3, 0.02)), layered=0.7, under=dict(OVER_SHOES, chest=0.012, waist=0.010, collar=0.008), bend=5e-6,
    ),
    "apron": Cut(apron(), splits=0, under={**OVER_A_SHIRT, "chest": 0.018, "waist": 0.022, "pelvis": 0.024}, bend=8e-6, trims=(ties,), hangs=1.0, peek=0.12),
    "sneakers": Cut(sneakers, is_stiff=True, peek=0.015, fine=4200, rough=500),
    "boots": Cut(
        "toigo_ankle_boots_male", (0, 1), is_stiff=True, peek=0.02, fine=2800, rough=400,
        shape=soled((-0.08, 0.006), (-0.02, 0.006), (0.01, 0.001), (0.04, -0.002), (0.07, -0.008), (0.10, -0.0115), (0.22, -0.0118)),
    ),
    "loafers": Cut(
        "shoes01", (0, 1, 2, 3), is_stiff=True, peek=0.02, fine=3000, rough=400,
        shape=soled((-0.08, 0.0205), (-0.04, 0.0205), (0.0, 0.0115), (0.07, 0.0058), (0.13, 0.0055), (0.16, 0.0095), (0.22, 0.0105)),
    ),
    "scarf": Cut(scarf, is_stiff=True, peek=1, beyond=0.02, fine=4600, rough=500),
    "bag": Cut(bag, is_stiff=True, peek=1, beyond=0.03, fine=2600, rough=300),
    "beanie": Cut(beanie, is_on_head=True, fine=2600, rough=300),
    "cap": Cut(cap, is_on_head=True, fine=3000, rough=300),
    "round_glasses": Cut(glasses(round_), is_on_head=True, fine=1800, rough=300),
    "square_glasses": Cut(glasses(square), is_on_head=True, fine=1800, rough=300),
    "headphones": Cut(headphones, is_on_head=True, fine=2600, rough=300),
    "flats": Cut("toigo_ballet_flats", (0, 1), is_stiff=True, peek=0.012, fine=2400, rough=300, shape=soled((-0.08, -0.0062), (0.2, -0.0062))),
}
