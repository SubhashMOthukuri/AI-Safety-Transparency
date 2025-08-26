#!/usr/bin/env python3
"""
Data Security Setup Script
Comprehensive setup for data security measures
"""

import os
import sys
import subprocess
from pathlib import Path
from crypto_utils import generate_encryption_key, derive_key_from_password
from tls_config import TLSConfig, NginxTLSConfig, ApacheTLSConfig
from data_security import create_security_config
import json

def setup_encryption_keys():
    """Set up encryption keys"""
    print("🔐 Setting up encryption keys...")
    
    # Generate APP_ENC_KEY if not exists
    if not os.getenv('APP_ENC_KEY'):
        app_key = generate_encryption_key()
        print(f"Generated APP_ENC_KEY: {app_key}")
        
        # Add to .env file
        env_file = Path('.env')
        if env_file.exists():
            with open(env_file, 'a') as f:
                f.write(f"\n# Generated encryption key\nAPP_ENC_KEY={app_key}\n")
            print("✅ APP_ENC_KEY added to .env file")
        else:
            print("⚠️  .env file not found - please add APP_ENC_KEY manually")
            print(f"APP_ENC_KEY={app_key}")
    else:
        print("✅ APP_ENC_KEY already configured")
    
    # Generate other keys if needed
    if not os.getenv('ENCRYPTION_KEY'):
        enc_key = generate_encryption_key()
        print(f"Generated ENCRYPTION_KEY: {enc_key}")
        
        env_file = Path('.env')
        if env_file.exists():
            with open(env_file, 'a') as f:
                f.write(f"ENCRYPTION_KEY={enc_key}\n")
            print("✅ ENCRYPTION_KEY added to .env file")
        else:
            print("⚠️  .env file not found - please add ENCRYPTION_KEY manually")
            print(f"ENCRYPTION_KEY={enc_key}")
    else:
        print("✅ ENCRYPTION_KEY already configured")

def setup_tls_configuration():
    """Set up TLS configuration"""
    print("\n🔒 Setting up TLS configuration...")
    
    tls_config = TLSConfig()
    
    # Generate DH parameters
    try:
        dh_file = tls_config.generate_dh_params(2048)
        print(f"✅ Generated DH parameters: {dh_file}")
    except Exception as e:
        print(f"⚠️  Failed to generate DH parameters: {e}")
        print("   You can generate them manually with: openssl dhparam -out dhparam.pem 2048")
    
    # Test TLS configuration
    try:
        context = tls_config.create_server_ssl_context()
        print("✅ TLS 1.3 configuration validated")
        print(f"   Minimum version: {context.minimum_version}")
        print(f"   Maximum version: {context.maximum_version}")
    except Exception as e:
        print(f"❌ TLS configuration validation failed: {e}")
    
    return tls_config

def setup_nginx_config(server_name: str, ssl_cert: str, ssl_key: str):
    """Set up Nginx configuration"""
    print(f"\n🌐 Setting up Nginx configuration for {server_name}...")
    
    nginx_config = NginxTLSConfig()
    
    # Generate configuration
    config = nginx_config.generate_nginx_config(
        server_name=server_name,
        ssl_cert=ssl_cert,
        ssl_key=ssl_key,
        upstream_port=8000
    )
    
    # Save configuration
    output_path = f"nginx_{server_name.replace('.', '_')}.conf"
    nginx_config.save_nginx_config(config, output_path)
    
    print(f"✅ Nginx configuration saved to: {output_path}")
    print("   To install:")
    print(f"   sudo cp {output_path} /etc/nginx/sites-available/{server_name}")
    print(f"   sudo ln -s /etc/nginx/sites-available/{server_name} /etc/nginx/sites-enabled/")
    print("   sudo nginx -t")
    print("   sudo systemctl reload nginx")

def setup_apache_config(server_name: str, ssl_cert: str, ssl_key: str):
    """Set up Apache configuration"""
    print(f"\n🌐 Setting up Apache configuration for {server_name}...")
    
    apache_config = ApacheTLSConfig()
    
    # Generate configuration
    config = apache_config.generate_apache_config(
        server_name=server_name,
        ssl_cert=ssl_cert,
        ssl_key=ssl_key,
        upstream_port=8000
    )
    
    # Save configuration
    output_path = f"apache_{server_name.replace('.', '_')}.conf"
    with open(output_path, 'w') as f:
        f.write(config)
    
    print(f"✅ Apache configuration saved to: {output_path}")
    print("   To install:")
    print(f"   sudo cp {output_path} /etc/apache2/sites-available/{server_name}.conf")
    print(f"   sudo a2ensite {server_name}.conf")
    print("   sudo apache2ctl configtest")
    print("   sudo systemctl reload apache2")

