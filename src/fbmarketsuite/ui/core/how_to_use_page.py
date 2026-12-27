"""Responsive multilingual guide built from real application screenshots."""

from pathlib import Path

from PySide6.QtCore import QEasingCurve, QTimer, Qt, QVariantAnimation
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from fbmarketsuite.ui.components.animations import animate_entry
from fbmarketsuite.ui.components.cards import CardFrame


GUIDES = {
    "English": [
        ("Start on Home", "Home shows your saved accounts, drafts, runs, and recent results. Use the buttons at the bottom to start a task.", "Home  →  Choose what you want to do"),
        ("Add an account", "Open Accounts and click Add account. Choose automatic sign-in. Add cookies, login details, or neither if the private browser is already signed in. Save, then click Open automatically.", "Accounts  →  Add account  →  Save  →  Open automatically"),
        ("Add listing details", "Add a title, price, category, condition, location, and at least one photo. Choose how many listings you want, then save the data group.", "Item Listings  →  Prepare listing data  →  Save"),
        ("Choose accounts", "Use Saved accounts — Recommended. Pick an account group, a data group, what the run should do, and how many accounts may work at once.", "Saved accounts  →  Group  →  Data  →  Run"),
        ("Run a first test", "Use Save drafts only or Fill forms for my review first. Check the Facebook form. Security checks, codes, and CAPTCHA must be completed by you.", "Start Automation  →  Check the browser"),
        ("Like or comment", "Choose one signed-in account and paste a Facebook post URL. Select Like and/or Comment, prepare a genuine message, then review the result before repeating it.", "Like & Comment  →  Account  →  Post URL  →  Review"),
        ("Collect visible listing data", "Paste one or more Marketplace URLs, choose only the fields you need, select an output CSV file, then start. This workflow reads visible listing information and does not publish anything.", "Scrape Data  →  URLs  →  Fields  →  CSV"),
        ("Check the result", "Job History shows what ran and what happened. If a run stops, read the short reason. Open Settings → Storage & checks → Check my setup before trying again.", "Job History  →  Read the result  →  Check my setup"),
    ],
    "Hinglish": [
        ("Overview samjhein", "Overview sirf status screen hai. Saved IDs, aaj ki activity, job health aur recent results yahan check karein; setup work screens mein hota hai.", "Overview  →  Apna next action choose karein"),
        ("Account add aur sign in karein", "Marketplace Accounts kholein, Add account dabayein, Browser Automatic rakhein, save karein, phir Open automatically se Facebook mein sirf ek baar sign in karein. Isolated Chrome profile login yaad rakhta hai.", "Accounts  →  Add  →  Open  →  Ek baar sign in"),
        ("Listing data tayyar karein", "Required: title, price, category, condition, valid location aur kam se kam ek image. Listings / tabs batata hai kitne forms tayyar honge. Aakhir mein data group save karein.", "Item Listings  →  Prepare data  →  Save"),
        ("Workflow choose karein", "Saved Accounts — Recommended use karein. Account group, data group, run mode aur Accounts at once select karein. Credentials aur cookies optional advanced tools hain.", "Workflow  →  Saved Accounts  →  Data group  →  Run mode"),
        ("Safe tareeqe se start karein", "Pehli test mein Drafts ya Review use karein. Publish se pehle Facebook form check karein. Fast/high-volume workflow par ban warning aati hai; dedicated test account use karein.", "Start Automation  →  Browser result review"),
        ("Like ya comment karein", "Signed-in account choose karke Facebook post URL paste karein. Like aur/or Comment select karein, genuine message tayyar karein aur result review karein.", "Like & Comment  →  Account  →  URL  →  Review"),
        ("Visible listing data collect karein", "Marketplace URLs paste karein, required fields aur output CSV choose karke start karein. Yeh visible data read karta hai; kuch publish nahi karta.", "Scrape Data  →  URLs  →  Fields  →  CSV"),
        ("Result confirm aur problem fix karein", "Job History exact result dikhata hai. Failure mein reason aur evidence path milta hai. Dobara run se pehle Automation Readiness ya Settings mein System Check chalayein.", "Job History  →  Exact result  →  System Check"),
    ],
    "اردو": [
        ("اوورویو سمجھیں", "اوورویو صرف اسٹیٹس اسکرین ہے۔ محفوظ آئی ڈیز، آج کی سرگرمی، جاب ہیلتھ اور حالیہ نتائج یہاں دیکھیں؛ سیٹ اپ ورک اسکرینز میں ہوتا ہے۔", "اوورویو  ←  اگلا کام منتخب کریں"),
        ("اکاؤنٹ شامل اور سائن اِن کریں", "مارکیٹ پلیس اکاؤنٹس کھولیں، اکاؤنٹ شامل کریں، براؤزر آٹومیٹک رکھیں، محفوظ کریں، پھر اوپن آٹومیٹکلی سے فیس بک میں صرف ایک بار سائن اِن کریں۔ الگ کروم پروفائل لاگ اِن محفوظ رکھتا ہے۔", "اکاؤنٹس  ←  شامل کریں  ←  کھولیں  ←  ایک بار سائن اِن"),
        ("لسٹنگ ڈیٹا تیار کریں", "ضروری: عنوان، قیمت، کیٹیگری، کنڈیشن، درست مقام اور کم از کم ایک تصویر۔ لسٹنگز / ٹیبز سے فارم کی تعداد منتخب ہوتی ہے۔ آخر میں ڈیٹا گروپ محفوظ کریں۔", "آئٹم لسٹنگز  ←  ڈیٹا تیار  ←  محفوظ"),
        ("ورک فلو منتخب کریں", "سیوڈ اکاؤنٹس — ریکمینڈڈ استعمال کریں۔ اکاؤنٹ گروپ، ڈیٹا گروپ، رن موڈ اور ایک ساتھ اکاؤنٹس کی تعداد چنیں۔ کریڈنشل اور کوکی امپورٹ اختیاری ایڈوانس ٹولز ہیں۔", "ورک فلو  ←  محفوظ اکاؤنٹس  ←  ڈیٹا  ←  رن موڈ"),
        ("محفوظ طریقے سے شروع کریں", "پہلے ٹیسٹ میں ڈرافٹس یا ریویو استعمال کریں۔ پبلش سے پہلے فیس بک فارم دیکھیں۔ تیز یا زیادہ کام والے ورک فلو پر اکاؤنٹ بین کی وارننگ آتی ہے؛ ٹیسٹ اکاؤنٹ استعمال کریں۔", "اسٹارٹ آٹومیشن  ←  براؤزر نتیجہ چیک"),
        ("لائک یا کمنٹ کریں", "ایک سائن اِن اکاؤنٹ چنیں اور فیس بک پوسٹ لنک پیسٹ کریں۔ لائک اور/یا کمنٹ منتخب کریں، حقیقی پیغام لکھیں اور نتیجہ دیکھیں۔", "لائک اینڈ کمنٹ  ←  اکاؤنٹ  ←  لنک  ←  ریویو"),
        ("ظاہر لسٹنگ ڈیٹا جمع کریں", "مارکیٹ پلیس لنکس پیسٹ کریں، مطلوبہ فیلڈز اور آؤٹ پٹ CSV چنیں، پھر شروع کریں۔ یہ صرف نظر آنے والا ڈیٹا پڑھتا ہے اور کچھ پبلش نہیں کرتا۔", "اسکریپ ڈیٹا  ←  لنکس  ←  فیلڈز  ←  CSV"),
        ("نتیجہ اور مسئلہ چیک کریں", "جاب ہسٹری مکمل نتیجہ دکھاتی ہے۔ ناکامی کے ساتھ وجہ اور ثبوت کا راستہ ملتا ہے۔ دوبارہ چلانے سے پہلے آٹومیشن ریڈینس یا سیٹنگز میں سسٹم چیک چلائیں۔", "جاب ہسٹری  ←  مکمل نتیجہ  ←  سسٹم چیک"),
    ],
    "हिन्दी": [
        ("ओवरव्यू समझें", "ओवरव्यू केवल स्टेटस स्क्रीन है। सेव IDs, आज की गतिविधि, जॉब हेल्थ और हाल के परिणाम यहाँ देखें; सेटअप वर्क स्क्रीन में होता है।", "ओवरव्यू  →  अगला काम चुनें"),
        ("अकाउंट जोड़ें और साइन इन करें", "मार्केटप्लेस अकाउंट्स खोलें, अकाउंट जोड़ें, ब्राउज़र ऑटोमैटिक रखें, सेव करें, फिर Open automatically से Facebook में केवल एक बार साइन इन करें। अलग Chrome प्रोफाइल लॉगिन याद रखता है।", "अकाउंट्स  →  जोड़ें  →  खोलें  →  एक बार साइन इन"),
        ("लिस्टिंग डेटा तैयार करें", "ज़रूरी: टाइटल, कीमत, कैटेगरी, कंडीशन, सही लोकेशन और कम से कम एक तस्वीर। Listings / tabs से फॉर्म की संख्या चुनें। अंत में डेटा ग्रुप सेव करें।", "आइटम लिस्टिंग्स  →  डेटा तैयार  →  सेव"),
        ("वर्कफ्लो चुनें", "Saved Accounts — Recommended इस्तेमाल करें। अकाउंट ग्रुप, डेटा ग्रुप, रन मोड और Accounts at once चुनें। क्रेडेंशियल और कुकी इम्पोर्ट वैकल्पिक एडवांस टूल हैं।", "वर्कफ्लो  →  सेव्ड अकाउंट्स  →  डेटा  →  रन मोड"),
        ("सुरक्षित रूप से शुरू करें", "पहले टेस्ट में Drafts या Review इस्तेमाल करें। Publish से पहले Facebook फॉर्म जाँचें। तेज़ या अधिक वॉल्यूम वाले वर्कफ्लो पर अकाउंट-बैन चेतावनी आती है; टेस्ट अकाउंट इस्तेमाल करें।", "स्टार्ट ऑटोमेशन  →  ब्राउज़र परिणाम जाँचें"),
        ("लाइक या कमेंट करें", "एक साइन-इन अकाउंट चुनें और Facebook पोस्ट URL पेस्ट करें। Like और/या Comment चुनें, वास्तविक संदेश तैयार करें और परिणाम जाँचें।", "लाइक एंड कमेंट  →  अकाउंट  →  URL  →  रिव्यू"),
        ("दिखाई देने वाला डेटा लें", "मार्केटप्लेस URLs पेस्ट करें, ज़रूरी फील्ड और आउटपुट CSV चुनकर शुरू करें। यह केवल दिखने वाला डेटा पढ़ता है और कुछ पब्लिश नहीं करता।", "स्क्रेप डेटा  →  URLs  →  फील्ड  →  CSV"),
        ("परिणाम और समस्या जाँचें", "जॉब हिस्ट्री पूरा परिणाम दिखाती है। विफलता के साथ कारण और एविडेंस पाथ मिलता है। फिर चलाने से पहले Automation Readiness या Settings में System Check चलाएँ।", "जॉब हिस्ट्री  →  पूरा परिणाम  →  सिस्टम चेक"),
    ],
    "বাংলা": [
        ("ওভারভিউ বুঝুন", "ওভারভিউ শুধু স্ট্যাটাস স্ক্রিন। সেভ করা আইডি, আজকের কাজ, জব হেলথ ও সাম্প্রতিক ফল এখানে দেখুন; সেটআপ ওয়ার্ক স্ক্রিনে হয়।", "ওভারভিউ  →  পরবর্তী কাজ বেছে নিন"),
        ("অ্যাকাউন্ট যোগ ও সাইন ইন করুন", "মার্কেটপ্লেস অ্যাকাউন্ট খুলে Add account চাপুন, Browser Automatic রাখুন, সেভ করুন, তারপর Open automatically দিয়ে Facebook-এ একবার সাইন ইন করুন। আলাদা Chrome প্রোফাইল লগইন মনে রাখে।", "অ্যাকাউন্টস  →  যোগ  →  খুলুন  →  একবার সাইন ইন"),
        ("লিস্টিং ডেটা তৈরি করুন", "প্রয়োজন: টাইটেল, দাম, ক্যাটাগরি, কন্ডিশন, সঠিক লোকেশন এবং অন্তত একটি ছবি। Listings / tabs দিয়ে ফর্মের সংখ্যা ঠিক করুন। শেষে ডেটা গ্রুপ সেভ করুন।", "আইটেম লিস্টিংস  →  ডেটা তৈরি  →  সেভ"),
        ("ওয়ার্কফ্লো বেছে নিন", "Saved Accounts — Recommended ব্যবহার করুন। অ্যাকাউন্ট গ্রুপ, ডেটা গ্রুপ, রান মোড এবং Accounts at once বেছে নিন। ক্রেডেনশিয়াল ও কুকি ইমপোর্ট ঐচ্ছিক অ্যাডভান্স টুল।", "ওয়ার্কফ্লো  →  সেভড অ্যাকাউন্টস  →  ডেটা  →  রান মোড"),
        ("নিরাপদে শুরু করুন", "প্রথম টেস্টে Drafts বা Review ব্যবহার করুন। Publish-এর আগে Facebook ফর্ম দেখুন। দ্রুত বা বেশি ভলিউমে অ্যাকাউন্ট-ব্যান সতর্কতা আসে; টেস্ট অ্যাকাউন্ট ব্যবহার করুন।", "স্টার্ট অটোমেশন  →  ব্রাউজার ফল দেখুন"),
        ("লাইক বা কমেন্ট করুন", "একটি সাইন-ইন অ্যাকাউন্ট বেছে Facebook পোস্ট URL পেস্ট করুন। Like এবং/অথবা Comment বেছে সত্যিকারের বার্তা তৈরি করে ফল দেখুন।", "লাইক অ্যান্ড কমেন্ট  →  অ্যাকাউন্ট  →  URL  →  রিভিউ"),
        ("দৃশ্যমান লিস্টিং ডেটা নিন", "মার্কেটপ্লেস URL পেস্ট করুন, দরকারি ফিল্ড ও আউটপুট CSV বেছে শুরু করুন। এটি শুধু দৃশ্যমান ডেটা পড়ে এবং কিছু প্রকাশ করে না।", "স্ক্রেপ ডেটা  →  URLs  →  ফিল্ড  →  CSV"),
        ("ফল ও সমস্যা পরীক্ষা করুন", "জব হিস্টরি সম্পূর্ণ ফল দেখায়। ব্যর্থতার সঙ্গে কারণ ও প্রমাণের পথ থাকে। আবার চালানোর আগে Automation Readiness বা Settings-এ System Check চালান।", "জব হিস্টরি  →  সম্পূর্ণ ফল  →  সিস্টেম চেক"),
    ],
}


