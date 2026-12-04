"""Curated multilingual (EN, HI, TE) educational lessons and glossary for Financial Inclusion."""

from typing import Any

LITERACY_LESSONS: list[dict[str, Any]] = [
    {
        "slug": "budgeting-basics",
        "category": "Budgeting",
        "read_minutes": 3,
        "translations": {
            "en": {
                "title": "How to Plan a Simple Monthly Budget",
                "summary": "Divide your monthly income into needs, everyday wants, and savings.",
                "key_points": [
                    "List your reliable monthly income first.",
                    "Cover essentials like food, rent, and utilities before non-essentials.",
                    "Set a monthly limit per category and review alerts at 80% usage.",
                ],
            },
            "hi": {
                "title": "सरल मासिक बजट कैसे बनाएं",
                "summary": "अपनी मासिक आय को ज़रूरतों, इच्छाओं और बचत में बाँटें।",
                "key_points": [
                    "सबसे पहले अपनी नियमित मासिक आय लिखें।",
                    "भोजन, किराया और बिजली जैसे ज़रूरी खर्च पहले रखें।",
                    "हर श्रेणी के लिए सीमा तय करें और 80% अलर्ट देखें।",
                ],
            },
            "te": {
                "title": "సరళమైన నెలవారీ బడ్జెట్ ఎలా వేసుకోవాలి",
                "summary": "మీ నెలవారీ ఆదాయాన్ని అవసరాలు, ఖర్చులు మరియు పొదుపుగా విభజించండి.",
                "key_points": [
                    "ముందుగా మీ నెలవారీ ఆదాయాన్ని నమోదు చేయండి.",
                    "ఆహారం, అద్దె, బిల్లులు వంటి ముఖ్య అవసరాలకు ప్రాధాన్యత ఇవ్వండి.",
                    "ప్రతి విభాగానికి పరిమితి పెట్టి 80% వద్ద హెచ్చరిక చూడండి.",
                ],
            },
        },
    },
    {
        "slug": "digital-payment-safety",
        "category": "Digital Safety",
        "read_minutes": 4,
        "translations": {
            "en": {
                "title": "Staying Safe with Digital Payments",
                "summary": "Protect your PIN, OTP, and bank details at all times.",
                "key_points": [
                    "Never share your UPI PIN, card CVV, or bank OTP with anyone.",
                    "Remember: you never need to enter a UPI PIN to RECEIVE money.",
                    "Keep test/sandbox transactions clearly separated from real accounts.",
                ],
            },
            "hi": {
                "title": "डिजिटल भुगतान में सुरक्षित कैसे रहें",
                "summary": "अपना पिन, ओटीपी और बैंक विवरण कभी साझा न करें।",
                "key_points": [
                    "अपना UPI पिन, कार्ड CVV या OTP किसी के साथ साझा न करें।",
                    "पैसे प्राप्त करने के लिए कभी भी UPI पिन दर्ज नहीं करना पड़ता।",
                    "भुगतान रसीद और संदर्भ हमेशा जांचें।",
                ],
            },
            "te": {
                "title": "డిజిటల్ చెల్లింపులలో సురక్షితంగా ఉండటం ఎలా",
                "summary": "మీ PIN, OTP మరియు కార్డు వివరాలను ఎవరితోనూ పంచుకోవద్దు.",
                "key_points": [
                    "UPI PIN, CVV లేదా OTP ఎవరికీ చెప్పకండి.",
                    "డబ్బు అందుకోవడానికి ఎప్పుడూ UPI PIN నమోదు చేయాల్సిన అవసరం లేదు.",
                    "ప్రతి చెల్లింపు రసీదును సరిచూసుకోండి.",
                ],
            },
        },
    },
    {
        "slug": "separate-business-personal",
        "category": "Small Business",
        "read_minutes": 3,
        "translations": {
            "en": {
                "title": "Why Keep Business and Personal Money Separate",
                "summary": "Tracking shop sales and household expenses separately reveals true profit.",
                "key_points": [
                    "Record shop revenue inside your business organization workspace.",
                    "Track stock levels and reorder alerts so fast-moving items stay available.",
                    "Revenue is total sales; profit is what remains after product cost and expenses.",
                ],
            },
            "hi": {
                "title": "व्यापार और व्यक्तिगत पैसों को अलग क्यों रखें",
                "summary": "दुकान की बिक्री और घर के खर्च अलग रखने से सही मुनाफ़ा दिखता है।",
                "key_points": [
                    "दुकान की बिक्री हमेशा अपने बिज़नेस खाते में दर्ज करें।",
                    "स्टॉक कम होने पर रीऑर्डर अलर्ट से सामान समय पर मंगाएं।",
                    "कुल बिक्री आय है; लागत और खर्च घटाकर मुनाफ़ा निकलता है।",
                ],
            },
            "te": {
                "title": "వ్యాపార మరియు వ్యక్తిగత ఖర్చులను ఎందుకు వేరుగా ఉంచాలి",
                "summary": "దుకాణం అమ్మకాలు మరియు ఇంటి ఖర్చులు వేరుగా ఉంచితే నిజమైన లాభం తెలుస్తుంది.",
                "key_points": [
                    "వ్యాపార ఆదాయాన్ని మీ ఆర్గనైజేషన్ ఖాతాలో నమోదు చేయండి.",
                    "తక్కువ స్టాక్ అలర్ట్లతో సరుకు సమయానికి తెప్పించుకోండి.",
                    "మొత్తం అమ్మకాలు ఆదాయం కాగా, ఖర్చులు తీసివేస్తే వచ్చేదే లాభం.",
                ],
            },
        },
    },
]

