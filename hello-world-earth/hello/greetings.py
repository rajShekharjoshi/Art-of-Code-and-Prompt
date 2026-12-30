"""'Hello' in every language used on the globe, the font for each script, which countries speak it,
and regional languages inside countries (each Indian state in its own script, Tibet, Wales, Quebec...)."""

F = dict(
    lat="NotoSerif-Bold.ttf", dev="NotoSerifDevanagari-Bold.ttf", ben="NotoSerifBengali-Bold.ttf",
    ori="NotoSerifOriya-Bold.ttf", guj="NotoSerifGujarati-Bold.ttf", gur="NotoSerifGurmukhi-Bold.ttf",
    tam="NotoSerifTamil-Bold.ttf", tel="NotoSerifTelugu-Bold.ttf", kan="NotoSerifKannada-Bold.ttf",
    mal="NotoSerifMalayalam-Bold.ttf", sin="NotoSerifSinhala-Bold.ttf", tib="NotoSerifTibetan-Bold.ttf",
    urd="NotoNastaliqUrdu-Bold.ttf", ara="NotoNaskhArabic-Bold.ttf", heb="NotoSerifHebrew-Bold.ttf",
    arm="NotoSerifArmenian-Bold.ttf", geo="NotoSerifGeorgian-Bold.ttf", cjk="NotoSerifCJK-Bold.ttc",
    tha="NotoSerifThai-Bold.ttf", lao="NotoSerifLao-Bold.ttf", khm="NotoSerifKhmer-Bold.ttf",
    mya="NotoSerifMyanmar-Bold.ttf", eth="NotoSerifEthiopic-Bold.ttf", tfn="NotoSansTifinagh-Regular.ttf",
    cas="NotoSansCanadianAboriginal-Bold.ttf",
)

