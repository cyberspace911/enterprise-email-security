#!/bin/bash

IP=${1:-"localhost"}

echo "🔥 SENDING PHISHING ATTACK TEST to $IP:25"
echo "=========================================="

cat > /tmp/phishing_attack.txt << 'ATTACK'
HELO evil-enterprise.com
MAIL FROM:<hacker@kali-linux.org>
RCPT TO:<victim@company.com>
DATA
From: security@microsoft-support.com
To: victim@company.com
Subject: URGENT: Your Microsoft Account Will Be Suspended

Dear Microsoft User,

We have detected suspicious activity on your Microsoft account.

Your account will be suspended within 24 hours unless you verify your identity immediately.

CLICK HERE TO VERIFY NOW:
http://microsoft-support.com/verify?user=victim&token=evil123

This is an automated security message from Microsoft.

Microsoft Security Team
.
QUIT
ATTACK

echo "Sending phishing email..."
nc $IP 25 < /tmp/phishing_attack.txt

echo ""
echo "✅ Phishing attack sent!"
echo ""
echo "Check the dashboard for detection results:"
echo "http://$IP:5001"
echo ""
echo "Or check the database:"
echo "sqlite3 /opt/enterprise_email_security/data/enterprise_emails.db \\"
echo "  \"SELECT sender_email, subject, threat_score, threat_level FROM enterprise_emails ORDER BY timestamp DESC LIMIT 3;\""
