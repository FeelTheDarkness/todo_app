#!/usr/bin/env python3

import requests
import sys
import json
from datetime import datetime, timedelta
import uuid

class TaskFlowAPITester:
    def __init__(self, base_url="https://taskflow-992.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.token = None
        self.user_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.created_resources = {
            'projects': [],
            'tasks': []
        }

    def log_test(self, name, success, details=""):
        """Log test results"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name} - PASSED {details}")
        else:
            print(f"❌ {name} - FAILED {details}")
        return success

    def make_request(self, method, endpoint, data=None, expected_status=200):
        """Make HTTP request with proper headers"""
        url = f"{self.api_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}
        
        if self.token:
            headers['Authorization'] = f'Bearer {self.token}'

        try:
            if method == 'GET':
                response = requests.get(url, headers=headers)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers)
            else:
                return False, {"error": f"Unsupported method: {method}"}

            success = response.status_code == expected_status
            
            try:
                response_data = response.json()
            except:
                response_data = {"raw_response": response.text}

            return success, response_data

        except Exception as e:
            return False, {"error": str(e)}

    def test_user_registration(self):
        """Test user registration"""
        test_email = f"test_{uuid.uuid4().hex[:8]}@example.com"
        test_data = {
            "name": "John Doe",
            "email": test_email,
            "password": "password123"
        }
        
        success, response = self.make_request('POST', 'auth/register', test_data, 200)
        
        if success and 'access_token' in response:
            self.token = response['access_token']
            self.user_id = response['user']['id']
            return self.log_test("User Registration", True, f"- Token received, User ID: {self.user_id}")
        else:
            return self.log_test("User Registration", False, f"- {response}")

    def test_user_login(self):
        """Test user login with existing credentials"""
        # First register a user
        test_email = f"login_test_{uuid.uuid4().hex[:8]}@example.com"
        register_data = {
            "name": "Login Test User",
            "email": test_email,
            "password": "password123"
        }
        
        # Register
        success, _ = self.make_request('POST', 'auth/register', register_data, 200)
        if not success:
            return self.log_test("User Login Setup", False, "- Failed to register test user")
        
        # Now test login
        login_data = {
            "email": test_email,
            "password": "password123"
        }
        
        success, response = self.make_request('POST', 'auth/login', login_data, 200)
        
        if success and 'access_token' in response:
            return self.log_test("User Login", True, "- Login successful")
        else:
            return self.log_test("User Login", False, f"- {response}")

    def test_get_current_user(self):
        """Test getting current user info"""
        success, response = self.make_request('GET', 'auth/me', expected_status=200)
        
        if success and 'id' in response:
            return self.log_test("Get Current User", True, f"- User: {response.get('name', 'Unknown')}")
        else:
            return self.log_test("Get Current User", False, f"- {response}")

    def test_create_project(self):
        """Test project creation"""
        project_data = {
            "name": f"Test Project {uuid.uuid4().hex[:6]}",
            "color": "#3b82f6"
        }
        
        success, response = self.make_request('POST', 'projects', project_data, 200)
        
        if success and 'id' in response:
            self.created_resources['projects'].append(response['id'])
            return self.log_test("Create Project", True, f"- Project ID: {response['id']}")
        else:
            return self.log_test("Create Project", False, f"- {response}")

    def test_get_projects(self):
        """Test getting user projects"""
        success, response = self.make_request('GET', 'projects', expected_status=200)
        
        if success and isinstance(response, list):
            return self.log_test("Get Projects", True, f"- Found {len(response)} projects")
        else:
            return self.log_test("Get Projects", False, f"- {response}")

    def test_create_task(self):
        """Test task creation"""
        # Create a project first if none exists
        if not self.created_resources['projects']:
            self.test_create_project()
        
        task_data = {
            "content": f"Test Task {uuid.uuid4().hex[:6]}",
            "priority": 2,
            "due_date": (datetime.now() + timedelta(days=1)).isoformat(),
            "project_id": self.created_resources['projects'][0] if self.created_resources['projects'] else None
        }
        
        success, response = self.make_request('POST', 'tasks', task_data, 200)
        
        if success and 'id' in response:
            self.created_resources['tasks'].append(response['id'])
            return self.log_test("Create Task", True, f"- Task ID: {response['id']}")
        else:
            return self.log_test("Create Task", False, f"- {response}")

    def test_get_tasks(self):
        """Test getting tasks with different views"""
        # Test inbox view
        success, response = self.make_request('GET', 'tasks', expected_status=200)
        inbox_success = success and isinstance(response, list)
        self.log_test("Get Tasks (Inbox)", inbox_success, f"- Found {len(response) if success else 0} tasks")
        
        # Test today view
        success, response = self.make_request('GET', 'tasks?view=today', expected_status=200)
        today_success = success and isinstance(response, list)
        self.log_test("Get Tasks (Today)", today_success, f"- Found {len(response) if success else 0} tasks")
        
        # Test upcoming view
        success, response = self.make_request('GET', 'tasks?view=upcoming', expected_status=200)
        upcoming_success = success and isinstance(response, list)
        self.log_test("Get Tasks (Upcoming)", upcoming_success, f"- Found {len(response) if success else 0} tasks")
        
        return inbox_success and today_success and upcoming_success

    def test_toggle_task_completion(self):
        """Test toggling task completion status"""
        if not self.created_resources['tasks']:
            self.test_create_task()
        
        if not self.created_resources['tasks']:
            return self.log_test("Toggle Task Completion", False, "- No tasks available")
        
        task_id = self.created_resources['tasks'][0]
        success, response = self.make_request('POST', f'tasks/{task_id}/toggle', expected_status=200)
        
        if success and 'is_completed' in response:
            return self.log_test("Toggle Task Completion", True, f"- Task completed: {response['is_completed']}")
        else:
            return self.log_test("Toggle Task Completion", False, f"- {response}")

    def test_update_task(self):
        """Test updating task"""
        if not self.created_resources['tasks']:
            self.test_create_task()
        
        if not self.created_resources['tasks']:
            return self.log_test("Update Task", False, "- No tasks available")
        
        task_id = self.created_resources['tasks'][0]
        update_data = {
            "content": "Updated Task Content",
            "priority": 1
        }
        
        success, response = self.make_request('PUT', f'tasks/{task_id}', update_data, 200)
        
        if success and response.get('content') == update_data['content']:
            return self.log_test("Update Task", True, "- Task updated successfully")
        else:
            return self.log_test("Update Task", False, f"- {response}")

    def test_delete_task(self):
        """Test deleting task"""
        # Create a task specifically for deletion
        task_data = {
            "content": "Task to be deleted",
            "priority": 4
        }
        
        success, response = self.make_request('POST', 'tasks', task_data, 200)
        if not success:
            return self.log_test("Delete Task Setup", False, "- Failed to create task for deletion")
        
        task_id = response['id']
        success, response = self.make_request('DELETE', f'tasks/{task_id}', expected_status=200)
        
        if success and response.get('message'):
            return self.log_test("Delete Task", True, "- Task deleted successfully")
        else:
            return self.log_test("Delete Task", False, f"- {response}")

    def test_authentication_protection(self):
        """Test that protected routes require authentication"""
        # Save current token
        original_token = self.token
        self.token = None
        
        # Try to access protected route without token
        success, response = self.make_request('GET', 'projects', expected_status=401)
        auth_required = not success  # Should fail without token
        
        # Restore token
        self.token = original_token
        
        return self.log_test("Authentication Protection", auth_required, "- Protected routes require auth")

    def test_invalid_credentials(self):
        """Test login with invalid credentials"""
        invalid_data = {
            "email": "nonexistent@example.com",
            "password": "wrongpassword"
        }
        
        success, response = self.make_request('POST', 'auth/login', invalid_data, 401)
        
        if not success:  # Should fail with 401
            return self.log_test("Invalid Credentials", True, "- Correctly rejected invalid login")
        else:
            return self.log_test("Invalid Credentials", False, "- Should have rejected invalid login")

    def run_all_tests(self):
        """Run all API tests"""
        print("🚀 Starting TaskFlow API Tests")
        print("=" * 50)
        
        # Authentication tests
        print("\n📝 Authentication Tests:")
        self.test_user_registration()
        self.test_user_login()
        self.test_get_current_user()
        self.test_authentication_protection()
        self.test_invalid_credentials()
        
        # Project tests
        print("\n📁 Project Tests:")
        self.test_create_project()
        self.test_get_projects()
        
        # Task tests
        print("\n✅ Task Tests:")
        self.test_create_task()
        self.test_get_tasks()
        self.test_toggle_task_completion()
        self.test_update_task()
        self.test_delete_task()
        
        # Summary
        print("\n" + "=" * 50)
        print(f"📊 Test Results: {self.tests_passed}/{self.tests_run} tests passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed!")
            return 0
        else:
            print(f"⚠️  {self.tests_run - self.tests_passed} tests failed")
            return 1

def main():
    tester = TaskFlowAPITester()
    return tester.run_all_tests()

if __name__ == "__main__":
    sys.exit(main())