GLOSSARY_TERMS: list[dict[str, Any]] = [
    {
        "term": "Budget",
        "translations": {
            "en": "A spending limit you set for a category (like Food) for one month.",
            "hi": "एक महीने में किसी श्रेणी (जैसे भोजन) के लिए तय की गई खर्च सीमा।",
            "te": "ఒక నెలలో ఆహారం వంటి విభాగానికి మీరు పెట్టుకునే ఖర్చు పరిమితి.",
        },
    },
    {
        "term": "Net Cash Flow",
        "translations": {
            "en": "Money coming in (Income) minus money going out (Expenses) over a period.",
            "hi": "किसी अवधि में आई कुल आय में से कुल खर्च घटाने के बाद बची राशि।",
            "te": "ఒక కాలంలో వచ్చిన ఆదాయంలో నుండి ఖర్చులు తీసివేసిన తర్వాత మిగిలే మొత్తం.",
        },
    },
    {
        "term": "Gross Profit",
        "translations": {
            "en": "Business sales revenue minus the cost of the products sold.",
            "hi": "व्यापार की कुल बिक्री में से बेचे गए सामान की लागत घटाने पर बचा लाभ।",
            "te": "వ్యాపార అమ్మకాల ఆదాయం నుండి అమ్మిన వస్తువుల ఖరీదు తీసివేయగా వచ్చే లాభం.",
        },
    },
    {
        "term": "Invoice",
        "translations": {
            "en": "An itemized bill issued to a customer showing items, quantity, and total due.",
            "hi": "ग्राहक को दिया गया विस्तृत बिल जिसमें सामान, मात्रा और कुल राशि लिखी होती है।",
            "te": "కస్టమర్‌కు ఇచ్చే వస్తువులు, పరిమాణం మరియు మొత్తం ధర చూపే బిల్లు.",
        },
    },
    {
        "term": "Reorder Level",
        "translations": {
            "en": "The minimum stock count at which you get a low-stock alert to buy more.",
            "hi": "वह न्यूनतम स्टॉक संख्या जिस पर नया सामान मंगाने का अलर्ट मिलता है।",
            "te": "కొత్త సరుకు తెప్పించుకోవడానికి హెచ్చరిక వచ్చే కనీస స్టాక్ సంఖ్య.",
        },
    },
]

