PHISH_SCENARIOS = [
    {
        "id": "p1",
        "sender": "support@kzbank-security.com",
        "subject": "Шот қауіпсіздігі: растау қажет",
        "body": "Сәлем! Қауіпсіздік мақсатында аккаунтыңызды 30 минут ішінде растаңыз. Әйтпесе уақытша бұғатталады.",
        "link_text": "Растау",
        "link_url": "http://kzbank-security.com/verify",
        "is_phish": True,
        "explanation": "Қысым жасау (30 минут), күмәнді домен, HTTPS жоқ — фишинг белгілері.",
        "tip": "Банк хаттарына сенбей тұрып, ресми сайт/қосымша арқылы тексер."
    },
    {
        "id": "p2",
        "sender": "no-reply@google.com",
        "subject": "Кіру әрекеті анықталды",
        "body": "Жаңа құрылғыдан кіру әрекеті болды. Егер бұл сіз болмасаңыз, аккаунт қауіпсіздігін тексеріңіз.",
        "link_text": "Қауіпсіздік параметрлері",
        "link_url": "https://myaccount.google.com/security",
        "is_phish": False,
        "explanation": "Ресми домен, HTTPS, нақты қауіпсіздік беті — қауіпсізге жақын.",
        "tip": "Сілтемені баспай-ақ браузерде myaccount.google.com деп өзің теріп кірген дұрыс."
    },
    {
        "id": "p3",
        "sender": "hr@company-careers.site",
        "subject": "Жұмысқа шақыру (PDF)",
        "body": "Сізді сұхбатқа шақырамыз. Тіркелу үшін файлды ашып, форманы толтырыңыз.",
        "link_text": "PDF жүктеу",
        "link_url": "http://company-careers.site/invite.pdf",
        "is_phish": True,
        "explanation": "Бейтаныс домен, HTTP, файл жүктетуге итермелеу — тәуекелі жоғары.",
        "tip": "Бейтаныс файлдарды ашпа. Компанияның ресми доменін тексер."
    },
    {
        "id": "p4",
        "sender": "billing@netflix.com",
        "subject": "Төлем сәтсіз болды",
        "body": "Төлеміңіз өтпеді. Жазылуды жалғастыру үшін төлем ақпаратын жаңартыңыз.",
        "link_text": "Төлемді жаңарту",
        "link_url": "https://www.netflix.com/youraccount",
        "is_phish": False,
        "explanation": "Ресми сайт, HTTPS. Дегенмен әрқашан доменді тексер.",
        "tip": "Төлем мәселесінде ең дұрыс жол — қосымшаның ішінен тексеру."
    },
]