# key: (language, hello, font)
L = {
    # South Asia
    "hi": ("Hindi", "नमस्ते", "dev"), "mr": ("Marathi", "नमस्कार", "dev"), "ne": ("Nepali", "नमस्ते", "dev"),
    "bn": ("Bengali", "নমস্কার", "ben"), "as": ("Assamese", "নমস্কাৰ", "ben"), "or": ("Odia", "ନମସ୍କାର", "ori"),
    "gu": ("Gujarati", "નમસ્તે", "guj"), "pa": ("Punjabi", "ਸਤ ਸ੍ਰੀ ਅਕਾਲ", "gur"), "ta": ("Tamil", "வணக்கம்", "tam"),
    "te": ("Telugu", "నమస్కారం", "tel"), "kn": ("Kannada", "ನಮಸ್ಕಾರ", "kan"), "ml": ("Malayalam", "നമസ്കാരം", "mal"),
    "ur": ("Urdu", "سلام", "urd"), "si": ("Sinhala", "ආයුබෝවන්", "sin"), "dz": ("Dzongkha", "ཀུ་ཟུ་ཟང་པོ།", "tib"),
    "bo": ("Tibetan", "བཀྲ་ཤིས་བདེ་ལེགས།", "tib"),
    # West & Central Asia
    "ar": ("Arabic", "مرحبا", "ara"), "fa": ("Persian", "سلام", "ara"), "ps": ("Pashto", "سلام", "ara"),
    "ku": ("Kurdish", "Silav", "lat"), "he": ("Hebrew", "שלום", "heb"), "tr": ("Turkish", "Merhaba", "lat"),
    "az": ("Azerbaijani", "Salam", "lat"), "hy": ("Armenian", "Բարեւ", "arm"), "ka": ("Georgian", "გამარჯობა", "geo"),
    "ug": ("Uyghur", "ياخشىمۇسىز", "ara"), "kk": ("Kazakh", "Сәлем", "lat"), "uz": ("Uzbek", "Salom", "lat"),
    "ky": ("Kyrgyz", "Салам", "lat"), "tg": ("Tajik", "Салом", "lat"), "tk": ("Turkmen", "Salam", "lat"),
    "mn": ("Mongolian", "Сайн байна уу", "lat"), "ru": ("Russian", "Привет", "lat"), "tt": ("Tatar", "Сәлам", "lat"),
    "sah": ("Sakha", "Дорообо", "lat"),
    # East & South-East Asia
    "zh": ("Chinese", "你好", "cjk"), "ja": ("Japanese", "こんにちは", "cjk"), "ko": ("Korean", "안녕하세요", "cjk"),
    "vi": ("Vietnamese", "Xin chào", "lat"), "th": ("Thai", "สวัสดี", "tha"), "lo": ("Lao", "ສະບາຍດີ", "lao"),
    "km": ("Khmer", "សួស្តី", "khm"), "my": ("Burmese", "မင်္ဂလာပါ", "mya"), "ms": ("Malay", "Apa khabar", "lat"),
    "id": ("Indonesian", "Halo", "lat"), "jv": ("Javanese", "Sugeng enjang", "lat"), "tl": ("Filipino", "Kumusta", "lat"),
    "ceb": ("Cebuano", "Maayong adlaw", "lat"), "tet": ("Tetum", "Bondia", "lat"),
    # Europe
    "en": ("English", "Hello", "lat"), "cy": ("Welsh", "Shwmae", "lat"), "gd": ("Scottish Gaelic", "Halò", "lat"),
    "ga": ("Irish", "Dia duit", "lat"), "fr": ("French", "Bonjour", "lat"), "br": ("Breton", "Demat", "lat"),
    "es": ("Spanish", "Hola", "lat"), "ca": ("Catalan", "Bon dia", "lat"), "eu": ("Basque", "Kaixo", "lat"),
    "gl": ("Galician", "Ola", "lat"), "pt": ("Portuguese", "Olá", "lat"), "it": ("Italian", "Ciao", "lat"),
    "de": ("German", "Hallo", "lat"), "gsw": ("Swiss German", "Grüezi", "lat"), "bar": ("Austrian German", "Servus", "lat"),
    "lb": ("Luxembourgish", "Moien", "lat"), "nl": ("Dutch", "Hallo", "lat"), "fy": ("Frisian", "Goeie", "lat"),
    "da": ("Danish", "Hej", "lat"), "sv": ("Swedish", "Hej", "lat"), "no": ("Norwegian", "Hei", "lat"),
    "fi": ("Finnish", "Moi", "lat"), "se": ("Sámi", "Bures", "lat"), "is": ("Icelandic", "Halló", "lat"),
    "kl": ("Greenlandic", "Aluu", "lat"), "pl": ("Polish", "Cześć", "lat"), "cs": ("Czech", "Ahoj", "lat"),
    "sk": ("Slovak", "Ahoj", "lat"), "hu": ("Hungarian", "Szia", "lat"), "ro": ("Romanian", "Bună", "lat"),
    "bg": ("Bulgarian", "Здравей", "lat"), "sr": ("Serbian", "Здраво", "lat"), "hr": ("Croatian", "Bok", "lat"),
    "bs": ("Bosnian", "Zdravo", "lat"), "sl": ("Slovene", "Živjo", "lat"), "mk": ("Macedonian", "Здраво", "lat"),
    "sq": ("Albanian", "Përshëndetje", "lat"), "el": ("Greek", "Γειά σου", "lat"), "mt": ("Maltese", "Bonġu", "lat"),
    "et": ("Estonian", "Tere", "lat"), "lv": ("Latvian", "Sveiki", "lat"), "lt": ("Lithuanian", "Labas", "lat"),
    "be": ("Belarusian", "Прывітанне", "lat"), "uk": ("Ukrainian", "Привіт", "lat"),
    # Africa
    "am": ("Amharic", "ሰላም", "eth"), "ti": ("Tigrinya", "ሰላም", "eth"), "om": ("Oromo", "Akkam", "lat"),
    "so": ("Somali", "Iska warran", "lat"), "sw": ("Swahili", "Jambo", "lat"), "lg": ("Luganda", "Oli otya", "lat"),
    "rw": ("Kinyarwanda", "Muraho", "lat"), "rn": ("Kirundi", "Amahoro", "lat"), "ln": ("Lingala", "Mbote", "lat"),
    "yo": ("Yoruba", "Báwo ni", "lat"), "ig": ("Igbo", "Ndewo", "lat"), "ha": ("Hausa", "Sannu", "lat"),
    "tw": ("Twi", "Akwaaba", "lat"), "ee": ("Ewe", "Woezɔ", "lat"), "wo": ("Wolof", "Nanga def", "lat"),
    "bm": ("Bambara", "I ni ce", "lat"), "sg": ("Sango", "Balao", "lat"), "zu": ("Zulu", "Sawubona", "lat"),
    "xh": ("Xhosa", "Molo", "lat"), "af": ("Afrikaans", "Hallo", "lat"), "st": ("Sesotho", "Lumela", "lat"),
    "tn": ("Setswana", "Dumela", "lat"), "sn": ("Shona", "Mhoro", "lat"), "ny": ("Chichewa", "Moni", "lat"),
    "bem": ("Bemba", "Muli shani", "lat"), "mg": ("Malagasy", "Salama", "lat"), "kri": ("Krio", "Kushe", "lat"),
    "ber": ("Tamazight", "ⴰⵣⵓⵍ", "tfn"), "ss": ("Swati", "Sawubona", "lat"),
    # Americas
    "jam": ("Jamaican Patois", "Wah gwaan", "lat"), "ht": ("Haitian Creole", "Bonjou", "lat"), "nv": ("Navajo", "Yá'át'ééh", "lat"),
    "haw": ("Hawaiian", "Aloha", "lat"), "iu": ("Inuktitut", "ᐊᐃ", "cas"), "nah": ("Nahuatl", "Niltze", "lat"),
    "yua": ("Yucatec Maya", "Ba'ax ka wa'alik", "lat"), "qu": ("Quechua", "Rimaykullayki", "lat"), "ay": ("Aymara", "Kamisaraki", "lat"),
    "gn": ("Guarani", "Mba'éichapa", "lat"), "srn": ("Sranan Tongo", "Fa waka", "lat"), "pap": ("Papiamento", "Bon dia", "lat"),
    # Oceania
    "mi": ("Māori", "Kia ora", "lat"), "tpi": ("Tok Pisin", "Gude", "lat"), "fj": ("Fijian", "Bula", "lat"),
    "sm": ("Samoan", "Talofa", "lat"), "to": ("Tongan", "Mālō e lelei", "lat"), "ty": ("Tahitian", "Ia ora na", "lat"),
    "ch": ("Chamorro", "Håfa adai", "lat"), "bi": ("Bislama", "Halo", "lat"), "rar": ("Cook Islands Māori", "Kia orana", "lat"),
}

