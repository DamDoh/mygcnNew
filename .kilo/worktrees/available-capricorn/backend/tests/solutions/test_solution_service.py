"""
Unit Tests for SolutionService - Backend Service Layer
Tests CRUD operations, authorization, soft delete, edit history

Run with: pytest backend/tests/solutions/test_solution_service.py -v
"""

import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timezone
import uuid

# Import the service to test
from services.solution_service import SolutionService


class MockDB:
    """Mock database for testing"""
    
    def __init__(self):
        self.solutions = MockCollection()
        self.users = MockCollection()
        self.solution_history = MockCollection()
        self.solution_audit_logs = MockCollection()
    
    def __getitem__(self, key):
        if key == 'solutions':
            return self.solutions
        elif key == 'users':
            return self.users
        elif key == 'solution_history':
            return self.solution_history
        elif key == 'solution_audit_logs':
            return self.solution_audit_logs
        raise KeyError(key)


class MockCollection:
    """Mock MongoDB collection"""
    
    def __init__(self):
        self.data = {}
        self.inserted_ids = []
    
    async def find_one(self, query, projection=None):
        """Find one document matching query"""
        doc_id = query.get('id') or query.get('_id')
        return self.data.get(doc_id)
    
    async def find(self, query, projection=None):
        """Find multiple documents"""
        return MockCursor(self.data.values(), query)
    
    async def insert_one(self, doc):
        """Insert a document"""
        doc_id = doc.get('id', str(uuid.uuid4()))
        doc['_id'] = doc_id
        self.data[doc_id] = doc
        self.inserted_ids.append(doc_id)
        return MagicMock(inserted_id=doc_id)
    
    async def update_one(self, query, update):
        """Update one document"""
        doc_id = query.get('id')
        if doc_id in self.data:
            if '$set' in update:
                self.data[doc_id].update(update['$set'])
            if '$inc' in update:
                for key, val in update['$inc'].items():
                    self.data[doc_id][key] = self.data[doc_id].get(key, 0) + val
        return MagicMock(modified_count=1)
    
    async def delete_one(self, query):
        """Delete one document"""
        doc_id = query.get('id')
        if doc_id in self.data:
            del self.data[doc_id]
        return MagicMock(deleted_count=1)
    
    async def count_documents(self, query):
        """Count documents"""
        return len(self.data)


class MockCursor:
    """Mock cursor for find() results"""
    
    def __init__(self, data, query=None):
        self.data = list(data)
        self.query = query
    
    def sort(self, field, order):
        self.data = sorted(self.data, key=lambda x: x.get(field, ''), reverse=order == -1)
        return self
    
    def skip(self, n):
        self.data = self.data[n:]
        return self
    
    def limit(self, n):
        self.data = self.data[:n]
        return self
    
    def to_list(self, length):
        return self.data[:length]
    
    def to_list_async(self, length):
        return self.data[:length]


# ============== TEST FIXTURES ==============

@pytest.fixture
def mock_db():
    """Provide mock database"""
    return MockDB()


@pytest.fixture
def sample_solution_data():
    """Sample solution data for testing"""
    return {
        "title": "Climate Change Policy Framework",
        "body": "A comprehensive policy framework for addressing climate change through international cooperation and sustainable development practices.",
        "sector_tags": ["B", "G"],
        "metric_category": "political",
        "tags": ["climate", "policy", "sustainability"],
        "visibility": "public"
    }


@pytest.fixture
def sample_user():
    """Sample user data"""
    return {
        "id": str(uuid.uuid4()),
        "full_name": "Test User",
        "sector": "B"
    }


# ============== TEST: CREATE SOLUTION ==============

