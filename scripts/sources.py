"""情报站的配置。想换新闻源、改口味，只改这个文件就够了。"""

# ---------------------------------------------------------------- 分类
# max_age_days     只看最近几天的内容
# half_life_hours  新鲜度减半所需的小时数，越小越偏爱刚发布的
# keywords         感兴趣的词，命中会加分（英文按整个单词匹配，不分大小写）
CATEGORIES = [
    {
        "id": "ai",
        "name": "AI 与开发",
        "max_age_days": 3,
        "half_life_hours": 20,
        "keywords": [
            "AI", "Claude", "Anthropic", "OpenAI", "GPT", "Gemini", "LLM", "LLMs", "agent", "agents",
            "GitHub", "GitHub Actions", "Docker", "Kubernetes", "Linux", "DevOps", "AWS",
            "Python", "Kotlin", "Android", "SQL", "SQLite", "Postgres", "open source",
            "vulnerability", "malware", "ransomware", "breach", "breaches", "hacker", "hackers",
            "zero-day", "exploit", "model", "models", "open-source", "software", "programming", "developer",
            "developers", "code", "coding", "compiler", "database", "browser", "kernel", "API", "server",
            "JavaScript", "TypeScript", "Rust", "Java", "C++", "Windows", "Google", "Microsoft",
            "大模型", "智能体", "开源", "编程", "开发者", "漏洞", "数据库",
        ],
    },
    {
        "id": "indie",
        "name": "独立游戏 & Godot",
        "max_age_days": 14,
        "half_life_hours": 72,
        "keywords": [
            "Godot", "GDScript", "indie", "indies", "pixel", "pixel art", "2D", "side-scroller",
            "side-scrolling", "platformer", "metroidvania", "roguelike", "roguelite",
            "Steam", "Steam Deck", "itch.io", "game jam", "demo", "gamedev", "game engine",
            "Unity", "GameMaker", "Aseprite", "typing",
            "独立游戏", "像素", "横版", "银河城", "肉鸽", "游戏引擎", "制作人", "独立开发",
        ],
    },
    {
        "id": "hardware",
        "name": "硬件数码",
        "max_age_days": 3,
        "half_life_hours": 20,
        "keywords": [
            "RTX", "GeForce", "Radeon", "Ryzen", "Nvidia", "AMD", "Intel", "GPU", "CPU", "SSD",
            "NVMe", "DDR5", "laptop", "laptops", "monitor", "keyboard", "mouse", "earbuds",
            "headphones", "smartphone", "smartphones", "phone", "tablet", "iPhone", "Samsung",
            "Redmi", "Xiaomi", "ASUS", "MSI", "Razer", "Steam Deck", "handheld",
            "显卡", "处理器", "固态", "内存", "笔记本", "显示器", "键盘", "鼠标", "耳机",
            "红米", "小米", "华硕", "微星", "雷蛇", "掌机", "手机", "平板", "迷你主机", "芯片",
            "英特尔", "英伟达", "三星",
        ],
    },
    {
        "id": "fun",
        "name": "有趣冷知识",
        "max_age_days": 10,
        "half_life_hours": 60,
        "keywords": [
            "strange", "bizarre", "weird", "mystery", "mysterious", "ancient", "secret",
            "surprising", "surprisingly", "discover", "discovered", "animal", "animals", "bees",
            "frog", "worm", "volcano", "volcanic", "space", "Mars", "brain", "ocean", "fossil",
            "legend", "legends", "history",
            "為什麼", "科學家", "研究發現", "動物", "大腦", "太空", "古代", "化石", "宇宙",
        ],
    },
]

