#!/bin/bash

echo "======================================================"
echo "   ENTERPRISE EMAIL SECURITY SYSTEM"
echo "======================================================"
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo "❌ Please run as root: sudo $0"
    exit 1
fi

# Stop services
echo "🛑 Stopping services..."
systemctl stop enterprise-email-gateway.service 2>/dev/null
systemctl stop enterprise-email-dashboard.service 2>/dev/null
pkill -f enterprise_smtp_gateway.py 2>/dev/null
pkill -f enterprise_dashboard.py 2>/dev/null
fuser -k 25/tcp 2>/dev/null
fuser -k 5001/tcp 2>/dev/null
sleep 2

# Start services
echo "🚀 Starting Enterprise SMTP Gateway..."
systemctl start enterprise-email-gateway.service
sleep 2

echo "🌐 Starting Enterprise Dashboard..."
systemctl enable enterprise-email-gateway.service 2>/dev/null
systemctl enable enterprise-email-dashboard.service 2>/dev/null
systemctl start enterprise-email-dashboard.service
sleep 3

# Check status
echo ""
echo "✅ SYSTEM STATUS:"
echo ""

if systemctl is-active --quiet enterprise-email-gateway.service; then
    echo "   🟢 SMTP GATEWAY: ACTIVE on port 25"
    echo "   📧 Accepting emails with advanced threat analysis"
else
    echo "   🔴 SMTP GATEWAY: INACTIVE"
    journalctl -u enterprise-email-gateway.service -n 10 --no-pager
fi

if systemctl is-active --quiet enterprise-email-dashboard.service; then
    echo "   🟢 DASHBOARD: ACTIVE on port 5001"
    echo "   📊 Real-time monitoring available"
else
    echo "   🔴 DASHBOARD: INACTIVE"
    journalctl -u enterprise-email-dashboard.service -n 10 --no-pager
fi

# Get IP address
IP=$(hostname -I | awk '{print $1}')
if [ -z "$IP" ]; then
    IP="127.0.0.1"
fi

echo ""
echo "🎯 ACCESS INFORMATION:"
echo ""
echo "   1. EMAIL SECURITY GATEWAY:"
echo "      Endpoint: $IP:25"
echo "      Protocol: SMTP"
echo "      Test: Send any email to this port"
echo ""
echo "   2. SECURITY DASHBOARD:"
echo "      URL: http://$IP:5001"
echo "      API: http://$IP:5001/api/stats"
echo "      Health: http://$IP:5001/api/health"
echo ""
echo "⚡ QUICK TEST COMMANDS:"
echo ""
echo "   Send phishing test:"
echo "   echo -e 'HELO test\\\\nMAIL FROM:<hacker@evil.com>\\\\nRCPT TO:<admin@company.com>\\\\nDATA\\\\nFrom: phishing@microsoft-support.com\\\\nSubject: Test\\\\n\\\\nPhishing test\\\\n.\\\\nQUIT' | nc $IP 25"
echo ""
echo "   Check dashboard:"
echo "   curl http://$IP:5001/api/stats"
echo ""
echo "   View logs:"
echo "   tail -f /opt/enterprise_email_security/logs/*.log"
echo ""
echo "======================================================"
echo "   🚀 SYSTEM READY FOR ENTERPRISE DEPLOYMENT"
echo "======================================================"

# Show recent threats
echo ""
echo "📋 RECENT THREATS (from test data):"
sqlite3 /opt/enterprise_email_security/data/enterprise_emails.db << 'SQL'
SELECT 
    time(timestamp) as time,
    substr(sender_email, 1, 25) as sender,
    substr(subject, 1, 30) as subject,
    threat_level,
    threat_score
FROM enterprise_emails 
WHERE threat_level IN ('high', 'critical')
ORDER BY timestamp DESC 
LIMIT 5;
SQL
