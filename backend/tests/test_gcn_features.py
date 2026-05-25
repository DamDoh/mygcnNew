"""
GCN Platform Backend API Tests
Tests for: Auth, War Rooms, Feed, Solutions, Events, Profile, Notifications
"""
import pytest
import requests
import os
import uuid
from conftest import TEST_USER_EMAIL, TEST_USER_PASSWORD, BASE_URL

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://gcn-leaders-1.preview.emergentagent.com')

# Test credentials
TEST_EMAIL = os.environ.get("TEST_USER_EMAIL", "alexandra.chen@gcnleader.com")
TEST_PASSWORD = TEST_USER_PASSWORD


class TestAuth:
    """Authentication endpoint tests"""
    
    def test_login_success(self):
        """Test login with valid demo credentials"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        
        data = response.json()
        assert "token" in data, "Token not in response"
        assert "user" in data, "User not in response"
        assert data["user"]["email"] == TEST_EMAIL
        assert "id" in data["user"]
        print(f"SUCCESS: Login returned user {data['user']['full_name']}")
    
    def test_login_invalid_credentials(self):
        """Test login with invalid credentials"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "wrong@example.com",
            "password": "wrongpass"
        })
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("SUCCESS: Invalid credentials rejected")
    
    def test_get_me_authenticated(self):
        """Test /auth/me with valid token"""
        # First login
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        token = login_response.json()["token"]
        
        # Get current user
        response = requests.get(f"{BASE_URL}/api/auth/me", headers={
            "Authorization": f"Bearer {token}"
        })
        assert response.status_code == 200, f"Get me failed: {response.text}"
        
        data = response.json()
        assert data["email"] == TEST_EMAIL
        print(f"SUCCESS: /auth/me returned user {data['full_name']}")
    
    def test_get_me_unauthenticated(self):
        """Test /auth/me without token"""
        response = requests.get(f"{BASE_URL}/api/auth/me")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("SUCCESS: Unauthenticated request rejected")


class TestWarRooms:
    """War Room endpoint tests"""
    
    @pytest.fixture
    def auth_headers(self):
        """Get authentication headers"""
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        token = login_response.json()["token"]
        return {"Authorization": f"Bearer {token}"}
    
    def test_get_war_rooms(self, auth_headers):
        """Test getting war rooms list"""
        response = requests.get(f"{BASE_URL}/api/war-rooms", headers=auth_headers)
        assert response.status_code == 200, f"Get war rooms failed: {response.text}"
        
        data = response.json()
        assert "war_rooms" in data
        print(f"SUCCESS: Got {len(data['war_rooms'])} war rooms")
    
    def test_get_war_room_detail(self, auth_headers):
        """Test getting war room detail"""
        # First get list
        list_response = requests.get(f"{BASE_URL}/api/war-rooms", headers=auth_headers)
        war_rooms = list_response.json()["war_rooms"]
        
        if war_rooms:
            room_id = war_rooms[0]["id"]
            response = requests.get(f"{BASE_URL}/api/war-rooms/{room_id}", headers=auth_headers)
            assert response.status_code == 200, f"Get war room detail failed: {response.text}"
            
            data = response.json()
            assert data["id"] == room_id
            assert "messages" in data
            assert "members" in data
            print(f"SUCCESS: Got war room '{data['title']}' with {len(data.get('messages', []))} messages")
        else:
            pytest.skip("No war rooms to test")
    
    def test_post_message_to_war_room(self, auth_headers):
        """Test posting a message to war room"""
        # First get list
        list_response = requests.get(f"{BASE_URL}/api/war-rooms", headers=auth_headers)
        war_rooms = list_response.json()["war_rooms"]
        
        if war_rooms:
            room_id = war_rooms[0]["id"]
            test_message = f"Test message from pytest - {uuid.uuid4()}"
            
            response = requests.post(
                f"{BASE_URL}/api/war-rooms/{room_id}/messages",
                headers=auth_headers,
                json={"content": test_message}
            )
            assert response.status_code == 200, f"Post message failed: {response.text}"
            
            data = response.json()
            assert "message" in data
            assert data["message"]["content"] == test_message
            print(f"SUCCESS: Posted message to war room")
        else:
            pytest.skip("No war rooms to test")


