"""
Rich bilingual (EN/AR) automated skin reports: executive summary, detection counts/confidence,
condition overview, symptoms, causes/risk factors, when to see a doctor, plus fixed AI disclaimers.

English keys match YOLO class names from model metadata. Clinical wording is educational, not diagnostic.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Tuple

# --- Shared disclaimers (appended to every substantive report) ---

AI_DISCLAIMER_EN = """
---
Important — limitations of this analysis
This report is produced automatically by artificial intelligence. It may be incomplete, uncertain, or mistaken. It is not a medical diagnosis and does not replace an in-person examination by a qualified clinician. If you have doubts, worsening symptoms, or any lesion that changes shape, color, size, or bleeds, please consult a dermatologist or physician promptly.
""".strip()

AI_DISCLAIMER_AR = """
---
تنبيه هام — حدود هذا التحليل
يُعد هذا التقرير تلقائياً بواسطة ذكاء اصطناعي؛ وقد يكون ناقصاً أو غير دقيق أو خاطئاً. وهو ليس تشخيصاً طبياً ولا يغني عن الفحص السريري لدى مختص مؤهل. إذا كانت لديك شكوك، أو تفاقمت الأعراض، أو لاحظت تغيّراً في شكل أو لون أو حجم أي آفة، أو نزفاً، يُنصح بمراجعة طبيب جلدية أو طبيب دون تأخير.
""".strip()

NO_DETECTION_BODY_EN = """Skin examination report (automated)

No skin condition was detected above the model’s confidence threshold in this image. That may mean the skin in the photographed area looks unremarkable to the model, or that lighting, focus, angle, or framing made findings hard to see.

Practical tips:
• Photograph the area in bright, even light, hold the camera steady, and fill most of the frame with the skin of concern.
• If you have itching, pain, spreading rash, pus, fever, or a changing mole, you should see a healthcare professional regardless of this result.

""".strip()

NO_DETECTION_BODY_AR = """تقرير فحص الجلد (تلقائي)

لم يُكتشف أي حالة جلدية فوق عتبة ثقة النموذج في هذه الصورة. قد يعني ذلك أن مظهر الجلد في المنطقة المصوّرة بدا طبيعياً بالنسبة للنموذج، أو أن الإضاءة أو الوضوح أو الزاوية أو الإطار جعلت المشاهدة أصعب.

نصائح عملية:
• صوّر المنطقة بإضاءة جيدة ومنتظمة، ثبّت الكاميرا، واجعل منطقة الجلد المعنية تملأ معظم الإطار.
• إذا كان لديك حكة أو ألم أو طفحاً متسعاً أو صديداً أو حمى، أو تغيّراً في وحمة، يجب مراجعة مختص صحي بغض النظر عن نتيجة هذا الفحص.