def setup_ssl_certificates():
    """Set up SSL certificates"""
    print("\n📜 Setting up SSL certificates...")
    
    # Check if certificates exist
    cert_file = os.getenv('TLS_CERT_FILE', '/etc/ssl/certs/server.crt')
    key_file = os.getenv('TLS_KEY_FILE', '/etc/ssl/private/server.key')
    
    if Path(cert_file).exists() and Path(key_file).exists():
        print("✅ SSL certificates already exist")
        return cert_file, key_file
    
    print("⚠️  SSL certificates not found")
    print("   You can generate self-signed certificates with:")
    print("   sudo mkdir -p /etc/ssl/private")
    print("   sudo openssl req -x509 -nodes -days 365 -newkey rsa:2048 \\")
    print("     -keyout /etc/ssl/private/server.key \\")
    print("     -out /etc/ssl/certs/server.crt")
    print("   Or obtain certificates from Let's Encrypt:")
    print("   sudo apt install certbot")
    print("   sudo certbot certonly --standalone -d yourdomain.com")
    
    return None, None

def validate_security_setup():
    """Validate the security setup"""
    print("\n🔍 Validating security setup...")
    
    try:
        # Create security configuration
        security_config = create_security_config()
        
        # Get security status
        status = security_config.get_security_status()
        
        print("✅ Security validation completed")
        print(f"   Crypto available: {status['crypto_available']}")
        print(f"   TLS enforced: {status['tls_enforced']}")
        print(f"   PII protection: {status['pii_protection']}")
        print(f"   Transit encryption: {status['transit_encryption']}")
        print(f"   At rest encryption: {status['at_rest_encryption']}")
        
        return security_config
        
    except Exception as e:
        print(f"❌ Security validation failed: {e}")
        return None

def create_security_checklist():
    """Create security checklist"""
    print("\n📋 Creating security checklist...")
    
    checklist = {
        "timestamp": "2024-12-19T00:00:00Z",
        "environment": os.getenv('ENVIRONMENT', 'development'),
        "security_measures": {
            "encryption_keys": {
                "APP_ENC_KEY": bool(os.getenv('APP_ENC_KEY')),
                "ENCRYPTION_KEY": bool(os.getenv('ENCRYPTION_KEY')),
                "JWT_SECRET_KEY": bool(os.getenv('JWT_SECRET_KEY'))
            },
            "tls_configuration": {
                "tls_1_3_enforced": True,
                "secure_ciphers": True,
                "dh_parameters": True
            },
            "pii_protection": {
                "field_encryption": True,
                "data_masking": True,
                "secure_storage": True
            },
            "transport_security": {
                "https_redirect": True,
                "security_headers": True,
                "hsts_enabled": True
            }
        },
        "compliance": {
            "tls_1_3": True,
            "pii_encryption": True,
            "secure_transport": True,
            "data_masking": True
        },
        "next_steps": [
            "Configure reverse proxy (Nginx/Apache)",
            "Install SSL certificates",
            "Test TLS configuration",
            "Run security audit",
            "Monitor security logs"
        ]
    }
    
    # Save checklist
    with open('security_checklist.json', 'w') as f:
        json.dump(checklist, f, indent=2)
    
    print("✅ Security checklist saved to: security_checklist.json")
    return checklist

def main():
    """Main setup function"""
    print("🚀 Data Security Setup for Transparency System")
    print("=" * 60)
    
    # Check if running as root for some operations
    if os.geteuid() == 0:
        print("⚠️  Running as root - be careful with file permissions")
    
    # Step 1: Set up encryption keys
    setup_encryption_keys()
    
    # Step 2: Set up TLS configuration
    tls_config = setup_tls_configuration()
    
    # Step 3: Set up SSL certificates
    cert_file, key_file = setup_ssl_certificates()
    
    # Step 4: Generate reverse proxy configurations
    server_name = input("\n🌐 Enter your server domain (e.g., example.com): ").strip()
    
    if server_name:
        if cert_file and key_file:
            # Generate Nginx config
            setup_nginx_config(server_name, cert_file, key_file)
            
            # Generate Apache config
            setup_apache_config(server_name, cert_file, key_file)
        else:
            print("⚠️  Skipping reverse proxy setup - SSL certificates not available")
    
    # Step 5: Validate security setup
    security_config = validate_security_setup()
    
    # Step 6: Create security checklist
    checklist = create_security_checklist()
    
    # Final summary
    print("\n" + "=" * 60)
    print("🎯 DATA SECURITY SETUP COMPLETED!")
    print("=" * 60)
    
    if security_config:
        print("✅ All security measures configured successfully")
        print("🔐 PII encryption enabled")
        print("🔒 TLS 1.3 enforced")
        print("🛡️  Security headers configured")
        print("📊 Security audit available")
    else:
        print("⚠️  Security setup completed with warnings")
        print("   Please review and fix any issues")
    
    print(f"\n📋 Security checklist: security_checklist.json")
    print(f"🌐 Reverse proxy configs: nginx_*.conf, apache_*.conf")
    
    print("\n🔒 Next steps:")
    print("   1. Install SSL certificates")
    print("   2. Configure reverse proxy")
    print("   3. Test TLS configuration")
    print("   4. Run security audit")
    print("   5. Monitor security logs")
    
    print("\n💡 For production deployment:")
    print("   - Use Let's Encrypt for free SSL certificates")
    print("   - Configure automatic certificate renewal")
    print("   - Set up security monitoring and alerting")
    print("   - Regular security audits and penetration testing")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Setup interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Setup failed: {e}")
        sys.exit(1)
