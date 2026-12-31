import os
import re
from survey import questions
import json
from urllib.request import Request, urlopen


URGENT = (
    "При сильном кровотечении, внезапной непрекращающейся боли в груди, обмороке или тяжёлой одышке немедленно вызывайте скорую. Не ждите результата анкеты.",
    "Қатты қан кетсе, кеуде кенеттен ауырып, ауырсыну басылмаса, есіңізден тансаңыз немесе қатты ентіксеңіз, дереу жедел жәрдем шақырыңыз. Анкета нәтижесін күтпеңіз."
)
def post(url, body, headers=None, timeout=35):
    request = Request(url, data=json.dumps(body).encode(),
                      headers={'Content-Type': 'application/json', **(headers or {})})
    with urlopen(request, timeout=timeout) as response:
        return json.load(response)


def warning(a, lang):
    blood = a.get('21') or []
    if 2 in (a.get('28') or []) or set(blood).intersection((3, 4)):
        return (("При крови в мокроте, желудочно-кишечном кровотечении или боли в груди срочно обратитесь за медицинской помощью.",
                 "Қақырықта қан болса, асқазаннан не ішектен қан кетсе немесе кеудеңіз ауырса, шұғыл медициналық көмекке жүгініңіз.")[lang]
                + ' ' + URGENT[lang])
    return ''


def report(a, lang):
    if (a.get('3') or 0) < 18:
        raise ValueError('Adults only')
    facts = []
    for key, value in a.items():
        if value is None or key == '3' or key.startswith('10'):
            continue
        titles, _, options = questions[key]
        if isinstance(value, list):
            value = [options[lang][i] for i in value]
        facts.append([titles[lang], value])
    if not facts:
        raise ValueError('Empty questionnaire')
    model = os.getenv('GEMINI_MODEL') or 'gemini-3.1-flash-lite'
    if not re.fullmatch(r'[a-zA-Z0-9._-]+', model):
        raise ValueError('Invalid model')
    prompt = ('Write only in ' + ('Kazakh (Cyrillic)' if lang else 'Russian') +
              '. Help this adult organize their own questionnaire for a conversation with a doctor. '
              'Summarize only what they explicitly reported. Refer to concrete answers and distinguish '
              'previous diagnoses from current concerns. Recommend how to prepare for the conversation, '
              'such as which missing dates or details to write down. Draft two relevant open questions '
              'they can ask. If there is little information, say so. No clinical interpretation, '
              'diagnosis, medical advice, tests, treatment, doses, triage, reassurance or risk scoring. '
              'Do not infer symptoms from missing answers. Plain text, no links. Under 1800 characters.')
    body = {'systemInstruction':{'parts':[{'text':prompt}]},
            'contents':[{'role':'user','parts':[{'text':json.dumps(facts,ensure_ascii=False)}]}]}
    data = post(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent',
                body, {'x-goog-api-key':os.environ['GEMINI_API_KEY']}, 30)
    candidate = data['candidates'][0]
    if candidate['finishReason'] != 'STOP':
        raise ValueError('Incomplete reply')
    reply = ''.join(p['text'] for p in candidate['content']['parts']
                    if isinstance(p,dict) and not p.get('thought')).strip()
    if not reply or len(reply) > 3000 or '://' in reply:
        raise ValueError('Invalid reply')
    title = ('Ответ Gemini · Проверьте факты перед приёмом.',
             'Gemini жауабы · Қабылдау алдында деректерді тексеріңіз.')[lang]
    return '\n\n'.join([title,reply,'/last · /start · /delete'])
