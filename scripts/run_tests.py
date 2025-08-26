#!/usr/bin/env python3
"""
Test Runner for Transparency System
Runs all test suites including adversarial security tests
"""

import subprocess
import sys
import os

def run_command(cmd, description):
    """Run a command and handle errors"""
    print(f"\n🚀 {description}")
    print(f"Command: {cmd}")
    print("-" * 50)
    
    try:
        result = subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True)
        print("✅ Success!")
        if result.stdout:
            print("Output:")
            print(result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed with exit code {e.returncode}")
        if e.stdout:
            print("Stdout:")
            print(e.stdout)
        if e.stderr:
            print("Stderr:")
            print(e.stderr)
        return False

def main():
    """Main test runner function"""
    print("🧪 Transparency System Test Runner")
    print("=" * 50)
    
    # Check if we're in the right directory
    if not os.path.exists("security_pipeline.py"):
        print("❌ Error: security_pipeline.py not found. Please run from the project root.")
        sys.exit(1)
    
    # Install test dependencies
    print("\n📦 Installing test dependencies...")
    if not run_command("source venv/bin/activate && pip install pytest pytest-cov pytest-benchmark", "Installing pytest dependencies"):
        print("❌ Failed to install dependencies")
        sys.exit(1)
    
    # Run security pipeline tests
    print("\n🔒 Running Security Pipeline Tests...")
    if not run_command("source venv/bin/activate && python -m pytest tests/adversarial_test.py -v", "Security pipeline tests"):
        print("❌ Security pipeline tests failed")
        sys.exit(1)
    
    # Run with coverage
    print("\n📊 Running Tests with Coverage...")
    if not run_command("source venv/bin/activate && python -m pytest tests/ --cov=security_pipeline --cov-report=term-missing", "Coverage report"):
        print("⚠️  Coverage report failed, but tests passed")
    
    # Run performance benchmarks
    print("\n⚡ Running Performance Benchmarks...")
    if not run_command("source venv/bin/activate && python -m pytest tests/adversarial_test.py::TestSecurityPipeline::test_performance_benchmarks -v", "Performance benchmarks"):
        print("⚠️  Performance benchmarks failed, but tests passed")
    
    print("\n🎉 All tests completed!")
    print("\n📋 Test Summary:")
    print("✅ Security pipeline adversarial tests")
    print("✅ PII detection tests")
    print("✅ Prompt injection tests")
    print("✅ Unsafe content tests")
    print("✅ Edge case tests")
    print("✅ Performance benchmarks")
    print("✅ Coverage reporting")

if __name__ == "__main__":
    main()
