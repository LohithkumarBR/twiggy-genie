from backend.app.core.security import (
    generate_access_token,
    hash_access_token
)

token = generate_access_token()
hashed_token = hash_access_token(token)

print("Original Token:", token)
print("Hashed Token:", hashed_token)
print("Token Length:", len(token))
print("Hash Length:", len(hashed_token))