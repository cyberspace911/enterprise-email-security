# Enterprise Email Security System

email security gateway with SMTP server, threat detection, and monitoring dashboard.

## ✅ WORKING COMPONENTS

| Component | File | Description |
|-----------|------|-------------|
| SMTP Gateway | `bin/enterprise_smtp_gateway.py` | Listens on port 25, analyzes emails |
| Dashboard | `bin/enterprise_dashboard.py` | Web UI on port 5001 |
| API | `bin/dashboard_api.py` | JSON endpoints for stats |
| Database | `data/enterprise_emails.db` | SQLite with 513 processed emails |
| SSL | `ssl/cert.pem`, `ssl/key.pem` | Certificates for HTTPS |

## 📁 FILE STRUCTURE
enterprise-email-security/
├── bin/
│ ├── enterprise_smtp_gateway.py # SMTP server
│ ├── enterprise_dashboard.py # Web dashboard
│ └── dashboard_api.py # API endpoints
├── data/
│ └── enterprise_emails.db # Database (513 emails)
├── ssl/
│ ├── cert.pem # SSL certificate
│ └── key.pem # SSL private key
├── logs/ # Empty (for future use)
├── start_enterprise.sh # Start script
├── test_system.sh # Test script
└── send_phishing_test.sh # Phishing simulator


## 🔧 QUICK START

```bash
# Install dependencies
sudo apt update
sudo apt install -y python3 python3-pip sqlite3 netcat-openbsd curl
pip3 install flask flask-cors aiosmtpd

# Start the system
sudo ./start_enterprise.sh
📊 USAGE
Start System
bash
sudo ./start_enterprise.sh
Test System
bash
sudo ./test_system.sh
Send Phishing Test
bash
./send_phishing_test.sh localhost
Access Points

SMTP Server:    localhost:25
Dashboard:      http://localhost:5001
API Stats:      http://localhost:5001/api/stats
API Health:     http://localhost:5001/api/health
Manual Email Test
bash
echo -e 'HELO test\nMAIL FROM:<test@evil.com>\nRCPT TO:<admin@company.com>\nDATA\nFrom: test@evil.com\nSubject: Test\n\nTest\n.\nQUIT' | nc localhost 25
🔍 DATABASE
bash
# View database
sqlite3 data/enterprise_emails.db

# Count emails
SELECT COUNT(*) FROM enterprise_emails;

# View recent threats
SELECT timestamp, sender_email, subject, threat_score, threat_level 
FROM enterprise_emails 
ORDER BY timestamp DESC LIMIT 5;
📝 NOTES
Run as root (required for port 25)

Database: 513 emails processed in testing

SSL certificates included


Tested on Ubuntu 20.04/22.04