# ---------------------------------------------------------------- 新闻源
# urls    可以写多个地址，前一个失败会自动试下一个
# lang    zh-CN 不用翻译；en 和 zh-TW 会自动翻成简体中文
# weight  权重，越大越容易入选（默认 1）
# limit   一天最多入选几条（默认 3）
# strict  内容比较杂的源设成 True，必须命中该分类的关键词才收
SOURCES = [
    # ---- AI 与开发
    {"name": "Hacker News", "category": "ai", "lang": "en", "weight": 1.2, "limit": 4, "strict": True,
     "urls": ["https://hnrss.org/frontpage?points=100&count=30", "https://news.ycombinator.com/rss"]},
    {"name": "Simon Willison", "category": "ai", "lang": "en", "limit": 2,
     "urls": ["https://simonwillison.net/atom/everything/"]},
    {"name": "GitHub Changelog", "category": "ai", "lang": "en", "weight": 0.9, "limit": 2,
     "urls": ["https://github.blog/changelog/feed/"]},
    {"name": "OpenAI", "category": "ai", "lang": "en", "weight": 0.8, "limit": 1,
     "urls": ["https://openai.com/news/rss.xml"]},
    {"name": "The Hacker News", "category": "ai", "lang": "en", "weight": 0.9, "limit": 2,
     "urls": ["https://feeds.feedburner.com/TheHackersNews"]},
    {"name": "开源中国", "category": "ai", "lang": "zh-CN", "limit": 2,
     "urls": ["https://www.oschina.net/news/rss"]},
    {"name": "Solidot", "category": "ai", "lang": "zh-CN", "limit": 2, "strict": True,
     "urls": ["https://www.solidot.org/index.rss"]},
    {"name": "阮一峰", "category": "ai", "lang": "zh-CN", "limit": 1,
     "urls": ["https://feeds.feedburner.com/ruanyifeng", "https://www.ruanyifeng.com/blog/atom.xml"]},

    # ---- 独立游戏 & Godot
    {"name": "Godot 官方", "category": "indie", "lang": "en", "weight": 1.4,
     "urls": ["https://godotengine.org/rss.xml", "https://github.com/godotengine/godot/releases.atom"]},
    {"name": "GameFromScratch", "category": "indie", "lang": "en", "weight": 1.2,
     "urls": ["https://gamefromscratch.com/feed/"]},
    {"name": "Game Developer", "category": "indie", "lang": "en", "weight": 0.9, "limit": 2,
     "urls": ["https://www.gamedeveloper.com/rss.xml"]},
    {"name": "Alpha Beta Gamer", "category": "indie", "lang": "en", "limit": 2,
     "urls": ["https://www.alphabetagamer.com/feed/"]},
    {"name": "Rock Paper Shotgun", "category": "indie", "lang": "en", "weight": 0.9, "limit": 2, "strict": True,
     "urls": ["https://www.rockpapershotgun.com/feed"]},
    {"name": "GamingOnLinux", "category": "indie", "lang": "en", "weight": 0.8, "limit": 1, "strict": True,
     "urls": ["https://www.gamingonlinux.com/article_rss.php"]},
    {"name": "游研社", "category": "indie", "lang": "zh-CN", "limit": 2,
     "urls": ["https://www.yystv.cn/rss/feed"]},
    {"name": "机核", "category": "indie", "lang": "zh-CN", "weight": 0.9, "limit": 2, "strict": True,
     "urls": ["https://www.gcores.com/rss"]},

    # ---- 硬件数码
    {"name": "IT之家", "category": "hardware", "lang": "zh-CN", "strict": True,
     "urls": ["https://www.ithome.com/rss/"]},
    {"name": "超能网", "category": "hardware", "lang": "zh-CN", "limit": 2, "strict": True,
     "urls": ["https://www.expreview.com/rss.php"]},
    {"name": "爱范儿", "category": "hardware", "lang": "zh-CN", "weight": 0.9, "limit": 1, "strict": True,
     "urls": ["https://www.ifanr.com/feed"]},
    {"name": "少数派", "category": "hardware", "lang": "zh-CN", "weight": 0.8, "limit": 1,
     "urls": ["https://sspai.com/feed"]},
    {"name": "Tom's Hardware", "category": "hardware", "lang": "en", "limit": 2, "strict": True,
     "urls": ["https://www.tomshardware.com/feeds/all"]},
    {"name": "Ars Technica", "category": "hardware", "lang": "en", "weight": 0.9, "limit": 1,
     "urls": ["https://arstechnica.com/gadgets/feed/"]},
    {"name": "SoyaCincau", "category": "hardware", "lang": "en", "weight": 1.1, "limit": 2, "strict": True,
     "urls": ["https://soyacincau.com/feed/"]},
    {"name": "Lowyat.NET", "category": "hardware", "lang": "en", "weight": 1.1, "limit": 2, "strict": True,
     "urls": ["https://www.lowyat.net/feed/"]},

    # ---- 有趣冷知识
    {"name": "ScienceDaily", "category": "fun", "lang": "en", "weight": 1.2,
     "urls": ["https://www.sciencedaily.com/rss/strange_offbeat.xml"]},
    {"name": "Atlas Obscura", "category": "fun", "lang": "en", "limit": 2,
     "urls": ["https://www.atlasobscura.com/feeds/latest"]},
    {"name": "Mental Floss", "category": "fun", "lang": "en", "limit": 2,
     "urls": ["https://www.mentalfloss.com/feed"]},
    {"name": "Smithsonian", "category": "fun", "lang": "en", "limit": 2,
     "urls": ["https://www.smithsonianmag.com/rss/smart-news/"]},
    {"name": "Futility Closet", "category": "fun", "lang": "en", "weight": 0.8, "limit": 1,
     "urls": ["https://www.futilitycloset.com/feed/"]},
    {"name": "泛科学", "category": "fun", "lang": "zh-TW", "limit": 2,
     "urls": ["https://pansci.asia/feed"]},
]

