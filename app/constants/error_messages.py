"""Error message constants."""

# Authentication Errors
AUTH_INVALID_CREDENTIALS = "Invalid email or password"
AUTH_USER_NOT_FOUND = "User not found"
AUTH_TOKEN_EXPIRED = "Token has expired"
AUTH_INVALID_TOKEN = "Invalid authentication token"
AUTH_TOKEN_REQUIRED = "Authentication token is required"
AUTH_USER_INACTIVE = "User account is inactive"
AUTH_EMAIL_EXISTS = "Email already registered"

# Authorization Errors
AUTH_NOT_AUTHORIZED = "You are not authorized to perform this action"
AUTH_INSUFFICIENT_PERMISSIONS = "Insufficient permissions"

# Component Errors
COMPONENT_NOT_FOUND = "Component not found"
COMPONENT_INVALID_TYPE = "Invalid component type"
COMPONENT_INVALID_CATEGORY = "Invalid component category"
COMPONENT_CODE_ERROR = "Error in component code"
COMPONENT_EXECUTION_ERROR = "Error executing component"
COMPONENT_VALIDATION_ERROR = "Component validation error"
COMPONENT_INPUT_MISSING = "Required input '{}' is missing"
COMPONENT_INPUT_INVALID = "Input '{}' must be of type {}"
COMPONENT_OUTPUT_MISSING = "Required output '{}' is missing"
COMPONENT_OUTPUT_INVALID = "Output '{}' must be of type {}"

# Workflow Errors
WORKFLOW_NOT_FOUND = "Workflow not found"
WORKFLOW_CYCLE_DETECTED = "Workflow contains a cycle"
WORKFLOW_NODE_NOT_FOUND = "Node '{}' not found in workflow"
WORKFLOW_EDGE_INVALID = "Invalid edge connection"
WORKFLOW_EXECUTION_ERROR = "Error executing workflow"
WORKFLOW_TOO_MANY_NODES = "Workflow exceeds maximum number of nodes"
WORKFLOW_TOO_MANY_EDGES = "Workflow exceeds maximum number of edges"

# Database Errors
DB_CONNECTION_ERROR = "Database connection error"
DB_QUERY_ERROR = "Database query error"
DB_WRITE_ERROR = "Database write error"
DB_DELETE_ERROR = "Database delete error"

# Rate Limiting Errors
RATE_LIMIT_EXCEEDED = "Rate limit exceeded. Please try again later"

# Validation Errors
VALIDATION_ERROR = "Validation error"
INVALID_INPUT_FORMAT = "Invalid input format"
INVALID_REQUEST_BODY = "Invalid request body"

# File Upload Errors
FILE_TOO_LARGE = "File size exceeds maximum limit"
FILE_TYPE_NOT_ALLOWED = "File type not allowed"
FILE_UPLOAD_ERROR = "Error uploading file"

# General Errors
INTERNAL_SERVER_ERROR = "Internal server error"
BAD_REQUEST = "Bad request"
NOT_FOUND = "Resource not found"
METHOD_NOT_ALLOWED = "Method not allowed" 