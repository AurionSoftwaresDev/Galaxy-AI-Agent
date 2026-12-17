import re

from source.config.databasePaths import DATABASES_ROOT_PATH

PERSONAL_MEMORY_PATH = DATABASES_ROOT_PATH / "personal_memory.db"
PERSONAL_MEMORY_MAX_CONTENT_LENGTH = 4_000
PERSONAL_MEMORY_MAX_TAGS = 12
PERSONAL_MEMORY_BUSY_TIMEOUT_MS = 10_000
PERSONAL_MEMORY_SECRET_PATTERNS = (
    re.compile(
        pattern = r"(?i)\b(api[_ -]?key|access[_ -]?token|password|passwd|secret)\s*[:=]\s*\S+",
    
    ),
    re.compile(
        pattern = r"\b[A-Za-z0-9_-]{32,}\b",
    ),
)
