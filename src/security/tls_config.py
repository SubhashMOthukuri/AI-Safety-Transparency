#!/usr/bin/env python3
"""
TLS Configuration for Reverse Proxy
Enforces TLS 1.3 and secure transport settings
"""

import ssl
import socket
from typing import Dict, Any, Optional, List
import logging
from pathlib import Path
import os

logger = logging.getLogger(__name__)

class TLSConfig:
    """TLS configuration manager for secure transport"""
    
    def __init__(self):
        self.min_tls_version = ssl.TLSVersion.TLSv1_3
        self.cipher_suites = self._get_secure_cipher_suites()
        self.cert_paths = self._get_cert_paths()
    
    def _get_secure_cipher_suites(self) -> List[str]:
        """Get list of secure cipher suites"""
        return [
            # TLS 1.3 cipher suites (only these are allowed)
            'TLS_AES_256_GCM_SHA384',
            'TLS_CHACHA20_POLY1305_SHA256',
            'TLS_AES_128_GCM_SHA256',
            
            # Fallback for older clients (if needed)
            'ECDHE-RSA-AES256-GCM-SHA384',
            'ECDHE-RSA-AES128-GCM-SHA256',
            'ECDHE-RSA-CHACHA20-POLY1305'
        ]
    
    def _get_cert_paths(self) -> Dict[str, str]:
        """Get certificate file paths from environment"""
        return {
            'cert_file': os.getenv('TLS_CERT_FILE', '/etc/ssl/certs/server.crt'),
            'key_file': os.getenv('TLS_KEY_FILE', '/etc/ssl/private/server.key'),
            'ca_file': os.getenv('TLS_CA_FILE', '/etc/ssl/certs/ca-bundle.crt'),
            'dh_param_file': os.getenv('TLS_DH_PARAM_FILE', '/etc/ssl/dhparam.pem')
        }
    
    def create_ssl_context(self, 
                          verify_mode: ssl.VerifyMode = ssl.VerifyMode.CERT_REQUIRED,
                          check_hostname: bool = True) -> ssl.SSLContext:
        """
        Create secure SSL context with TLS 1.3 enforcement
        
        Args:
            verify_mode: SSL verification mode
            check_hostname: Whether to check hostname
            
        Returns:
            Configured SSL context
        """
        try:
            # Create SSL context with TLS 1.3
            context = ssl.SSLContext(ssl.PROTOCOL_TLS)
            
            # Enforce minimum TLS version
            context.minimum_version = self.min_tls_version
            context.maximum_version = ssl.TLSVersion.TLSv1_3
            
            # Set secure cipher suites
            context.set_ciphers(':'.join(self.cipher_suites))
            
            # Security options
            context.options |= ssl.OP_NO_SSLv2      # Disable SSLv2
            context.options |= ssl.OP_NO_SSLv3      # Disable SSLv3
            context.options |= ssl.OP_NO_TLSv1      # Disable TLS 1.0
            context.options |= ssl.OP_NO_TLSv1_1    # Disable TLS 1.1
            context.options |= ssl.OP_NO_TLSv1_2    # Disable TLS 1.2 (optional, for strict TLS 1.3)
            context.options |= ssl.OP_NO_COMPRESSION # Disable compression (CRIME attack protection)
            context.options |= ssl.OP_SINGLE_DH_USE  # Use fresh DH parameters
            context.options |= ssl.OP_SINGLE_ECDH_USE # Use fresh ECDH parameters
            
            # Verification settings
            context.verify_mode = verify_mode
            context.check_hostname = check_hostname
            
            # Load certificates if available
            self._load_certificates(context)
            
            # Set default verify paths
            context.load_default_certs(ssl.Purpose.SERVER_AUTH)
            
            logger.info("✅ SSL context created with TLS 1.3 enforcement")
            return context
            
        except Exception as e:
            logger.error(f"❌ Failed to create SSL context: {e}")
            raise
    
    def _load_certificates(self, context: ssl.SSLContext):
        """Load SSL certificates and keys"""
        try:
            cert_file = self.cert_paths['cert_file']
            key_file = self.cert_paths['key_file']
            
            if Path(cert_file).exists() and Path(key_file).exists():
                context.load_cert_chain(cert_file, key_file)
                logger.info(f"✅ Loaded SSL certificate: {cert_file}")
            else:
                logger.warning(f"⚠️  SSL certificate files not found: {cert_file}, {key_file}")
                
        except Exception as e:
            logger.warning(f"⚠️  Failed to load SSL certificates: {e}")
    
    def create_client_ssl_context(self) -> ssl.SSLContext:
        """Create SSL context for client connections"""
        return self.create_ssl_context(
            verify_mode=ssl.VerifyMode.CERT_REQUIRED,
            check_hostname=True
        )
    
    def create_server_ssl_context(self) -> ssl.SSLContext:
        """Create SSL context for server connections"""
        return self.create_ssl_context(
            verify_mode=ssl.VerifyMode.CERT_REQUIRED,
            check_hostname=False  # Server doesn't check client hostname
        )
    
    def verify_tls_version(self, hostname: str, port: int = 443) -> Dict[str, Any]:
        """
        Verify TLS version and security settings of a remote host
        
        Args:
            hostname: Host to check
            port: Port to check
            
        Returns:
            Dictionary with verification results
        """
        try:
            # Create socket
            sock = socket.create_connection((hostname, port), timeout=10)
            
            # Wrap with SSL
            context = self.create_client_ssl_context()
            ssl_sock = context.wrap_socket(sock, server_hostname=hostname)
            
            # Get connection info
            cipher = ssl_sock.cipher()
            version = ssl_sock.version()
            cert = ssl_sock.getpeercert()
            
            ssl_sock.close()
            
            result = {
                'hostname': hostname,
                'port': port,
                'tls_version': version,
                'cipher_suite': cipher[0] if cipher else None,
                'key_exchange': cipher[1] if cipher else None,
                'encryption': cipher[2] if cipher else None,
                'certificate': {
                    'subject': dict(x[0] for x in cert['subject']) if cert else None,
                    'issuer': dict(x[0] for x in cert['issuer']) if cert else None,
                    'version': cert.get('version') if cert else None,
                    'serial_number': cert.get('serialNumber') if cert else None,
                    'not_before': cert.get('notBefore') if cert else None,
                    'not_after': cert.get('notAfter') if cert else None,
                },
                'tls_1_3_compliant': version.startswith('TLSv1.3'),
                'secure_cipher': cipher[0] in self.cipher_suites if cipher else False
            }
            
            logger.info(f"✅ TLS verification completed for {hostname}:{port}")
            return result
            
        except Exception as e:
            logger.error(f"❌ TLS verification failed for {hostname}:{port}: {e}")
            return {
                'hostname': hostname,
                'port': port,
                'error': str(e),
                'tls_1_3_compliant': False,
                'secure_cipher': False
            }
    
    def generate_dh_params(self, bits: int = 2048) -> str:
        """
        Generate Diffie-Hellman parameters
        
        Args:
            bits: Key size in bits
            
        Returns:
            Path to generated DH parameters file
        """
        try:
            import subprocess
            
            dh_file = self.cert_paths['dh_param_file']
            dh_dir = Path(dh_file).parent
            
            # Create directory if it doesn't exist
            dh_dir.mkdir(parents=True, exist_ok=True)
            
            # Generate DH parameters using OpenSSL
            cmd = ['openssl', 'dhparam', '-out', dh_file, str(bits)]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            
            if result.returncode == 0:
                logger.info(f"✅ Generated DH parameters: {dh_file}")
                return dh_file
            else:
                logger.error(f"❌ Failed to generate DH parameters: {result.stderr}")
                raise RuntimeError(f"OpenSSL command failed: {result.stderr}")
                
        except Exception as e:
            logger.error(f"❌ Failed to generate DH parameters: {e}")
            raise
    
    def get_security_headers(self) -> Dict[str, str]:
        """Get security headers for HTTP responses"""
        return {
            'Strict-Transport-Security': 'max-age=31536000; includeSubDomains; preload',
            'X-Content-Type-Options': 'nosniff',
            'X-Frame-Options': 'DENY',
            'X-XSS-Protection': '1; mode=block',
            'Referrer-Policy': 'strict-origin-when-cross-origin',
            'Content-Security-Policy': "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'",
            'Permissions-Policy': 'geolocation=(), microphone=(), camera=()',
            'Cross-Origin-Embedder-Policy': 'require-corp',
            'Cross-Origin-Opener-Policy': 'same-origin',
            'Cross-Origin-Resource-Policy': 'same-origin'
        }

