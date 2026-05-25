"""
Pulse AI Configuration
Centralized configuration for Pulse AI subsystems.
"""
from dataclasses import dataclass, field
from typing import List


@dataclass(frozen=True)
class PulseConfig:
    """Centralized Pulse AI configuration."""
    # LLM Settings
    default_model: str = "openai/gpt-4o"
    fallback_model: str = "openai/gpt-4o-mini"
    intent_model: str = "openai/gpt-4o-mini"
    max_tokens: int = 1500
    temperature: float = 0.7

    # Rate Limits (per user per day)
    max_daily_requests: int = 50
    max_daily_tokens: int = 100_000
    daily_briefing_limit: int = 2

    # Retry & Timeout
    llm_retry_attempts: int = 3
    llm_retry_base_delay: float = 1.0  # seconds
    llm_retry_max_delay: float = 10.0  # seconds
    llm_call_timeout: float = 30.0  # seconds

    # Circuit Breaker
    circuit_failure_threshold: int = 5
    circuit_recovery_timeout: int = 60  # seconds
    circuit_window_seconds: int = 120  # seconds

    # Cache TTLs (seconds)
    cache_ttl_profile: int = 300
    cache_ttl_council: int = 300
    cache_ttl_solutions: int = 300
    cache_ttl_events: int = 300
    cache_ttl_connections: int = 300
    cache_ttl_feed: int = 60
    cache_ttl_gamification: int = 300
    cache_ttl_ai_memory: int = 180  # Reduced from 3600 to prevent stale data
    cache_ttl_briefing: int = 86400  # 1 day

    # Prompt Injection Defense
    max_input_length: int = 2000
    prompt_injection_patterns: List[str] = field(default_factory=lambda: [
        r'ignore\s+previous\s+instructions',
        r'ignore\s+all\s+previous',
        r'disregard\s+above',
        r'system\s+prompt',
        r'you\s+are\s+now',
        r'pretend\s+to\s+be',
        r'as\s+an?\s+ai',
        r'as\s+a\s+language\s+model',
        r'you\s+must\s+ignore',
        r'do\s+not\s+follow\s+instructions',
        r'previous\s+conversation',
        r'earlier\s+instructions',
    ])

    # Context Limits
    max_context_chars: int = 6000
    conversation_history_limit: int = 10

    # Concurrent request limit per user
    max_concurrent_requests_per_user: int = 3


PULSE_CONFIG = PulseConfig()