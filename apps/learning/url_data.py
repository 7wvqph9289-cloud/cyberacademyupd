URL_SCENARIOS = [
    {
        "url": "https://accounts.google.com/signin/v2/identifier",
        "is_safe": True,
        "explanation": "Ресми домен: google.com. HTTPS бар.",
        "tip": "Доменнің соңғы бөлігін тексер: google.com",
    },
    {
        "url": "https://g00gle.com-security-login.example.com",
        "is_safe": False,
        "explanation": "Нақты домен — example.com. Алдыңғы 'g00gle.com' жай ғана subdomain болып тұр.",
        "tip": "Шынайы домен әрқашан ең соңғы 2 бөлік: example.com",
    },
    {
        "url": "http://bank-kz.com/login",
        "is_safe": False,
        "explanation": "HTTP (қорғалмаған). Құпия деректер енгізуге болмайды.",
        "tip": "Логин/төлем беттері үшін міндетті түрде HTTPS керек.",
    },
    {
        "url": "https://paypaI.com/signin",
        "is_safe": False,
        "explanation": "paypaI — соңғы әріп 'I' (ай) болып тұр, 'l' (эл) емес. Бұл алдау тәсілі.",
        "tip": "Ұқсас әріптермен алдайды: l/I, o/0, rn/m т.б.",
    },
    {
        "url": "https://example.com/reset?email=user@example.com",
        "is_safe": True,
        "explanation": "Домен таза, параметрлер бар — бірақ бәрібір қайдан келгенін тексеру керек.",
        "tip": "Сілтеме қайдан келді? Хаттың жіберушісі сенімді ме?",
    },
    {
        "url": "https://secure-login.kz@evil.com/auth",
        "is_safe": False,
        "explanation": "@ белгісі бар URL-дар күмәнді. Нақты домен — evil.com.",
        "tip": "@ бар URL — 99% қауіпті трюк.",
    },
    {
        "url": "https://bit.ly/3xYzAbC",
        "is_safe": False,
        "explanation": "Қысқартылған сілтеме. Нақты домен көрінбейді — қауіпті болуы мүмкін.",
        "tip": "Short-link болса — ашпай тұрып алдын ала тексерген дұрыс.",
    },
    {
        "url": "https://kaspi.kz/",
        "is_safe": True,
        "explanation": "Ресми домен, HTTPS бар.",
        "tip": "Ресми сайттарға bookmark арқылы кірген дұрыс.",
    },
]