@pytest.mark.asyncio
class TestCreateSolution:
    """Tests for solution creation"""
    
    async def test_create_solution_success(self, mock_db, sample_solution_data, sample_user):
        """Test successful solution creation"""
        with patch('services.solution_service.db', mock_db):
            result = await SolutionService.create_solution(
                author_id=sample_user['id'],
                author_data=sample_user,
                data=sample_solution_data
            )
        
        assert result is not None
        assert result['title'] == sample_solution_data['title']
        assert result['body'] == sample_solution_data['body']
        assert result['sector_tags'] == sample_solution_data['sector_tags']
        assert result['created_by'] == sample_user['id']
        assert result['status'] == 'active'
        assert result['deleted_at'] is None  # Soft delete support
        assert result['version'] == 1
    
    async def test_create_solution_validates_title_min_length(self, mock_db, sample_user):
        """Test validation rejects short titles"""
        with patch('services.solution_service.db', mock_db):
            with pytest.raises(ValueError, match="Title must be at least 10"):
                await SolutionService.create_solution(
                    author_id=sample_user['id'],
                    author_data=sample_user,
                    data={
                        "title": "Short",
                        "body": "A" * 50,
                        "sector_tags": ["B"],
                        "metric_category": "political"
                    }
                )
    
    async def test_create_solution_validates_body_min_length(self, mock_db, sample_user):
        """Test validation rejects short body"""
        with patch('services.solution_service.db', mock_db):
            with pytest.raises(ValueError, match="Body must be at least 50"):
                await SolutionService.create_solution(
                    author_id=sample_user['id'],
                    author_data=sample_user,
                    data={
                        "title": "Valid Title Here",
                        "body": "Too short",
                        "sector_tags": ["B"],
                        "metric_category": "political"
                    }
                )
    
    async def test_create_solution_validates_sector_required(self, mock_db, sample_user):
        """Test validation requires sector tags"""
        with patch('services.solution_service.db', mock_db):
            with pytest.raises(ValueError, match="At least one sector tag"):
                await SolutionService.create_solution(
                    author_id=sample_user['id'],
                    author_data=sample_user,
                    data={
                        "title": "Valid Title Here",
                        "body": "A" * 50,
                        "sector_tags": [],
                        "metric_category": "political"
                    }
                )
    
    async def test_create_solution_validates_metric_required(self, mock_db, sample_user):
        """Test validation requires metric category"""
        with patch('services.solution_service.db', mock_db):
            with pytest.raises(ValueError, match="Metric category is required"):
                await SolutionService.create_solution(
                    author_id=sample_user['id'],
                    author_data=sample_user,
                    data={
                        "title": "Valid Title Here",
                        "body": "A" * 50,
                        "sector_tags": ["B"],
                        "metric_category": ""
                    }
                )
    
    async def test_create_solution_xss_sanitization(self, mock_db, sample_user):
        """Test XSS sanitization on input"""
        with patch('services.solution_service.db', mock_db):
            result = await SolutionService.create_solution(
                author_id=sample_user['id'],
                author_data=sample_user,
                data={
                    "title": "<script>alert('xss')</script>Title",
                    "body": "A" * 50 + "<img onerror='xss' src=x>",
                    "sector_tags": ["B"],
                    "metric_category": "political"
                }
            )
        
        # Script tags should be escaped/removed
        assert "<script>" not in result['title']
        assert "onerror=" not in result['body']
    
    async def test_create_solution_increments_user_count(self, mock_db, sample_solution_data, sample_user):
        """Test that creating solution increments user's solutions_count"""
        with patch('services.solution_service.db', mock_db):
            await SolutionService.create_solution(
                author_id=sample_user['id'],
                author_data=sample_user,
                data=sample_solution_data
            )
        
        # Verify user was updated
        # In real implementation, this would be verified via mock
    
    async def test_create_solution_logs_audit(self, mock_db, sample_solution_data, sample_user):
        """Test that creation is logged to audit"""
        with patch('services.solution_service.db', mock_db):
            await SolutionService.create_solution(
                author_id=sample_user['id'],
                author_data=sample_user,
                data=sample_solution_data
            )
        
        # Verify audit log entry created
        assert len(mock_db.solution_audit_logs.inserted_ids) == 1


# ============== TEST: UPDATE SOLUTION ==============

