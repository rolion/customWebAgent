"""El idioma elegido en Configuración → Idioma de la web, y los mensajes fijos en cada uno.

Gradio solo guarda esa elección en la pestaña del navegador. Para que llegue al servidor,
`HEAD` lee el idioma que Gradio está mostrando y lo añade como cabecera a cada petición,
solo si la persona lo cambió. Sin elección no se envía nada y nada cambia.
"""

import json
from collections.abc import Callable
from typing import NamedTuple

import gradio as gr

HEADER = "x-webagent-lang"
# Texto oculto que Gradio traduce: siempre muestra el código del idioma activo.
MARKER_ID = "webagent-locale"
_MARKER_KEY = "webagent.locale"
# Botón oculto que el script pulsa al cambiar el idioma, para traducir lo ya pintado.
TRIGGER_ID = "webagent-translate"


class Language(NamedTuple):
    name: str  # en español, como el prompt
    no_answer: str
    sources: str
    no_sources: str
    empty_question: str
    long_question: str  # admite {limit}
    error: str


SPANISH = Language(
    "español",
    "No lo sé.",
    "Fuentes",
    "Sin fuentes",
    "Escribe una pregunta.",
    "La pregunta supera los {limit} caracteres.",
    "No pude responder tu pregunta. Inténtalo de nuevo en unos momentos.",
)

