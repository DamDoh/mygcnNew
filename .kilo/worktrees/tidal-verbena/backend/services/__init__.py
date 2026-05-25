"""
Services package for GCN Solutions Module
Version: 1.0.0
Date: 2026-04-15

Enterprise-grade service layer providing:
- SolutionService: CRUD and business logic
- VotingService: Idempotent voting with race condition protection
- TrendingService: Pre-computed trending with Redis caching

Usage:
    from services.solution_service import solution_service
    from services.voting_service import voting_service
    from services.trending_service import trending_service
"""

from .solution_service import SolutionService, solution_service
from .voting_service import VotingService, voting_service
from .trending_service import TrendingService, trending_service

__all__ = [
    'SolutionService',
    'solution_service',
    'VotingService',
    'voting_service',
    'TrendingService',
    'trending_service'
]