""".strip()

SECTION_HEADERS_EN = {
    "executive": "Executive summary",
    "quantitative": "Quantitative details",
    "about": "About this condition",
    "symptoms": "Common symptoms",
    "causes": "Causes and risk factors",
    "doctor": "When to seek medical care",
    "stats": "Detection summary",
}

SECTION_HEADERS_AR = {
    "executive": "ملخص تنفيذي",
    "quantitative": "تفاصيل كمية",
    "about": "نبذة عن الحالة",
    "symptoms": "أعراض شائعة",
    "causes": "الأسباب وعوامل الخطر",
    "doctor": "متى تزور الطبيب",
    "stats": "ملخص الاكتشاف",
}

# Per-class rich text: same keys as model English labels
DISEASE_DETAIL_EN: Dict[str, Dict[str, str]] = {
    "Normal Skin": {
        "overview": (
            "The analyzed region was classified as visually consistent with normal skin under the model’s criteria. "
            "“Normal” here refers to appearance in a single photograph, not a guarantee of overall health."
        ),
        "doctor": (
            "Routine skin self-checks are still useful. See a clinician if you notice any new or changing spots, "
            "asymmetry, irregular borders, multiple colors, enlargement, bleeding, or symptoms that persist."
        ),
    },
    "Acne": {
        "overview": (
            "Acne is a very common inflammatory condition of hair follicles and oil glands. It can show as comedones "
            "(blackheads/whiteheads), papules, pustules, or deeper nodules depending on severity."
        ),
        "doctor": (
            "Seek care if lesions are painful, scarring, widespread, affecting mood, or not improving with basic skin care. "
            "A dermatologist can prescribe topical or systemic treatments tailored to your case."
        ),
    },
    "Rosacea": {
        "overview": (
            "Rosacea is a chronic facial skin condition often featuring redness, flushing, visible vessels, and sometimes "
            "bumps resembling acne. Triggers may include heat, sun, spicy food, stress, and certain skin products."
        ),
        "doctor": (
            "If redness is persistent, spreads, or affects the eyes (burning, gritty feeling, redness), book a dermatology visit. "
            "Early treatment helps control flares and protect the skin barrier."
        ),
    },
    "Hemangioma": {
        "overview": (
            "A hemangioma is a benign blood-vessel-related growth. Appearance varies; some are flat or raised and red-purple. "
            "Many childhood hemangiomas change over time, but adult lesions also warrant professional assessment."
        ),
        "doctor": (
            "Have any rapidly growing, ulcerating, painful, or cosmetically concerning vascular lesion evaluated. "
            "A dermatologist can distinguish benign lesions from those needing specific management."
        ),
    },
    "Tungiasis": {
        "overview": (
            "Tungiasis is caused by penetration of the skin by the sand flea (Tunga penetrans), often on feet. "
            "It can cause itching, pain, and secondary infection in endemic areas or after travel."
        ),
        "doctor": (
            "If you suspect parasitic skin infestation, see a clinician for diagnosis, safe removal, wound care, and prevention advice. "
            "Do not attempt deep extraction without medical guidance."
        ),
    },
    "Impetigo": {
        "overview": (
            "Impetigo is a common superficial bacterial skin infection, often with honey-colored crusts or blisters. "
            "It can spread by touch and is more frequent in children and warm, humid settings."
        ),
        "doctor": (
            "Medical evaluation is advised for suspected impetigo—especially if fever, spreading redness, or pain occurs—"
            "because antibiotics (topical or oral) may be required and complications should be ruled out."
        ),
    },
    "Molluscum": {
        "overview": (
            "Molluscum contagiosum is a viral skin infection that produces small, often pearly bumps with a central dimple. "
            "It can spread by skin contact or shared items and may persist for months."
        ),
        "doctor": (
            "Consult a clinician if lesions are widespread, on the face/genitals, immunocompromised, or bothersome. "
            "Treatment options include cryotherapy, topical therapy, or observation depending on age and site."
        ),
    },
    "Lupus": {
        "overview": (
            "Cutaneous lupus refers to autoimmune-related skin findings that may accompany or reflect systemic disease. "
            "Photosensitivity, discoid plaques, and malar-type rashes are examples; presentation varies widely."
        ),
        "doctor": (
            "Suspicion of lupus requires medical work-up beyond a photo. Seek rheumatology/dermatology care urgently if you have "
            "joint pain, mouth sores, chest pain, neurological symptoms, or a photosensitive rash."
        ),
    },
    "Lichen Planus": {
        "overview": (
            "Lichen planus is an inflammatory condition that can affect skin, hair, nails, and mucous membranes. "
            "Skin lesions are often itchy, polygonal, violaceous papules, sometimes with fine white lines on the surface."
        ),
        "doctor": (
            "See a dermatologist for diagnosis (sometimes biopsy), symptom relief, and monitoring—especially for oral, genital, "
            "or erosive forms that need targeted therapy."
        ),
    },
    "Psoriasis": {
        "overview": (
            "Psoriasis is a chronic immune-mediated disease with well-demarcated, scaly plaques, often on elbows, knees, or scalp. "
            "Severity ranges from mild localized patches to extensive or joint-involved disease."
        ),
        "doctor": (
            "A dermatologist can confirm the diagnosis, assess for psoriatic arthritis, and offer topical, phototherapy, or systemic options. "
            "Seek care if joints swell or become painful."
        ),
    },
    "Nevi": {
        "overview": (
            "A nevus (mole) is a common benign collection of pigment cells. Most are harmless, but some features raise concern "
            "for change over time."
        ),
        "doctor": (
            "Use the ABCDE warning signs (Asymmetry, Border, Color, Diameter, Evolution). Any evolving mole should be examined "
            "in person—dermoscopy or biopsy may be needed; do not rely on a photo alone to exclude melanoma."
        ),
    },
    "Basal Cell Carcinoma": {
        "overview": (
            "Basal cell carcinoma (BCC) is the most common skin cancer; it often appears as a pearly bump, ulcer, or scar-like area "
            "on sun-exposed skin. It usually grows slowly but can be locally destructive."
        ),
        "doctor": (
            "Any suspected skin cancer needs an in-person dermatology assessment. Treatment may include surgical excision, "
            "Mohs surgery, or other modalities—early treatment improves outcomes and preserves tissue."
        ),
    },
    "Melasma": {
        "overview": (
            "Melasma is hyperpigmentation often on the face, frequently linked to sun exposure and hormonal factors (e.g., pregnancy, pills). "
            "Patches are usually symmetric and can be stubborn."
        ),
        "doctor": (
            "A dermatologist can combine sun protection, topical agents, and sometimes procedures; rule out look-alike conditions. "
            "Avoid harsh bleaching without supervision."
        ),
    },
    "Vitiligo": {
        "overview": (
            "Vitiligo causes well-defined patches of pigment loss due to autoimmune destruction of melanocytes. "
            "It can affect any site, including hair color."
        ),
        "doctor": (
            "Dermatology input helps confirm diagnosis, screen for associated conditions, and plan camouflage, phototherapy, "
            "or newer therapies—especially if lesions are rapidly expanding or emotionally distressing."
        ),
    },
    "Herpes": {
        "overview": (
            "Herpes simplex infection often presents as grouped painful blisters on a red base, recurring at the same site. "
            "Type and location (oral/genital) guide management."
        ),
        "doctor": (
            "Seek medical advice for first episode, eye involvement, widespread rash, pregnancy, or immunosuppression. "
            "Antiviral therapy may shorten outbreaks; sexual-health counseling may be relevant."
        ),
    },
    "Alopecia": {
        "overview": (
            "Alopecia means hair loss and has many causes: androgenetic pattern, alopecia areata, traction, telogen effluvium, "
            "infection, or systemic illness. The pattern and speed of loss matter for diagnosis."
        ),
        "doctor": (
            "See a dermatologist for sudden patchy loss, scarring, scalp inflammation, or extensive shedding—"
            "treatment depends on cause and may include topical, intralesional, or systemic options."
        ),
    },
    "Contact Dermatitis": {
        "overview": (
            "Contact dermatitis is skin inflammation from irritants or allergens (nickel, fragrances, plants, etc.). "
            "It may look eczematous, blistered, or lichenified depending on chronicity."
        ),
        "doctor": (
            "If rash is severe, widespread, involves face/genitals, or does not improve after avoiding suspected triggers, "
            "see a clinician—patch testing may be needed for allergic contact dermatitis."
        ),
    },
    "Tinea": {
        "overview": (
            "Tinea (dermatophyte infection) commonly affects feet, groin, trunk, or scalp, often with scaling, itching, "
            "and sometimes ring-shaped borders."
        ),
        "doctor": (
            "Confirm diagnosis if lesions persist—some eczemas and psoriasis mimic tinea. A clinician may use microscopy/culture "
            "and prescribe antifungals with correct duration and hygiene advice."
        ),
    },
    "Seborrheic Keratosis": {
        "overview": (
            "Seborrheic keratoses are benign “stuck-on” growths that can be tan, brown, or black. They are common with age; "
            "irritation or sudden eruption of many lesions sometimes needs evaluation."
        ),
        "doctor": (
            "Any lesion that bleeds, grows fast, or looks unusual should be examined to exclude skin cancer. "
            "Removal is optional for bothersome benign lesions."
        ),
    },
    "Atopic Dermatitis": {
        "overview": (
            "Atopic dermatitis (eczema) is chronic, itchy, inflamed skin often linked to barrier dysfunction and allergy history. "
            "It flares with triggers like dryness, sweat, stress, and irritants."
        ),
        "doctor": (
            "Seek care for uncontrolled itch, sleep loss, infection signs, or widespread disease—"
            "step-up therapy (including biologics or JAK inhibitors) may be appropriate under specialist guidance."
        ),
    },
}

DISEASE_DETAIL_AR: Dict[str, Dict[str, str]] = {
    "Normal Skin": {
        "overview": (
            "صُنّفت المنطقة المحلّلة بأنها متوافقة بصرياً مع البشرة الطبيعية وفق معايير النموذج. "
            "يشير «طبيعي» هنا إلى مظهر صورة واحدة، وليس ضماناً للصحة العامة."
        ),
        "doctor": (
            "ما زال من المفيد فحص الجلد ذاتياً بشكل دوري. راجع مختصاً إذا لاحظت بقعاً جديدة أو متغيّرة، "
            "أو عدم تناظر، أو حدوداً غير منتظمة، أو ألواناً متعددة، أو توسعاً، أو نزفاً، أو أعراضاً مستمرة."
        ),
    },
    "Acne": {
        "overview": (
            "حب الشباب التهاب شائع جداً يصيب جريبات الشعر والغدد الدهنية؛ وقد يظهر كرؤوس سوداء/بيضاء أو حبوب أو قيحاً أو عقداً أعمق بحسب الشدة."
        ),
        "doctor": (
            "اطلب الرعاية إذا كانت الآفات مؤلمة أو تترك ندوباً أو منتشرة أو تؤثر على المزاج أو لا تتحسن مع العناية الأساسية. "
            "يستطيع طبيب الجلدية وصف علاجات موضعية أو جهازية مناسبة لحالتك."
        ),
    },
    "Rosacea": {
        "overview": (
            "الوردية حالة مزمنة غالباً في الوجه تتضمن احمراراً ووهجاً وأوعية ظاهرة وأحياناً نتوءات تشبه حب الشباب. "
            "قد تُفَعّلها الحرارة والشمس والطعام الحار والتوتر وبعض المستحضرات."
        ),
        "doctor": (
            "إذا استمر الاحمرار أو انتشر أو صاحبه تهيج في العينين (حرقة، رمل، احمرار)، احجز موعداً مع أخصائي جلدية. "
            "المعالجة المبكرة تساعد على ضبط النوبات وحماية حاجز الجلد."
        ),
    },
    "Hemangioma": {
        "overview": (
            "الوحمات الوعائية نموٌّ حميد يتعلق بالأوعية الدموية؛ يختلف مظهرها، وبعضها مسطّح أو بارز وأحمر-بنفسجي. "
            "تتغير بعضها مع العمر، لكن آفات البالغين تستحق تقييماً مهنياً أيضاً."
        ),
        "doctor": (
            "قيّم أي آفة وعائية تتسارع نموّها أو تتقرّح أو تؤلم أو تؤثر جمالياً. "
            "يساعد اختصاصي الجلدية على التمييز بين الآفات الحميدة وتلك التي تحتاج إدارة خاصة."
        ),
    },
    "Tungiasis": {
        "overview": (
            "داء الرمل ناجم عن اختراق جل البرغش الرملي للجلد، غالباً في القدمين. يسبب حكة وألماً وقد يُعقَب بعدوى ثانوية في مناطق وبائية أو بعد السفر."
        ),
        "doctor": (
            "إذا اشتبهتَ باصابة طفيلية جلدية، راجع طبيباً للتشخيص وإزالة آمنة ورعاية الجرح ونصائح وقائية. "
            "تجنّب العمق دون إشراف طبي."
        ),
    },
    "Impetigo": {
        "overview": (
            "القوباء عدوى بكتيرية سطحية شائعة، غالباً بقشور لونها كالعسل أو بثور؛ تنتشر باللمس وتكثر عند الأطفال والحرارة الرطبة."
        ),
        "doctor": (
            "يُنصح بتقييم طبي عند الاشتباه—خصوصاً مع حمى أو احمرار متسع أو ألم—لأن المضادات الحيوية قد تكون لازمة ويجب استبعاد المضاعفات."
        ),
    },
    "Molluscum": {
        "overview": (
            "الحلأ المعدي عدوى فيروسية تُظهر نتوءات صغيرة لؤلؤية غالباً بانخفاف مركزي؛ ينتقل بالملامسة أو الأدوات المشتركة وقد يدوم شهوراً."
        ),
        "doctor": (
            "استشر طبيباً إذا كانت الآفات منتشرة أو في الوجه/الأعضاء التناسلية أو لدى ضعف المناعة أو كانت مزعجة. "
            "العلاج قد يشمل التجميد أو موضعياً أو المراقبة حسب العمر والموقع."
        ),
    },
    "Lupus": {
        "overview": (
            "الذئبة الجلدية تشير إلى مظاهر جلدية ذاتية المناعة قد ترافق أو تعكس مرضاً جهازياً. "
            "قد يظهر تحسس ضوئي، لويحات قرصية، طفحاً شبه وردياً؛ والأعراض تتفاوت كثيراً."
        ),
        "doctor": (
            "الاشتباه بالذئبة يحتاج فحوصاً خارج الصورة. اطلب رعاية روماتيزم/جلدية بسرعة عند ألم مفاصل، تقرحات فموية، ألم صدري، أعراض عصبية، أو طفح ضوئي."
        ),
    },
    "Lichen Planus": {
        "overview": (
            "الحزاز المسطح التهاب يصيب الجلد والشعر والأظافر والأغشية المخاطية؛ غالباً حبيبات بنفسجية مثمنة مائلة للحكة وأحياناً خطوط بيضاء دقيقة على السطح."
        ),
        "doctor": (
            "راجع اختصاصي جلدية للتشخيص (أحياناً خزعة)، تخفيف الأعراض والمتابعة—خصوصاً للأشكال الفموية أو التناسلية أو التقرحية."
        ),
    },
    "Psoriasis": {
        "overview": (
            "الصدفية مرض مزمن مناعي بلويحات محددة الجوانب وقشوراً، غالباً على الأكواع والركبتين أو فروة الرأس. "
            "تتراوح الشدة من بقع محدودة إلى انتشار أو إصابة مفصلية."
        ),
        "doctor": (
            "يؤكد اختصاصي الجلدية التشخيص ويفحص التهاب المفاصل الصدفي. اطلب رعاية إذا انتفخت المفاصل أو آلَمت؛ العلاج قد يكون موضعياً أو ضوئياً أو جهازياً."
        ),
    },
    "Nevi": {
        "overview": (
            "الوحمة تجمع شائع لخلايا صبغية؛ أغلبها حميد لكن بعض السمات تثير قلق التغيّر مع الزمن."
        ),
        "doctor": (
            "انتبه لعلامات ABCDE (تناظر، حدود، لون، قطر، تطور). أي وحمة متطورة تحتاج فحصاً مباشرة—قد يلزم منظار جلدي أو خزعة؛ لا تعتمد على الصورة وحدها لاستبعاد الميلانوما."
        ),
    },
    "Basal Cell Carcinoma": {
        "overview": (
            "سرطان الخلايا القاعدية الأكثر شيوعاً بين أورام الجلد؛ غالباً نتوء لؤلؤي أو قرحة أو ندبة على الجلد المعرّض للشمس؛ ينمو ببطء لكنه قد يدمّر موضعياً."
        ),
        "doctor": (
            "أي اشتباه بسرطان جلد يحتاج تقييماً لدى أخصائي جلدية. العلاج قد يشمل الاستئصال أو جراحة موهز أو غيرها—المبكر يحسن النتائج ويحافظ على الأنسجة."
        ),
    },
    "Melasma": {
        "overview": (
            "الكلف فرط تصبغ غالباً في الوجه، يرتبط غالباً بالشمس والهرمونات (حمل، حبوب). غالباً متماثل وقد يكون عنيداً."
        ),
        "doctor": (
            "يخطط اختصاصي الجلدية الحماية من الشمس وموضعيات وربما إجراءات؛ يُستبعد تشابه الصور مع أمراض أخرى. تجنّب تبييضاً قاسياً دون إشراف."
        ),
    },
    "Vitiligo": {
        "overview": (
            "البهاق يسبب بقعاً محددة لفقدان الصبغ بسبب مناعة ضد الخلايا الصبغية؛ قد يصيب أي موضع بما فيها شعر الرأس."
        ),
        "doctor": (
            "مساهمة الجلدية تؤكد التشخيص وتفحص الأمراض المصاحبة وتخطط للتمويه أو العلاج الضوئي أو الأدوية الحديثة—خصوصاً إذا توسعت البقع بسرعة أو سببت ضيقاً نفسياً."
        ),
    },
    "Herpes": {
        "overview": (
            "الهربس البسيط غالباً بثور مجمّعة مؤلمة على قاعدة حمراء ويتكرر في نفس الموضع؛ النوع والموقع (فموي/تناسلي) يحددان الإدارة."
        ),
        "doctor": (
            "اطلب رعاية للنوبة الأولى أو إشراك العين أو طفح واسع أو حمل أو ضعف مناعة. المضادات الفيروسية قد تقصر النوبة؛ قد يلزم استشارة صحة جنسية."
        ),
    },
    "Alopecia": {
        "overview": (
            "تساقط الشعر له أسباب عديدة: نمطي، ثعلبة، جذب، تساقط مفاجئ، عدوى، أو مرض جهازي؛ النمط وسرعة التساقط مهمان للتشخيص."
        ),
        "doctor": (
            "راجع اختصاصي جلدية عند تساقط بقعي مفاجئ، ندبي، التهاب فروة، أو تساقط واسع—العلاج يعتمد على السبب."
        ),
    },
    "Contact Dermatitis": {
        "overview": (
            "التهاب الجلد التماسي التهاب ناجم عن مهيجات أو مواد مسببة للحساسية (نيكل، عطور، نباتات…). قد يبدو أكزيماً أو بثوراً أو سميكاً بحسب الإزمنة."
        ),
        "doctor": (
            "إذا كان الطفح شديداً أو منتشراً أو يشمل الوجه/الأعضاء التناسلية أو لا يتحسن بعد تجنّب المشتبه به، راجع طبيباً—قد تُجرى رقعة تحسسية."
        ),
    },
    "Tinea": {
        "overview": (
            "الفطريات السطحية (السعفة) تصيب القدمين والأربية والجذع أو فروة الرأس غالباً بحكة وتقشر وأحياناً حدوداً حلقية."
        ),
        "doctor": (
            "أكّد التشخيص إذا استمرت الآفات—بعض الأكزيما والصدف يحاكيان السعفة. قد يستخدم الطبيب مجهراً/مزرعة ويوصي بمضاد فطري بمدة كافٍ ونصائح نظافة."
        ),
    },
    "Seborrheic Keratosis": {
        "overview": (
            "الكيراتوز الدهني نمو حميد «ملتصق» يمكن أن يكون أسمر أو أسود؛ شائع مع العمر؛ التهيج أو ظهور عشرات فجأة قد يستدعي تقييماً."
        ),
        "doctor": (
            "أي آفة تنزف أو تكبر بسرعة أو تبدو غير اعتيادية تُفحص لاستبعاد السرطان؛ إزالة الآفات الحميدة المزعجة اختيارية."
        ),
    },
    "Atopic Dermatitis": {
        "overview": (
            "التهاب الجلد التأتبي (أكزيما) جلد مزمن مثير للحكة وملتهب غالباً مع خلل حاجز وتاريخ تحسسي؛ تُفَعّله الجفاف والعرق والتوتر والمهيجات."
        ),
        "doctor": (
            "اطلب رعاية عند حكة غير مضبوطة، اضطراب نوم، علامات عدوى، أو مرض منتشر—قد تُرفع العلاجات (بما فيها البيولوجية أو مثبطات JAK) بإشراف مختص."
        ),
    },
}


# Symptoms & causes (EN) — complements DISEASE_DETAIL_* "overview" / "doctor"; sourced from general dermatology references.
SYMPTOMS_EN: Dict[str, str] = {
    "Normal Skin": (
        "No specific pathological symptoms are implied by a “normal skin” visual label. Everyday skin can still itch, flake, or redden from dryness, irritation, sunburn, or unrelated issues."
    ),
    "Acne": (
        "Open and closed comedones (blackheads/whiteheads), small red bumps (papules), pus-filled spots (pustules), and sometimes deeper painful nodules or cysts; may leave dark marks or scars."
    ),
    "Rosacea": (
        "Persistent facial redness, flushing episodes, visible blood vessels, burning or stinging, and sometimes acne-like bumps; in ocular rosacea, eye irritation may occur."
    ),
    "Hemangioma": (
        "A red, pink, or purplish bump or patch that may be flat or raised; size can change over time; sometimes ulceration or bleeding if traumatized."
    ),
    "Tungiasis": (
        "Intense itching and pain at the site of skin penetration (often feet), sometimes a visible black dot, swelling, and risk of secondary bacterial infection."
    ),
    "Impetigo": (
        "Honey-colored crusts, weeping erosions, or fluid-filled blisters; often itchy; may spread to nearby skin or contacts."
    ),
    "Molluscum": (
        "Small, firm, pearly bumps with a central dimple; usually painless but can itch; may spread along skin lines or by shaving."
    ),
    "Lupus": (
        "Photosensitive rashes (e.g., malar or discoid), oral ulcers, joint pain, fatigue, hair loss, and in systemic disease possibly fever or organ involvement—presentation varies."
    ),
    "Lichen Planus": (
        "Intensely itchy, flat-topped purple polygonal papules, sometimes lacy white lines on the surface; oral or genital variants can be painful or erosive."
    ),
    "Psoriasis": (
        "Well-demarcated red plaques with silvery scale, often on elbows, knees, or scalp; may itch, crack, or bleed; nail pitting and joint pain can occur."
    ),
    "Nevi": (
        "Usually uniform brown/tan macules or bumps; warning features include asymmetry, irregular borders, color variation, enlargement, itching, bleeding, or rapid change."
    ),
    "Basal Cell Carcinoma": (
        "A pearly or waxy bump, non-healing sore, shiny pink patch, or scar-like area; may bleed, crust, or slowly enlarge—often on sun-exposed skin."
    ),
    "Melasma": (
        "Brown or gray-brown patches on sun-exposed areas (often cheeks, forehead, upper lip); usually symmetric and cosmetically bothersome rather than physically painful."
    ),
    "Vitiligo": (
        "Well-defined milky-white patches of pigment loss; may affect hair color; skin in depigmented areas sunburns more easily."
    ),
    "Herpes": (
        "Grouped painful blisters on a red base that crust over; recurrent episodes at a similar site; first episodes may include fever or malaise."
    ),
    "Alopecia": (
        "Hair thinning or bald patches depending on cause—sudden round patches (alopecia areata), receding hairline (pattern), or diffuse shedding."
    ),
    "Contact Dermatitis": (
        "Itchy red rash, vesicles, oozing, or chronic thickening; distribution often matches contact with an allergen or irritant (hands, eyelids, linear streaks from plants)."
    ),
    "Tinea": (
        "Itching, scaling, ring-shaped borders, or bald patches (scalp); athlete’s foot may show maceration between toes."
    ),
    "Seborrheic Keratosis": (
        "Waxy, stuck-on growths ranging from tan to black; usually asymptomatic unless irritated; sudden eruption of many lesions rarely prompts work-up."
    ),
    "Atopic Dermatitis": (
        "Chronic itch, dry skin, red scaly patches in flexures (children) or elsewhere; sleep disturbance and lichenification from scratching are common."
    ),
}

CAUSES_EN: Dict[str, str] = {
    "Normal Skin": (
        "Not a disease entity; appearance reflects genetics, age, cumulative sun exposure, skincare, and general health."
    ),
    "Acne": (
        "Hormonal influence on sebum, follicular hyperkeratinization, Cutibacterium acnes, inflammation; genetics; some medications; occlusive cosmetics; diet and stress may modulate severity."
    ),
    "Rosacea": (
        "Multifactorial—neurovascular dysregulation, innate immune activation, Demodex mites may play a role; triggers include sun, heat, alcohol, spicy food, and vasodilating drugs."
    ),
    "Hemangioma": (
        "Benign endothelial proliferation; infantile hemangiomas have a natural history distinct from adult vascular lesions—exact triggers for each lesion vary."
    ),
    "Tungiasis": (
        "Parasitic infestation by Tunga penetrans sand flea, often in endemic regions or after barefoot exposure to contaminated soil/sand."
    ),
    "Impetigo": (
        "Usually Staphylococcus aureus or Streptococcus pyogenes; risk rises with breaks in skin barrier, warm humid climate, crowding, and poor hygiene."
    ),
    "Molluscum": (
        "Molluscum contagiosum virus; spread by skin-to-skin contact, autoinoculation, fomites, or sexual contact depending on location."
    ),
    "Lupus": (
        "Autoimmune dysregulation with genetic and environmental triggers (UV, hormones, infections, medications); cutaneous findings may exist with or without systemic disease."
    ),
    "Lichen Planus": (
        "T-cell mediated autoimmune reaction targeting basal keratinocytes; associations include hepatitis C (oral LP), drugs, and metals in some cases."
    ),
    "Psoriasis": (
        "Immune-mediated (IL-23/Th17 axis); genetic predisposition; triggers include infection, stress, trauma (Koebner), alcohol, and certain drugs."
    ),
    "Nevi": (
        "Benign nests of melanocytes; sun exposure and genetics influence number; new or changing nevi warrant clinical review to exclude melanoma."
    ),
    "Basal Cell Carcinoma": (
        "UV radiation is the main environmental risk; fair skin, immunosuppression, prior radiotherapy, and genetic syndromes increase risk."
    ),
    "Melasma": (
        "UV exposure, hormones (pregnancy, oral contraceptives), genetics, cosmetics, and visible light may contribute to hyperpigmentation."
    ),
    "Vitiligo": (
        "Autoimmune destruction of melanocytes; genetic susceptibility; possible link with other autoimmune conditions."
    ),
    "Herpes": (
        "Herpes simplex virus types 1 and 2; lifelong latency in sensory ganglia with reactivation triggered by stress, UV, fever, or immunosuppression."
    ),
    "Alopecia": (
        "Varies by type: autoimmunity (alopecia areata), androgens (pattern hair loss), traction, telogen effluvium after stress/illness, infection, or nutritional deficiency."
    ),
    "Contact Dermatitis": (
        "Irritant (direct chemical injury) or allergic (delayed hypersensitivity, e.g., nickel, fragrances, poison ivy); occupational exposures are common."
    ),
    "Tinea": (
        "Dermatophyte fungi (Trichophyton, Microsporum, Epidermophyton); warm moist environments, shared showers, pets, and occlusive footwear increase risk."
    ),
    "Seborrheic Keratosis": (
        "Benign clonal expansion of epidermal cells; prevalence increases with age; rare genetic patterns of sudden widespread eruption are described."
    ),
    "Atopic Dermatitis": (
        "Genetic skin barrier defects (e.g., filaggrin), immune dysregulation, environmental allergens, microbes (S. aureus), and climate."
    ),
}

SYMPTOMS_AR: Dict[str, str] = {
    "Normal Skin": (
        "لا تُستدل أعراض مرضية محددة من تسمية «بشرة طبيعية»؛ قد تظهر حكة أو تقشر أو احمرار من جفاف أو تهيج أو أسباب أخرى."
    ),
    "Acne": (
        "رؤوس سوداء/بيضاء، حبوب حمراء، بثور قيحية، وقد تظهر عقد عميقة مؤلمة؛ قد يترك تصبغاً أو ندوباً."
    ),
    "Rosacea": (
        "احمرار وجهي دائم، نوبات احمرار، أوعية ظاهرة، حرقة أو وخز، وأحياناً نتوءات تشبه حب الشباب؛ قد يصاحبها تهيج عيني."
    ),
    "Hemangioma": (
        "نتوء أو بقعة حمراء أو بنفسجية، مسطحة أو بارزة؛ قد يتغير الحجم؛ قد ينزف عند الإصابة."
    ),
    "Tungiasis": (
        "حكة شديدة وألم عند موضع الاختراق (غالباً القدمان)، نقطة سوداء أحياناً، تورم، وخطر عدوى بكتيرية ثانوية."
    ),
    "Impetigo": (
        "قشور عسلية، تقرحات رطبة، أو بثور؛ غالباً حكة؛ قد ينتشر للجلد المجاور."
    ),
    "Molluscum": (
        "نتوءات صغيرة لؤلؤية بانخفاف مركزي؛ غالباً غير مؤلمة وقد تسبب حكة؛ تنتشر بالاحتكاك."
    ),
    "Lupus": (
        "طفح ضوئي، تقرحات فموية، ألم مفاصل، إرهاق، تساقط شعر؛ في الذئبة الجهازية قد تظهر حمى أو أعراض أعضاء."
    ),
    "Lichen Planus": (
        "حبيبات بنفسجية مثمنة شديدة الحكة، وخطوط بيضاء دقيقة؛ الأشكال الفموية أو التناسلية قد تكون مؤلمة."
    ),
    "Psoriasis": (
        "لويحات حمراء محددة مع قشور فضية؛ غالباً في الأكواع والركبتين أو فروة الرأس؛ قد يصاحبها حكة أو ألم مفصلي."
    ),
    "Nevi": (
        "بقع بنية منتظمة عادةً؛ تنبيه إذا تغيرت التناظر أو الحدود أو اللون أو الحجم أو نزف الورم."
    ),
    "Basal Cell Carcinoma": (
        "نتوء لؤلؤي، قرحة لا تلتئم، أو بقعة لامعة؛ قد ينزف أو يتقشر—غالباً في الجلد المعرض للشمس."
    ),
    "Melasma": (
        "بقع بنية أو رمادية في أماكن التعرض للشمس؛ غالباً متماثلة وتزعج من الناحية الجمالية."
    ),
    "Vitiligo": (
        "بقع فقدان صبغي محددة؛ قد يصبغ الشعر؛ الجلد الأبيض يتعرض للحرق الشمسي بسهولة أكبر."
    ),
    "Herpes": (
        "بثور مجمعة مؤلمة على قاعدة حمراء؛ نوبات متكررة؛ النوبة الأولى قد تصاحبها حمى."
    ),
    "Alopecia": (
        "تخفيف أو بقع صلع حسب السبب—ثعلبة، نمط ذكوري/أنثوي، أو تساقط منتشر."
    ),
    "Contact Dermatitis": (
        "طفح أحمر يحك، بثور أو تقرح؛ غالباً يتوافق مع ملامسة مادة مهيجة أو مسببة للحساسية."
    ),
    "Tinea": (
        "حكة، تقشر، حدود حلقية؛ قدم الرياضي قد تظهر بيضاً بين الأصابع."
    ),
    "Seborrheic Keratosis": (
        "نمو بني يشبه الملتصق؛ غالباً بدون ألم إلا عند التهيج؛ ندرة ظهور عشرات فجأة قد تستدعي تقييماً."
    ),
    "Atopic Dermatitis": (
        "حكة مزمنة وجفاف وبقع حمراء قشرية؛ قد يضطرب النوم ويحدث تسكين من الحك."
    ),
}

CAUSES_AR: Dict[str, str] = {
    "Normal Skin": (
        "ليست كياناً مرضياً؛ المظهر يعكس الجينات والعمر والشمس والعناية والصحة العامة."
    ),
    "Acne": (
        "هرمونات تؤثر على الدهن، انسداد الجريبات، بكتيريا، التهاب، جينات، بعض الأدوية، ومستحضرات دسمة؛ النظام والتوتر قد يؤثران."
    ),
    "Rosacea": (
        "عوامل متعددة—اضطراب عصبي وعائي، مناعة فطرية، قد تساهم سوسة الوجه؛ المحفزات: شمس، حرارة، كحول، توابل."
    ),
    "Hemangioma": (
        "تكاثر حميد للأوعية؛ تاريخ الوحمات الطفولية يختلف عن آفات البالغين."
    ),
    "Tungiasis": (
        "عدوى طفيلية بجل البرغش الرملي؛ التعرض حافي القدمين في تربة رملية."
    ),
    "Impetigo": (
        "عادة عقديات أو مخمجات؛ يزيد الخطر مع كسر الحاجز والحرارة والازدحام."
    ),
    "Molluscum": (
        "فيروس الحلأ المعدي؛ ينتقل بالملامسة والأدوات المشتركة."
    ),
    "Lupus": (
        "اضطراب مناعي ذاتي مع محفزات جينية وبيئية (أشعة، هرمونات، أدوية)."
    ),
    "Lichen Planus": (
        "استجابة مناعية خلوية؛ ارتباط محتمل مع التهاب الكبد C أو أدوية أو معادن."
    ),
    "Psoriasis": (
        "مرض مناعي وسيط؛ استعداد جيني؛ محفزات: عدوى، توتر، صدمة جلدية، كحول."
    ),
    "Nevi": (
        "تجمعات حميدة من الخلايا الصبغية؛ الشمس والجينات يزيدان العدد؛ أي تغيّر يستدعي فحصاً."
    ),
    "Basal Cell Carcinoma": (
        "الأشعة فوق البنفسجية العامل الرئيسي؛ البشرة الفاتحة والمناعة المخفضة تزيد الخطر."
    ),
    "Melasma": (
        "شمس، هرمونات (حمل، حبوب)، جينات، وإضاءة مرئية."
    ),
    "Vitiligo": (
        "دمار مناعي للخلايا الصبغية؛ استعداد جيني؛ قد يصاحب أمراضاً مناعية أخرى."
    ),
    "Herpes": (
        "فيروس الهربس البسيط؛ كمون دائم مع إعادة تنشيط بالتوتر والحمى والمناعة."
    ),
    "Alopecia": (
        "يختلف حسب النوع: مناعة ذاتية، هرمونات، جذب، تساقط بعد مرض، أو سوء تغذية."
    ),
    "Contact Dermatitis": (
        "مهيج مباشر أو حساسية متأخرة (نيكل، عطور، نباتات)؛ مهنياً شائع."
    ),
    "Tinea": (
        "فطريات جلدية؛ الرطوبة والدوش المشترك والحيوانات الأليفة تزيد الخطر."
    ),
    "Seborrheic Keratosis": (
        "تكاثر حميد؛ يزيد مع العمر."
    ),
    "Atopic Dermatitis": (
        "خلل حاجز جلدي ومناعة وبيئة؛ المكورات العنقودية وحساسية المحيط."
    ),
}


def _confidence_display(value: float) -> Tuple[float, str]:
    """Return (numeric_for_display, suffix) treating YOLO-style 0–1 scores as fractions."""
    if value is None:
        return 0.0, ""
    v = float(value)
    if 0 <= v <= 1.0:
        return v * 100.0, "%"
    return v, ""


def _generic_detail(class_name: str, language_id: int, display_label: str) -> Dict[str, str]:
    if language_id == 2:
        return {
            "overview": (
                f"The model highlighted findings labeled “{class_name}” in the image. "
                f"This label describes a visual pattern the AI was trained to recognize; it is not proof of disease by itself."
            ),
            "symptoms": (
                "Symptoms vary widely by true diagnosis; a photograph cannot capture texture evolution, pain, or systemic signs—clinical examination is needed."
            ),
            "causes": (
                "Etiology depends on the actual condition; AI similarity scores do not establish cause."
            ),
            "doctor": (
                "Please discuss these findings with a dermatologist or physician who can examine you in person, "
                "consider your history, and order tests if needed."
            ),
        }
    return {
        "overview": (
            f"أبرز النموذج نتائج مُصنَّفة باسم «{display_label}» في الصورة. "
            f"هذا وصف لنمط بصري تدرب عليه الذكاء الاصطناعي؛ وليس إثباتاً للمرض بذاته."
        ),
        "symptoms": (
            "تختلف الأعراض باختلاف التشخيص الحقيقي؛ الصورة لا تغني عن فحص الملمس وتطور الآفة أو الأعراض الجهازية."
        ),
        "causes": (
            "السبب يعتمد على الحالة الفعلية؛ درجة تشابه الذكاء الاصطناعي لا تثبت المسبب."
        ),
        "doctor": (
            "ناقش هذه النتائج مع طبيب جلدية أو طبيب يمكنه فحصك سريرياً، الأخذ بتاريخك الطبي، وطلب تحاليل عند الحاجة."
        ),
    }


def _pick_symptoms_causes(
    class_name: str,
    language_id: int,
    detail: Optional[Dict[str, Any]],
) -> Tuple[str, str]:
    """Resolve symptoms/causes strings from per-class dicts or generic detail."""
    if detail and detail.get("symptoms") and detail.get("causes"):
        return str(detail["symptoms"]), str(detail["causes"])
    if language_id == 2:
        s = SYMPTOMS_EN.get(class_name)
        c = CAUSES_EN.get(class_name)
    else:
        s = SYMPTOMS_AR.get(class_name)
        c = CAUSES_AR.get(class_name)
    if s and c:
        return s, c
    if detail:
        return str(detail.get("symptoms", "")), str(detail.get("causes", ""))
    return "", ""


def build_rich_skin_report(
    report: Dict[str, Dict[str, Any]],
    language_id: int,
    label_for_display: Callable[[str], str],
) -> str:
    """Assemble multi-section report from aggregated detection stats."""
    lbl_detected_class = "Detected condition: " if language_id == 2 else "الحالة المكتشفة: "
    lbl_detected = "Detected " if language_id == 2 else "تم إكتشاف "
    lbl_at_points = "times in regions " if language_id == 2 else "مرة في النقاط "
    lbl_avg_conf = "Average model confidence" if language_id == 2 else "متوسط ثقة النموذج"
    lbl_max_conf = "Highest confidence" if language_id == 2 else "أعلى ثقة"

    title = "Skin examination report (automated)" if language_id == 2 else "تقرير فحص الجلد (تلقائي)"
    lines: List[str] = [title, ""]

    for class_name, details in sorted(report.items(), key=lambda x: x[0]):
        count = details["count"]
        indices = ", ".join(map(str, details["indices"]))
        avg_c = sum(details["confidences"]) / len(details["confidences"])
        max_c = max(details["confidences"])

        display = label_for_display(class_name)
        detail = DISEASE_DETAIL_EN.get(class_name) if language_id == 2 else DISEASE_DETAIL_AR.get(class_name)

        if detail:
            overview = detail["overview"]
            doctor_advice = detail["doctor"]
            symptoms, causes = _pick_symptoms_causes(class_name, language_id, detail)
        else:
            gen = _generic_detail(class_name, language_id, display)
            overview = gen["overview"]
            doctor_advice = gen["doctor"]
            symptoms = gen["symptoms"]
            causes = gen["causes"]

        sec = SECTION_HEADERS_EN if language_id == 2 else SECTION_HEADERS_AR

        avg_n, avg_suf = _confidence_display(avg_c)
        max_n, max_suf = _confidence_display(max_c)

        if language_id == 2:
            exec_para = (
                f"In this image, the model associates {count} region(s) (detection point(s): {indices}) "
                f"with visual features labeled “{display}”. Average model confidence is {avg_n:.1f}{avg_suf} "
                f"and the peak score is {max_n:.1f}{max_suf}. These values reflect similarity to training examples—not clinical certainty."
            )
        else:
            exec_para = (
                f"في هذه الصورة يربط النموذج {count} منطقة/مناطق (نقاط الاكتشاف: {indices}) "
                f"بمظاهر بصرية مُصنَّفة باسم «{display}». متوسط ثقة النموذج {avg_n:.1f}{avg_suf} "
                f"وأعلى قيمة {max_n:.1f}{max_suf}. تعكس هذه الأرقام التشابه مع بيانات التدريب وليست يقيناً سريرياً."
            )

        lines.append(f"▸ {lbl_detected_class}{display}")
        lines.append("")
        lines.append(f"  {sec['executive']}")
        lines.append(f"  {exec_para}")
        lines.append("")
        lines.append(f"  {sec['quantitative']}")
        lines.append(f"  • {sec['stats']}: {lbl_detected}{display} {count} {lbl_at_points}{indices}")
        lines.append(f"  • {lbl_avg_conf}: {avg_n:.1f}{avg_suf}  |  {lbl_max_conf}: {max_n:.1f}{max_suf}")
        lines.append("")
        lines.append(f"  {sec['about']}")
        lines.append(f"  {overview}")
        lines.append("")
        lines.append(f"  {sec['symptoms']}")
        lines.append(f"  {symptoms}")
        lines.append("")
        lines.append(f"  {sec['causes']}")
        lines.append(f"  {causes}")
        lines.append("")
        lines.append(f"  {sec['doctor']}")
        lines.append(f"  {doctor_advice}")
        lines.append("")
        lines.append("─" * 40)
        lines.append("")

    disclaimer = AI_DISCLAIMER_EN if language_id == 2 else AI_DISCLAIMER_AR
    lines.append(disclaimer)
    return "\n".join(lines).strip()


def get_no_detection_report(language_id: int) -> str:
    body = NO_DETECTION_BODY_EN if language_id == 2 else NO_DETECTION_BODY_AR
    disc = AI_DISCLAIMER_EN if language_id == 2 else AI_DISCLAIMER_AR
    return f"{body}\n\n{disc}".strip()