UI_TEXT = {
    "English": {
        "title": "How to Use",
        "subtitle": "Follow the real screens from adding an account to checking the result.",
        "language": "Guide language",
        "quick_title": "Quick start — five easy steps",
        "quick": "1. Add an account.\n\n2. Add and save listing details.\n\n3. Choose Saved accounts — Recommended.\n\n4. Start with Save drafts only and one account at once.\n\n5. Read the result in Job History.\n\nThe app chooses cookies, login details, or a saved browser sign-in automatically.",
        "back": "Back", "next": "Next", "restart": "Start again", "pause": "Pause guide", "play": "Play guide", "step": "STEP {current} OF {total}", "screenshot": "REAL APP SCREEN — SAMPLE DATA",
    },
    "Hinglish": {
        "title": "Tool kaise use karein", "subtitle": "Real screens ke through safe workflow: account setup se final result tak.", "language": "Guide language",
        "quick_title": "Quick Start — sirf yeh 5 steps", "quick": "1. Account add karke ek baar sign in karein.\n\n2. Listing data tayyar karke save karein.\n\n3. Saved Accounts — Recommended choose karein.\n\n4. Drafts ya Review aur Accounts at once = 1 se start karein.\n\n5. Publish se pehle Job History check karein.\n\nIsolated browser logged in ho to cookies aur credentials OPTIONAL hain.",
        "back": "Peechay", "next": "Agla", "restart": "Dobara start", "pause": "Guide pause", "play": "Guide play", "step": "STEP {current} / {total}", "screenshot": "REAL APP SCREEN — SAMPLE DATA",
    },
    "اردو": {
        "title": "ٹول استعمال کرنے کا طریقہ", "subtitle": "حقیقی اسکرینز کے ساتھ محفوظ ورک فلو: اکاؤنٹ سیٹ اپ سے آخری نتیجے تک۔", "language": "گائیڈ کی زبان",
        "quick_title": "فوری آغاز — صرف یہ پانچ مرحلے", "quick": "1۔ اکاؤنٹ شامل کرکے ایک بار سائن اِن کریں۔\n\n2۔ لسٹنگ ڈیٹا تیار کرکے محفوظ کریں۔\n\n3۔ سیوڈ اکاؤنٹس — ریکمینڈڈ منتخب کریں۔\n\n4۔ ڈرافٹس یا ریویو اور ایک وقت میں 1 اکاؤنٹ سے شروع کریں۔\n\n5۔ پبلش سے پہلے جاب ہسٹری دیکھیں۔\n\nالگ براؤزر لاگ اِن ہو تو کوکیز اور کریڈنشل اختیاری ہیں۔",
        "back": "پیچھے", "next": "اگلا", "restart": "دوبارہ شروع", "pause": "گائیڈ روکیں", "play": "گائیڈ چلائیں", "step": "مرحلہ {current} از {total}", "screenshot": "حقیقی ایپ اسکرین — نمونہ ڈیٹا",
    },
    "हिन्दी": {
        "title": "टूल का उपयोग कैसे करें", "subtitle": "वास्तविक स्क्रीन के साथ सुरक्षित वर्कफ्लो: अकाउंट सेटअप से अंतिम परिणाम तक।", "language": "गाइड भाषा",
        "quick_title": "क्विक स्टार्ट — केवल ये पाँच चरण", "quick": "1. अकाउंट जोड़कर एक बार साइन इन करें।\n\n2. लिस्टिंग डेटा तैयार करके सेव करें।\n\n3. Saved Accounts — Recommended चुनें।\n\n4. Drafts या Review और Accounts at once = 1 से शुरू करें।\n\n5. Publish से पहले Job History देखें।\n\nअलग ब्राउज़र लॉग इन हो तो cookies और credentials वैकल्पिक हैं।",
        "back": "पीछे", "next": "अगला", "restart": "फिर शुरू", "pause": "गाइड रोकें", "play": "गाइड चलाएँ", "step": "चरण {current} / {total}", "screenshot": "वास्तविक ऐप स्क्रीन — नमूना डेटा",
    },
    "বাংলা": {
        "title": "টুল কীভাবে ব্যবহার করবেন", "subtitle": "আসল স্ক্রিন দিয়ে নিরাপদ ওয়ার্কফ্লো: অ্যাকাউন্ট সেটআপ থেকে শেষ ফল পর্যন্ত।", "language": "গাইড ভাষা",
        "quick_title": "কুইক স্টার্ট — শুধু এই পাঁচ ধাপ", "quick": "1. অ্যাকাউন্ট যোগ করে একবার সাইন ইন করুন।\n\n2. লিস্টিং ডেটা তৈরি করে সেভ করুন।\n\n3. Saved Accounts — Recommended বেছে নিন।\n\n4. Drafts বা Review এবং Accounts at once = 1 দিয়ে শুরু করুন।\n\n5. Publish-এর আগে Job History দেখুন।\n\nআলাদা ব্রাউজার লগ ইন থাকলে cookies ও credentials ঐচ্ছিক।",
        "back": "পেছনে", "next": "পরের", "restart": "আবার শুরু", "pause": "গাইড থামান", "play": "গাইড চালান", "step": "ধাপ {current} / {total}", "screenshot": "আসল অ্যাপ স্ক্রিন — নমুনা ডেটা",
    },
}


