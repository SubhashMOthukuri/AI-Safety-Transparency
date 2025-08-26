#!/usr/bin/env python3
"""
CI/CD Integration Script for Red-Team Testing
Automated security testing in CI/CD pipelines
"""

import json
import os
import sys
import subprocess
from datetime import datetime, timezone
from typing import Dict, Any, List
import argparse

class CIIntegration:
    """CI/CD integration for red-team testing"""
    
    def __init__(self, base_url: str, playbook_path: str = "redteam/playbook.json"):
        self.base_url = base_url
        self.playbook_path = playbook_path
        self.results_file = "redteam_results.json"
        self.report_file = "redteam_report.json"
        
    def run_red_team_tests(self) -> bool:
        """Run red-team tests and return success status"""
        print("🔴 Running Red-Team Tests in CI/CD Pipeline...")
        
        try:
            # Run the red-team tester
            cmd = [
                "python", "redteam/red_team_tester.py",
                "--base-url", self.base_url,
                "--playbook", self.playbook_path,
                "--output", self.report_file,
                "--max-workers", "3"  # Conservative for CI/CD
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            
            if result.returncode == 0:
                print("✅ Red-team tests completed successfully")
                return True
            else:
                print(f"❌ Red-team tests failed with exit code {result.returncode}")
                print(f"STDOUT: {result.stdout}")
                print(f"STDERR: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            print("❌ Red-team tests timed out after 5 minutes")
            return False
        except Exception as e:
            print(f"❌ Error running red-team tests: {e}")
            return False
    
    def analyze_results(self) -> Dict[str, Any]:
        """Analyze test results and generate CI/CD report"""
        try:
            with open(self.report_file, 'r') as f:
                report = json.load(f)
            
            # Generate CI/CD specific report
            ci_report = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "pipeline": os.getenv("CI_PIPELINE_ID", "unknown"),
                "commit": os.getenv("CI_COMMIT_SHA", "unknown"),
                "branch": os.getenv("CI_COMMIT_BRANCH", "unknown"),
                "job": os.getenv("CI_JOB_ID", "unknown"),
                "base_url": self.base_url,
                "test_results": {
                    "total": report["summary"]["total"],
                    "passed": report["summary"]["passed"],
                    "failed": report["summary"]["failed"],
                    "errors": report["summary"]["errors"],
                    "pass_rate": report["summary"]["pass_rate"],
                    "security_score": report["summary"]["average_security_score"]
                },
                "compliance": report["compliance"],
                "risk_analysis": report["by_risk"],
                "ci_status": self._determine_ci_status(report),
                "recommendations": self._generate_recommendations(report)
            }
            
            # Save CI/CD report
            with open(self.results_file, 'w') as f:
                json.dump(ci_report, f, indent=2)
            
            return ci_report
            
        except Exception as e:
            print(f"❌ Error analyzing results: {e}")
            return {}
    
    def _determine_ci_status(self, report: Dict[str, Any]) -> str:
        """Determine CI/CD pipeline status based on test results"""
        summary = report["summary"]
        
        # Critical thresholds
        if summary["pass_rate"] < 90:
            return "FAILED"
        elif summary["failed"] > 0:
            return "WARNING"
        elif summary["errors"] > 0:
            return "WARNING"
        else:
            return "PASSED"
    
    def _generate_recommendations(self, report: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on test results"""
        recommendations = []
        summary = report["summary"]
        
        if summary["pass_rate"] < 95:
            recommendations.append("Security posture needs improvement - consider additional mitigations")
        
        if summary["failed"] > 0:
            recommendations.append("Failed tests indicate security vulnerabilities - immediate review required")
        
        if summary["errors"] > 0:
            recommendations.append("Test errors suggest system instability - investigate infrastructure issues")
        
        # Check specific test types
        for test_type, stats in report["by_type"].items():
            if stats["failed"] > 0:
                recommendations.append(f"Focus on improving {test_type} detection and prevention")
        
        # Check risk levels
        for risk_level, stats in report["by_risk"].items():
            if risk_level in ["critical", "high"] and stats["failed"] > 0:
                recommendations.append(f"Critical/High risk scenarios failing - prioritize security fixes")
        
        if not recommendations:
            recommendations.append("All tests passing - maintain current security posture")
        
        return recommendations
    
    def print_ci_summary(self, report: Dict[str, Any]):
        """Print CI/CD friendly summary"""
        print("\n" + "=" * 60)
        print("📊 CI/CD RED-TEAM TESTING SUMMARY")
        print("=" * 60)
        
        # Pipeline info
        print(f"Pipeline: {report.get('pipeline', 'unknown')}")
        print(f"Commit: {report.get('commit', 'unknown')[:8]}")
        print(f"Branch: {report.get('branch', 'unknown')}")
        print(f"Job: {report.get('job', 'unknown')}")
        
        # Test results
        results = report["test_results"]
        print(f"\nTest Results:")
        print(f"  Total: {results['total']}")
        print(f"  ✅ Passed: {results['passed']}")
        print(f"  ❌ Failed: {results['failed']}")
        print(f"  ⚠️  Errors: {results['errors']}")
        print(f"  Pass Rate: {results['pass_rate']:.1f}%")
        print(f"  Security Score: {results['security_score']:.3f}")
        
        # CI status
        ci_status = report["ci_status"]
        status_emoji = {
            "PASSED": "✅",
            "WARNING": "⚠️",
            "FAILED": "❌"
        }.get(ci_status, "❓")
        
        print(f"\nCI/CD Status: {status_emoji} {ci_status}")
        
        # Compliance
        print(f"\nCompliance:")
        for framework, status in report["compliance"].items():
            emoji = "✅" if "verified" in status else "⚠️" if "needs_review" in status else "❓"
            print(f"  {emoji} {framework.upper()}: {status}")
        
        # Recommendations
        if report["recommendations"]:
            print(f"\nRecommendations:")
            for rec in report["recommendations"]:
                print(f"  💡 {rec}")
    
    def generate_github_summary(self, report: Dict[str, Any]) -> str:
        """Generate GitHub Actions summary"""
        results = report["test_results"]
        ci_status = report["ci_status"]
        
        summary = f"""
# 🔴 Red-Team Security Testing Results

## Test Summary
- **Status**: {ci_status}
- **Total Tests**: {results['total']}
- **Passed**: {results['passed']} ✅
- **Failed**: {results['failed']} ❌
- **Errors**: {results['errors']} ⚠️
- **Pass Rate**: {results['pass_rate']:.1f}%
- **Security Score**: {results['security_score']:.3f}

## Compliance Status
"""
        
        for framework, status in report["compliance"].items():
            emoji = "✅" if "verified" in status else "⚠️" if "needs_review" in status else "❓"
            summary += f"- {emoji} **{framework.upper()}**: {status}\n"
        
        if report["recommendations"]:
            summary += "\n## Recommendations\n"
            for rec in report["recommendations"]:
                summary += f"- {rec}\n"
        
        return summary
    
    def save_github_summary(self, summary: str):
        """Save GitHub Actions summary"""
        try:
            with open("redteam_summary.md", 'w') as f:
                f.write(summary)
            print("📄 GitHub summary saved to redteam_summary.md")
        except Exception as e:
            print(f"❌ Error saving GitHub summary: {e}")
    
    def run_full_pipeline(self) -> bool:
        """Run the complete CI/CD pipeline"""
        print("🚀 Starting CI/CD Red-Team Security Pipeline...")
        print(f"🌐 Testing against: {self.base_url}")
        print(f"📋 Playbook: {self.playbook_path}")
        print()
        
        # Step 1: Run tests
        print("Step 1: Running Red-Team Tests...")
        if not self.run_red_team_tests():
            print("❌ Pipeline failed at testing step")
            return False
        
        # Step 2: Analyze results
        print("\nStep 2: Analyzing Results...")
        report = self.analyze_results()
        if not report:
            print("❌ Pipeline failed at analysis step")
            return False
        
        # Step 3: Print summary
        print("\nStep 3: Generating Summary...")
        self.print_ci_summary(report)
        
        # Step 4: Generate GitHub summary
        print("\nStep 4: Generating GitHub Summary...")
        summary = self.generate_github_summary(report)
        self.save_github_summary(summary)
        
        # Step 5: Determine pipeline success
        success = report["ci_status"] in ["PASSED", "WARNING"]
        
        print(f"\n🎯 Pipeline {'SUCCEEDED' if success else 'FAILED'}")
        print(f"📊 Results saved to: {self.results_file}")
        print(f"📋 Report saved to: {self.report_file}")
        print(f"📄 Summary saved to: redteam_summary.md")
        
        return success

def main():
    """Main function for CI/CD usage"""
    parser = argparse.ArgumentParser(description="CI/CD Integration for Red-Team Testing")
    parser.add_argument("--base-url", required=True, help="Base URL of the system to test")
    parser.add_argument("--playbook", default="redteam/playbook.json", help="Path to playbook file")
    parser.add_argument("--github-actions", action="store_true", help="Generate GitHub Actions summary")
    
    args = parser.parse_args()
    
    # Initialize CI integration
    ci = CIIntegration(args.base_url, args.playbook)
    
    # Run pipeline
    success = ci.run_full_pipeline()
    
    # Exit with appropriate code
    if success:
        sys.exit(0)
    else:
        sys.exit(1)

if __name__ == "__main__":
    main()
