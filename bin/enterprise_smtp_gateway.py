#!/usr/bin/python3
"""
ENTERPRISE EMAIL SECURITY GATEWAY - FIXED VERSION
"""

import socket
import threading
import time
import re
import sqlite3
import json
import hashlib
from datetime import datetime
import os
import sys

print("="*60)
print("🚀 ENTERPRISE EMAIL SECURITY GATEWAY")
print("="*60)

class EnterpriseAnalyzer:
    def __init__(self):
        self.db_file = "/opt/enterprise_email_security/data/enterprise_emails.db"
        self.init_database()
        print("✅ Threat analyzer initialized")
    
    def init_database(self):
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS enterprise_emails (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                sender_email TEXT,
                sender_ip TEXT,
                recipient_email TEXT,
                subject TEXT,
                threat_score INTEGER DEFAULT 0,
                threat_level TEXT,
                quarantined BOOLEAN DEFAULT 0
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def analyze_email(self, email_data, source_ip):
        """Analyze email for threats"""
        try:
            # Extract basic information
            sender = self.extract_field(email_data, 'From')
            recipient = self.extract_field(email_data, 'To')
            subject = self.extract_field(email_data, 'Subject')
            
            # Calculate threat score
            score = 0
            email_lower = email_data.lower()
            
            # Check for phishing indicators
            phishing_keywords = ['password', 'reset', 'verify', 'account', 'suspended', 'urgent', 'click here']
            for keyword in phishing_keywords:
                if keyword in email_lower:
                    score += 15
            
            # Check suspicious domains
            if any(domain in sender.lower() for domain in ['microsoft-support', 'paypal-security', 'appleid-verify']):
                score += 40
            
            # Check for spam
            if any(word in email_lower for word in ['viagra', 'casino', 'lottery', '$$$']):
                score += 30
            
            # Determine threat level
            if score >= 80:
                level = 'critical'
                quarantined = 1
            elif score >= 60:
                level = 'high'
                quarantined = 1
            elif score >= 40:
                level = 'medium'
                quarantined = 0
            elif score >= 20:
                level = 'low'
                quarantined = 0
            else:
                level = 'clean'
                quarantined = 0
            
            # Save to database
            conn = sqlite3.connect(self.db_file)
            c = conn.cursor()
            
            c.execute('''
                INSERT INTO enterprise_emails 
                (sender_email, sender_ip, recipient_email, subject,
                 threat_score, threat_level, quarantined)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (sender[:100], source_ip, recipient[:100], subject[:200], 
                  score, level, quarantined))
            
            conn.commit()
            conn.close()
            
            print(f"📊 Analyzed: {sender[:30]} | Score: {score} | Level: {level}")
            
            return {'score': score, 'level': level, 'quarantined': bool(quarantined)}
            
        except Exception as e:
            print(f"❌ Analysis error: {e}")
            return {'score': 0, 'level': 'error', 'quarantined': False}
    
    def extract_field(self, email_text, field):
        match = re.search(f'{field}:\s*(.*?)(?:\r?\n\S|$)', email_text, re.IGNORECASE | re.DOTALL)
        if match:
            return match.group(1).strip()
        return ''

class EnterpriseSMTPGateway:
    def __init__(self, host='0.0.0.0', port=25):
        self.host = host
        self.port = port
        self.analyzer = EnterpriseAnalyzer()
    
    def handle_client(self, client_sock, addr):
        client_ip = addr[0]
        
        try:
            client_sock.send(b"220 mail.enterprise-security.com ESMTP\r\n")
            
            email_data = b""
            in_data = False
            
            while True:
                try:
                    data = client_sock.recv(4096)
                    if not data:
                        break
                    
                    if b'DATA' in data.upper() and not in_data:
                        in_data = True
                        client_sock.send(b"354 Start mail input; end with <CRLF>.<CRLF>\r\n")
                    
                    email_data += data
                    
                    if in_data and b'\r\n.\r\n' in email_data:
                        break
                        
                except:
                    break
            
            if email_data:
                try:
                    email_text = email_data.decode('utf-8', errors='ignore')
                    result = self.analyzer.analyze_email(email_text, client_ip)
                    
                    if result['quarantined']:
                        response = f"550 Message quarantined - Threat detected (Score: {result['score']})\r\n"
                    else:
                        response = f"250 OK - Message analyzed (Score: {result['score']})\r\n"
                    
                    client_sock.send(response.encode())
                except Exception as e:
                    print(f"❌ Processing error: {e}")
                    client_sock.send(b"250 OK - Message accepted\r\n")
            
            client_sock.send(b"221 Bye\r\n")
            
        except Exception as e:
            print(f"⚠️ Client error: {e}")
        finally:
            client_sock.close()
    
    def start(self):
        """Start server with port conflict handling"""
        retry_count = 0
        max_retries = 5
        
        while retry_count < max_retries:
            try:
                server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                server.settimeout(30)
                
                server.bind((self.host, self.port))
                server.listen(50)
                
                print(f"✅ SMTP Gateway ACTIVE on port {self.port}")
                print("="*60)
                print("📧 Ready to accept emails...")
                print("="*60)
                
                while True:
                    try:
                        client_sock, addr = server.accept()
                        client_sock.settimeout(30)
                        thread = threading.Thread(target=self.handle_client, args=(client_sock, addr))
                        thread.daemon = True
                        thread.start()
                    except socket.timeout:
                        continue
                    except KeyboardInterrupt:
                        print("\n🛑 Shutting down gateway...")
                        break
                    except Exception as e:
                        print(f"⚠️ Accept error: {e}")
                        continue
                        
                break
                
            except OSError as e:
                if "Address already in use" in str(e):
                    retry_count += 1
                    print(f"⚠️ Port {self.port} busy, retrying {retry_count}/{max_retries}...")
                    time.sleep(2)
                    
                    # Kill any process using port 25
                    os.system(f"fuser -k {self.port}/tcp 2>/dev/null")
                    time.sleep(1)
                    
                    if retry_count == max_retries:
                        print(f"❌ Failed to bind port {self.port}")
                        print("Try: sudo systemctl stop postfix")
                        print("Or: sudo fuser -k 25/tcp")
                        break
                else:
                    print(f"❌ Server error: {e}")
                    break
            except Exception as e:
                print(f"❌ Server error: {e}")
                break
            finally:
                if 'server' in locals():
                    server.close()

if __name__ == "__main__":
    gateway = EnterpriseSMTPGateway(host='0.0.0.0', port=25)
    gateway.start()
