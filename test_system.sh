#!/bin/bash

echo "🧪 TESTING ENTERPRISE EMAIL SECURITY SYSTEM"
echo "=========================================="

IP=${1:-"localhost"}

# Test 1: Check if services are running
echo ""
echo "1. Checking services..."
if systemctl is-active --quiet enterprise-email-gateway.service; then
    echo "   ✅ SMTP Gateway: Running"
else
    echo "   ❌ SMTP Gateway: Not running"
fi

if systemctl is-active --quiet enterprise-email-dashboard.service; then
    echo "   ✅ Dashboard: Running"
else
    echo "   ❌ Dashboard: Not running"
fi

# Test 2: Check ports
echo ""
echo "2. Checking ports..."
if netstat -tln | grep -q ':25 '; then
    echo "   ✅ Port 25 (SMTP): Listening"
else
    echo "   ❌ Port 25: Not listening"
fi

if netstat -tln | grep -q ':5001 '; then
    echo "   ✅ Port 5001 (Dashboard): Listening"
else
    echo "   ❌ Port 5001: Not listening"
fi

# Test 3: Test database
echo ""
echo "3. Testing database..."
COUNT=$(sqlite3 /opt/enterprise_email_security/data/enterprise_emails.db "SELECT COUNT(*) FROM enterprise_emails;" 2>/dev/null || echo "0")
echo "   ✅ Emails in database: $COUNT"

# Test 4: Send test email
echo ""
echo "4. Sending test email..."
cat > /tmp/test_email.txt << 'EMAIL'
HELO test.com
MAIL FROM:<test@evil-enterprise.com>
RCPT TO:<admin@company.com>
DATA
From: test@evil-enterprise.com
Subject: Security System Test
This is a test email for the enterprise security system.

The system should analyze this email and assign a threat score.
.
QUIT
EMAIL

echo "   Sending to $IP:25..."
timeout 5 nc $IP 25 < /tmp/test_email.txt && echo "   ✅ Test email sent" || echo "   ❌ Failed to send test email"

# Test 5: Check API
echo ""
echo "5. Testing dashboard API..."
sleep 2
if curl -s http://$IP:5001/api/health | grep -q '"status":"healthy"'; then
    echo "   ✅ API: Healthy"
else
    echo "   ❌ API: Not responding"
fi

# Test 6: Get statistics
echo ""
echo "6. Getting statistics..."
STATS=$(curl -s http://$IP:5001/api/stats)
TOTAL=$(echo "$STATS" | grep -o '"total":[0-9]*' | cut -d: -f2)
echo "   ✅ Total emails processed: ${TOTAL:-0}"

echo ""
echo "=========================================="
echo "✅ SYSTEM TEST COMPLETE"
echo ""
echo "Dashboard: http://$IP:5001"
echo "SMTP Server: $IP:25"
echo ""
echo "To send a phishing test:"
echo "./send_phishing_test.sh $IP"
echo ""
echo "To monitor logs:"
echo "tail -f /opt/enterprise_email_security/logs/*.log"