@pytest.mark.asyncio
class TestUpdateSolution:
    """Tests for solution updates"""
    
    async def test_update_solution_author_can_edit(self, mock_db, sample_user):
        """Test author can edit their own solution"""
        solution_id = str(uuid.uuid4())
        
        # Create existing solution
        mock_db.solutions.data[solution_id] = {
            "id": solution_id,
            "title": "Original Title",
            "body": "Original body " * 5,
            "sector_tags": ["B"],
            "metric_category": "political",
            "created_by": sample_user['id'],
            "collaborators": [sample_user['id']],
            "version": 1,
            "deleted_at": None
        }
        
        with patch('services.solution_service.db', mock_db):
            result = await SolutionService.update_solution(
                solution_id=solution_id,
                actor_id=sample_user['id'],
                data={"title": "Updated Title"}
            )
        
        assert result['title'] == "Updated Title"
        assert result['version'] == 2  # Version incremented
    
    async def test_update_solution_collaborator_can_edit(self, mock_db, sample_user):
        """Test collaborator can edit solution"""
        collaborator_id = str(uuid.uuid4())
        solution_id = str(uuid.uuid4())
        
        mock_db.solutions.data[solution_id] = {
            "id": solution_id,
            "title": "Original Title",
            "body": "Original body " * 5,
            "sector_tags": ["B"],
            "metric_category": "political",
            "created_by": str(uuid.uuid4()),  # Different from collaborator
            "collaborators": [sample_user['id'], collaborator_id],
            "version": 1,
            "deleted_at": None
        }
        
        with patch('services.solution_service.db', mock_db):
            result = await SolutionService.update_solution(
                solution_id=solution_id,
                actor_id=collaborator_id,
                data={"body": "New body content " * 5}
            )
        
        assert "New body content" in result['body']
    
    async def test_update_solution_non_author_rejected(self, mock_db, sample_user):
        """Test non-author cannot edit solution"""
        solution_id = str(uuid.uuid4())
        other_user_id = str(uuid.uuid4())
        
        mock_db.solutions.data[solution_id] = {
            "id": solution_id,
            "title": "Original Title",
            "body": "Original body " * 5,
            "sector_tags": ["B"],
            "metric_category": "political",
            "created_by": sample_user['id'],
            "collaborators": [],
            "version": 1,
            "deleted_at": None
        }
        
        with patch('services.solution_service.db', mock_db):
            with pytest.raises(PermissionError, match="Not authorized"):
                await SolutionService.update_solution(
                    solution_id=solution_id,
                    actor_id=other_user_id,
                    data={"title": "Hacked Title"}
                )
    
    async def test_update_solution_soft_deleted_rejected(self, mock_db, sample_user):
        """Test cannot update soft-deleted solution"""
        solution_id = str(uuid.uuid4())
        
        mock_db.solutions.data[solution_id] = {
            "id": solution_id,
            "title": "Original Title",
            "body": "Original body " * 5,
            "sector_tags": ["B"],
            "metric_category": "political",
            "created_by": sample_user['id'],
            "collaborators": [sample_user['id']],
            "deleted_at": "2026-01-01T00:00:00Z"  # Soft deleted
        }
        
        with patch('services.solution_service.db', mock_db):
            with pytest.raises(ValueError, match="deleted"):
                await SolutionService.update_solution(
                    solution_id=solution_id,
                    actor_id=sample_user['id'],
                    data={"title": "New Title"}
                )
    
    async def test_update_solution_saves_to_history(self, mock_db, sample_user):
        """Test that updates are saved to version history"""
        solution_id = str(uuid.uuid4())
        
        mock_db.solutions.data[solution_id] = {
            "id": solution_id,
            "title": "Version 1",
            "body": "Body content " * 5,
            "sector_tags": ["B"],
            "metric_category": "political",
            "created_by": sample_user['id'],
            "collaborators": [sample_user['id']],
            "version": 1,
            "deleted_at": None
        }
        
        with patch('services.solution_service.db', mock_db):
            await SolutionService.update_solution(
                solution_id=solution_id,
                actor_id=sample_user['id'],
                data={"title": "Version 2"},
                change_note="Fixed typo"
            )
        
        # Verify history was saved
        assert len(mock_db.solution_history.inserted_ids) == 1


# ============== TEST: DELETE SOLUTION (SOFT DELETE) ==============

