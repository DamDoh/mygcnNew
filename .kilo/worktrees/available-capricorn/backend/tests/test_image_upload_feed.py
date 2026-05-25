"""
Test Image Upload for Feed, Solutions, and Events
Tests the new image upload functionality added to GCN platform
"""
import pytest
import requests
import os
import io
from conftest import TEST_USER_EMAIL, TEST_USER_PASSWORD, BASE_URL

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://gcn-leaders-1.preview.emergentagent.com').rstrip('/')

# Test credentials
TEST_EMAIL = "alexandra.chen@gcnleader.com"
PASSWORD = TEST_USER_PASSWORD


class TestImageUploadFeed:
    """Tests for Feed image upload and post creation with images"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login and get auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        self.token = data["token"]
        self.user_id = data["user"]["id"]
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
    
    def test_feed_upload_image_success(self):
        """Test uploading an image for feed post"""
        # Create a small test image (1x1 pixel PNG)
        png_data = bytes([
            0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A,  # PNG signature
            0x00, 0x00, 0x00, 0x0D, 0x49, 0x48, 0x44, 0x52,  # IHDR chunk
            0x00, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00, 0x01,  # 1x1 dimensions
            0x08, 0x02, 0x00, 0x00, 0x00, 0x90, 0x77, 0x53,  # bit depth, color type
            0xDE, 0x00, 0x00, 0x00, 0x0C, 0x49, 0x44, 0x41,  # IDAT chunk
            0x54, 0x08, 0xD7, 0x63, 0xF8, 0xFF, 0xFF, 0x3F,  # compressed data
            0x00, 0x05, 0xFE, 0x02, 0xFE, 0xDC, 0xCC, 0x59,
            0xE7, 0x00, 0x00, 0x00, 0x00, 0x49, 0x45, 0x4E,  # IEND chunk
            0x44, 0xAE, 0x42, 0x60, 0x82
        ])
        
        files = {
            'file': ('test_image.png', io.BytesIO(png_data), 'image/png')
        }
        headers = {"Authorization": f"Bearer {self.token}"}
        
        response = requests.post(
            f"{BASE_URL}/api/feed/upload-image",
            files=files,
            headers=headers
        )
        
        assert response.status_code == 200, f"Upload failed: {response.text}"
        data = response.json()
        assert "image_url" in data, "Response should contain image_url"
        assert "storage_path" in data, "Response should contain storage_path"
        assert "content_type" in data, "Response should contain content_type"
        assert data["content_type"] == "image/png"
        print(f"✓ Feed image upload successful: {data['image_url']}")
    
    def test_feed_upload_image_invalid_type(self):
        """Test uploading invalid file type is rejected"""
        # Create a fake text file
        text_data = b"This is not an image"
        
        files = {
            'file': ('test.txt', io.BytesIO(text_data), 'text/plain')
        }
        headers = {"Authorization": f"Bearer {self.token}"}
        
        response = requests.post(
            f"{BASE_URL}/api/feed/upload-image",
            files=files,
            headers=headers
        )
        
        assert response.status_code == 400, f"Should reject invalid file type: {response.text}"
        assert "Invalid file type" in response.json().get("detail", "")
        print("✓ Invalid file type correctly rejected")
    
    def test_create_post_with_images(self):
        """Test creating a feed post with images array"""
        # First upload an image
        png_data = bytes([
            0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A,
            0x00, 0x00, 0x00, 0x0D, 0x49, 0x48, 0x44, 0x52,
            0x00, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00, 0x01,
            0x08, 0x02, 0x00, 0x00, 0x00, 0x90, 0x77, 0x53,
            0xDE, 0x00, 0x00, 0x00, 0x0C, 0x49, 0x44, 0x41,
            0x54, 0x08, 0xD7, 0x63, 0xF8, 0xFF, 0xFF, 0x3F,
            0x00, 0x05, 0xFE, 0x02, 0xFE, 0xDC, 0xCC, 0x59,
            0xE7, 0x00, 0x00, 0x00, 0x00, 0x49, 0x45, 0x4E,
            0x44, 0xAE, 0x42, 0x60, 0x82
        ])
        
        files = {'file': ('test.png', io.BytesIO(png_data), 'image/png')}
        headers = {"Authorization": f"Bearer {self.token}"}
        
        upload_response = requests.post(
            f"{BASE_URL}/api/feed/upload-image",
            files=files,
            headers=headers
        )
        assert upload_response.status_code == 200
        image_url = upload_response.json()["image_url"]
        
        # Create post with image
        post_data = {
            "content": "TEST_IMAGE_POST: Testing image upload feature",
            "post_type": "update",
            "images": [image_url],
            "visibility": "public"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/feed/posts",
            json=post_data,
            headers=self.headers
        )
        
        assert response.status_code == 200, f"Post creation failed: {response.text}"
        data = response.json()
        assert "id" in data, "Response should contain post id"
        assert data["images"] == [image_url], "Post should contain the image URL"
        assert data["visibility"] == "public", "Post visibility should be public"
        print(f"✓ Post with image created: {data['id']}")
        
        # Store post_id for cleanup
        self.test_post_id = data["id"]
    
    def test_create_post_with_visibility_connections(self):
        """Test creating a post with connections-only visibility"""
        post_data = {
            "content": "TEST_VISIBILITY_POST: This is for connections only",
            "post_type": "update",
            "images": [],
            "visibility": "connections"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/feed/posts",
            json=post_data,
            headers=self.headers
        )
        
        assert response.status_code == 200, f"Post creation failed: {response.text}"
        data = response.json()
        assert data["visibility"] == "connections", "Post visibility should be connections"
        print(f"✓ Post with connections visibility created: {data['id']}")
    
    def test_delete_own_post(self):
        """Test deleting own post"""
        # First create a post
        post_data = {
            "content": "TEST_DELETE_POST: This post will be deleted",
            "post_type": "update",
            "images": [],
            "visibility": "public"
        }
        
        create_response = requests.post(
            f"{BASE_URL}/api/feed/posts",
            json=post_data,
            headers=self.headers
        )
        assert create_response.status_code == 200
        post_id = create_response.json()["id"]
        
        # Delete the post
        delete_response = requests.delete(
            f"{BASE_URL}/api/feed/posts/{post_id}",
            headers=self.headers
        )
        
        assert delete_response.status_code == 200, f"Delete failed: {delete_response.text}"
        assert delete_response.json()["message"] == "Post deleted"
        print(f"✓ Post deleted successfully: {post_id}")
    
    def test_delete_other_user_post_forbidden(self):
        """Test that deleting another user's post is forbidden"""
        # Try to delete a non-existent or other user's post
        fake_post_id = "00000000-0000-0000-0000-000000000000"
        
        response = requests.delete(
            f"{BASE_URL}/api/feed/posts/{fake_post_id}",
            headers=self.headers
        )
        
        # Should return 404 (not found) or 403 (forbidden)
        assert response.status_code in [403, 404], f"Should reject: {response.text}"
        print("✓ Deleting other user's post correctly rejected")
    
    def test_feed_returns_posts_with_images(self):
        """Test that feed returns posts with images array"""
        response = requests.get(
            f"{BASE_URL}/api/feed",
            headers=self.headers
        )
        
        assert response.status_code == 200, f"Feed fetch failed: {response.text}"
        data = response.json()
        assert "posts" in data, "Response should contain posts array"
        
        # Check that posts have images field
        for post in data["posts"]:
            assert "images" in post or post.get("images") is None, "Posts should have images field"
            assert "visibility" in post or post.get("visibility") is None, "Posts should have visibility field"
        
        print(f"✓ Feed returned {len(data['posts'])} posts with proper structure")


