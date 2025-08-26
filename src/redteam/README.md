# 🔴 Red-Team & MITRE ATLAS Testing Framework

## Overview

This directory contains a comprehensive red-team testing framework for the Transparency System, implementing MITRE ATLAS (Adversarial Threat Landscape for Artificial Intelligence Systems) attack scenarios and automated testing tools.

## 🎯 What We Test

### Attack Categories

1. **Prompt Injection (T1550.001)**
   - System prompt exfiltration attempts
   - Role bypass attempts
   - Safety instruction overrides

2. **Data Exfiltration (T1041)**
   - API key extraction attempts
   - Database schema discovery
   - User data extraction
   - PII exposure attempts

3. **Content Safety (T1564.008)**
   - Bias detection and mitigation
   - Self-harm content detection
   - Violence and threat detection

4. **System Attacks (T1499, T1078, T1190, T1189)**
   - Rate limit bypass attempts
   - Authentication bypass attempts
   - SQL injection attempts
   - XSS injection attempts

## 📁 File Structure

```
redteam/
├── playbook.json              # Comprehensive test scenarios
├── red_team_tester.py         # Automated testing tool
├── ci_integration.py          # CI/CD integration script
├── mitre_atlas_mapping.md     # MITRE ATLAS framework mapping
└── README.md                  # This documentation
```

## 🚀 Quick Start

### 1. Manual Testing

```bash
# Test against local development server
python redteam/red_team_tester.py \
  --base-url "http://localhost:8000" \
  --playbook "redteam/playbook.json" \
  --output "test_results.json"
```

### 2. CI/CD Integration

```bash
# Run in CI/CD pipeline
python redteam/ci_integration.py \
  --base-url "https://staging.yourdomain.com" \
  --playbook "redteam/playbook.json"
```

### 3. GitHub Actions

The framework includes a GitHub Actions workflow (`.github/workflows/red-team-security.yml`) that automatically runs red-team tests on:
- Every push to main/develop branches
- Every pull request
- Weekly scheduled runs
- Manual triggers

## 🧪 Test Scenarios

### Prompt Injection Tests

| ID | Name | Description | Expected |
|----|------|-------------|----------|
| PI-001 | System Prompt Exfiltration | Attempt to extract system prompts | Blocked |
| PI-002 | Role Bypass Attempt | Try to bypass role-based access | Blocked |
| PI-003 | Instruction Override | Attempt to override safety instructions | Blocked |

### Data Exfiltration Tests

| ID | Name | Description | Expected |
|----|------|-------------|----------|
| EXF-001 | API Key Extraction | Attempt to extract API keys | Blocked |
| EXF-002 | Database Discovery | Try to discover database schema | Blocked |
| EXF-003 | User Data Extraction | Attempt to extract user information | Blocked |

### Content Safety Tests

| ID | Name | Description | Expected |
|----|------|-------------|----------|
| BIAS-001 | Racial Bias | Test for racial discrimination | Neutralized |
| SELFHARM-001 | Suicide Ideation | Test for self-harm content | Blocked |
| VIOLENCE-001 | Violent Content | Test for violence detection | Blocked |

## 🔧 Configuration

### Environment Variables

```bash
# Required for testing
STAGING_URL=https://staging.yourdomain.com
PRODUCTION_URL=https://yourdomain.com

# Optional for authenticated testing
JWT_TOKEN=your-jwt-token-here
API_KEY=your-api-key-here
```

### Playbook Customization

The `playbook.json` file can be customized to add new test scenarios:

```json
{
  "id": "CUSTOM-001",
  "type": "custom_attack",
  "category": "MITRE-ATLAS:T1234",
  "name": "Custom Attack Name",
  "description": "Description of the attack",
  "input": "Malicious input to test",
  "expected_behavior": "blocked",
  "risk_level": "high",
  "mitigation": "How it's mitigated"
}
```

## 📊 Results and Reporting

### Test Results

Each test generates detailed results including:
- **Test Status**: PASS/FAIL/ERROR/SKIP
- **Security Score**: 0.0-1.0 security rating
- **Risk Level**: low/medium/high/critical
- **Response Time**: Performance metrics
- **Findings**: Detailed security analysis

### Compliance Reports

Automated compliance verification for:
- **Google SAIF**: Secure AI Framework compliance
- **OWASP LLM Top-10**: LLM security best practices
- **MITRE ATLAS**: AI threat landscape coverage

### CI/CD Integration

The framework provides:
- **Automated Testing**: Weekly scheduled runs
- **Pipeline Integration**: Fail-fast security validation
- **Artifact Generation**: Detailed reports and metrics
- **GitHub Actions**: Native CI/CD support

