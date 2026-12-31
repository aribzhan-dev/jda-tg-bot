"""Static navigation. Kept under the previous module name for compatibility."""
DEFAULT = (
    '/start — начать заново, удалив черновик\n/resume — продолжить анкету\n/last — последний результат\n/cancel — удалить черновик\n/delete — удалить профиль и все анкеты из базы бота',
    '/start — аяқталмаған сауалнаманы өшіріп, жаңасын бастау\n/resume — сауалнаманы жалғастыру\n/last — соңғы нәтиже\n/cancel — аяқталмаған сауалнаманы өшіру\n/delete — бот базасынан профиль мен барлық сауалнамаларды жою'
)


def help_text(lang):
    return DEFAULT[lang] if lang in (0,1) else '\n\n'.join(DEFAULT)
