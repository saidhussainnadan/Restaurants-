import requests
import urllib3

# Disable SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

url = "https://graph.facebook.com/v18.0/1026488553890521/messages"
headers = {
    "Authorization": "Bearer EAATgLjGOjIMBRXTGJTzg3CMiGm9OMNn3VTGlvaZBm2xQX2yCwoITLs9F3LaOCFKkMBj6X0w9sQQrCDsBsD86bufETj2wfAs3xS7ud4EEnFdAesVfpIhfX9ga03fCxYislq4hWDUXevAJGZAr2CDWIjfx1dbuQOLXmLuD4dsSxvngqkmFni8w0WRav4JLqtEBBaKGj7VTbk2zVxg1xhlQ3Oc6lWKbd1lTuYDBs2T3i6LtLrKVtxCyG6CQJ7oRLs0QfpOQoAjr1JfPv8sRDQqqR9Tm4VUPC8c1dzywZDZD",
    "Content-Type": "application/json"
}
payload = {
    "messaging_product": "whatsapp",
    "recipient_type": "individual",
    "to": "923059183196",
    "type": "text",
    "text": {"body": "Test from Python script"}
}

print("Testing with SSL verification ON...")
try:
    response = requests.post(url, headers=headers, json=payload, timeout=30)
    print(f"Status: {response.status_code}")
    print(f"Response: {response.text[:500]}")
except Exception as e:
    print(f"FAILED with SSL verify: {e}")

print("\nTesting with SSL verification OFF...")
try:
    response = requests.post(url, headers=headers, json=payload, timeout=30, verify=False)
    print(f"Status: {response.status_code}")
    print(f"Response: {response.text[:500]}")
except Exception as e:
    print(f"FAILED without SSL verify: {e}")

print("\nTesting with HTTP instead of HTTPS...")
try:
    response = requests.post(url.replace("https://", "http://"), headers=headers, json=payload, timeout=30)
    print(f"Status: {response.status_code}")
    print(f"Response: {response.text[:500]}")
except Exception as e:
    print(f"FAILED with HTTP: {e}")