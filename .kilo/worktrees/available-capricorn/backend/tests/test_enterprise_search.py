"""
Comprehensive Test Suite for Enterprise Search System
Tests fuzzy matching, faceted navigation, personalization, RBAC, and audit logging
"""
import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

# Import search modules
from services.search_fuzzy import FuzzyMatcher, SynonymExpander
from services.search_facets import facet_manager
from services.search_rbac import search_rbac
from services.search_audit import search_auditor
from services.search_personalization import personalization_engine


# ============== FUZZY MATCHING TESTS ==============

class TestFuzzyMatching:
    """Test n-gram, phonetic, and synonym features"""
    
    def test_generate_ngrams_basic(self):
        result = FuzzyMatcher.generate_ngrams("test")
        assert isinstance(result, list)
        assert len(result) > 0
    
    def test_generate_ngrams_with_spaces(self):
        result = FuzzyMatcher.generate_ngrams("hello world")
        assert isinstance(result, list)
    
    def test_generate_ngrams_empty(self):
        assert FuzzyMatcher.generate_ngrams("") == []
        assert FuzzyMatcher.generate_ngrams(None) == []
    
    def test_generate_phonetic(self):
        codes = FuzzyMatcher.generate_phonetic("Smith")
        assert isinstance(codes, list)
        assert len(codes) > 0
        assert len(codes[0]) == 4
    
    def test_levenshtein_distance(self):
        assert FuzzyMatcher.levenshtein_distance("test", "test") == 0
        assert FuzzyMatcher.levenshtein_distance("test", "tent") == 1
        assert FuzzyMatcher.levenshtein_distance("test", "best") == 1
        assert FuzzyMatcher.levenshtein_distance("test", "worst") == 3
    
    def test_is_fuzzy_match(self):
        assert FuzzyMatcher.is_fuzzy_match("test", "test", max_distance=0)
        assert FuzzyMatcher.is_fuzzy_match("test", "tent", max_distance=1)
        assert not FuzzyMatcher.is_fuzzy_match("test", "worst", max_distance=1)
        assert FuzzyMatcher.is_fuzzy_match("test", "best", max_distance=1)
    
    def test_synonym_expansion(self):
        expanded = SynonymExpander.expand("create")
        assert "create" in expanded or "build" in expanded or "make" in expanded
    
    def test_synonym_dictionary_coverage(self):
        common_terms = ['create', 'help', 'learn', 'connect', 'find']
        for term in common_terms:
            expanded = SynonymExpander.expand(term)
            assert term in expanded or term.lower() in expanded


# ============== FACETED NAVIGATION TESTS ==============

class TestFacetedNavigation:
    """Test facet management and filtering"""
    
    def test_get_facets_for_entity_users(self):
        facets = facet_manager.get_facets_for_entity('users')
        assert isinstance(facets, list)
        facet_fields = [f['field'] for f in facets]
        assert 'sector' in facet_fields
        assert 'country' in facet_fields
    
    def test_get_facets_for_entity_solutions(self):
        facets = facet_manager.get_facets_for_entity('solutions')
        facet_fields = [f['field'] for f in facets]
        assert 'sector' in facet_fields
        assert 'status' in facet_fields
    
    def test_get_facets_invalid_entity(self):
        facets = facet_manager.get_facets_for_entity('unknown_entity')
        assert facets == []
    
    def test_get_all_facets(self):
        all_facets = facet_manager.get_all_facets()
        assert isinstance(all_facets, dict)
        assert 'users' in all_facets
        assert 'solutions' in all_facets
    
    def test_build_filter_string_simple(self):
        filters = {'sector': 'E', 'status': 'published'}
        filter_str = facet_manager.build_filter_string(filters)
        assert 'sector:E' in filter_str
        assert 'status:published' in filter_str
    
    def test_build_filter_string_with_lists(self):
        filters = {'sector': ['E', 'A'], 'status': 'published'}
        filter_str = facet_manager.build_filter_string(filters)
        assert '(sector:E OR sector:A)' in filter_str
    
    def test_build_filter_string_empty(self):
        assert facet_manager.build_filter_string({}) is None
    
    def test_parse_filter_string(self):
        filter_str = "sector:E && country:US && status:published"
        parsed = facet_manager.parse_filter_string(filter_str)
        assert parsed['sector'] == 'E'
        assert parsed['country'] == 'US'


# ============== RBAC TESTS ==============

