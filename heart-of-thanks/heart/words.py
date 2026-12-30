"""'Thank you' in every language used in the heart, with the font for each script."""

F = dict(
    lat="NotoSerif-Bold.ttf", dev="NotoSerifDevanagari-Bold.ttf", ben="NotoSerifBengali-Bold.ttf",
    ori="NotoSerifOriya-Bold.ttf", guj="NotoSerifGujarati-Bold.ttf", gur="NotoSerifGurmukhi-Bold.ttf",
    tam="NotoSerifTamil-Bold.ttf", tel="NotoSerifTelugu-Bold.ttf", kan="NotoSerifKannada-Bold.ttf",
    mal="NotoSerifMalayalam-Bold.ttf", sin="NotoSerifSinhala-Bold.ttf", urd="NotoNastaliqUrdu-Bold.ttf",
    ara="NotoNaskhArabic-Bold.ttf", heb="NotoSerifHebrew-Bold.ttf", arm="NotoSerifArmenian-Bold.ttf",
    geo="NotoSerifGeorgian-Bold.ttf", cjk="NotoSerifCJK-Bold.ttc", tha="NotoSerifThai-Bold.ttf",
    lao="NotoSerifLao-Bold.ttf", khm="NotoSerifKhmer-Bold.ttf", mya="NotoSerifMyanmar-Bold.ttf",
    tib="NotoSerifTibetan-Bold.ttf", eth="NotoSerifEthiopic-Bold.ttf", cas="NotoSansCanadianAboriginal-Bold.ttf",
)

# (language, thank you, font)
WORDS = [
    ("English", "Thank you", "lat"),
    # India and South Asia
    ("Hindi", "धन्यवाद", "dev"), ("Marathi", "धन्यवाद", "dev"), ("Sanskrit", "धन्यवादः", "dev"),
    ("Nepali", "धन्यवाद", "dev"), ("Konkani", "देव बरें करूं", "dev"), ("Bengali", "ধন্যবাদ", "ben"),
    ("Assamese", "ধন্যবাদ", "ben"), ("Odia", "ଧନ୍ୟବାଦ", "ori"), ("Gujarati", "આભાર", "guj"),
    ("Punjabi", "ਧੰਨਵਾਦ", "gur"), ("Tamil", "நன்றி", "tam"), ("Telugu", "ధన్యవాదాలు", "tel"),
    ("Kannada", "ಧನ್ಯವಾದಗಳು", "kan"), ("Malayalam", "നന്ദി", "mal"), ("Urdu", "شکریہ", "urd"),
    ("Sindhi", "مهرباني", "ara"), ("Sinhala", "ස්තූතියි", "sin"), ("Tibetan", "ཐུགས་རྗེ་ཆེ།", "tib"),
    # West and Central Asia
    ("Arabic", "شكرا", "ara"), ("Persian", "ممنون", "ara"), ("Pashto", "مننه", "ara"), ("Uyghur", "رەھمەت", "ara"),
    ("Hebrew", "תודה", "heb"), ("Yiddish", "אַ דאַנק", "heb"), ("Turkish", "Teşekkürler", "lat"),
    ("Azerbaijani", "Sağ ol", "lat"), ("Kurdish", "Spas", "lat"), ("Armenian", "Շնորհակալություն", "arm"),
    ("Georgian", "მადლობა", "geo"), ("Kazakh", "Рахмет", "lat"), ("Uzbek", "Rahmat", "lat"),
    ("Kyrgyz", "Рахмат", "lat"), ("Tajik", "Ташаккур", "lat"), ("Mongolian", "Баярлалаа", "lat"),
    ("Tatar", "Рәхмәт", "lat"),
    # East and South-East Asia
    ("Chinese", "谢谢", "cjk"), ("Cantonese", "多謝", "cjk"), ("Japanese", "ありがとう", "cjk"),
    ("Korean", "감사합니다", "cjk"), ("Vietnamese", "Cảm ơn", "lat"), ("Thai", "ขอบคุณ", "tha"),
    ("Lao", "ຂອບໃຈ", "lao"), ("Khmer", "អរគុណ", "khm"), ("Burmese", "ကျေးဇူးတင်ပါတယ်", "mya"),
    ("Malay", "Terima kasih", "lat"), ("Indonesian", "Terima kasih", "lat"), ("Filipino", "Salamat", "lat"),
    ("Javanese", "Matur nuwun", "lat"),
    # Europe
    ("Russian", "Спасибо", "lat"), ("Ukrainian", "Дякую", "lat"), ("Belarusian", "Дзякуй", "lat"),
    ("Polish", "Dziękuję", "lat"), ("Czech", "Děkuji", "lat"), ("Slovak", "Ďakujem", "lat"),
    ("Slovenian", "Hvala", "lat"), ("Croatian", "Hvala", "lat"), ("Bosnian", "Hvala", "lat"),
    ("Serbian", "Хвала", "lat"), ("Macedonian", "Благодарам", "lat"), ("Bulgarian", "Благодаря", "lat"),
    ("Romanian", "Mulțumesc", "lat"), ("Hungarian", "Köszönöm", "lat"), ("Finnish", "Kiitos", "lat"),
    ("Estonian", "Aitäh", "lat"), ("Latvian", "Paldies", "lat"), ("Lithuanian", "Ačiū", "lat"),
    ("Swedish", "Tack", "lat"), ("Norwegian", "Takk", "lat"), ("Danish", "Tak", "lat"), ("Icelandic", "Takk", "lat"),
    ("Dutch", "Dank je", "lat"), ("German", "Danke", "lat"), ("French", "Merci", "lat"),
    ("Spanish", "Gracias", "lat"), ("Portuguese", "Obrigado", "lat"), ("Italian", "Grazie", "lat"),
    ("Catalan", "Gràcies", "lat"), ("Galician", "Grazas", "lat"), ("Basque", "Eskerrik asko", "lat"),
    ("Welsh", "Diolch", "lat"), ("Irish", "Go raibh maith agat", "lat"), ("Scottish Gaelic", "Tapadh leat", "lat"),
    ("Breton", "Trugarez", "lat"), ("Greek", "Ευχαριστώ", "lat"), ("Albanian", "Faleminderit", "lat"),
    ("Maltese", "Grazzi", "lat"), ("Esperanto", "Dankon", "lat"), ("Latin", "Gratias tibi", "lat"),
    # Africa
    ("Swahili", "Asante", "lat"), ("Amharic", "አመሰግናለሁ", "eth"), ("Yoruba", "Ẹ ṣé", "lat"),
    ("Igbo", "Daalụ", "lat"), ("Hausa", "Na gode", "lat"), ("Zulu", "Ngiyabonga", "lat"), ("Xhosa", "Enkosi", "lat"),
    ("Afrikaans", "Dankie", "lat"), ("Somali", "Mahadsanid", "lat"), ("Malagasy", "Misaotra", "lat"),
    ("Shona", "Ndatenda", "lat"), ("Kinyarwanda", "Murakoze", "lat"), ("Wolof", "Jërëjëf", "lat"),
    # Pacific and the Americas
    ("Hawaiian", "Mahalo", "lat"), ("Samoan", "Faʻafetai", "lat"), ("Tongan", "Mālō", "lat"),
    ("Fijian", "Vinaka", "lat"), ("Quechua", "Sulpayki", "lat"), ("Guarani", "Aguyje", "lat"),
    ("Haitian Creole", "Mèsi", "lat"), ("Navajo", "Ahéheeʼ", "lat"), ("Inuktitut", "ᖁᔭᓐᓇᒦᒃ", "cas"),
]
