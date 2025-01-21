"""Application-wide constants."""

# Auth Constants
TOKEN_TYPE = "bearer"
ACCESS_TOKEN_EXPIRE_DAYS = 7

# Pagination Constants
DEFAULT_PAGE_SIZE = 10
MAX_PAGE_SIZE = 100

# Component Types
COMPONENT_TYPE_LLM = "llm"
COMPONENT_TYPE_PREPROCESSOR = "preprocessor"
COMPONENT_TYPE_POSTPROCESSOR = "postprocessor"
COMPONENT_TYPE_CUSTOM = "custom"

# Component Categories
CATEGORY_AI = "AI"
CATEGORY_TEXT = "Text"
CATEGORY_DATA = "Data"
CATEGORY_UTILITY = "Utility"

# Workflow Constants
MAX_NODES_PER_WORKFLOW = 50
MAX_EDGES_PER_WORKFLOW = 100

# API Rate Limits
RATE_LIMIT_PER_MINUTE = 60
RATE_LIMIT_PER_DAY = 1000

# Cache Constants
CACHE_TTL_SECONDS = 3600  # 1 hour
MAX_CACHE_SIZE = 1000

# File Upload Constants
MAX_FILE_SIZE_MB = 10
ALLOWED_FILE_EXTENSIONS = [".txt", ".json", ".yaml", ".py"]

# Database Collections
COLLECTION_USERS = "users"
COLLECTION_COMPONENTS = "components"
COLLECTION_WORKFLOWS = "workflows"
COLLECTION_EXECUTIONS = "executions" 