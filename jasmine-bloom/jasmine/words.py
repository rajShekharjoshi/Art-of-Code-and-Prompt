"""'Jasmine' in every language used in the plant, with the font for each script."""

F = dict(
    lat="NotoSerif-Bold.ttf", dev="NotoSerifDevanagari-Bold.ttf", ben="NotoSerifBengali-Bold.ttf",
    ori="NotoSerifOriya-Bold.ttf", guj="NotoSerifGujarati-Bold.ttf", gur="NotoSerifGurmukhi-Bold.ttf",
    tam="NotoSerifTamil-Bold.ttf", tel="NotoSerifTelugu-Bold.ttf", kan="NotoSerifKannada-Bold.ttf",
    mal="NotoSerifMalayalam-Bold.ttf", sin="NotoSerifSinhala-Bold.ttf", urd="NotoNastaliqUrdu-Bold.ttf",
    ara="NotoNaskhArabic-Bold.ttf", heb="NotoSerifHebrew-Bold.ttf", arm="NotoSerifArmenian-Bold.ttf",
    geo="NotoSerifGeorgian-Bold.ttf", cjk="NotoSerifCJK-Bold.ttc", tha="NotoSerifThai-Bold.ttf",
    lao="NotoSerifLao-Bold.ttf", khm="NotoSerifKhmer-Bold.ttf", mya="NotoSerifMyanmar-Bold.ttf",
)

# (language, word, font)
WORDS = [
    ("English", "Jasmine", "lat"),
    # India and South Asia
    ("Hindi", "चमेली", "dev"), ("Marathi", "मोगरा", "dev"), ("Sanskrit", "मल्लिका", "dev"),
    ("Bengali", "জুঁই", "ben"), ("Odia", "ମଲ୍ଲୀ", "ori"), ("Gujarati", "મોગરો", "guj"),
    ("Punjabi", "ਚਮੇਲੀ", "gur"), ("Tamil", "மல்லிகை", "tam"), ("Telugu", "మల్లె", "tel"),
    ("Kannada", "ಮಲ್ಲಿಗೆ", "kan"), ("Malayalam", "മുല്ല", "mal"), ("Urdu", "چنبیلی", "urd"),
    ("Sinhala", "පිච්ච", "sin"),
    # West and Central Asia
    ("Arabic", "ياسمين", "ara"), ("Persian", "یاسمن", "ara"), ("Pashto", "یاسمین", "ara"),
    ("Hebrew", "יסמין", "heb"), ("Turkish", "Yasemin", "lat"), ("Azerbaijani", "Yasəmən", "lat"),
    ("Kurdish", "Yasemîn", "lat"), ("Uzbek", "Yasmin", "lat"), ("Kazakh", "Жасмин", "lat"),
    ("Kyrgyz", "Жасмин", "lat"), ("Mongolian", "Жасмин", "lat"), ("Armenian", "Հասմիկ", "arm"),
    ("Georgian", "ჟასმინი", "geo"),
    # East and South-East Asia
    ("Chinese", "茉莉花", "cjk"), ("Japanese", "ジャスミン", "cjk"), ("Korean", "재스민", "cjk"),
    ("Thai", "มะลิ", "tha"), ("Lao", "ມະລິ", "lao"), ("Khmer", "ម្លិះ", "khm"), ("Burmese", "စံပယ်", "mya"),
    ("Vietnamese", "Hoa nhài", "lat"), ("Indonesian", "Melati", "lat"), ("Malay", "Melur", "lat"),
    ("Filipino", "Sampaguita", "lat"), ("Javanese", "Mlathi", "lat"),
    # Europe
    ("French", "Jasmin", "lat"), ("German", "Jasmin", "lat"), ("Spanish", "Jazmín", "lat"),
    ("Portuguese", "Jasmim", "lat"), ("Italian", "Gelsomino", "lat"), ("Catalan", "Gessamí", "lat"),
    ("Galician", "Xasmín", "lat"), ("Dutch", "Jasmijn", "lat"), ("Afrikaans", "Jasmyn", "lat"),
    ("Swedish", "Jasmin", "lat"), ("Norwegian", "Sjasmin", "lat"), ("Danish", "Jasmin", "lat"),
    ("Finnish", "Jasmiini", "lat"), ("Estonian", "Jasmiin", "lat"), ("Latvian", "Jasmīns", "lat"),
    ("Lithuanian", "Jazminas", "lat"), ("Polish", "Jaśmin", "lat"), ("Czech", "Jasmín", "lat"),
    ("Slovak", "Jazmín", "lat"), ("Hungarian", "Jázmin", "lat"), ("Romanian", "Iasomie", "lat"),
    ("Albanian", "Jasemin", "lat"), ("Croatian", "Jasmin", "lat"), ("Slovenian", "Jasmin", "lat"),
    ("Bosnian", "Jasmin", "lat"), ("Russian", "Жасмин", "lat"), ("Ukrainian", "Жасмин", "lat"),
    ("Bulgarian", "Жасмин", "lat"), ("Serbian", "Јасмин", "lat"), ("Macedonian", "Јасмин", "lat"),
    ("Greek", "Γιασεμί", "lat"), ("Esperanto", "Jasmeno", "lat"), ("Latin", "Jasminum", "lat"),
    # Africa and the Pacific
    ("Swahili", "Yasmini", "lat"), ("Hawaiian", "Pīkake", "lat"),
]
