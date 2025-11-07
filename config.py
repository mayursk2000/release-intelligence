import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # AWS Configuration
    AWS_REGION = os.getenv('AWS_DEFAULT_REGION', 'us-east-1')
    AWS_ACCESS_KEY = os.getenv('AWS_ACCESS_KEY_ID')
    AWS_SECRET_KEY = os.getenv('AWS_SECRET_ACCESS_KEY')
    
    # GitHub Configuration
    GITHUB_TOKEN = os.getenv('GITHUB_TOKEN', None)
    DEFAULT_DAYS_BACK = int(os.getenv('DEFAULT_DAYS_BACK', 7))
    MAX_COMMITS = int(os.getenv('MAX_COMMITS', 100))
    MAX_PRS = int(os.getenv('MAX_PRS', 50))
    
    # Bedrock Models
    MODELS = {
        'opus': 'anthropic.claude-3-opus-20240229-v1:0',
        'sonnet': 'anthropic.claude-3-sonnet-20240229-v1:0',
        'haiku': 'anthropic.claude-3-haiku-20240307-v1:0'
    }
    
    # Patterns for detection
    BREAKING_PATTERNS = [
        r'BREAKING[\s:-]',
        r'removes?\s+(?:support|deprecated)',
        r'(\w+)\s+renamed\s+to\s+(\w+)',
        r'parameter\s+\w+\s+is\s+now\s+required',
        r'deleted\s+(?:method|function|class)',
        r'no longer supported',
        r'incompatible change',
    ]
    
    SECURITY_PATTERNS = [
        r'CVE-\d{4}-\d+',
        r'security\s+(?:fix|patch|update)',
        r'vulnerability',
        r'(?:SQL|XSS|CSRF|XXE)\s+injection',
        r'authentication\s+bypass',
        r'privilege escalation',
        r'remote code execution',
    ]
    
    PERFORMANCE_PATTERNS = [
        r'(?:performance|perf|optimization|optimize)',
        r'(?:faster|slower|speed|latency)',
        r'memory\s+(?:leak|usage|optimization)',
        r'cache|caching',
        r'reduce[sd]?\s+(?:time|memory)',
        r'\d+%\s+(?:faster|improvement)',
    ]


class SecurityConfig:
    # Token validation
    MIN_TOKEN_LENGTH = 40
    TOKEN_PREFIX = 'ghp_'
    
    # Session management
    SESSION_TIMEOUT_MINUTES = 60
    
    # Rate limiting per user
    MAX_ANALYSES_PER_HOUR = 100
    
    @staticmethod
    def validate_token_format(token: str) -> bool:
        """Basic token format validation"""
        if not token:
            return False
        if len(token) < SecurityConfig.MIN_TOKEN_LENGTH:
            return False
        if not token.startswith(SecurityConfig.TOKEN_PREFIX):
            return False
        return True