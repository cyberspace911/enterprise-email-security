#!/usr/bin/python3
"""
ENTERPRISE EMAIL SECURITY DASHBOARD - FIXED VERSION
"""

from flask import Flask, jsonify, render_template_string, request, Response
import sqlite3
from datetime import datetime, timedelta
import json
import os
import threading
import time
from collections import defaultdict

app = Flask(__name__)

# HTML Template
HTML_TEMPLATE = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>🛡️ Enterprise Email Security Dashboard</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css">
    <style>
        .glass { background: rgba(255, 255, 255, 0.05); backdrop-filter: blur(10px); border: 1px solid rgba(255, 255, 255, 0.1); }
        .threat-critical { background: linear-gradient(135deg, #dc2626, #7f1d1d); }
        .threat-high { background: linear-gradient(135deg, #ea580c, #7c2d12); }
        .threat-medium { background: linear-gradient(135deg, #d97706, #78350f); }
        .threat-low { background: linear-gradient(135deg, #ca8a04, #713f12); }
        .threat-clean { background: linear-gradient(135deg, #16a34a, #14532d); }
    </style>
</head>
<body class="bg-gray-900 text-white min-h-screen p-4">
    <div class="max-w-7xl mx-auto">
        <h1 class="text-3xl font-bold mb-6">
            <i class="fas fa-shield-alt text-blue-400 mr-2"></i>
            Enterprise Email Security Dashboard
        </h1>
        
        <!-- Stats -->
        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4 mb-8">
            <div class="glass p-4 rounded">
                <div class="text-2xl font-bold" id="total">0</div>
                <div class="text-gray-400">Total Emails</div>
            </div>
            <div class="glass p-4 rounded threat-clean">
                <div class="text-2xl font-bold" id="clean">0</div>
                <div class="text-gray-300">Clean</div>
            </div>
            <div class="glass p-4 rounded threat-medium">
                <div class="text-2xl font-bold" id="medium">0</div>
                <div class="text-gray-300">Medium</div>
            </div>
            <div class="glass p-4 rounded threat-high">
                <div class="text-2xl font-bold" id="high">0</div>
                <div class="text-gray-300">High</div>
            </div>
            <div class="glass p-4 rounded threat-critical">
                <div class="text-2xl font-bold" id="critical">0</div>
                <div class="text-gray-300">Critical</div>
            </div>
        </div>
        
        <!-- Recent Emails -->
        <div class="glass p-6 rounded mb-8">
            <h2 class="text-xl font-bold mb-4">Recent Emails</h2>
            <div id="emails" class="space-y-2 max-h-96 overflow-y-auto">
                Loading...
            </div>
        </div>
        
        <!-- Quick Test -->
        <div class="glass p-6 rounded">
            <h2 class="text-xl font-bold mb-4">Quick Test</h2>
            <div class="bg-gray-800 p-4 rounded font-mono text-sm">
                echo -e 'HELO test\\nMAIL FROM:<test@evil.com>\\nRCPT TO:<admin@company.com>\\nDATA\\nFrom: phishing@microsoft-support.com\\nSubject: Test\\n\\nTest\\n.\\nQUIT' | nc localhost 25
            </div>
            <button onclick="sendTest()" class="mt-4 px-4 py-2 bg-blue-600 rounded">Send Test</button>
            <div id="testResult" class="mt-2"></div>
        </div>
    </div>
    
    <script>
        async function loadData() {
            try {
                const statsRes = await fetch('/api/stats');
                const stats = await statsRes.json();
                
                document.getElementById('total').textContent = stats.total;
                document.getElementById('clean').textContent = stats.clean;
                document.getElementById('medium').textContent = stats.medium;
                document.getElementById('high').textContent = stats.high;
                document.getElementById('critical').textContent = stats.critical;
                
                const emailsRes = await fetch('/api/emails?limit=20');
                const emails = await emailsRes.json();
                
                const emailsDiv = document.getElementById('emails');
                emailsDiv.innerHTML = emails.map(email => `
                    <div class="p-3 bg-gray-800 rounded">
                        <div class="flex justify-between">
                            <div>
                                <div class="font-bold">${email.sender_email || 'Unknown'}</div>
                                <div class="text-sm text-gray-400">${email.subject || 'No subject'}</div>
                            </div>
                            <div>
                                <span class="px-2 py-1 rounded threat-${email.threat_level}">
                                    ${email.threat_level}
                                </span>
                                <div class="text-xs text-gray-400">${email.time_display || ''}</div>
                            </div>
                        </div>
                    </div>
                `).join('');
                
            } catch (error) {
                console.error('Error:', error);
            }
        }
        
        async function sendTest() {
            const resultDiv = document.getElementById('testResult');
            resultDiv.innerHTML = 'Sending test...';
            
            try {
                const res = await fetch('/api/test');
                const data = await res.json();
                resultDiv.innerHTML = data.success ? '✅ Test sent!' : '❌ Test failed';
                setTimeout(loadData, 2000);
            } catch (error) {
                resultDiv.innerHTML = '❌ Error sending test';
            }
        }
        
        setInterval(loadData, 5000);
        loadData();
    </script>
</body>
</html>'''

# Database functions
def get_db():
    conn = sqlite3.connect('/opt/enterprise_email_security/data/enterprise_emails.db')
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/stats')
def api_stats():
    try:
        conn = get_db()
        c = conn.cursor()
        
        c.execute("SELECT COUNT(*) as total FROM enterprise_emails")
        total = c.fetchone()['total']
        
        c.execute("SELECT threat_level, COUNT(*) as count FROM enterprise_emails GROUP BY threat_level")
        
        counts = {'clean': 0, 'low': 0, 'medium': 0, 'high': 0, 'critical': 0}
        for row in c.fetchall():
            level = row['threat_level']
            if level in counts:
                counts[level] = row['count']
        
        conn.close()
        
        return jsonify({
            'total': total,
            'clean': counts['clean'],
            'low': counts['low'],
            'medium': counts['medium'],
            'high': counts['high'],
            'critical': counts['critical'],
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/emails')
def api_emails():
    try:
        limit = int(request.args.get('limit', 50))
        threat_level = request.args.get('threat_level')
        
        conn = get_db()
        c = conn.cursor()
        
        query = "SELECT * FROM enterprise_emails"
        params = []
        
        if threat_level and threat_level != 'all':
            query += " WHERE threat_level = ?"
            params.append(threat_level)
        
        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)
        
        c.execute(query, params)
        
        emails = []
        for row in c.fetchall():
            email = dict(row)
            try:
                dt = datetime.fromisoformat(email['timestamp'].replace('Z', '+00:00'))
                email['time_display'] = dt.strftime('%H:%M:%S')
            except:
                email['time_display'] = email['timestamp'][11:19] if len(email['timestamp']) > 19 else email['timestamp']
            emails.append(email)
        
        conn.close()
        return jsonify(emails)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/test')
def api_test():
    """Test endpoint"""
    try:
        import subprocess
        import time
        
        test_email = """HELO test.com
MAIL FROM:<test@evil.com>
RCPT TO:<admin@company.com>
DATA
From: test@evil.com
Subject: Test Email

This is a test email.
.
QUIT"""
        
        proc = subprocess.Popen(['nc', 'localhost', '25'],
                              stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE,
                              text=True)
        
        proc.stdin.write(test_email)
        proc.stdin.close()
        time.sleep(1)
        
        return jsonify({
            'success': True,
            'message': 'Test email sent successfully'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

@app.route('/api/health')
def api_health():
    return jsonify({
        'status': 'healthy',
        'service': 'enterprise_email_security',
        'timestamp': datetime.now().isoformat()
    })

if __name__ == '__main__':
    print("="*60)
    print("🚀 ENTERPRISE EMAIL SECURITY DASHBOARD")
    print("="*60)
    print("Dashboard: http://0.0.0.0:5001")
    print("API: http://0.0.0.0:5001/api/stats")
    print("="*60)
    
    app.run(host='0.0.0.0', port=5001, debug=False)
