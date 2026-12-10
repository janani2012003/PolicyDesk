

\# Day 8 - Identity: Passwords, Sessions and Roles



\## 1. Password Security

\- Passwords are stored as salted hashes using `hashlib.scrypt`.

\- A random salt is generated for every password.

\- Plaintext passwords are never stored.

\- `hmac.compare\_digest()` is used for secure password comparison.



\## 2. Login Protection

\- The system allows a maximum of 5 failed login attempts.

\- After 5 failed attempts, the account is locked for 15 minutes.

\- The same error message is returned for an unknown email, incorrect password, or locked account.

\- A dummy password hash is used for unknown email addresses to reduce timing differences.



\## 3. Session and JWT Security

\- JSON Web Tokens are signed using HS256.

\- Tokens include user identity and expiration time.

\- Expired or invalid tokens are rejected.

\- The user is checked against the database on every token validation.



\## 4. Role-Based Access Control

\- The system supports employee, support, and admin roles.

\- `require\_role()` checks whether a user has permission to perform an action.

\- Unauthorized access raises a Forbidden error.



\## 5. Security Testing

The following tests were executed:



\- Salted password hashing and verification.

\- Same error for wrong password and unknown email.

\- Account lock after five failed attempts.

\- JWT token validation and expiration.

\- Role-based access checks.



\*\*Final result: 5 passed.\*\*



\## 6. Break-It Exercise

The account-lock condition was temporarily changed from:



`if correct and not locked:`



to:



`if correct:`



The account-lock test failed as expected because a locked account could log in with the correct password.



The original condition was restored, and all 5 tests passed again.



\## 7. Security Conclusion

Day 8 demonstrates secure password storage, login attempt protection, JWT session validation, and role-based access control.



