#!/usr/bin/env python3

import requests
import sys
import json
from datetime import datetime
from typing import Dict, Any, Optional

class RablaAutoAPITester:
    def __init__(self, base_url="https://auto-marketplace-122.preview.emergentagent.com"):
        self.base_url = base_url
        self.token = None
        self.user_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name: str, success: bool, details: str = ""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
        
        result = {
            "test": name,
            "success": success,
            "details": details,
            "timestamp": datetime.now().isoformat()
        }
        self.test_results.append(result)
        
        status = "✅ PASSED" if success else "❌ FAILED"
        print(f"{status} - {name}")
        if details:
            print(f"   Details: {details}")

    def make_request(self, method: str, endpoint: str, data: Optional[Dict] = None, 
                    expected_status: int = 200, auth_required: bool = False) -> tuple[bool, Dict]:
        """Make HTTP request and validate response"""
        url = f"{self.base_url}/api/{endpoint}"
        headers = {'Content-Type': 'application/json'}
        
        if auth_required and self.token:
            headers['Authorization'] = f'Bearer {self.token}'

        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=10)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers, timeout=10)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=10)
            else:
                return False, {"error": f"Unsupported method: {method}"}

            success = response.status_code == expected_status
            
            try:
                response_data = response.json()
            except:
                response_data = {"raw_response": response.text}

            if not success:
                response_data["status_code"] = response.status_code
                response_data["expected_status"] = expected_status

            return success, response_data

        except requests.exceptions.RequestException as e:
            return False, {"error": str(e)}

    def test_api_root(self):
        """Test API root endpoint"""
        success, response = self.make_request('GET', '')
        expected_message = "RablaAuto.ro API"
        
        if success and response.get("message") == expected_message:
            self.log_test("API Root", True, f"Message: {response.get('message')}")
            return True
        else:
            self.log_test("API Root", False, f"Response: {response}")
            return False

    def test_get_brands(self):
        """Test get car brands endpoint"""
        success, response = self.make_request('GET', 'brands')
        
        if success and "brands" in response and isinstance(response["brands"], list):
            brands_count = len(response["brands"])
            self.log_test("Get Brands", True, f"Found {brands_count} brands")
            return True
        else:
            self.log_test("Get Brands", False, f"Response: {response}")
            return False

    def test_user_registration(self):
        """Test user registration"""
        test_email = f"test_{datetime.now().strftime('%H%M%S')}@rablaauto.ro"
        registration_data = {
            "email": test_email,
            "password": "Test123456",
            "name": "Test User",
            "phone": "+40123456789"
        }
        
        success, response = self.make_request('POST', 'auth/register', registration_data, 200)
        
        if success and "access_token" in response and "user" in response:
            self.token = response["access_token"]
            self.user_id = response["user"]["user_id"]
            self.test_email = test_email
            self.log_test("User Registration", True, f"User ID: {self.user_id}")
            return True
        else:
            self.log_test("User Registration", False, f"Response: {response}")
            return False

    def test_user_login(self):
        """Test user login with registered credentials"""
        if not hasattr(self, 'test_email'):
            self.log_test("User Login", False, "No test email available - registration failed")
            return False
            
        login_data = {
            "email": self.test_email,
            "password": "Test123456"
        }
        
        success, response = self.make_request('POST', 'auth/login', login_data, 200)
        
        if success and "access_token" in response:
            self.token = response["access_token"]  # Update token
            self.log_test("User Login", True, f"Token received")
            return True
        else:
            self.log_test("User Login", False, f"Response: {response}")
            return False

    def test_get_current_user(self):
        """Test get current user endpoint"""
        success, response = self.make_request('GET', 'auth/me', auth_required=True)
        
        if success and "user_id" in response and response["user_id"] == self.user_id:
            self.log_test("Get Current User", True, f"User: {response.get('name')}")
            return True
        else:
            self.log_test("Get Current User", False, f"Response: {response}")
            return False

    def test_create_listing(self):
        """Test creating a new car listing"""
        listing_data = {
            "title": "Test BMW X5 2020",
            "description": "Mașină în stare foarte bună, întreținută regulat",
            "brand": "BMW",
            "model": "X5",
            "year": 2020,
            "price": 45000.0,
            "contact_phone": "+40123456789",
            "contact_email": self.test_email
        }
        
        success, response = self.make_request('POST', 'listings', listing_data, 200, auth_required=True)
        
        if success and "listing_id" in response:
            self.test_listing_id = response["listing_id"]
            self.log_test("Create Listing", True, f"Listing ID: {self.test_listing_id}")
            return True
        else:
            self.log_test("Create Listing", False, f"Response: {response}")
            return False

    def test_get_listings(self):
        """Test get all listings endpoint"""
        success, response = self.make_request('GET', 'listings')
        
        if success and isinstance(response, list):
            listings_count = len(response)
            self.log_test("Get Listings", True, f"Found {listings_count} listings")
            return True
        else:
            self.log_test("Get Listings", False, f"Response: {response}")
            return False

    def test_get_single_listing(self):
        """Test get single listing endpoint"""
        if not hasattr(self, 'test_listing_id'):
            self.log_test("Get Single Listing", False, "No test listing available")
            return False
            
        success, response = self.make_request('GET', f'listings/{self.test_listing_id}')
        
        if success and response.get("listing_id") == self.test_listing_id:
            # Contact info should be hidden for non-owners without payment
            contact_hidden = response.get("contact_phone") is None and response.get("contact_email") is None
            self.log_test("Get Single Listing", True, f"Contact hidden: {contact_hidden}")
            return True
        else:
            self.log_test("Get Single Listing", False, f"Response: {response}")
            return False

    def test_get_my_listings(self):
        """Test get user's own listings"""
        success, response = self.make_request('GET', 'my-listings', auth_required=True)
        
        if success and isinstance(response, list):
            my_listings_count = len(response)
            # Should have at least the test listing we created
            has_test_listing = any(l.get("listing_id") == getattr(self, 'test_listing_id', None) for l in response)
            self.log_test("Get My Listings", True, f"Found {my_listings_count} listings, includes test: {has_test_listing}")
            return True
        else:
            self.log_test("Get My Listings", False, f"Response: {response}")
            return False

    def test_update_listing(self):
        """Test updating a listing"""
        if not hasattr(self, 'test_listing_id'):
            self.log_test("Update Listing", False, "No test listing available")
            return False
            
        update_data = {
            "price": 42000.0,
            "description": "Preț redus! Mașină în stare foarte bună"
        }
        
        success, response = self.make_request('PUT', f'listings/{self.test_listing_id}', update_data, 200, auth_required=True)
        
        if success and response.get("price") == 42000.0:
            self.log_test("Update Listing", True, f"Price updated to {response.get('price')}")
            return True
        else:
            self.log_test("Update Listing", False, f"Response: {response}")
            return False

    def test_payment_checkout_creation(self):
        """Test creating payment checkout session"""
        if not hasattr(self, 'test_listing_id'):
            self.log_test("Payment Checkout", False, "No test listing available")
            return False
            
        payment_data = {
            "listing_id": self.test_listing_id,
            "origin_url": "https://auto-marketplace-122.preview.emergentagent.com"
        }
        
        success, response = self.make_request('POST', 'payments/checkout', payment_data, 200, auth_required=True)
        
        if success and "url" in response and "session_id" in response:
            self.test_session_id = response["session_id"]
            self.log_test("Payment Checkout", True, f"Session ID: {self.test_session_id}")
            return True
        else:
            self.log_test("Payment Checkout", False, f"Response: {response}")
            return False

    def test_unauthorized_access(self):
        """Test endpoints that require authentication without token"""
        # Temporarily remove token
        original_token = self.token
        self.token = None
        
        success, response = self.make_request('GET', 'auth/me', expected_status=401, auth_required=True)
        
        # Restore token
        self.token = original_token
        
        if success:  # Success means we got the expected 401
            self.log_test("Unauthorized Access", True, "Correctly rejected unauthorized request")
            return True
        else:
            self.log_test("Unauthorized Access", False, f"Response: {response}")
            return False

    def test_invalid_login(self):
        """Test login with invalid credentials"""
        invalid_login_data = {
            "email": "nonexistent@example.com",
            "password": "wrongpassword"
        }
        
        success, response = self.make_request('POST', 'auth/login', invalid_login_data, expected_status=401)
        
        if success:  # Success means we got the expected 401
            self.log_test("Invalid Login", True, "Correctly rejected invalid credentials")
            return True
        else:
            self.log_test("Invalid Login", False, f"Response: {response}")
            return False

    def run_all_tests(self):
        """Run all API tests"""
        print(f"🚀 Starting RablaAuto.ro API Tests")
        print(f"📍 Base URL: {self.base_url}")
        print("=" * 60)
        
        # Basic API tests
        self.test_api_root()
        self.test_get_brands()
        
        # Authentication tests
        self.test_user_registration()
        self.test_user_login()
        self.test_get_current_user()
        
        # Listing tests
        self.test_create_listing()
        self.test_get_listings()
        self.test_get_single_listing()
        self.test_get_my_listings()
        self.test_update_listing()
        
        # Payment tests
        self.test_payment_checkout_creation()
        
        # Security tests
        self.test_unauthorized_access()
        self.test_invalid_login()
        
        # Print summary
        print("=" * 60)
        print(f"📊 Test Results: {self.tests_passed}/{self.tests_run} passed")
        success_rate = (self.tests_passed / self.tests_run * 100) if self.tests_run > 0 else 0
        print(f"📈 Success Rate: {success_rate:.1f}%")
        
        return self.tests_passed == self.tests_run

def main():
    tester = RablaAutoAPITester()
    success = tester.run_all_tests()
    
    # Save detailed results
    with open('/app/backend_test_results.json', 'w') as f:
        json.dump({
            "summary": {
                "total_tests": tester.tests_run,
                "passed_tests": tester.tests_passed,
                "success_rate": (tester.tests_passed / tester.tests_run * 100) if tester.tests_run > 0 else 0,
                "timestamp": datetime.now().isoformat()
            },
            "test_results": tester.test_results
        }, f, indent=2)
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())