# Los idiomas que ofrece el selector de Gradio.
LANGUAGES = {
    "ar": Language(
        "árabe", "لا أعرف.", "المصادر", "لا توجد مصادر", "اكتب سؤالاً.",
        "يتجاوز السؤال {limit} حرف.", "تعذّرت الإجابة عن سؤالك. حاول مرة أخرى بعد قليل.",
    ),
    "ca": Language(
        "catalán", "No ho sé.", "Fonts", "Sense fonts", "Escriu una pregunta.",
        "La pregunta supera els {limit} caràcters.",
        "No he pogut respondre la teva pregunta. Torna-ho a provar d'aquí a uns moments.",
    ),
    "ckb": Language(
        "kurdo sorani", "نازانم.", "سەرچاوەکان", "هیچ سەرچاوەیەک نییە", "پرسیارێک بنووسە.",
        "پرسیارەکە لە {limit} پیت زیاترە.",
        "نەمتوانی وەڵامی پرسیارەکەت بدەمەوە. دوای کەمێک دووبارە هەوڵ بدەرەوە.",
    ),
    "de": Language(
        "alemán", "Ich weiß es nicht.", "Quellen", "Keine Quellen", "Schreib eine Frage.",
        "Die Frage ist länger als {limit} Zeichen.",
        "Ich konnte deine Frage nicht beantworten. Versuch es gleich noch einmal.",
    ),
    "en": Language(
        "inglés", "I don't know.", "Sources", "No sources", "Type a question.",
        "The question is longer than {limit} characters.",
        "I couldn't answer your question. Please try again in a moment.",
    ),
    "es": SPANISH,
    "et": Language(
        "estonio", "Ma ei tea.", "Allikad", "Allikad puuduvad", "Kirjuta küsimus.",
        "Küsimus on pikem kui {limit} tähemärki.",
        "Ma ei saanud su küsimusele vastata. Proovi mõne hetke pärast uuesti.",
    ),
    "eu": Language(
        "euskera", "Ez dakit.", "Iturriak", "Iturririk ez", "Idatzi galdera bat.",
        "Galderak {limit} karaktere baino gehiago ditu.",
        "Ezin izan dut zure galdera erantzun. Saiatu berriro une batzuk barru.",
    ),
    "fa": Language(
        "persa", "نمی‌دانم.", "منابع", "بدون منبع", "یک پرسش بنویسید.",
        "پرسش بیش از {limit} نویسه است.",
        "نتوانستم به پرسش شما پاسخ دهم. کمی بعد دوباره تلاش کنید.",
    ),
    "fi": Language(
        "finés", "En tiedä.", "Lähteet", "Ei lähteitä", "Kirjoita kysymys.",
        "Kysymys on yli {limit} merkkiä pitkä.",
        "En voinut vastata kysymykseesi. Yritä hetken kuluttua uudelleen.",
    ),
    "fr": Language(
        "francés", "Je ne sais pas.", "Sources", "Aucune source", "Écris une question.",
        "La question dépasse {limit} caractères.",
        "Je n'ai pas pu répondre à ta question. Réessaie dans quelques instants.",
    ),
    "he": Language(
        "hebreo", "אני לא יודע.", "מקורות", "אין מקורות", "כתבו שאלה.",
        "השאלה ארוכה מ-{limit} תווים.", "לא הצלחתי לענות על השאלה. נסו שוב בעוד כמה רגעים.",
    ),
    "hi": Language(
        "hindi", "मुझे नहीं पता।", "स्रोत", "कोई स्रोत नहीं", "कोई प्रश्न लिखें।",
        "प्रश्न {limit} वर्णों से लंबा है।",
        "आपके प्रश्न का उत्तर नहीं दिया जा सका। कुछ देर बाद फिर कोशिश करें।",
    ),
    "ja": Language(
        "japonés", "わかりません。", "出典", "出典なし", "質問を入力してください。",
        "質問が{limit}文字を超えています。",
        "質問に回答できませんでした。しばらくしてからもう一度お試しください。",
    ),
    "ko": Language(
        "coreano", "모르겠습니다.", "출처", "출처 없음", "질문을 입력하세요.",
        "질문이 {limit}자를 초과합니다.",
        "질문에 답하지 못했습니다. 잠시 후 다시 시도하세요.",
    ),
    "lt": Language(
        "lituano", "Nežinau.", "Šaltiniai", "Šaltinių nėra", "Parašyk klausimą.",
        "Klausimas ilgesnis nei {limit} simbolių.",
        "Nepavyko atsakyti į tavo klausimą. Pabandyk dar kartą po kelių akimirkų.",
    ),
    "nb": Language(
        "noruego", "Jeg vet ikke.", "Kilder", "Ingen kilder", "Skriv et spørsmål.",
        "Spørsmålet er lengre enn {limit} tegn.",
        "Jeg kunne ikke svare på spørsmålet ditt. Prøv igjen om litt.",
    ),
    "nl": Language(
        "neerlandés", "Ik weet het niet.", "Bronnen", "Geen bronnen", "Typ een vraag.",
        "De vraag is langer dan {limit} tekens.",
        "Ik kon je vraag niet beantwoorden. Probeer het zo meteen opnieuw.",
    ),
    "pl": Language(
        "polaco", "Nie wiem.", "Źródła", "Brak źródeł", "Wpisz pytanie.",
        "Pytanie ma więcej niż {limit} znaków.",
        "Nie udało się odpowiedzieć na pytanie. Spróbuj ponownie za chwilę.",
    ),
    "pt-BR": Language(
        "portugués de Brasil", "Não sei.", "Fontes", "Sem fontes", "Escreva uma pergunta.",
        "A pergunta ultrapassa {limit} caracteres.",
        "Não consegui responder à sua pergunta. Tente novamente em instantes.",
    ),
    "pt": Language(
        "portugués de Portugal", "Não sei.", "Fontes", "Sem fontes", "Escreve uma pergunta.",
        "A pergunta ultrapassa os {limit} caracteres.",
        "Não consegui responder à tua pergunta. Tenta novamente dentro de momentos.",
    ),
    "ro": Language(
        "rumano", "Nu știu.", "Surse", "Fără surse", "Scrie o întrebare.",
        "Întrebarea depășește {limit} de caractere.",
        "Nu am putut răspunde la întrebare. Încearcă din nou în câteva momente.",
    ),
    "ru": Language(
        "ruso", "Я не знаю.", "Источники", "Нет источников", "Введите вопрос.",
        "Вопрос длиннее {limit} символов.",
        "Не удалось ответить на ваш вопрос. Повторите попытку чуть позже.",
    ),
    "sv": Language(
        "sueco", "Jag vet inte.", "Källor", "Inga källor", "Skriv en fråga.",
        "Frågan är längre än {limit} tecken.",
        "Jag kunde inte svara på din fråga. Försök igen om en stund.",
    ),
    "ta": Language(
        "tamil", "எனக்குத் தெரியாது.", "ஆதாரங்கள்", "ஆதாரங்கள் இல்லை", "ஒரு கேள்வியை எழுதுங்கள்.",
        "கேள்வி {limit} எழுத்துகளை விட நீளமாக உள்ளது.",
        "உங்கள் கேள்விக்கு பதிலளிக்க முடியவில்லை. சிறிது நேரம் கழித்து மீண்டும் முயலுங்கள்.",
    ),
    "th": Language(
        "tailandés", "ไม่ทราบ", "แหล่งที่มา", "ไม่มีแหล่งที่มา", "พิมพ์คำถาม",
        "คำถามยาวเกิน {limit} อักขระ", "ไม่สามารถตอบคำถามได้ โปรดลองอีกครั้งในอีกสักครู่",
    ),
    "tr": Language(
        "turco", "Bilmiyorum.", "Kaynaklar", "Kaynak yok", "Bir soru yazın.",
        "Soru {limit} karakterden uzun.",
        "Sorunuz yanıtlanamadı. Lütfen birazdan tekrar deneyin.",
    ),
    "uk": Language(
        "ucraniano", "Я не знаю.", "Джерела", "Немає джерел", "Введіть запитання.",
        "Запитання довше за {limit} символів.",
        "Не вдалося відповісти на ваше запитання. Спробуйте ще раз трохи згодом.",
    ),
    "ur": Language(
        "urdu", "مجھے نہیں معلوم۔", "ذرائع", "کوئی ذریعہ نہیں", "کوئی سوال لکھیں۔",
        "سوال {limit} حروف سے لمبا ہے۔",
        "آپ کے سوال کا جواب نہیں دیا جا سکا۔ تھوڑی دیر بعد دوبارہ کوشش کریں۔",
    ),
    "uz": Language(
        "uzbeko", "Bilmayman.", "Manbalar", "Manbalar yo'q", "Savol yozing.",
        "Savol {limit} belgidan uzun.",
        "Savolingizga javob berib bo'lmadi. Birozdan so'ng qayta urinib ko'ring.",
    ),
    "zh-CN": Language(
        "chino simplificado", "我不知道。", "来源", "无来源", "请输入问题。",
        "问题超过了 {limit} 个字符。", "无法回答你的问题。请稍后再试。",
    ),
    "zh-TW": Language(
        "chino tradicional", "我不知道。", "來源", "沒有來源", "請輸入問題。",
        "問題超過 {limit} 個字元。", "無法回答你的問題。請稍後再試。",
    ),
}  # fmt: skip