class NginxTLSConfig:
    """Nginx-specific TLS configuration"""
    
    def __init__(self):
        self.tls_config = TLSConfig()
    
    def generate_nginx_config(self, 
                            server_name: str,
                            ssl_cert: str,
                            ssl_key: str,
                            upstream_port: int = 8000) -> str:
        """
        Generate Nginx configuration with TLS 1.3 enforcement
        
        Args:
            server_name: Server name for the site
            ssl_cert: Path to SSL certificate
            ssl_key: Path to SSL private key
            upstream_port: Port for upstream application
            
        Returns:
            Nginx configuration string
        """
        config = f"""
# Nginx configuration with TLS 1.3 enforcement
server {{
    listen 80;
    server_name {server_name};
    
    # Redirect HTTP to HTTPS
    return 301 https://$server_name$request_uri;
}}

server {{
    listen 443 ssl http2;
    server_name {server_name};
    
    # SSL Configuration
    ssl_certificate {ssl_cert};
    ssl_certificate_key {ssl_key};
    
    # TLS 1.3 only
    ssl_protocols TLSv1.3;
    
    # Secure cipher suites
    ssl_ciphers ECDHE-RSA-AES256-GCM-SHA384:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-RSA-CHACHA20-POLY1305;
    ssl_prefer_server_ciphers off;
    
    # SSL session settings
    ssl_session_timeout 1d;
    ssl_session_cache shared:SSL:50m;
    ssl_session_tickets off;
    
    # OCSP Stapling
    ssl_stapling on;
    ssl_stapling_verify on;
    ssl_trusted_certificate /etc/ssl/certs/ca-bundle.crt;
    resolver 8.8.8.8 8.8.4.4 valid=300s;
    resolver_timeout 5s;
    
    # Security headers
    add_header Strict-Transport-Security "max-age=63072000" always;
    add_header X-Frame-Options DENY always;
    add_header X-Content-Type-Options nosniff always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    
    # Content Security Policy
    add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline';" always;
    
    # Upstream application
    location / {{
        proxy_pass http://127.0.0.1:{upstream_port};
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Security headers for proxied content
        proxy_hide_header X-Powered-By;
        proxy_hide_header Server;
    }}
    
    # Health check endpoint
    location /health {{
        access_log off;
        return 200 "healthy\\n";
        add_header Content-Type text/plain;
    }}
    
    # Deny access to sensitive files
    location ~ /\\. {{
        deny all;
    }}
    
    location ~* \\.(log|sql|db|bak|old|orig|tmp)$ {{
        deny all;
    }}
}}
"""
        return config
    
    def save_nginx_config(self, 
                         config: str, 
                         output_path: str = "/etc/nginx/sites-available/transparency"):
        """Save Nginx configuration to file"""
        try:
            with open(output_path, 'w') as f:
                f.write(config)
            logger.info(f"✅ Nginx configuration saved to: {output_path}")
        except Exception as e:
            logger.error(f"❌ Failed to save Nginx configuration: {e}")
            raise