class TestFeed:
    """Feed endpoint tests"""
    
    @pytest.fixture
    def auth_headers(self):
        """Get authentication headers"""
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        token = login_response.json()["token"]
        return {"Authorization": f"Bearer {token}"}
    
    def test_get_feed(self, auth_headers):
        """Test getting feed posts"""
        response = requests.get(f"{BASE_URL}/api/feed", headers=auth_headers)
        assert response.status_code == 200, f"Get feed failed: {response.text}"
        
        data = response.json()
        assert "posts" in data
        print(f"SUCCESS: Got {len(data['posts'])} feed posts")
    
    def test_create_post(self, auth_headers):
        """Test creating a feed post"""
        test_content = f"Test post from pytest - {uuid.uuid4()}"
        
        response = requests.post(
            f"{BASE_URL}/api/feed/posts",
            headers=auth_headers,
            json={"content": test_content, "post_type": "update"}
        )
        assert response.status_code == 200, f"Create post failed: {response.text}"
        
        data = response.json()
        assert data["content"] == test_content
        assert "id" in data
        print(f"SUCCESS: Created feed post with id {data['id']}")
        return data["id"]
    
    def test_like_post(self, auth_headers):
        """Test liking a feed post"""
        # First get feed
        feed_response = requests.get(f"{BASE_URL}/api/feed", headers=auth_headers)
        posts = feed_response.json()["posts"]
        
        if posts:
            post_id = posts[0]["id"]
            response = requests.post(
                f"{BASE_URL}/api/feed/posts/{post_id}/like",
                headers=auth_headers
            )
            assert response.status_code == 200, f"Like post failed: {response.text}"
            
            data = response.json()
            assert "liked" in data
            print(f"SUCCESS: Toggled like on post (liked={data['liked']})")
        else:
            pytest.skip("No posts to like")
    
    def test_comment_on_post(self, auth_headers):
        """Test commenting on a feed post"""
        # First get feed
        feed_response = requests.get(f"{BASE_URL}/api/feed", headers=auth_headers)
        posts = feed_response.json()["posts"]
        
        if posts:
            post_id = posts[0]["id"]
            test_comment = f"Test comment from pytest - {uuid.uuid4()}"
            
            response = requests.post(
                f"{BASE_URL}/api/feed/posts/{post_id}/comment",
                headers=auth_headers,
                json={"content": test_comment}
            )
            assert response.status_code == 200, f"Comment failed: {response.text}"
            
            data = response.json()
            assert "comment" in data
            assert data["comment"]["content"] == test_comment
            print(f"SUCCESS: Added comment to post")
        else:
            pytest.skip("No posts to comment on")


class TestSolutions:
    """Solutions endpoint tests"""
    
    @pytest.fixture
    def auth_headers(self):
        """Get authentication headers"""
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        token = login_response.json()["token"]
        return {"Authorization": f"Bearer {token}"}
    
    def test_get_solutions(self, auth_headers):
        """Test getting solutions list"""
        response = requests.get(f"{BASE_URL}/api/solutions", headers=auth_headers)
        assert response.status_code == 200, f"Get solutions failed: {response.text}"
        
        data = response.json()
        assert "solutions" in data
        assert "total" in data
        print(f"SUCCESS: Got {len(data['solutions'])} solutions (total: {data['total']})")
    
    def test_get_solution_detail(self, auth_headers):
        """Test getting solution detail"""
        # First get list
        list_response = requests.get(f"{BASE_URL}/api/solutions", headers=auth_headers)
        solutions = list_response.json()["solutions"]
        
        if solutions:
            solution_id = solutions[0]["id"]
            response = requests.get(f"{BASE_URL}/api/solutions/{solution_id}", headers=auth_headers)
            assert response.status_code == 200, f"Get solution detail failed: {response.text}"
            
            data = response.json()
            assert data["id"] == solution_id
            assert "consensus_score" in data
            assert "votes" in data
            print(f"SUCCESS: Got solution '{data['title']}' with consensus {data['consensus_score']}%")
        else:
            pytest.skip("No solutions to test")
    
    def test_consensus_vote(self, auth_headers):
        """Test casting a consensus vote"""
        # First get list
        list_response = requests.get(f"{BASE_URL}/api/solutions", headers=auth_headers)
        solutions = list_response.json()["solutions"]
        
        if solutions:
            solution_id = solutions[0]["id"]
            response = requests.post(
                f"{BASE_URL}/api/consensus/vote",
                headers=auth_headers,
                json={"solution_id": solution_id, "vote_type": "AGREE"}
            )
            assert response.status_code == 200, f"Vote failed: {response.text}"
            
            data = response.json()
            assert "consensus_score" in data
            assert "votes" in data
            print(f"SUCCESS: Cast vote, new consensus: {data['consensus_score']}%")
        else:
            pytest.skip("No solutions to vote on")