# ---------------------------------------------------------------- 扣分词
# 标题里出现这些词会大幅扣分（促销、软文、解谜答案）
BORING_WORDS = [
    "deals", "discount", "coupon", "on sale", "sponsored", "promo code", "gift guide",
    "Best Buy", "Black Friday", "Prime Day", "cheapest", "Wordle", "hints and answers", "holidays from",
    "公测", "预约开启", "优惠", "到手价", "促销", "领券", "圆满收官",
]

# ---------------------------------------------------------------- 翻译时保留英文的名字
# 不保护的话，免费机器翻译真的会把 Claude Opus 翻成“克劳德作品”，把 Anthropic 翻成“人类”。
# 看到哪个名字被翻坏了，把它加进来就好（区分大小写）。
PROTECTED_TERMS = [
    # AI
    "Claude Code", "Claude", "Opus", "Sonnet", "Haiku", "Anthropic", "OpenAI", "ChatGPT", "GPT",
    "Codex", "Gemini", "Copilot", "Cursor", "Llama", "Meta", "Muse", "Mistral", "Hugging Face",
    "Perplexity", "DeepSeek", "Qwen", "Grok",
    # 开发
    "Hacker News", "Show HN", "Ask HN", "GitHub Actions", "GitHub", "GitLab", "Docker",
    "Kubernetes", "Rust", "Python", "Kotlin", "Swift", "Flutter", "Node.js", "Redis", "Postgres",
    "SQLite", "Cloudflare", "Ubuntu", "Debian", "Fedora", "Arch Linux", "Linux", "Windows",
    "macOS", "Android", "Chrome", "Firefox", "Electron",
    # 游戏
    "Godot Wild Jam", "Game Jam", "game jam", "jam", "Godot", "GDScript", "Unity", "Unreal Engine", "GameMaker", "Phaser",
    "Blender", "Aseprite", "Steam Next Fest", "Next Fest", "Steam Deck", "Steam Machine",
    "SteamOS", "Steam", "Proton", "Valve", "Epic Games", "itch.io", "Nintendo Switch", "Switch 2",
    "PlayStation", "Xbox", "Game Pass",
    # 硬件
    "Nvidia", "NVIDIA", "GeForce", "Radeon", "Ryzen", "Threadripper", "Intel Arc", "Intel",
    "Core Ultra", "Snapdragon", "Dimensity", "Apple Silicon", "MacBook", "Google Pixel",
    "Samsung Galaxy", "Xiaomi", "Redmi", "HyperOS", "Razer", "Lexar", "Noctua",
]