ARAB = ["Egypt", "Libya", "Tunisia", "W. Sahara", "Mauritania", "Sudan", "Saudi Arabia", "Yemen", "Oman",
        "United Arab Emirates", "Qatar", "Bahrain", "Kuwait", "Syria", "Jordan", "Lebanon", "Palestine"]
SPANISH = ["Mexico", "Guatemala", "Honduras", "El Salvador", "Nicaragua", "Costa Rica", "Panama", "Cuba", "Dominican Rep.",
           "Puerto Rico", "Colombia", "Venezuela", "Ecuador", "Peru", "Bolivia", "Chile", "Argentina", "Uruguay", "Spain",
           "Eq. Guinea"]
FRENCH = ["France", "Monaco", "Burkina Faso", "Guinea", "Côte d'Ivoire", "Benin", "Cameroon", "Gabon", "Comoros",
          "New Caledonia", "St-Martin", "St-Barthélemy", "St. Pierre and Miquelon", "Wallis and Futuna Is.",
          "Fr. S. Antarctic Lands", "Mauritius", "Seychelles"]
PORTUGUESE = ["Brazil", "Portugal", "Angola", "Mozambique", "Guinea-Bissau", "Cabo Verde", "São Tomé and Principe"]
ENGLISH = ["United States of America", "United Kingdom", "Canada", "Australia", "Bahamas", "Barbados", "Trinidad and Tobago",
           "Belize", "Guyana", "Liberia", "S. Sudan", "Solomon Is.", "Kiribati", "Marshall Is.", "Micronesia", "Palau", "Nauru",
           "N. Mariana Is.", "Niue", "Pitcairn Is.", "Norfolk Island", "Bermuda", "Cayman Is.", "Turks and Caicos Is.",
           "U.S. Virgin Is.", "British Virgin Is.", "Anguilla", "Montserrat", "Antigua and Barb.", "St. Kitts and Nevis",
           "Saint Lucia", "St. Vin. and Gren.", "Grenada", "Dominica", "Falkland Is.", "S. Geo. and the Is.", "Saint Helena",
           "Br. Indian Ocean Ter.", "Indian Ocean Ter.", "Ashmore and Cartier Is.", "Heard I. and McDonald Is.", "Isle of Man",
           "Jersey", "Guernsey", "Maldives", "Sint Maarten"]