class ApacheTLSConfig:
    """Apache-specific TLS configuration"""
    
    def __init__(self):
        self.tls_config = TLSConfig()
    
    def generate_apache_config(self,
                             server_name: str,
                             ssl_cert: str,
                             ssl_key: str,
                             upstream_port: int = 8000) -> str:
        """
        Generate Apache configuration with TLS 1.3 enforcement
        
        Args:
            server_name: Server name for the site
            ssl_cert: Path to SSL certificate
            ssl_key: Path to SSL private key
            upstream_port: Port for upstream application
            
        Returns:
            Apache configuration string
        """
        config = f"""
# Apache configuration with TLS 1.3 enforcement
<VirtualHost *:80>
    ServerName {server_name}
    
    # Redirect HTTP to HTTPS
    Redirect permanent / https://{server_name}/
</VirtualHost>

<VirtualHost *:443>
    ServerName {server_name}
    
    # SSL Configuration
    SSLEngine on
    SSLCertificateFile {ssl_cert}
    SSLCertificateKeyFile {ssl_key}
    
    # TLS 1.3 only
    SSLProtocol -all +TLSv1.3
    
    # Secure cipher suites
    SSLCipherSuite ECDHE-RSA-AES256-GCM-SHA384:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-RSA-CHACHA20-POLY1305
    SSLHonorCipherOrder on
    
    # SSL session settings
    SSLSessionCache "shmcb:/var/cache/mod_ssl/scache(512000)"
    SSLSessionCacheTimeout 300
    
    # OCSP Stapling
    SSLUseStapling on
    SSLStaplingCache "shmcb:/var/cache/ocsp-stapling(128000)"
    
    # Security headers
    Header always set Strict-Transport-Security "max-age=63072000"
    Header always set X-Frame-Options DENY
    Header always set X-Content-Type-Options nosniff
    Header always set X-XSS-Protection "1; mode=block"
    Header always set Referrer-Policy "strict-origin-when-cross-origin"
    
    # Content Security Policy
    Header always set Content-Security-Policy "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline';"
    
    # Proxy to upstream application
    ProxyPreserveHost On
    ProxyPass / http://127.0.0.1:{upstream_port}/
    ProxyPassReverse / http://127.0.0.1:{upstream_port}/
    
    # Health check endpoint
    <Location /health>
        SetHandler application/x-httpd-php
        Require all granted
    </Location>
    
    # Deny access to sensitive files
    <FilesMatch "^\\.|\.(log|sql|db|bak|old|orig|tmp)$">
        Require all denied
    </FilesMatch>
</VirtualHost>
"""
        return config

def test_tls_configuration():
    """Test TLS configuration"""
    print("🔐 Testing TLS Configuration...")
    
    tls_config = TLSConfig()
    
    # Test SSL context creation
    try:
        context = tls_config.create_server_ssl_context()
        print("✅ SSL context created successfully")
        print(f"   Minimum TLS version: {context.minimum_version}")
        print(f"   Maximum TLS version: {context.maximum_version}")
        print(f"   Cipher suites: {len(context.get_ciphers())}")
    except Exception as e:
        print(f"❌ SSL context creation failed: {e}")
    
    # Test security headers
    headers = tls_config.get_security_headers()
    print(f"✅ Security headers configured: {len(headers)}")
    
    # Test Nginx config generation
    try:
        nginx_config = NginxTLSConfig()
        config = nginx_config.generate_nginx_config(
            server_name="example.com",
            ssl_cert="/etc/ssl/certs/server.crt",
            ssl_key="/etc/ssl/private/server.key"
        )
        print("✅ Nginx configuration generated successfully")
    except Exception as e:
        print(f"❌ Nginx configuration generation failed: {e}")
    
    print("✅ TLS configuration test completed!")

if __name__ == "__main__":
    test_tls_configuration()