def messages_for(code: str | None) -> Language:
    """Los mensajes del idioma; sin idioma elegido, los de siempre."""
    return LANGUAGES.get(code, SPANISH)


def chosen_language(request: gr.Request | None) -> str | None:
    """El código elegido en la web, o None. La cabecera la escribe el cliente: solo vale
    un código conocido, así nada suyo llega al prompt."""
    code = request.headers.get(HEADER) if request is not None else None
    return code if code in LANGUAGES else None


_HEAD_TEMPLATE = """<style>#%(marker)s, #%(trigger)s { display: none !important; }</style>
<script>
(() => {
  const codes = %(codes)s;
  let initial = null;
  let chosen = null;
  new MutationObserver(() => {
    const code = document.getElementById("%(marker)s")?.textContent.trim();
    if (!codes.includes(code)) return;
    initial ??= code;
    if (code === chosen || (!chosen && code === initial)) return;
    chosen = code;
    document.getElementById("%(trigger)s")?.click();
  }).observe(document, { subtree: true, childList: true, characterData: true });

  const originalFetch = window.fetch;
  window.fetch = function (input, init) {
    const url = new URL(input instanceof Request ? input.url : input, location.href);
    if (!chosen || url.origin !== location.origin) return originalFetch.apply(this, arguments);
    const headers = new Headers(init?.headers ?? (input instanceof Request ? input.headers : {}));
    headers.set("%(header)s", chosen);
    return originalFetch.call(this, input, { ...init, headers });
  };
})();
</script>"""

HEAD = _HEAD_TEMPLATE % {
    "marker": MARKER_ID,
    "trigger": TRIGGER_ID,
    "codes": json.dumps(list(LANGUAGES)),
    "header": HEADER,
}


def launch_options() -> dict:
    """Lo que `launch()` necesita para que el idioma elegido llegue al servidor."""
    translations = {code: {_MARKER_KEY: code} for code in LANGUAGES}
    return {"head": HEAD, "i18n": gr.I18n(**translations)}


def add_marker() -> None:
    """Añade el texto oculto. Llamar dentro del `with` de la interfaz."""
    gr.Markdown(gr.I18n()(_MARKER_KEY), elem_id=MARKER_ID)


def add_translation_trigger(translate: Callable, outputs: list) -> None:
    """`translate` se llama al elegir idioma. Llamar dentro del `with` de la interfaz."""
    gr.Button(elem_id=TRIGGER_ID).click(
        translate, outputs=outputs, queue=False, api_visibility="private"
    )
