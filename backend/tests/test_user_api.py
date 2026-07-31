from fastapi.testclient import TestClient
from app.main import app
import time

client = TestClient(app)

def test_user_flow():
    # Generate unique credentials for this test run
    unique_suffix = int(time.time())
    test_username = f"user_{unique_suffix}"
    test_email = f"user_{unique_suffix}@example.com"
    test_password = "password123"

    # 1. Register a test user
    register_payload = {
        "username": test_username,
        "email": test_email,
        "password": test_password
    }
    response = client.post("/api/users/register", json=register_payload)
    assert response.status_code == 201
    user_data = response.json()
    assert user_data["username"] == test_username
    assert user_data["email"] == test_email
    assert "id" in user_data
    
    user_id = user_data["id"]

    # 2. Try registering the same user again (should fail)
    response = client.post("/api/users/register", json=register_payload)
    assert response.status_code == 400

    # 3. Login
    login_payload = {
        "username": test_username,
        "password": test_password
    }
    response = client.post("/api/users/login", json=login_payload)
    assert response.status_code == 200
    token_data = response.json()
    assert "access_token" in token_data
    assert token_data["token_type"] == "bearer"
    token = token_data["access_token"]
    
    headers = {"Authorization": f"Bearer {token}"}

    # 4. Get Current User profile
    response = client.get("/api/users/me", headers=headers)
    assert response.status_code == 200
    profile_data = response.json()
    assert profile_data["username"] == test_username
    assert profile_data["id"] == user_id

    # 5. Read User list
    response = client.get("/api/users/", headers=headers)
    assert response.status_code == 200
    users_list = response.json()
    assert len(users_list) >= 1
    assert any(u["id"] == user_id for u in users_list)

    # 6. Read User by ID
    response = client.get(f"/api/users/{user_id}", headers=headers)
    assert response.status_code == 200
    assert response.json()["username"] == test_username

    # 7. Update User profile
    update_payload = {
        "email": f"updated_{unique_suffix}@example.com"
    }
    response = client.put(f"/api/users/{user_id}", json=update_payload, headers=headers)
    assert response.status_code == 200
    updated_data = response.json()
    assert updated_data["email"] == f"updated_{unique_suffix}@example.com"

    # 8. Delete User
    response = client.delete(f"/api/users/{user_id}", headers=headers)
    assert response.status_code == 200
    assert response.json()["id"] == user_id

    # 9. Verify user is deleted (old token is now invalid -> returns 401 Unauthorized)
    response = client.get(f"/api/users/{user_id}", headers=headers)
    assert response.status_code == 401

def test_patient_email_access_restriction():
    unique_suffix = int(time.time() * 1000)
    
    # 1. Register a doctor/admin user to create a patient
    admin_username = f"admin_{unique_suffix}"
    admin_email = f"admin_{unique_suffix}@clinic.com"
    register_payload = {
        "username": admin_username,
        "email": admin_email,
        "password": "password123"
    }
    res = client.post("/api/users/register", json=register_payload)
    assert res.status_code == 201
    
    # Login admin
    login_payload = {
        "username": admin_username,
        "password": "password123"
    }
    res = client.post("/api/users/login", json=login_payload)
    assert res.status_code == 200
    admin_token = res.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    
    # 2. Create a patient
    patient_email = f"patient_{unique_suffix}@gmail.com"
    patient_payload = {
        "name": "Test Patient",
        "email": patient_email,
        "phone": "+123456789",
        "date_of_birth": "1990-01-01",
        "gender": "male"
    }
    res = client.post("/api/patients/", json=patient_payload, headers=admin_headers)
    assert res.status_code == 201
    
    # 3. Attempt to register a User using the patient's email (should fail)
    bad_register_payload = {
        "username": f"pat_user_{unique_suffix}",
        "email": patient_email,
        "password": "password123"
    }
    res = client.post("/api/users/register", json=bad_register_payload)
    assert res.status_code == 400
    assert "registered as a patient" in res.json()["detail"]
    
    # 4. Register a normal User first, login, then add them to the patients list afterwards
    test_user_email = f"user_to_patient_{unique_suffix}@gmail.com"
    user_payload = {
        "username": f"utp_{unique_suffix}",
        "email": test_user_email,
        "password": "password123"
    }
    res = client.post("/api/users/register", json=user_payload)
    assert res.status_code == 201
    
    # Login before being added to patients table (should succeed)
    user_login_payload = {
        "username": f"utp_{unique_suffix}",
        "password": "password123"
    }
    res = client.post("/api/users/login", json=user_login_payload)
    assert res.status_code == 200
    user_token = res.json()["access_token"]
    user_headers = {"Authorization": f"Bearer {user_token}"}
    
    # Verify we can access a protected endpoint
    res = client.get("/api/users/me", headers=user_headers)
    assert res.status_code == 200
    
    # 5. Now register that user's email as a patient
    patient_payload2 = {
        "name": "User Turned Patient",
        "email": test_user_email,
        "phone": "+987654321",
        "date_of_birth": "1995-05-05",
        "gender": "female"
    }
    res = client.post("/api/patients/", json=patient_payload2, headers=admin_headers)
    assert res.status_code == 201
    
    # 6. Try to login again (should fail with 403 Forbidden)
    res = client.post("/api/users/login", json=user_login_payload)
    assert res.status_code == 403
    assert "Patients are not allowed" in res.json()["detail"]
    
    # 7. Try to call a protected endpoint with the old token (should fail with 403 Forbidden)
    res = client.get("/api/users/me", headers=user_headers)
    assert res.status_code == 403
    assert "Patients are not allowed" in res.json()["detail"]
