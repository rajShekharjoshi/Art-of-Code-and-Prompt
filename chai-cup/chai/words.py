"""'Tea' in every language used in the cup, the font for each script, and which family the word belongs to.

Almost every language's word for tea comes from one of two Chinese pronunciations of 茶:
  'cha'  (Mandarin and Cantonese), the word that mostly travelled over land: chai, çay, chá, шай...
  'te'   (Min Chinese around the port of Xiamen), the word that mostly travelled by sea: tea, thé, té, Tee...
A few languages use other roots (Burmese lahpet)."""

F = dict(
    lat="NotoSerif-Bold.ttf", dev="NotoSerifDevanagari-Bold.ttf", ben="NotoSerifBengali-Bold.ttf",
    ori="NotoSerifOriya-Bold.ttf", guj="NotoSerifGujarati-Bold.ttf", gur="NotoSerifGurmukhi-Bold.ttf",
    tam="NotoSerifTamil-Bold.ttf", tel="NotoSerifTelugu-Bold.ttf", kan="NotoSerifKannada-Bold.ttf",
    mal="NotoSerifMalayalam-Bold.ttf", sin="NotoSerifSinhala-Bold.ttf", urd="NotoNastaliqUrdu-Bold.ttf",
    ara="NotoNaskhArabic-Bold.ttf", heb="NotoSerifHebrew-Bold.ttf", arm="NotoSerifArmenian-Bold.ttf",
    geo="NotoSerifGeorgian-Bold.ttf", cjk="NotoSerifCJK-Bold.ttc", tha="NotoSerifThai-Bold.ttf",
    lao="NotoSerifLao-Bold.ttf", khm="NotoSerifKhmer-Bold.ttf", mya="NotoSerifMyanmar-Bold.ttf",
    tib="NotoSerifTibetan-Bold.ttf", eth="NotoSerifEthiopic-Bold.ttf",
)

# (language, word for tea, font, family)
WORDS = [
    # India and South Asia
    ("Hindi", "चाय", "dev", "cha"), ("Marathi", "चहा", "dev", "cha"), ("Nepali", "चिया", "dev", "cha"),
    ("Bengali", "চা", "ben", "cha"), ("Assamese", "চাহ", "ben", "cha"), ("Odia", "ଚା", "ori", "cha"),
    ("Gujarati", "ચા", "guj", "cha"), ("Punjabi", "ਚਾਹ", "gur", "cha"), ("Kannada", "ಚಹಾ", "kan", "cha"),
    ("Malayalam", "ചായ", "mal", "cha"), ("Urdu", "چائے", "urd", "cha"), ("Tamil", "தேநீர்", "tam", "te"),
    ("Telugu", "టీ", "tel", "te"), ("Sinhala", "තේ", "sin", "te"), ("Tibetan", "ཇ", "tib", "cha"),
    # West and Central Asia
    ("Persian", "چای", "ara", "cha"), ("Arabic", "شاي", "ara", "cha"), ("Pashto", "چای", "ara", "cha"),
    ("Uyghur", "چاي", "ara", "cha"), ("Hebrew", "תה", "heb", "te"), ("Turkish", "Çay", "lat", "cha"),
    ("Azerbaijani", "Çay", "lat", "cha"), ("Kurdish", "Çay", "lat", "cha"), ("Turkmen", "Çaý", "lat", "cha"),
    ("Uzbek", "Choy", "lat", "cha"), ("Kazakh", "Шай", "lat", "cha"), ("Kyrgyz", "Чай", "lat", "cha"),
    ("Tajik", "Чой", "lat", "cha"), ("Tatar", "Чәй", "lat", "cha"), ("Mongolian", "Цай", "lat", "cha"),
    ("Georgian", "ჩაი", "geo", "cha"), ("Armenian", "Թեյ", "arm", "te"),
    # East and South-East Asia
    ("Mandarin", "茶", "cjk", "cha"), ("Japanese", "お茶", "cjk", "cha"), ("Korean", "차", "cjk", "cha"),
    ("Vietnamese", "Trà", "lat", "cha"), ("Thai", "ชา", "tha", "cha"), ("Lao", "ຊາ", "lao", "cha"),
    ("Filipino", "Tsaa", "lat", "cha"), ("Khmer", "តែ", "khm", "te"), ("Malay", "Teh", "lat", "te"),
    ("Indonesian", "Teh", "lat", "te"), ("Javanese", "Tèh", "lat", "te"),
    ("Burmese", "လက်ဖက်ရည်", "mya", "other"),
    # Europe
    ("Russian", "Чай", "lat", "cha"), ("Ukrainian", "Чай", "lat", "cha"), ("Bulgarian", "Чай", "lat", "cha"),
    ("Serbian", "Чај", "lat", "cha"), ("Macedonian", "Чај", "lat", "cha"), ("Croatian", "Čaj", "lat", "cha"),
    ("Bosnian", "Čaj", "lat", "cha"), ("Slovenian", "Čaj", "lat", "cha"), ("Czech", "Čaj", "lat", "cha"),
    ("Slovak", "Čaj", "lat", "cha"), ("Romanian", "Ceai", "lat", "cha"), ("Greek", "Τσάι", "lat", "cha"),
    ("Albanian", "Çaj", "lat", "cha"), ("Portuguese", "Chá", "lat", "cha"),
    ("English", "Tea", "lat", "te"), ("French", "Thé", "lat", "te"), ("Spanish", "Té", "lat", "te"),
    ("Italian", "Tè", "lat", "te"), ("German", "Tee", "lat", "te"), ("Dutch", "Thee", "lat", "te"),
    ("Afrikaans", "Tee", "lat", "te"), ("Swedish", "Te", "lat", "te"), ("Norwegian", "Te", "lat", "te"),
    ("Danish", "Te", "lat", "te"), ("Icelandic", "Te", "lat", "te"), ("Finnish", "Tee", "lat", "te"),
    ("Estonian", "Tee", "lat", "te"), ("Latvian", "Tēja", "lat", "te"), ("Lithuanian", "Arbata", "lat", "te"),
    ("Polish", "Herbata", "lat", "te"), ("Belarusian", "Гарбата", "lat", "te"), ("Hungarian", "Tea", "lat", "te"),
    ("Catalan", "Te", "lat", "te"), ("Galician", "Té", "lat", "te"), ("Welsh", "Te", "lat", "te"),
    ("Irish", "Tae", "lat", "te"), ("Scottish Gaelic", "Tì", "lat", "te"), ("Esperanto", "Teo", "lat", "te"),
    ("Latin", "Thea", "lat", "te"), ("Yiddish", "טיי", "heb", "te"),
    # Africa and the Pacific
    ("Swahili", "Chai", "lat", "cha"), ("Amharic", "ሻይ", "eth", "cha"), ("Somali", "Shaah", "lat", "cha"),
    ("Hausa", "Shayi", "lat", "cha"), ("Zulu", "Itiye", "lat", "te"), ("Xhosa", "Iti", "lat", "te"),
    ("Hawaiian", "Kī", "lat", "te"), ("Māori", "Tī", "lat", "te"),
]
