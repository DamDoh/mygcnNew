import requests
import sys
import json
from datetime import datetime

class GCNAPITester:
    def __init__(self, base_url="https://mobile-compose-hub.preview.emergentagent.com"):
        self.base_url = base_url
        self.token = None
        self.user_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None):
        """Run a single API test"""
        url = f"{self.base_url}/api/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        if self.token:
            test_headers['Authorization'] = f'Bearer {self.token}'
        if headers:
            test_headers.update(headers)

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=test_headers, timeout=30)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=test_headers, timeout=30)
            elif method == 'PATCH':
                response = requests.patch(url, json=data, headers=test_headers, timeout=30)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json() if response.content else {}
                except:
                    response_data = {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_data = response.json() if response.content else {}
                    print(f"   Error: {error_data}")
                except:
                    print(f"   Raw response: {response.text[:200]}")
                response_data = {}

            self.test_results.append({
                'name': name,
                'method': method,
                'endpoint': endpoint,
                'expected_status': expected_status,
                'actual_status': response.status_code,
                'success': success,
                'response_data': response_data if success else None
            })

            return success, response_data

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            self.test_results.append({
                'name': name,
                'method': method,
                'endpoint': endpoint,
                'expected_status': expected_status,
                'actual_status': 'ERROR',
                'success': False,
                'error': str(e)
            })
            return False, {}

    def test_root_endpoint(self):
        """Test root API endpoint"""
        return self.run_test("Root API", "GET", "", 200)

    def test_sectors_endpoint(self):
        """Test sectors endpoint"""
        return self.run_test("Get Sectors", "GET", "sectors", 200)

    def test_register(self):
        """Test user registration"""
        timestamp = datetime.now().strftime('%H%M%S')
        test_data = {
            "email": f"test_user_{timestamp}@gcntest.com",
            "password": "TestPass123!",
            "full_name": f"Test User {timestamp}",
            "sector": "B",
            "headline": "Test Business Leader",
            "country": "United States",
            "city": "New York"
        }
        
        success, response = self.run_test("User Registration", "POST", "auth/register", 200, test_data)
        if success and 'token' in response:
            self.token = response['token']
            self.user_id = response['user']['id']
            print(f"   Registered user ID: {self.user_id}")
        return success

    def test_login(self):
        """Test user login with existing credentials"""
        if not self.user_id:
            print("⚠️  Skipping login test - no registered user")
            return False
            
        # Use the same email from registration
        timestamp = datetime.now().strftime('%H%M%S')
        login_data = {
            "email": f"test_user_{timestamp}@gcntest.com",
            "password": "TestPass123!"
        }
        
        success, response = self.run_test("User Login", "POST", "auth/login", 200, login_data)
        if success and 'token' in response:
            self.token = response['token']
            print(f"   Login successful for user: {response['user']['full_name']}")
        return success

    def test_get_me(self):
        """Test get current user"""
        if not self.token:
            print("⚠️  Skipping get me test - no token")
            return False
        return self.run_test("Get Current User", "GET", "auth/me", 200)[0]

    def test_get_profile(self):
        """Test get user profile"""
        if not self.user_id:
            print("⚠️  Skipping profile test - no user ID")
            return False
        return self.run_test("Get User Profile", "GET", f"profiles/{self.user_id}", 200)[0]

    def test_create_solution(self):
        """Test creating a Living Solution"""
        if not self.token:
            print("⚠️  Skipping solution creation - no token")
            return False
            
        solution_data = {
            "title": "Test Climate Solution",
            "body": "This is a test solution for addressing climate change through cross-sector collaboration.",
            "sector_tags": ["B", "G", "E"],
            "metric_category": "economic"
        }
        
        success, response = self.run_test("Create Solution", "POST", "solutions", 200, solution_data)
        if success and 'id' in response:
            self.solution_id = response['id']
            print(f"   Created solution ID: {self.solution_id}")
        return success

    def test_get_solutions(self):
        """Test getting solutions list"""
        return self.run_test("Get Solutions", "GET", "solutions", 200)[0]

    def test_vote_on_solution(self):
        """Test voting on a solution"""
        if not hasattr(self, 'solution_id') or not self.token:
            print("⚠️  Skipping vote test - no solution or token")
            return False
            
        vote_data = {
            "solution_id": self.solution_id,
            "vote_type": "AGREE",
            "amendment_text": None
        }
        
        return self.run_test("Vote on Solution", "POST", "consensus/vote", 200, vote_data)[0]

    def test_get_feed(self):
        """Test getting feed"""
        if not self.token:
            print("⚠️  Skipping feed test - no token")
            return False
        return self.run_test("Get Feed", "GET", "feed", 200)[0]

    def test_create_feed_post(self):
        """Test creating a feed post"""
        if not self.token:
            print("⚠️  Skipping feed post creation - no token")
            return False
            
        post_data = {
            "content": "This is a test post from the GCN testing suite!",
            "post_type": "update"
        }
        
        return self.run_test("Create Feed Post", "POST", "feed/posts", 200, post_data)[0]

    def test_get_events(self):
        """Test getting events"""
        return self.run_test("Get Events", "GET", "events", 200)[0]

    def test_get_leaderboard(self):
        """Test getting leaderboard"""
        return self.run_test("Get Leaderboard", "GET", "leaderboard", 200)[0]

    def test_get_connection_suggestions(self):
        """Test getting connection suggestions"""
        if not self.token:
            print("⚠️  Skipping connection suggestions - no token")
            return False
        return self.run_test("Get Connection Suggestions", "GET", "connections/suggestions", 200)[0]

    def test_get_pulse_alerts(self):
        """Test getting AI pulse alerts"""
        if not self.token:
            print("⚠️  Skipping pulse alerts - no token")
            return False
        return self.run_test("Get Pulse Alerts", "GET", "pulse/alerts", 200)[0]

    def test_get_war_rooms(self):
        """Test getting war rooms"""
        if not self.token:
            print("⚠️  Skipping war rooms - no token")
            return False
        return self.run_test("Get War Rooms", "GET", "war-rooms", 200)[0]

def main():
    print("🚀 Starting GCN API Testing Suite")
    print("=" * 50)
    
    tester = GCNAPITester()
    
    # Test sequence
    test_sequence = [
        ("Root API", tester.test_root_endpoint),
        ("Sectors Info", tester.test_sectors_endpoint),
        ("User Registration", tester.test_register),
        ("Get Current User", tester.test_get_me),
        ("Get User Profile", tester.test_get_profile),
        ("Create Solution", tester.test_create_solution),
        ("Get Solutions", tester.test_get_solutions),
        ("Vote on Solution", tester.test_vote_on_solution),
        ("Get Feed", tester.test_get_feed),
        ("Create Feed Post", tester.test_create_feed_post),
        ("Get Events", tester.test_get_events),
        ("Get Leaderboard", tester.test_get_leaderboard),
        ("Connection Suggestions", tester.test_get_connection_suggestions),
        ("AI Pulse Alerts", tester.test_get_pulse_alerts),
        ("War Rooms", tester.test_get_war_rooms)
    ]
    
    # Run all tests
    for test_name, test_func in test_sequence:
        try:
            test_func()
        except Exception as e:
            print(f"❌ {test_name} failed with exception: {str(e)}")
    
    # Print final results
    print("\n" + "=" * 50)
    print(f"📊 Test Results: {tester.tests_passed}/{tester.tests_run} tests passed")
    print(f"Success Rate: {(tester.tests_passed/tester.tests_run)*100:.1f}%")
    
    # Save detailed results
    results_file = f"/app/test_reports/backend_api_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(results_file, 'w') as f:
        json.dump({
            'summary': {
                'total_tests': tester.tests_run,
                'passed_tests': tester.tests_passed,
                'success_rate': (tester.tests_passed/tester.tests_run)*100 if tester.tests_run > 0 else 0,
                'timestamp': datetime.now().isoformat()
            },
            'test_results': tester.test_results
        }, f, indent=2)
    
    print(f"📄 Detailed results saved to: {results_file}")
    
    return 0 if tester.tests_passed == tester.tests_run else 1

if __name__ == "__main__":
    sys.exit(main())