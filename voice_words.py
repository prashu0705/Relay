"""Voice prompts in English, Hindi and Tamil, including spoken dates."""

import datetime as dt

LOCALES = {"en": "en-IN", "hi": "hi-IN", "ta": "ta-IN"}
KEYS = {"7": "en", "8": "hi", "9": "ta"}


def language(c):
    code = c.get("voice_lang") or c.get("lang", "en")
    return "hi" if code == "hinglish" else code if code in LOCALES else "en"


def say(c, key, **args):
    return WORDS[key].split("|")[list(LOCALES).index(language(c))].format(**args)


WORDS = {
    "intro": "Hi, this is Relay calling for Dellivery.|नमस्ते, मैं डेलिवरी की ओर से रिले बोल रही हूँ।|வணக்கம், டெல்லிவரி சார்பாக ரிலே பேசுகிறேன்.",
    "demo": "This is a test call.|यह एक टेस्ट कॉल है।|இது ஒரு சோதனை அழைப்பு.",
    "notice": "Your answers are transcribed.|आपके जवाब लिखित रूप में दर्ज किए जाएंगे।|உங்கள் பதில்கள் எழுத்து வடிவில் பதிவு செய்யப்படும்.",
    "keys": "For English press 7, Hindi 8, Tamil 9.|अंग्रेज़ी के लिए सात, हिंदी के लिए आठ, तमिल के लिए नौ दबाएँ।|ஆங்கிலத்திற்கு ஏழு, இந்திக்கு எட்டு, தமிழுக்கு ஒன்பது அழுத்தவும்.",
    "missed": "We missed you. When should we try again? For example, say tomorrow evening.|आपका पार्सल नहीं पहुँच पाया। दोबारा कब भेजें? जैसे, कल शाम।|உங்கள் பார்சலை வழங்க முடியவில்லை. மீண்டும் எப்போது வரலாம்? உதாரணமாக, நாளை மாலை என்று சொல்லுங்கள்.",
    "COD_NOT_READY": "Would you prefer to pay online or pick a new delivery time?|ऑनलाइन भुगतान करना चाहेंगे या डिलीवरी का समय बदलना चाहेंगे?|ஆன்லைனில் பணம் செலுத்த விரும்புகிறீர்களா அல்லது வேறு நேரம் வேண்டுமா?",
    "ADDRESS_ISSUE": "We had trouble finding your address. Say address help or ask for an agent.|आपका पता नहीं मिला। पता बदलने के लिए पता बोलें या सहायता माँगें।|உங்கள் முகவரியைக் கண்டுபிடிக்க முடியவில்லை. முகவரி என்று சொல்லுங்கள் அல்லது உதவி கேளுங்கள்.",
    "CUSTOMER_REFUSED": "Do you still want your parcel? Say a delivery time or say return it.|क्या आपको पार्सल अभी भी चाहिए? समय बताएँ या वापस भेजें बोलें।|உங்களுக்கு பார்சல் இன்னும் வேண்டுமா? நேரத்தைச் சொல்லுங்கள் அல்லது திருப்பி அனுப்புங்கள் என்று சொல்லுங்கள்.",
    "options": "Press 1 for slots, 0 for help, or say stop to opt out.|समय के लिए एक, मदद के लिए शून्य दबाएँ। संपर्क रोकने के लिए बंद करो बोलें।|நேரம் தேர்வு செய்ய ஒன்று, உதவிக்கு பூஜ்ஜியம் அழுத்தவும். தொடர்பை நிறுத்த நிறுத்து என்று சொல்லுங்கள்.",
    "menu": "For {date}, press 1 for morning, 2 for afternoon or 3 for evening. Or say a different day and time.|{date} को सुबह के लिए एक, दोपहर के लिए दो, शाम के लिए तीन दबाएँ। या कोई और दिन और समय बताएँ।|{date} அன்று காலைக்கு ஒன்று, மதியத்திற்கு இரண்டு, மாலைக்கு மூன்று அழுத்தவும். அல்லது வேறு நாள் மற்றும் நேரம் சொல்லுங்கள்.",
    "screen": "Relay calling about a delivery.|रिले से पार्सल के बारे में कॉल है।|பார்சல் பற்றி ரிலேவிலிருந்து அழைக்கிறோம்.",
    "ready": "Hello. If you are ready to discuss your delivery, say hello or press one.|पार्सल के बारे में बात करने के लिए नमस्ते कहें या एक दबाएँ।|பார்சல் பற்றிப் பேச வணக்கம் என்று சொல்லுங்கள் அல்லது ஒன்று அழுத்தவும்.",
    "chat": "Please check your delivery chat. Thank you.|कृपया डिलीवरी चैट देखें। धन्यवाद।|டெலிவரி உரையாடலைப் பாருங்கள். நன்றி.",
    "human": "Our delivery team will review this. You can continue in chat. Goodbye.|हमारी डिलीवरी टीम इसकी जाँच करेगी। आप चैट में बात जारी रख सकते हैं। धन्यवाद।|எங்கள் டெலிவரி குழு இதைப் பரிசீலிக்கும். நீங்கள் உரையாடலைத் தொடரலாம். நன்றி.",
    "silence": "Are you there?|क्या आप सुन रहे हैं?|கேட்கிறதா?",
    "unclear": "I didn't hear that clearly. Please repeat or press zero for help.|साफ़ सुनाई नहीं दिया। दोबारा बोलें या मदद के लिए शून्य दबाएँ।|தெளிவாகக் கேட்கவில்லை. மீண்டும் சொல்லுங்கள் அல்லது உதவிக்கு பூஜ்ஜியம் அழுத்தவும்.",
    "stop": "We will stop contacting you.|अब हम आपसे संपर्क नहीं करेंगे।|இனி உங்களைத் தொடர்பு கொள்ள மாட்டோம்.",
    "reattempt": "Should I try delivery on {date} in the {slot}?|क्या हम {date} को {slot} पार्सल भेजें?|{date} அன்று {slot} பார்சலை வழங்கலாமா?",
    "prepaid": "Should I switch this order to online payment?|क्या मैं इस ऑर्डर के लिए ऑनलाइन भुगतान चुनूँ?|இந்த ஆர்டருக்கு ஆன்லைன் கட்டண முறையைத் தேர்வு செய்யலாமா?",
    "rto": "Should I return this parcel to the sender?|क्या मैं यह पार्सल वापस भेज दूँ?|இந்தப் பார்சலை அனுப்பியவருக்குத் திருப்பி அனுப்பலாமா?",
    "confirm": "Say yes or press 1 to confirm. Say no or press 2 to change it.|पुष्टि के लिए हाँ बोलें या एक दबाएँ। बदलने के लिए नहीं बोलें या दो दबाएँ।|உறுதி செய்ய ஆம் என்று சொல்லுங்கள் அல்லது ஒன்று அழுத்தவும். மாற்ற இல்லை என்று சொல்லுங்கள் அல்லது இரண்டு அழுத்தவும்.",
    "done_reattempt": "Your new delivery slot is confirmed. Thank you.|आपकी डिलीवरी का नया समय तय हो गया है। धन्यवाद।|உங்கள் புதிய டெலிவரி நேரம் உறுதி செய்யப்பட்டது. நன்றி.",
    "done_prepaid": "Online payment confirmed as your preference. Please use the official payment link.|ऑनलाइन भुगतान का विकल्प चुन लिया गया है। कृपया आधिकारिक लिंक से भुगतान करें।|ஆன்லைன் கட்டண முறை தேர்வு செய்யப்பட்டது. அதிகாரப்பூர்வ இணைப்பைப் பயன்படுத்தவும்.",
    "done_rto": "The return is confirmed. Thank you.|पार्सल वापस भेजने की पुष्टि हो गई है। धन्यवाद।|பார்சலைத் திருப்பி அனுப்புவது உறுதி செய்யப்பட்டது. நன்றி.",
    "unchanged": "I haven't changed your order.|आपके ऑर्डर में कोई बदलाव नहीं हुआ है।|உங்கள் ஆர்டரில் எந்த மாற்றமும் செய்யப்படவில்லை.",
    "address": "For privacy, send your corrected address and landmark in the delivery chat.|गोपनीयता के लिए सही पता और पास की पहचान डिलीवरी चैट में भेजें।|தனியுரிமைக்காகச் சரியான முகவரியையும் அருகிலுள்ள அடையாளத்தையும் டெலிவரி உரையாடலில் அனுப்புங்கள்.",
    "promise": "I can't promise that. Would you prefer a new time or a return?|मैं इसका वादा नहीं कर सकती। नया समय चुनेंगे या पार्सल वापस भेजें?|அதற்கு உறுதி அளிக்க முடியாது. வேறு நேரம் வேண்டுமா அல்லது திருப்பி அனுப்பலாமா?",
    "one": "Please say one day and time, such as tomorrow morning.|एक दिन और समय बताएँ, जैसे कल सुबह।|ஒரு நாள் மற்றும் நேரம் சொல்லுங்கள். உதாரணமாக நாளை காலை.",
    "time": "Which slot works for you? Morning, afternoon or evening?|कौन सा समय ठीक रहेगा? सुबह, दोपहर या शाम?|எந்த நேரம் வசதியாக இருக்கும்? காலை, மதியம் அல்லது மாலை?",
    "day": "Choose today or the next three days, except Sunday.|आज या अगले तीन दिनों में से रविवार छोड़कर कोई दिन चुनें।|இன்று முதல் அடுத்த மூன்று நாட்களுக்குள் ஞாயிறு தவிர ஒரு நாளைத் தேர்வு செய்யுங்கள்.",
    "help": "I can help with a new slot, online payment or a return. What would you like?|मैं समय बदलने, ऑनलाइन भुगतान या पार्सल वापस भेजने में मदद कर सकती हूँ। आप क्या चाहेंगे?|நேரத்தை மாற்ற, ஆன்லைனில் பணம் செலுத்த அல்லது திருப்பி அனுப்ப உதவலாம். என்ன செய்ய விரும்புகிறீர்கள்?",
    "close": "Sorry for the trouble. Goodbye.|असुविधा के लिए खेद है। धन्यवाद।|சிரமத்திற்கு மன்னிக்கவும். நன்றி.",
    "wait": "I'm still checking this. Please check your delivery chat for the final status. Goodbye.|अभी जाँच जारी है। अंतिम स्थिति के लिए डिलीवरी चैट देखें। धन्यवाद।|சரிபார்ப்பு நடக்கிறது. இறுதி நிலையை டெலிவரி உரையாடலில் பாருங்கள். நன்றி.",
    "morning": "morning|सुबह|காலையில்",
    "afternoon": "afternoon|दोपहर|மதியம்",
    "evening": "evening|शाम|மாலையில்",
    "days": "Monday Tuesday Wednesday Thursday Friday Saturday Sunday|सोमवार मंगलवार बुधवार गुरुवार शुक्रवार शनिवार रविवार|திங்கள் செவ்வாய் புதன் வியாழன் வெள்ளி சனி ஞாயிறு",
    "months": "January February March April May June July August September October November December|जनवरी फ़रवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर|ஜனவரி பிப்ரவரி மார்ச் ஏப்ரல் மே ஜூன் ஜூலை ஆகஸ்ட் செப்டம்பர் அக்டோபர் நவம்பர் டிசம்பர்",
}


def date_text(c, day):
    return f"{say(c,'days').split()[day.weekday()]}, {day.day} {say(c,'months').split()[day.month-1]}"


def confirm(c):
    p = c["pending"]
    detail = {}
    if p["action"] == "reattempt":
        detail = dict(
            date=date_text(c, dt.date.fromisoformat(p["date"])), slot=say(c, p["slot"])
        )
    return say(c, p["action"], **detail) + " " + say(c, "confirm")