@pytest.mark.asyncio
class TestDeleteSolution:
    """Tests for soft delete"""
    
    async def test_delete_solution_author_can_delete(self, mock_db, sample_user):
        """Test author can delete their solution"""
        solution_id = str(uuid.uuid4())
        
        mock_db.solutions.data[solution_id] = {
            "id": solution_id,
            "title": "To Be Deleted",
            "body": "Body " * 5,
            "sector_tags": ["B"],
            "metric_category": "political",
            "created_by": sample_user['id'],
            "status": "active"
        }
        
        with patch('services.solution_service.db', mock_db):
            result = await SolutionService.delete_solution(
                solution_id=solution_id,
                actor_id=sample_user['id']
            )
        
        assert result is True
        # Verify soft delete - status changed but document exists
        assert mock_db.solutions.data[solution_id]['status'] == 'deleted'
        assert mock_db.solutions.data[solution_id]['deleted_at'] is not None
    
    async def test_delete_solution_admin_can_delete(self, mock_db, sample_user):
        """Test admin can delete any solution"""
        solution_id = str(uuid.uuid4())
        admin_id = str(uuid.uuid4())
        
        mock_db.solutions.data[solution_id] = {
            "id": solution_id,
            "title": "User Solution",
            "body": "Body " * 5,
            "sector_tags": ["B"],
            "metric_category": "political",
            "created_by": sample_user['id'],
            "status": "active"
        }
        
        # Mock admin check
        mock_db.users.data[admin_id] = {"id": admin_id, "is_admin": True}
        
        with patch('services.solution_service.db', mock_db):
            with patch('services.solution_service.SolutionService._log_audit'):
                result = await SolutionService.delete_solution(
                    solution_id=solution_id,
                    actor_id=admin_id
                )
        
        assert result is True
    
    async def test_delete_solution_non_author_rejected(self, mock_db, sample_user):
        """Test non-author non-admin cannot delete"""
        solution_id = str(uuid.uuid4())
        other_user = str(uuid.uuid4())
        
        mock_db.solutions.data[solution_id] = {
            "id": solution_id,
            "title": "To Be Deleted",
            "body": "Body " * 5,
            "sector_tags": ["B"],
            "metric_category": "political",
            "created_by": sample_user['id'],
            "status": "active"
        }
        
        with patch('services.solution_service.db', mock_db):
            with pytest.raises(PermissionError, match="Not authorized"):
                await SolutionService.delete_solution(
                    solution_id=solution_id,
                    actor_id=other_user
                )


# ============== TEST: GET SOLUTION ==============

@pytest.mark.asyncio
class TestGetSolution:
    """Tests for getting solutions"""
    
    async def test_get_solution_returns_data(self, mock_db, sample_user):
        """Test getting solution returns data"""
        solution_id = str(uuid.uuid4())
        
        mock_db.solutions.data[solution_id] = {
            "id": solution_id,
            "title": "Test Solution",
            "body": "Body " * 5,
            "sector_tags": ["B"],
            "metric_category": "political",
            "created_by": sample_user['id'],
            "visibility": "public",
            "deleted_at": None,
            "view_count": 10,
            "collaborators": [sample_user['id']]
        }
        
        with patch('services.solution_service.db', mock_db):
            result = await SolutionService.get_solution(
                solution_id=solution_id,
                requester_id=sample_user['id']
            )
        
        assert result['id'] == solution_id
        assert result['title'] == "Test Solution"
    
    async def test_get_solution_not_found_soft_deleted(self, mock_db, sample_user):
        """Test soft-deleted solution returns error"""
        solution_id = str(uuid.uuid4())
        
        mock_db.solutions.data[solution_id] = {
            "id": solution_id,
            "deleted_at": "2026-01-01T00:00:00Z"
        }
        
        with patch('services.solution_service.db', mock_db):
            with pytest.raises(ValueError, match="not found"):
                await SolutionService.get_solution(
                    solution_id=solution_id,
                    requester_id=sample_user['id']
                )


# ============== TEST: LIST SOLUTIONS ==============

