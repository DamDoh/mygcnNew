"""
Feature Flags for GCN
Allows gradual rollout of new features and A/B testing
"""
import os
import logging
from typing import Dict, Any, Optional
from core.cache import cache_manager

logger = logging.getLogger(__name__)

# Default feature flags
DEFAULT_FEATURE_FLAGS = {
    "ai_assistant": True,
    "passkeys": False,  # Not fully implemented yet
    "vr_rooms": True,
    "council_rooms_ai": True,
    "push_notifications": True,
    "real_time_feed": True,
    "gamification": True,
    "compliance_gdpr": True,
    "advanced_search": True,
    "offline_sync": False,  # Not implemented
    "beta_features": False,
}


class FeatureFlags:
    """Feature flag management system"""

    def __init__(self):
        self._flags = DEFAULT_FEATURE_FLAGS.copy()
        self._cache_ttl = 300  # 5 minutes

    async def initialize(self):
        """Load feature flags from database/environment"""
        try:
            # Load from environment variables (FEATURE_FLAG_*)
            for key in DEFAULT_FEATURE_FLAGS.keys():
                env_key = f"FEATURE_FLAG_{key.upper()}"
                env_value = os.environ.get(env_key)
                if env_value is not None:
                    # Parse boolean values
                    if env_value.lower() in ('true', '1', 'yes', 'on'):
                        self._flags[key] = True
                    elif env_value.lower() in ('false', '0', 'no', 'off'):
                        self._flags[key] = False
                    else:
                        # Try to parse as percentage (for gradual rollout)
                        try:
                            self._flags[key] = float(env_value)
                        except ValueError:
                            logger.warning(f"Invalid feature flag value for {key}: {env_value}")

            logger.info(f"Feature flags initialized: {self._flags}")

        except Exception as e:
            logger.error(f"Failed to initialize feature flags: {e}")

    async def is_enabled(self, flag: str, user_id: str = None, default: bool = None) -> bool:
        """
        Check if a feature flag is enabled for a user.
        Supports percentage-based rollouts using user ID as seed.
        """
        if flag not in self._flags:
            return default if default is not None else False

        flag_value = self._flags[flag]

        # Boolean flag
        if isinstance(flag_value, bool):
            return flag_value

        # Percentage rollout (0.0 to 1.0)
        if isinstance(flag_value, (int, float)) and 0 <= flag_value <= 1:
            if not user_id:
                return False  # No user context for percentage rollout

            # Use user ID hash for consistent rollout
            import hashlib
            user_hash = int(hashlib.md5(user_id.encode()).hexdigest()[:8], 16)
            rollout_percentage = user_hash / (2**32 - 1)

            return rollout_percentage <= flag_value

        return False

    async def get_all_flags(self) -> Dict[str, Any]:
        """Get all feature flags"""
        return self._flags.copy()

    async def set_flag(self, flag: str, value: Any):
        """Set a feature flag value (admin only)"""
        self._flags[flag] = value

        # Invalidate cache
        if cache_manager.is_available:
            await cache_manager.delete(f"feature_flags:{flag}")

        logger.info(f"Feature flag {flag} set to {value}")


# Global instance
feature_flags = FeatureFlags()