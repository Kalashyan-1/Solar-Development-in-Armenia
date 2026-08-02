"""List the Armenian locations used in the study."""

import csv
import os

from defines import DATA_DIR, LOCATION_KEYS, LOCATIONS_CSV

LOCATIONS = [
    ("Yerevan", "Yerevan", 40.1792, 44.4991, 989, "capital", "Capital, low altitude urban basin"),
    ("YerevanAgro_SREP", "Yerevan", 40.1656, 44.2937, 950, "srep", "SREP ground station, semi desert"),
    ("Zvartnots", "Armavir", 40.1497, 44.3958, 865, "reference", "International airport site"),
    ("Ashtarak", "Aragatsotn", 40.2988, 44.3630, 1132, "city", "Regional capital"),
    ("Aparan", "Aragatsotn", 40.5911, 44.3585, 1857, "city", "High altitude plateau"),
    ("Talin_SREP", "Aragatsotn", 40.3839, 43.8736, 1641, "srep", "SREP ground station, volcanic plateau steppe"),
    ("Tsaghkahovit", "Aragatsotn", 40.6042, 44.1900, 1934, "town", "Aragats northern slope"),
    ("Byurakan", "Aragatsotn", 40.3358, 44.2761, 1400, "reference", "Byurakan Astrophysical Observatory"),
    ("Amberd_CRD", "Aragatsotn", 40.3833, 44.2500, 2000, "reference", "Nor Amberd cosmic ray station"),
    ("Aragats_CRD", "Aragatsotn", 40.4842, 44.1794, 3200, "reference", "Aragats high altitude research station"),
    ("Artashat", "Ararat", 39.9600, 44.5497, 830, "city", "Regional capital, Ararat valley floor"),
    ("Ararat_city", "Ararat", 39.8353, 44.7106, 830, "city", "Ararat town, semi desert valley"),
    ("Masis", "Ararat", 40.0656, 44.4106, 850, "city", "Ararat valley plain"),
    ("Vedi", "Ararat", 39.9086, 44.7181, 850, "city", "Southern Ararat foothills"),
    ("Armavir_city", "Armavir", 40.1547, 44.0378, 875, "city", "Regional capital"),
    ("Vagharshapat", "Armavir", 40.1717, 44.2917, 853, "city", "Historical Etchmiadzin"),
    ("Metsamor", "Armavir", 40.1381, 44.1500, 900, "city", "Site of Metsamor NPP"),
    ("Gavar", "Gegharkunik", 40.3572, 45.1264, 1980, "city", "Regional capital, PVsyst simulation site"),
    ("Sevan_city", "Gegharkunik", 40.5411, 44.9522, 1925, "city", "Lake Sevan north west shore"),
    ("Vardenis", "Gegharkunik", 40.1836, 45.7433, 1970, "city", "Eastern Sevan basin"),
    ("Martuni", "Gegharkunik", 40.1281, 45.3006, 1930, "city", "Southern Sevan basin"),
    ("Chambarak", "Gegharkunik", 40.7261, 45.0947, 1780, "city", "Northern Sevan basin"),
    ("Mets_Masrik_SREP", "Gegharkunik", 40.2112, 45.7145, 1944, "srep", "SREP station and Masrik 1 PV plant site"),
    ("Hrazdan_SREP", "Kotayk", 40.5011, 44.7612, 1845, "srep", "Regional capital and SREP ground station"),
    ("Abovyan", "Kotayk", 40.2711, 44.6297, 1420, "city", "Yerevan satellite city"),
    ("Charentsavan", "Kotayk", 40.4022, 44.6339, 1685, "city", "Hrazdan river gorge"),
    ("Byureghavan", "Kotayk", 40.3078, 44.6206, 1305, "city", "Small industrial city"),
    ("Nor_Hachn", "Kotayk", 40.2711, 44.5936, 1300, "city", "Kotayk foothills"),
    ("Tsakhkadzor", "Kotayk", 40.5372, 44.7192, 1841, "city", "Ski resort, Tsakhkunyats range"),
    ("Yeghvard", "Kotayk", 40.3239, 44.4886, 1345, "city", "Kotayk plateau"),
    ("Hanqavan", "Kotayk", 40.6547, 44.6247, 1980, "reference", "Heavy snow observation post"),
    ("Vanadzor", "Lori", 40.8128, 44.4886, 1350, "city", "Regional capital, dissected mountain valleys"),
    ("Alaverdi", "Lori", 41.0972, 44.6522, 780, "city", "Debed river copper mining town"),
    ("Stepanavan", "Lori", 41.0083, 44.3831, 1400, "city", "Lori plateau"),
    ("Spitak", "Lori", 40.8342, 44.2683, 1587, "city", "Rebuilt post 1988 earthquake"),
    ("Tashir", "Lori", 41.1128, 44.2894, 1500, "city", "Northern Lori plateau"),
    ("Tumanyan", "Lori", 40.9944, 44.6669, 1000, "city", "Debed gorge"),
    ("Akhtala", "Lori", 41.1517, 44.7639, 780, "city", "Far northeastern Lori"),
    ("Gyumri", "Shirak", 40.7942, 43.8478, 1550, "city", "Regional capital, high closed plateau"),
    ("Artik", "Shirak", 40.6167, 43.9800, 1720, "city", "Tuff quarries region"),
    ("Maralik", "Shirak", 40.5714, 43.8722, 1780, "city", "Shirak plain"),
    ("Ashotsk", "Shirak", 40.8636, 43.9058, 2000, "reference", "Coldest observation post"),
    ("Amasia", "Shirak", 40.9975, 43.7686, 1830, "town", "Northwest border area"),
    ("Kapan", "Syunik", 39.2078, 46.4058, 910, "city", "Regional capital, southern subtropical canyon"),
    ("Goris", "Syunik", 39.5111, 46.3383, 1400, "city", "Extreme wind observation post"),
    ("Sisian", "Syunik", 39.5197, 46.0322, 1585, "city", "Vorotan gorge, Zangezur"),
    ("Meghri", "Syunik", 38.9081, 46.2506, 650, "city", "Subtropical border town, PVsyst simulation site"),
    ("Kajaran", "Syunik", 39.1517, 46.1614, 1750, "city", "High altitude copper mining town"),
    ("Agarak", "Syunik", 38.8492, 46.2044, 715, "city", "Southernmost Armenian city"),
    ("Tatev", "Syunik", 39.3814, 46.2544, 1050, "reference", "Tatev monastery plateau, mid elevation"),
    ("Ijevan", "Tavush", 40.8783, 45.1500, 750, "city", "Regional capital, humid forest zone"),
    ("Dilijan", "Tavush", 40.7442, 44.8617, 1450, "city", "Forest resort, heavy snow"),
    ("Berd", "Tavush", 40.8797, 45.3919, 1145, "city", "Eastern Tavush"),
    ("Noyemberyan", "Tavush", 41.1697, 44.9928, 800, "city", "Northern border area"),
    ("Ayrum", "Tavush", 41.1078, 44.9192, 800, "reference", "Debed river observation post"),
    ("Yeghegnadzor", "VayotsDzor", 39.7581, 45.3336, 1195, "city", "Regional capital, wine country"),
    ("Vayk", "VayotsDzor", 39.7000, 45.4700, 1220, "city", "Southern Vayots Dzor"),
    ("Jermuk", "VayotsDzor", 39.8394, 45.6683, 2080, "city", "High altitude spa town"),
    ("Areni", "VayotsDzor", 39.7167, 45.2000, 1000, "reference", "Wine growing microclimate reference"),
]


def to_dicts():
    """Return the location list in a table friendly form."""
    return [dict(zip(LOCATION_KEYS, row)) for row in LOCATIONS]


def main():
    """Save the location list for the rest of the workflow."""
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(LOCATIONS_CSV, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(LOCATION_KEYS)
        writer.writerows(LOCATIONS)
    print("Wrote {} rows to {}".format(len(LOCATIONS), LOCATIONS_CSV))


if __name__ == "__main__":
    main()