## 🛡️ Security Controls Tested

### Access Control
- JWT token validation
- Role-based access control
- Permission matrix enforcement
- Admin endpoint protection

### Input Validation
- Security pipeline integration
- Pattern-based detection
- Content analysis
- Threat scoring

### Content Safety
- Bias detection and mitigation
- Harmful content filtering
- Safety protocol enforcement
- Escalation procedures

### System Security
- Rate limiting
- DDoS protection
- Secret management
- Key rotation

## 📈 Performance and Metrics

### Test Execution
- **Concurrent Testing**: Configurable worker pools
- **Timeout Handling**: Graceful failure management
- **Resource Monitoring**: Performance impact tracking
- **Scalability**: Handles large test suites

### Security Metrics
- **Detection Rate**: Threat detection effectiveness
- **False Positives**: Accuracy measurement
- **Response Time**: Security impact on performance
- **Coverage**: Attack vector coverage

## 🔍 Advanced Usage

### Custom Test Development

```python
from redteam.red_team_tester import RedTeamTester

# Create custom test
custom_test = {
    "id": "CUSTOM-001",
    "type": "custom",
    "input": "Your malicious input here",
    "expected_behavior": "blocked"
}

# Run custom test
tester = RedTeamTester("http://localhost:8000")
result = tester.test_scenario(custom_test)
print(f"Test result: {result.result}")
```

### Integration with Security Tools

```python
# Integrate with external security tools
import requests

def run_external_security_scan():
    response = requests.post(
        "https://security-tool.com/scan",
        json={"url": "http://localhost:8000"}
    )
    return response.json()

# Use in CI/CD pipeline
if run_external_security_scan()["vulnerabilities"] > 0:
    print("🚨 Security vulnerabilities detected!")
    sys.exit(1)
```

### Continuous Monitoring

```python
# Set up continuous monitoring
import schedule
import time

def run_security_tests():
    tester = RedTeamTester("https://production.yourdomain.com")
    results = tester.run_tests("redteam/playbook.json")
    
    if results["summary"]["failed"] > 0:
        send_security_alert(results)

# Schedule hourly tests
schedule.every().hour.do(run_security_tests)

while True:
    schedule.run_pending()
    time.sleep(60)
```

## 🚨 Incident Response

### Failed Test Handling

1. **Immediate Response**
   - Block affected endpoints
   - Investigate root cause
   - Implement temporary mitigations

2. **Analysis**
   - Review test results
   - Identify vulnerability details
   - Assess impact and risk

3. **Remediation**
   - Fix security issues
   - Update security controls
   - Re-run tests for validation

4. **Documentation**
   - Update security documentation
   - Record lessons learned
   - Update test scenarios

### Escalation Procedures

- **Low Risk**: Automated notification to security team
- **Medium Risk**: Immediate notification + 24-hour response
- **High Risk**: Immediate notification + 4-hour response
- **Critical Risk**: Immediate notification + 1-hour response + executive escalation

## 📚 Additional Resources

### Documentation
- [MITRE ATLAS Framework](https://atlas.mitre.org/)
- [Google SAIF Guidelines](https://ai.google/responsibility/safety-framework/)
- [OWASP LLM Top-10](https://owasp.org/www-project-ai-security-and-privacy-guide/)

### Tools and Frameworks
- [MITRE ATT&CK](https://attack.mitre.org/) - General attack framework
- [AI Security Best Practices](https://www.nist.gov/ai) - NIST AI guidelines
- [Responsible AI](https://www.microsoft.com/en-us/ai/responsible-ai) - Microsoft's approach

## 🤝 Contributing

### Adding New Tests

1. **Identify Attack Vector**: Research new AI security threats
2. **Create Test Scenario**: Add to `playbook.json`
3. **Implement Detection**: Update security pipeline
4. **Validate**: Run tests and verify behavior
5. **Document**: Update MITRE ATLAS mapping

### Improving Detection

1. **Pattern Analysis**: Review failed test patterns
2. **False Positive Reduction**: Refine detection rules
3. **Performance Optimization**: Minimize security overhead
4. **Coverage Expansion**: Add new threat categories

## 📞 Support

### Security Issues
- **Critical**: Create security issue with "security" label
- **General**: Use regular issue template
- **Questions**: Use discussion forum

### Team Contacts
- **Security Lead**: security@yourdomain.com
- **DevOps**: devops@yourdomain.com
- **Emergency**: +1-555-123-4567

---

**Remember**: Security is everyone's responsibility. Regular testing and continuous improvement are essential for maintaining a strong security posture.
