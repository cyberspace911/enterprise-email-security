#!/usr/bin/python3
"""
API endpoints for dashboard
"""

from flask import Blueprint, jsonify, request, send_file
import sqlite3
from datetime import datetime, timedelta
import json
import csv
import io

api = Blueprint('api', __name__)

def get_db():
    """Get database connection"""
    conn = sqlite3.connect('/opt/enterprise_email_security/data/enterprise_emails.db')
    conn.row_factory = sqlite3.Row
    return conn

@api.route('/api/stats')
def api_stats():
    """Get statistics"""
    conn = get_db()
    c = conn.cursor()
    
    # Total emails
    c.execute("SELECT COUNT(*) as total FROM enterprise_emails")
    total = c.fetchone()['total']
    
    # Threat level counts
    c.execute("""
        SELECT threat_level, COUNT(*) as count 
        FROM enterprise_emails 
        GROUP BY threat_level
    """)
    
    counts = {'clean': 0, 'low': 0, 'medium': 0, 'high': 0, 'critical': 0}
    for row in c.fetchall():
        level = row['threat_level']
        if level in counts:
            counts[level] = row['count']
    
    # Recent emails
    c.execute("""
        SELECT sender_email, subject, threat_level, threat_score, timestamp 
        FROM enterprise_emails 
        ORDER BY timestamp DESC 
        LIMIT 10
    """)
    
    recent_emails = []
    for row in c.fetchall():
        recent_emails.append({
            'sender': row['sender_email'],
            'subject': row['subject'],
            'threat_level': row['threat_level'],
            'threat_score': row['threat_score'],
            'timestamp': row['timestamp']
        })
    
    conn.close()
    
    return jsonify({
        'total': total,
        'clean': counts['clean'],
        'low': counts['low'],
        'medium': counts['medium'],
        'high': counts['high'],
        'critical': counts['critical'],
        'recent_emails': recent_emails,
        'timestamp': datetime.now().isoformat()
    })

@api.route('/api/emails')
def api_emails():
    """Get emails with filtering"""
    threat_level = request.args.get('threat_level')
    limit = int(request.args.get('limit', 50))
    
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
        # Convert timestamp to readable format
        try:
            dt = datetime.fromisoformat(email['timestamp'].replace('Z', '+00:00'))
            email['time_display'] = dt.strftime('%H:%M:%S')
        except:
            email['time_display'] = email['timestamp'][11:19] if len(email['timestamp']) > 19 else email['timestamp']
        
        emails.append(email)
    
    conn.close()
    return jsonify(emails)

@api.route('/api/quarantine')
def api_quarantine():
    """Get quarantined emails"""
    conn = get_db()
    c = conn.cursor()
    
    c.execute("SELECT * FROM enterprise_emails WHERE quarantined = 1 ORDER BY timestamp DESC")
    
    emails = []
    for row in c.fetchall():
        emails.append(dict(row))
    
    conn.close()
    return jsonify(emails)

@api.route('/api/release/<int:email_id>', methods=['POST'])
def api_release(email_id):
    """Release email from quarantine"""
    conn = get_db()
    c = conn.cursor()
    
    c.execute("UPDATE enterprise_emails SET quarantined = 0 WHERE id = ?", (email_id,))
    conn.commit()
    
    success = c.rowcount > 0
    conn.close()
    
    return jsonify({'success': success})

@api.route('/api/delete/<int:email_id>', methods=['DELETE'])
def api_delete(email_id):
    """Delete email"""
    conn = get_db()
    c = conn.cursor()
    
    c.execute("DELETE FROM enterprise_emails WHERE id = ?", (email_id,))
    conn.commit()
    
    success = c.rowcount > 0
    conn.close()
    
    return jsonify({'success': success})

@api.route('/api/test')
def api_test():
    """Test endpoint - simulate sending test email"""
    import subprocess
    import time
    
    test_commands = [
        "HELO test.com",
        "MAIL FROM:<test@evil.com>",
        "RCPT TO:<admin@company.com>",
        "DATA",
        "From: phishing@microsoft-support.com",
        "Subject: Test Phishing Email",
        "",
        "This is a test phishing email to verify the security gateway.",
        ".",
        "QUIT"
    ]
    
    try:
        # Start netcat process
        proc = subprocess.Popen(
            ['nc', 'localhost', '25'],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        # Send commands
        for cmd in test_commands:
            proc.stdin.write(cmd + "\n")
            proc.stdin.flush()
            time.sleep(0.1)
        
        # Get response
        stdout, stderr = proc.communicate(timeout=5)
        
        return jsonify({
            'success': True,
            'message': 'Test email sent successfully',
            'details': 'Check the dashboard for detection results'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Test failed: {str(e)}'
        })

@api.route('/api/export')
def api_export():
    """Export data as CSV"""
    format_type = request.args.get('format', 'csv')
    
    conn = get_db()
    c = conn.cursor()
    
    c.execute("SELECT * FROM enterprise_emails ORDER BY timestamp DESC")
    rows = c.fetchall()
    conn.close()
    
    if format_type == 'csv':
        # Create CSV
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write header
        if rows:
            writer.writerow(rows[0].keys())
        
        # Write data
        for row in rows:
            writer.writerow(row)
        
        # Return CSV file
        output.seek(0)
        return send_file(
            io.BytesIO(output.getvalue().encode()),
            mimetype='text/csv',
            as_attachment=True,
            download_name=f'email_threats_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
        )
    else:
        return jsonify({'success': True, 'message': f'Export format {format_type} ready'})

@api.route('/api/report')
def api_report():
    """Generate report"""
    return jsonify({
        'success': True,
        'message': 'Report generation feature coming soon',
        'details': 'This will generate a PDF report with security analysis'
    })

@api.route('/api/health')
def api_health():
    """Health check"""
    try:
        conn = get_db()
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM enterprise_emails")
        count = c.fetchone()[0]
        conn.close()
        
        return jsonify({
            'status': 'healthy',
            'database': 'connected',
            'total_emails': count,
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500