class TestRBAC:
    """Test role-based access control filtering"""
    
    @pytest.mark.asyncio
    async def test_apply_visibility_filters_anonymous(self):
        with patch('services.search_rbac.db') as mock_db:
            result = await search_rbac.apply_visibility_filters(
                user_id=None,
                entity_type='solutions',
                base_filter={}
            )
            assert result.get('visibility') == 'public'
    
    @pytest.mark.asyncio
    async def test_apply_visibility_filters_admin(self):
        with patch('services.search_rbac.db') as mock_db:
            mock_db.admin_accounts.find_one = AsyncMock(return_value={'user_id': 'admin123'})
            result = await search_rbac.apply_visibility_filters(
                user_id='admin123',
                entity_type='solutions',
                base_filter={}
            )
            assert 'visibility' not in result or result.get('visibility') != 'public'
    
    @pytest.mark.asyncio
    async def test_apply_visibility_filters_regular_user(self):
        with patch('services.search_rbac.db') as mock_db:
            mock_db.admin_accounts.find_one = AsyncMock(return_value=None)
            mock_db.users.find_one = AsyncMock(return_value={'membership_tier': 'silver'})
            mock_db.hub_members.find = MagicMock()
            mock_db.hub_members.find.return_value.to_list = AsyncMock(return_value=[])
            
            result = await search_rbac.apply_visibility_filters(
                user_id='user123',
                entity_type='solutions',
                base_filter={}
            )
            assert '$or' in result or 'visibility' in result


# ============== AUDIT LOGGING TESTS ==============

class TestAuditLogging:
    """Test search audit logging and analytics"""
    
    @pytest.mark.asyncio
    async def test_log_search_event(self):
        with patch('services.search_audit.db') as mock_db:
            audit_coll = AsyncMock()
            zero_coll = AsyncMock()
            
            def getitem(key):
                if key == 'search_audit_log':
                    return audit_coll
                elif key == 'search_zero_results':
                    return zero_coll
                return AsyncMock()
            
            mock_db.__getitem__ = MagicMock(side_effect=getitem)
            
            log_id = await search_auditor.log_search(
                query="test query",
                user_id="user123",
                result_count=10,
                filters={'sector': 'E'},
                response_time_ms=45
            )
            
            assert log_id is not None
            assert isinstance(log_id, str)
            assert audit_coll.insert_one.called
    
    @pytest.mark.asyncio
    async def test_get_analytics(self):
        with patch('services.search_audit.db') as mock_db:
            audit_coll = AsyncMock()
            
            # Mock aggregate().to_list() pattern - return post-projection metrics
            agg_result = AsyncMock()
            agg_result.to_list = AsyncMock(return_value=[{
                'total_searches': 100,
                'unique_queries': 50,
                'zero_result_count': 5,
                'zero_result_rate': 0.05,
                'avg_response_time': 50.0,
                'unique_users': 25,
                'top_queries': [],
                'zero_result_queries': []
            }])
            audit_coll.aggregate = MagicMock(return_value=agg_result)
            
            def getitem(key):
                if key == 'search_audit_log':
                    return audit_coll
                return AsyncMock()
            
            mock_db.__getitem__ = MagicMock(side_effect=getitem)
            
            metrics = await search_auditor.get_analytics()
            
            assert metrics['total_searches'] == 100
            assert 'zero_result_rate' in metrics
            assert metrics['avg_response_time'] == 50.0


# ============== PERSONALIZATION TESTS ==============

class TestPersonalization:
    """Test personalized ranking engine"""
    
    @pytest.mark.asyncio
    async def test_calculate_boost_connection_match(self):
        document = {'entity_type': 'users', 'id': 'user456'}
        user_context = {'connections': ['user456']}
        
        score = await personalization_engine.calculate_boost(
            document, user_context, 'user123'
        )
        assert score >= 10.0
    
    @pytest.mark.asyncio
    async def test_calculate_boost_shared_hub(self):
        document = {'entity_type': 'solutions', 'hub_id': 'hub123'}
        user_context = {'hubs': ['hub123']}
        
        score = await personalization_engine.calculate_boost(
            document, user_context, 'user123'
        )
        assert score >= 5.0
    
    @pytest.mark.asyncio
    async def test_calculate_boost_sector_match(self):
        document = {'entity_type': 'solutions', 'sector': 'E'}
        user_context = {'sector': 'E'}
        
        score = await personalization_engine.calculate_boost(
            document, user_context, 'user123'
        )
        assert score >= 3.0
    
    @pytest.mark.asyncio
    async def test_calculate_boost_no_context(self):
        document = {'entity_type': 'solutions'}
        score = await personalization_engine.calculate_boost(
            document, None, 'user123'
        )
        assert score == 0.0


# ============== PERFORMANCE TESTS ==============

class TestPerformance:
    """Performance benchmarks for search components"""
    
    def test_ngram_generation_performance(self):
        import time
        text = "The quick brown fox jumps over the lazy dog"
        
        start = time.time()
        for _ in range(100):
            FuzzyMatcher.generate_ngrams(text)
        elapsed = time.time() - start
        
        assert elapsed < 1.0, f"N-gram generation too slow: {elapsed}s"
    
    def test_synonym_expansion_performance(self):
        import time
        start = time.time()
        for _ in range(10000):
            SynonymExpander.expand("create")
        elapsed = time.time() - start
        
        assert elapsed < 0.5, f"Synonym expansion too slow: {elapsed}s"


if __name__ == '__main__':
    pytest.main([__file__, '-v', '--tb=short'])