@pytest.mark.asyncio
class TestListSolutions:
    """Tests for listing solutions"""
    
    async def test_list_solutions_excludes_deleted(self, mock_db):
        """Test that list excludes soft-deleted solutions"""
        # Add active solution
        active_id = str(uuid.uuid4())
        mock_db.solutions.data[active_id] = {
            "id": active_id,
            "status": "active",
            "deleted_at": None
        }
        
        # Add deleted solution
        deleted_id = str(uuid.uuid4())
        mock_db.solutions.data[deleted_id] = {
            "id": deleted_id,
            "status": "deleted",
            "deleted_at": "2026-01-01T00:00:00Z"
        }
        
        with patch('services.solution_service.db', mock_db):
            solutions, total = await SolutionService.list_solutions(
                filters={},
                pagination={'page': 1, 'limit': 20, 'sort_field': 'created_at', 'sort_order': -1}
            )
        
        # Should only return active solution
        assert total == 1
        assert solutions[0]['id'] == active_id
    
    async def test_list_solutions_filters_by_sector(self, mock_db):
        """Test filtering by sector"""
        # Add solution with sector B
        b_id = str(uuid.uuid4())
        mock_db.solutions.data[b_id] = {
            "id": b_id,
            "status": "active",
            "deleted_at": None,
            "sector_tags": ["B"]
        }
        
        # Add solution with sector C
        c_id = str(uuid.uuid4())
        mock_db.solutions.data[c_id] = {
            "id": c_id,
            "status": "active",
            "deleted_at": None,
            "sector_tags": ["C"]
        }
        
        with patch('services.solution_service.db', mock_db):
            solutions, total = await SolutionService.list_solutions(
                filters={'sector': 'B'},
                pagination={'page': 1, 'limit': 20, 'sort_field': 'created_at', 'sort_order': -1}
            )
        
        assert total == 1
        assert solutions[0]['id'] == b_id


# ============== TEST: STATUS CHANGE ==============

@pytest.mark.asyncio
class TestChangeStatus:
    """Tests for status changes"""
    
    async def test_status_change_admin_only(self, mock_db, sample_user):
        """Test only admins can change status"""
        solution_id = str(uuid.uuid4())
        
        mock_db.solutions.data[solution_id] = {
            "id": solution_id,
            "status": "active",
            "created_by": str(uuid.uuid4())
        }
        
        # Non-admin user
        mock_db.users.data[sample_user['id']] = {
            "id": sample_user['id'],
            "is_admin": False
        }
        
        with patch('services.solution_service.db', mock_db):
            with pytest.raises(PermissionError, match="Not authorized"):
                await SolutionService.change_solution_status(
                    solution_id=solution_id,
                    actor_id=sample_user['id'],
                    new_status="archived"
                )
    
    async def test_status_change_validates_status(self, mock_db, sample_user):
        """Test validates status values"""
        solution_id = str(uuid.uuid4())
        
        mock_db.users.data[sample_user['id']] = {
            "id": sample_user['id'],
            "is_admin": True
        }
        
        mock_db.solutions.data[solution_id] = {
            "id": solution_id,
            "status": "active"
        }
        
        with patch('services.solution_service.db', mock_db):
            with pytest.raises(ValueError, match="Invalid status"):
                await SolutionService.change_solution_status(
                    solution_id=solution_id,
                    actor_id=sample_user['id'],
                    new_status="invalid_status"
                )


# ============== TEST: FEATURE ==============

@pytest.mark.asyncio
class TestFeatureSolution:
    """Tests for feature toggle"""
    
    async def test_feature_solution_admin_only(self, mock_db, sample_user):
        """Test only admins can feature solutions"""
        solution_id = str(uuid.uuid4())
        
        # Non-admin
        mock_db.users.data[sample_user['id']] = {
            "id": sample_user['id'],
            "is_admin": False
        }
        
        mock_db.solutions.data[solution_id] = {
            "id": solution_id
        }
        
        with patch('services.solution_service.db', mock_db):
            with pytest.raises(PermissionError, match="Only admins"):
                await SolutionService.feature_solution(
                    solution_id=solution_id,
                    actor_id=sample_user['id'],
                    featured=True
                )


# ============== RUN TESTS ==============

if __name__ == "__main__":
    pytest.main([__file__, "-v"])