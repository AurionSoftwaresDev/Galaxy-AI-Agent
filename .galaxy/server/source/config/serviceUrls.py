"""Central endpoints used by backend integrations and browser navigation."""

GOOGLE_SEARCH_ENDPOINT : str = "https://www.google.com/search"
GOOGLE_SEARCH_PREFIX : str = f"{GOOGLE_SEARCH_ENDPOINT}?q="
GOOGLE_HOME_URL : str = "https://www.google.com"

YOUTUBE_HOME_URL : str = "https://www.youtube.com"

GITHUB_HOME_URL : str = "https://github.com"

WIKIPEDIA_HOME_URL : str = "https://www.wikipedia.org"

GOOGLE_OAUTH_TOKEN_URL : str = "https://oauth2.googleapis.com/token"
GOOGLE_OAUTH_AUTHORIZATION_URL : str = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_CALENDAR_API_BASE_URL : str = "https://www.googleapis.com/calendar/v3"
GOOGLE_TASKS_API_BASE_URL : str = "https://tasks.googleapis.com/tasks/v1"

GEMINI_MODELS_API_URL : str = "https://generativelanguage.googleapis.com/v1beta/models"

OPENAI_MODELS_API_URL : str = "https://api.openai.com/v1/models"

MISTRAL_MODELS_API_URL : str = "https://api.mistral.ai/v1/models"

GROQ_MODELS_API_URL : str = "https://api.groq.com/openai/v1/models"

DEEPSEEK_MODELS_API_URL : str = "https://api.deepseek.com/models"

DUCKDUCKGO_HTML_SEARCH_URL : str = "https://html.duckduckgo.com/html/"

LOCAL_SERVER_URL_TEMPLATE : str = "http://localhost:{port}"