C = {c: [("ar", 1)] for c in ARAB}
C.update({c: [("es", 1)] for c in SPANISH})
C.update({c: [("fr", 1)] for c in FRENCH})
C.update({c: [("pt", 1)] for c in PORTUGUESE})
C.update({c: [("en", 1)] for c in ENGLISH})
C.update({
    "India": [("hi", 1)], "Nepal": [("ne", 1)], "Bangladesh": [("bn", 1)], "Pakistan": [("ur", 1)], "Sri Lanka": [("si", 0.7), ("ta", 0.3)],
    "Bhutan": [("dz", 1)], "Afghanistan": [("fa", 0.5), ("ps", 0.5)], "Iran": [("fa", 1)], "Iraq": [("ar", 1)], "Israel": [("he", 1)],
    "Turkey": [("tr", 1)], "Azerbaijan": [("az", 1)], "Armenia": [("hy", 1)], "Georgia": [("ka", 1)], "Kazakhstan": [("kk", 1)],
    "Uzbekistan": [("uz", 1)], "Kyrgyzstan": [("ky", 1)], "Tajikistan": [("tg", 1)], "Turkmenistan": [("tk", 1)], "Mongolia": [("mn", 1)],
    "Russia": [("ru", 1)], "China": [("zh", 1)], "Taiwan": [("zh", 1)], "Hong Kong": [("zh", 1)], "Macao": [("zh", 1)],
    "Japan": [("ja", 1)], "South Korea": [("ko", 1)], "North Korea": [("ko", 1)], "Vietnam": [("vi", 1)], "Thailand": [("th", 1)],
    "Laos": [("lo", 1)], "Cambodia": [("km", 1)], "Myanmar": [("my", 1)], "Malaysia": [("ms", 1)], "Brunei": [("ms", 1)],
    "Singapore": [("en", 0.4), ("zh", 0.3), ("ms", 0.15), ("ta", 0.15)], "Indonesia": [("id", 1)], "Philippines": [("tl", 1)],
    "Timor-Leste": [("tet", 0.6), ("pt", 0.4)], "Ireland": [("en", 0.6), ("ga", 0.4)], "Belgium": [("nl", 1)], "Switzerland": [("gsw", 1)],
    "Luxembourg": [("lb", 1)], "Netherlands": [("nl", 1)], "Germany": [("de", 1)], "Austria": [("bar", 1)], "Liechtenstein": [("de", 1)],
    "Italy": [("it", 1)], "San Marino": [("it", 1)], "Vatican": [("it", 1)], "Andorra": [("ca", 1)], "Denmark": [("da", 1)],
    "Sweden": [("sv", 1)], "Norway": [("no", 1)], "Finland": [("fi", 1)], "Åland": [("sv", 1)], "Iceland": [("is", 1)],
    "Faeroe Is.": [("da", 1)], "Greenland": [("kl", 1)], "Poland": [("pl", 1)], "Czechia": [("cs", 1)], "Slovakia": [("sk", 1)],
    "Hungary": [("hu", 1)], "Romania": [("ro", 1)], "Moldova": [("ro", 1)], "Bulgaria": [("bg", 1)], "Serbia": [("sr", 1)],
    "Croatia": [("hr", 1)], "Bosnia and Herz.": [("bs", 1)], "Slovenia": [("sl", 1)], "Montenegro": [("sr", 1)], "Macedonia": [("mk", 1)],
    "Albania": [("sq", 1)], "Kosovo": [("sq", 1)], "Greece": [("el", 1)], "Cyprus": [("el", 1)], "N. Cyprus": [("tr", 1)],
    "Malta": [("mt", 1)], "Estonia": [("et", 1)], "Latvia": [("lv", 1)], "Lithuania": [("lt", 1)], "Belarus": [("be", 1)],
    "Ukraine": [("uk", 1)], "Ethiopia": [("am", 1)], "Eritrea": [("ti", 1)], "Somalia": [("so", 1)], "Somaliland": [("so", 1)],
    "Djibouti": [("so", 0.5), ("ar", 0.5)], "Kenya": [("sw", 1)], "Tanzania": [("sw", 1)], "Uganda": [("lg", 0.5), ("sw", 0.5)],
    "Rwanda": [("rw", 1)], "Burundi": [("rn", 1)], "Dem. Rep. Congo": [("ln", 1)], "Congo": [("ln", 0.6), ("fr", 0.4)],
    "Nigeria": [("ha", 1)], "Ghana": [("tw", 0.7), ("en", 0.3)], "Togo": [("ee", 0.5), ("fr", 0.5)], "Senegal": [("wo", 0.7), ("fr", 0.3)],
    "Gambia": [("wo", 0.5), ("en", 0.5)], "Mali": [("bm", 0.7), ("fr", 0.3)], "Niger": [("ha", 0.6), ("fr", 0.4)],
    "Chad": [("ar", 0.5), ("fr", 0.5)], "Central African Rep.": [("sg", 0.7), ("fr", 0.3)], "South Africa": [("zu", 1)],
    "Lesotho": [("st", 1)], "eSwatini": [("ss", 1)], "Botswana": [("tn", 1)], "Namibia": [("af", 0.5), ("en", 0.5)],
    "Zimbabwe": [("sn", 0.7), ("en", 0.3)], "Zambia": [("bem", 0.6), ("en", 0.4)], "Malawi": [("ny", 1)], "Madagascar": [("mg", 1)],
    "Sierra Leone": [("kri", 0.7), ("en", 0.3)], "Algeria": [("ar", 0.7), ("ber", 0.3)], "Morocco": [("ar", 0.7), ("ber", 0.3)],
    "Jamaica": [("jam", 0.6), ("en", 0.4)], "Haiti": [("ht", 1)], "Paraguay": [("gn", 0.5), ("es", 0.5)], "Suriname": [("srn", 1)],
    "Curaçao": [("pap", 1)], "Aruba": [("pap", 1)], "New Zealand": [("mi", 0.5), ("en", 0.5)], "Papua New Guinea": [("tpi", 1)],
    "Fiji": [("fj", 1)], "Samoa": [("sm", 1)], "American Samoa": [("sm", 1)], "Tonga": [("to", 1)], "Fr. Polynesia": [("ty", 1)],
    "Guam": [("ch", 1)], "Vanuatu": [("bi", 1)], "Cook Is.": [("rar", 1)],
})
SKIP = {"Antarctica", "Siachen Glacier"}