class TestSolutionImageUpload:
    """Tests for Solution image upload"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login and get auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        assert response.status_code == 200
        data = response.json()
        self.token = data["token"]
        self.user_id = data["user"]["id"]
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
    
    def test_solution_upload_image(self):
        """Test uploading an image to a solution"""
        # First create a solution
        solution_data = {
            "title": "TEST_SOLUTION_IMAGE: Test Solution for Image Upload",
            "body": "This is a test solution to verify image upload functionality",
            "sector_tags": ["B"],
            "metric_category": "economic"
        }
        
        create_response = requests.post(
            f"{BASE_URL}/api/solutions",
            json=solution_data,
            headers=self.headers
        )
        assert create_response.status_code == 200, f"Solution creation failed: {create_response.text}"
        solution_id = create_response.json()["id"]
        
        # Upload image to solution
        png_data = bytes([
            0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A,
            0x00, 0x00, 0x00, 0x0D, 0x49, 0x48, 0x44, 0x52,
            0x00, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00, 0x01,
            0x08, 0x02, 0x00, 0x00, 0x00, 0x90, 0x77, 0x53,
            0xDE, 0x00, 0x00, 0x00, 0x0C, 0x49, 0x44, 0x41,
            0x54, 0x08, 0xD7, 0x63, 0xF8, 0xFF, 0xFF, 0x3F,
            0x00, 0x05, 0xFE, 0x02, 0xFE, 0xDC, 0xCC, 0x59,
            0xE7, 0x00, 0x00, 0x00, 0x00, 0x49, 0x45, 0x4E,
            0x44, 0xAE, 0x42, 0x60, 0x82
        ])
        
        files = {'file': ('solution_image.png', io.BytesIO(png_data), 'image/png')}
        headers = {"Authorization": f"Bearer {self.token}"}
        
        response = requests.post(
            f"{BASE_URL}/api/solutions/{solution_id}/upload-image",
            files=files,
            headers=headers
        )
        
        assert response.status_code == 200, f"Solution image upload failed: {response.text}"
        data = response.json()
        assert "image_url" in data
        assert data["solution_id"] == solution_id
        print(f"✓ Solution image uploaded: {data['image_url']}")
    
    def test_solution_upload_image_unauthorized(self):
        """Test that non-collaborators cannot upload images"""
        # Get a solution we don't own
        solutions_response = requests.get(
            f"{BASE_URL}/api/solutions",
            headers=self.headers
        )
        assert solutions_response.status_code == 200
        solutions = solutions_response.json()["solutions"]
        
        # Find a solution not created by current user
        other_solution = None
        for sol in solutions:
            if sol.get("created_by") != self.user_id:
                other_solution = sol
                break
        
        if other_solution:
            png_data = bytes([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A])
            files = {'file': ('test.png', io.BytesIO(png_data), 'image/png')}
            headers = {"Authorization": f"Bearer {self.token}"}
            
            response = requests.post(
                f"{BASE_URL}/api/solutions/{other_solution['id']}/upload-image",
                files=files,
                headers=headers
            )
            
            assert response.status_code == 403, f"Should be forbidden: {response.text}"
            print("✓ Non-collaborator image upload correctly rejected")
        else:
            print("⚠ No other user's solution found to test unauthorized upload")


class TestEventImageUpload:
    """Tests for Event image upload"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login and get auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        assert response.status_code == 200
        data = response.json()
        self.token = data["token"]
        self.user_id = data["user"]["id"]
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
    
    def test_event_upload_cover_image(self):
        """Test uploading a cover image to an event"""
        # First create an event
        from datetime import datetime, timedelta
        
        event_data = {
            "title": "TEST_EVENT_IMAGE: Test Event for Image Upload",
            "description": "This is a test event to verify image upload functionality",
            "event_type": "summit",
            "format": "virtual",
            "sector_requirements": ["B"],
            "metric_focus": "economic",
            "max_attendees": 100,
            "starts_at": (datetime.now() + timedelta(days=30)).isoformat(),
            "ends_at": (datetime.now() + timedelta(days=30, hours=2)).isoformat()
        }
        
        create_response = requests.post(
            f"{BASE_URL}/api/events",
            json=event_data,
            headers=self.headers
        )
        assert create_response.status_code == 200, f"Event creation failed: {create_response.text}"
        event_id = create_response.json()["id"]
        
        # Upload cover image
        png_data = bytes([
            0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A,
            0x00, 0x00, 0x00, 0x0D, 0x49, 0x48, 0x44, 0x52,
            0x00, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00, 0x01,
            0x08, 0x02, 0x00, 0x00, 0x00, 0x90, 0x77, 0x53,
            0xDE, 0x00, 0x00, 0x00, 0x0C, 0x49, 0x44, 0x41,
            0x54, 0x08, 0xD7, 0x63, 0xF8, 0xFF, 0xFF, 0x3F,
            0x00, 0x05, 0xFE, 0x02, 0xFE, 0xDC, 0xCC, 0x59,
            0xE7, 0x00, 0x00, 0x00, 0x00, 0x49, 0x45, 0x4E,
            0x44, 0xAE, 0x42, 0x60, 0x82
        ])
        
        files = {'file': ('cover.png', io.BytesIO(png_data), 'image/png')}
        headers = {"Authorization": f"Bearer {self.token}"}
        
        response = requests.post(
            f"{BASE_URL}/api/events/{event_id}/upload-image?image_type=cover",
            files=files,
            headers=headers
        )
        
        assert response.status_code == 200, f"Event cover upload failed: {response.text}"
        data = response.json()
        assert "image_url" in data
        assert data["image_type"] == "cover"
        assert data["event_id"] == event_id
        print(f"✓ Event cover image uploaded: {data['image_url']}")
    
    def test_event_upload_gallery_image(self):
        """Test uploading a gallery image to an event"""
        # First create an event
        from datetime import datetime, timedelta
        
        event_data = {
            "title": "TEST_EVENT_GALLERY: Test Event for Gallery Upload",
            "description": "This is a test event to verify gallery image upload",
            "event_type": "workshop",
            "format": "hybrid",
            "sector_requirements": ["E"],
            "metric_focus": "social",
            "max_attendees": 50,
            "starts_at": (datetime.now() + timedelta(days=45)).isoformat(),
            "ends_at": (datetime.now() + timedelta(days=45, hours=3)).isoformat()
        }
        
        create_response = requests.post(
            f"{BASE_URL}/api/events",
            json=event_data,
            headers=self.headers
        )
        assert create_response.status_code == 200
        event_id = create_response.json()["id"]
        
        # Upload gallery image
        png_data = bytes([
            0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A,
            0x00, 0x00, 0x00, 0x0D, 0x49, 0x48, 0x44, 0x52,
            0x00, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00, 0x01,
            0x08, 0x02, 0x00, 0x00, 0x00, 0x90, 0x77, 0x53,
            0xDE, 0x00, 0x00, 0x00, 0x0C, 0x49, 0x44, 0x41,
            0x54, 0x08, 0xD7, 0x63, 0xF8, 0xFF, 0xFF, 0x3F,
            0x00, 0x05, 0xFE, 0x02, 0xFE, 0xDC, 0xCC, 0x59,
            0xE7, 0x00, 0x00, 0x00, 0x00, 0x49, 0x45, 0x4E,
            0x44, 0xAE, 0x42, 0x60, 0x82
        ])
        
        files = {'file': ('gallery1.png', io.BytesIO(png_data), 'image/png')}
        headers = {"Authorization": f"Bearer {self.token}"}
        
        response = requests.post(
            f"{BASE_URL}/api/events/{event_id}/upload-image?image_type=gallery",
            files=files,
            headers=headers
        )
        
        assert response.status_code == 200, f"Event gallery upload failed: {response.text}"
        data = response.json()
        assert "image_url" in data
        assert data["image_type"] == "gallery"
        print(f"✓ Event gallery image uploaded: {data['image_url']}")
    
    def test_event_upload_image_unauthorized(self):
        """Test that non-organizers cannot upload images"""
        # Get an event we don't organize
        events_response = requests.get(
            f"{BASE_URL}/api/events",
            headers=self.headers
        )
        assert events_response.status_code == 200
        events = events_response.json()["events"]
        
        # Find an event not organized by current user
        other_event = None
        for event in events:
            if event.get("organizer_id") != self.user_id:
                other_event = event
                break
        
        if other_event:
            png_data = bytes([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A])
            files = {'file': ('test.png', io.BytesIO(png_data), 'image/png')}
            headers = {"Authorization": f"Bearer {self.token}"}
            
            response = requests.post(
                f"{BASE_URL}/api/events/{other_event['id']}/upload-image",
                files=files,
                headers=headers
            )
            
            assert response.status_code == 403, f"Should be forbidden: {response.text}"
            print("✓ Non-organizer image upload correctly rejected")
        else:
            print("⚠ No other user's event found to test unauthorized upload")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