class TestEvents:
    """Events endpoint tests"""
    
    @pytest.fixture
    def auth_headers(self):
        """Get authentication headers"""
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        token = login_response.json()["token"]
        return {"Authorization": f"Bearer {token}"}
    
    def test_get_events(self, auth_headers):
        """Test getting events list"""
        response = requests.get(f"{BASE_URL}/api/events", headers=auth_headers)
        assert response.status_code == 200, f"Get events failed: {response.text}"
        
        data = response.json()
        assert "events" in data
        assert "total" in data
        print(f"SUCCESS: Got {len(data['events'])} events (total: {data['total']})")
    
    def test_get_events_map(self, auth_headers):
        """Test getting events for map view"""
        response = requests.get(f"{BASE_URL}/api/events/map", headers=auth_headers)
        assert response.status_code == 200, f"Get events map failed: {response.text}"
        
        data = response.json()
        assert "events" in data
        print(f"SUCCESS: Got {len(data['events'])} events for map view")


class TestProfile:
    """Profile endpoint tests"""
    
    @pytest.fixture
    def auth_headers(self):
        """Get authentication headers"""
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        token = login_response.json()["token"]
        user_id = login_response.json()["user"]["id"]
        return {"Authorization": f"Bearer {token}"}, user_id
    
    def test_get_profile(self, auth_headers):
        """Test getting user profile"""
        headers, user_id = auth_headers
        response = requests.get(f"{BASE_URL}/api/profiles/{user_id}", headers=headers)
        assert response.status_code == 200, f"Get profile failed: {response.text}"
        
        data = response.json()
        assert data["id"] == user_id
        assert "full_name" in data
        assert "sector" in data
        print(f"SUCCESS: Got profile for {data['full_name']}")
    
    def test_get_impact_dashboard(self, auth_headers):
        """Test getting impact dashboard"""
        headers, user_id = auth_headers
        response = requests.get(f"{BASE_URL}/api/profiles/{user_id}/impact-dashboard", headers=headers)
        assert response.status_code == 200, f"Get impact dashboard failed: {response.text}"
        
        data = response.json()
        assert "user" in data
        assert "impact_metrics" in data
        print(f"SUCCESS: Got impact dashboard with {data['impact_metrics']['impact_points']} points")


class TestNotifications:
    """Notifications endpoint tests"""
    
    @pytest.fixture
    def auth_headers(self):
        """Get authentication headers"""
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        token = login_response.json()["token"]
        return {"Authorization": f"Bearer {token}"}
    
    def test_get_notifications(self, auth_headers):
        """Test getting notifications"""
        response = requests.get(f"{BASE_URL}/api/notifications", headers=auth_headers, params={"limit": 10})
        assert response.status_code == 200, f"Get notifications failed: {response.text}"
        
        data = response.json()
        assert "notifications" in data
        assert "unread_count" in data
        print(f"SUCCESS: Got {len(data['notifications'])} notifications ({data['unread_count']} unread)")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