# regions: (lang, lon0, lon1, lat0, lat1, country or None, probability)
REGIONS = [
    # India: each state in its own language
    ("ta", 76.2, 80.4, 8.0, 13.5, "India", 1.0), ("ml", 74.8, 77.4, 8.2, 12.8, "India", 1.0),
    ("kn", 74.0, 78.6, 11.6, 18.4, "India", 0.95), ("te", 76.8, 84.8, 12.6, 19.9, "India", 1.0),
    ("mr", 72.6, 80.9, 15.6, 22.1, "India", 0.95), ("gu", 68.1, 74.5, 20.1, 24.7, "India", 1.0),
    ("pa", 73.8, 77.0, 29.5, 32.6, "India", 1.0), ("bn", 85.8, 89.9, 21.5, 27.3, "India", 1.0),
    ("or", 81.4, 87.5, 17.8, 22.6, "India", 1.0), ("as", 89.7, 96.1, 24.1, 28.0, "India", 0.9),
    ("ur", 73.5, 80.3, 32.3, 37.1, "India", 0.6),
    # Asia
    ("bo", 78.0, 99.0, 27.5, 36.5, "China", 0.9), ("ug", 73.5, 96.0, 36.5, 49.2, "China", 0.85),
    ("tt", 47.0, 54.0, 54.0, 56.7, "Russia", 1.0), ("sah", 105.0, 162.0, 56.0, 74.0, "Russia", 0.85),
    ("ku", 42.3, 46.5, 34.8, 37.4, "Iraq", 1.0), ("ku", 38.0, 44.8, 36.6, 39.5, "Turkey", 0.6), ("ku", 44.0, 48.5, 34.0, 38.0, "Iran", 0.7),
    ("jv", 105.0, 114.7, -8.9, -5.8, "Indonesia", 0.8), ("ceb", 122.0, 126.0, 9.0, 11.8, "Philippines", 0.9),
    ("ta", 79.4, 82.0, 8.4, 10.0, "Sri Lanka", 0.9),
    # Europe
    ("cy", -5.4, -2.6, 51.3, 53.5, "United Kingdom", 1.0), ("gd", -7.8, -3.5, 56.2, 58.7, "United Kingdom", 0.8),
    ("br", -4.9, -1.6, 47.2, 48.9, "France", 1.0), ("ca", 0.2, 3.4, 40.4, 42.9, "Spain", 1.0), ("eu", -3.5, -1.6, 42.4, 43.5, "Spain", 1.0),
    ("gl", -9.4, -6.8, 41.8, 43.9, "Spain", 1.0), ("fr", 2.5, 6.5, 49.4, 50.8, "Belgium", 1.0),
    ("fr", 5.9, 7.2, 45.8, 47.6, "Switzerland", 1.0), ("it", 8.4, 10.6, 45.8, 46.55, "Switzerland", 1.0),
    ("fy", 5.2, 6.5, 52.8, 53.5, "Netherlands", 0.9), ("se", 14.0, 31.0, 67.5, 71.5, None, 0.7),
    # Africa
    ("yo", 2.6, 6.0, 6.2, 9.4, "Nigeria", 1.0), ("ig", 6.4, 9.2, 4.2, 7.0, "Nigeria", 1.0), ("om", 34.0, 42.5, 3.3, 9.3, "Ethiopia", 0.8),
    ("sw", 25.0, 31.5, -13.5, 3.0, "Dem. Rep. Congo", 0.8), ("af", 16.0, 24.0, -35.0, -28.0, "South Africa", 1.0),
    ("xh", 24.0, 30.2, -34.5, -31.0, "South Africa", 1.0), ("st", 24.0, 29.5, -31.0, -25.5, "South Africa", 0.6),
    # Americas & Pacific
    ("fr", -80.0, -57.0, 45.0, 55.0, "Canada", 1.0), ("iu", -120.0, -61.0, 60.0, 84.0, "Canada", 0.8),
    ("haw", -161.0, -154.0, 18.5, 22.5, "United States of America", 1.0), ("nv", -112.0, -107.5, 35.0, 37.0, "United States of America", 0.9),
    ("es", -118.5, -96.0, 25.5, 34.5, "United States of America", 0.35), ("nah", -100.5, -97.0, 18.0, 21.0, "Mexico", 0.5),
    ("yua", -90.6, -86.7, 18.0, 21.7, "Mexico", 0.8), ("qu", -76.0, -69.0, -17.5, -9.0, "Peru", 0.45),
    ("ay", -69.6, -66.5, -19.5, -15.5, "Bolivia", 0.5), ("qu", -68.5, -63.5, -21.5, -16.5, "Bolivia", 0.4),
]


def languages_used():
    keys = set()
    for opts in C.values():
        keys.update(k for k, _ in opts)
    keys.update(r[0] for r in REGIONS)
    return sorted(keys)