SCREENSHOTS = (
    "01_overview.png", "02_accounts.png", "03_listing_data.png", "04_choose_workflow.png",
    "05_start_safely.png", "06_like_comment.png", "07_scrape_data.png", "08_results.png",
)


class GuideScreenshot(QLabel):
    """Aspect-correct real UI screenshot that remains readable when resized."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.scene = 0
        self._source = QPixmap()
        self._entry_animation = None
        self.setObjectName("GuideScreenshot")
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumHeight(270)
        self.setMaximumHeight(440)

    def set_scene(self, index: int, animate: bool = True):
        self.scene = index
        path = Path(__file__).resolve().parents[2] / "assets" / "guide" / SCREENSHOTS[index]
        self._source = QPixmap(str(path))
        self._fit()
        if animate:
            self._entry_animation = animate_entry(self, duration=340)

    def _fit(self):
        if not self._source.isNull() and self.width() > 8 and self.height() > 8:
            self.setPixmap(self._source.scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def resizeEvent(self, event):
        self._fit()
        super().resizeEvent(event)


class HowToUsePage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.step = 0
        self.auto_enabled = True
        self._progress_animation = None
        self.timer = QTimer(self)
        self.timer.setInterval(12000)
        self.timer.timeout.connect(self.next_step)
        self._setup_ui()

    def _setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.content = QWidget()
        layout = QVBoxLayout(self.content)
        layout.setContentsMargins(26, 24, 26, 24)
        layout.setSpacing(15)

        self.page_title = QLabel()
        self.page_title.setObjectName("HeaderLabel")
        self.page_subtitle = QLabel()
        self.page_subtitle.setObjectName("SubHeaderLabel")
        self.page_subtitle.setWordWrap(True)
        layout.addWidget(self.page_title)
        layout.addWidget(self.page_subtitle)

        language_row = QHBoxLayout()
        self.language_label = QLabel()
        self.language = QComboBox()
        self.language.addItems(GUIDES.keys())
        self.language.setMinimumWidth(180)
        self.language.currentTextChanged.connect(self._language_changed)
        language_row.addWidget(self.language_label, alignment=Qt.AlignVCenter)
        language_row.addWidget(self.language)
        language_row.addStretch()
        layout.addLayout(language_row)

        self.quick_card = CardFrame()
        quick_layout = QVBoxLayout(self.quick_card)
        quick_layout.setContentsMargins(20, 20, 20, 20)
        quick_layout.setSpacing(10)
        self.quick_title = QLabel()
        self.quick_title.setObjectName("CardTitleLabel")
        self.quick_text = QLabel()
        self.quick_text.setObjectName("GuideBody")
        self.quick_text.setWordWrap(True)
        self.quick_text.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        quick_layout.addWidget(self.quick_title)
        quick_layout.addWidget(self.quick_text, 1)

        self.guide_card = CardFrame()
        card = QVBoxLayout(self.guide_card)
        card.setContentsMargins(24, 22, 24, 22)
        card.setSpacing(10)
        badge_row = QHBoxLayout()
        self.step_badge = QLabel()
        self.step_badge.setObjectName("GuideStepBadge")
        self.screenshot_badge = QLabel()
        self.screenshot_badge.setObjectName("InfoPill")
        badge_row.addWidget(self.step_badge)
        badge_row.addStretch()
        badge_row.addWidget(self.screenshot_badge)
        self.visual = GuideScreenshot()
        self.guide_title = QLabel()
        self.guide_title.setObjectName("GuideTitle")
        self.guide_title.setWordWrap(True)
        self.guide_body = QLabel()
        self.guide_body.setObjectName("GuideBody")
        self.guide_body.setWordWrap(True)
        self.flow = QLabel()
        self.flow.setObjectName("GuideFlow")
        self.flow.setAlignment(Qt.AlignCenter)
        self.flow.setWordWrap(True)
        card.addLayout(badge_row)
        card.addWidget(self.visual, 1)
        card.addWidget(self.guide_title)
        card.addWidget(self.guide_body)
        card.addWidget(self.flow)

        self.guide_splitter = QSplitter(Qt.Horizontal)
        self.guide_splitter.setChildrenCollapsible(False)
        self.guide_splitter.setHandleWidth(10)
        self.guide_splitter.addWidget(self.quick_card)
        self.guide_splitter.addWidget(self.guide_card)
        self.guide_splitter.setStretchFactor(0, 1)
        self.guide_splitter.setStretchFactor(1, 3)
        self.guide_splitter.setSizes([320, 900])
        layout.addWidget(self.guide_splitter, 1)

        self.progress = QProgressBar()
        self.progress.setRange(0, len(GUIDES["English"]))
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(8)
        controls = QHBoxLayout()
        self.back = QPushButton()
        self.back.setObjectName("SecondaryButton")
        self.back.clicked.connect(self.previous_step)
        self.play = QPushButton()
        self.play.setObjectName("SecondaryButton")
        self.play.clicked.connect(self.toggle_auto)
        self.next = QPushButton()
        self.next.setObjectName("PrimaryButton")
        self.next.clicked.connect(self.next_step)
        controls.addWidget(self.back)
        controls.addStretch()
        controls.addWidget(self.play)
        controls.addWidget(self.next)
        self.scroll.setWidget(self.content)
        root.addWidget(self.scroll, 1)
        footer = QWidget()
        footer_layout = QVBoxLayout(footer)
        footer_layout.setContentsMargins(26, 6, 26, 18)
        footer_layout.setSpacing(9)
        footer_layout.addWidget(self.progress)
        footer_layout.addLayout(controls)
        root.addWidget(footer)
        self._render(animate=False)

    def _language_changed(self):
        self.step = 0
        self._render()

    def _render(self, animate: bool = True):
        language = self.language.currentText()
        text = UI_TEXT[language]
        steps = GUIDES[language]
        previous_progress = self.progress.value()
        title, body, flow = steps[self.step]
        self.page_title.setText(text["title"])
        self.page_subtitle.setText(text["subtitle"])
        self.language_label.setText(text["language"])
        self.quick_title.setText(text["quick_title"])
        self.quick_text.setText(text["quick"])
        self.step_badge.setText(text["step"].format(current=self.step + 1, total=len(steps)))
        self.screenshot_badge.setText(text["screenshot"])
        self.visual.set_scene(self.step, animate=animate)
        self.guide_title.setText(title)
        self.guide_body.setText(body)
        self.flow.setText(flow)
        self.back.setText(text["back"])
        self.back.setEnabled(self.step > 0)
        self.play.setText(text["pause"] if self.timer.isActive() else text["play"])
        self.next.setText(text["restart"] if self.step == len(steps) - 1 else text["next"])
        if not animate:
            self.progress.setValue(self.step + 1)
            return
        self._progress_animation = QVariantAnimation(self)
        self._progress_animation.setStartValue(previous_progress)
        self._progress_animation.setEndValue(self.step + 1)
        self._progress_animation.setDuration(380)
        self._progress_animation.setEasingCurve(QEasingCurve.OutQuint)
        self._progress_animation.valueChanged.connect(lambda value: self.progress.setValue(int(value)))
        self._progress_animation.start()

    def next_step(self):
        self.step = (self.step + 1) % len(GUIDES[self.language.currentText()])
        self._render()

    def previous_step(self):
        self.step = max(0, self.step - 1)
        self._render()

    def toggle_auto(self):
        if self.timer.isActive():
            self.timer.stop()
            self.auto_enabled = False
        else:
            self.auto_enabled = True
            self.timer.start()
        self._render(animate=False)

    def showEvent(self, event):
        if self.auto_enabled:
            self.timer.start()
        self._render(animate=False)
        super().showEvent(event)

    def hideEvent(self, event):
        self.timer.stop()
        super().hideEvent(event)

    def resizeEvent(self, event):
        compact = event.size().width() < 1020
        orientation = Qt.Vertical if compact else Qt.Horizontal
        if self.guide_splitter.orientation() != orientation:
            self.guide_splitter.setOrientation(orientation)
            self.quick_card.setMaximumWidth(16777215 if compact else 380)
            self.guide_splitter.setSizes([300, 650] if compact else [320, 900])
        self.guide_splitter.setMinimumHeight(980 if compact else 640)
        super().resizeEvent(event)
