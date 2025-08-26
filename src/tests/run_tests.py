#!/usr/bin/env python3
"""
Test Runner for Transparency System Enhanced Features
Runs comprehensive test suites for all new enterprise features
"""

import sys
import os
import subprocess
import argparse
from pathlib import Path

# Add src directory to Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

def run_command(command, description):
    """Run a command and return the result"""
    print(f"\n🔄 {description}")
    print(f"Running: {' '.join(command)}")
    print("-" * 60)
    
    try:
        result = subprocess.run(
            command, 
            capture_output=True, 
            text=True, 
            cwd=Path(__file__).parent.parent
        )
        
        if result.stdout:
            print(result.stdout)
        if result.stderr:
            print(result.stderr)
            
        if result.returncode == 0:
            print(f"✅ {description} - PASSED")
        else:
            print(f"❌ {description} - FAILED (exit code: {result.returncode})")
            
        return result.returncode == 0
        
    except Exception as e:
        print(f"❌ {description} - ERROR: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(description="Run Transparency System tests")
    parser.add_argument("--suite", choices=["all", "security", "monitoring", "data", "ux"], 
                       default="all", help="Test suite to run")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    parser.add_argument("--coverage", action="store_true", help="Run with coverage reporting")
    parser.add_argument("--performance", action="store_true", help="Include performance tests")
    parser.add_argument("--no-cache", action="store_true", help="Disable pytest cache")
    
    args = parser.parse_args()
    
    print("🚀 Transparency System - Enhanced Features Test Runner")
    print("=" * 60)
    
    # Base pytest command
    pytest_cmd = ["python", "-m", "pytest"]
    
    if args.verbose:
        pytest_cmd.append("-v")
    
    if args.no_cache:
        pytest_cmd.append("--cache-clear")
    
    # Add asyncio mode
    pytest_cmd.extend(["--asyncio-mode=auto"])
    
    # Add coverage if requested
    if args.coverage:
        pytest_cmd.extend([
            "--cov=security",
            "--cov=monitoring", 
            "--cov=data_management",
            "--cov=user_experience",
            "--cov-report=html",
            "--cov-report=term-missing"
        ])
    
    # Performance tests marker
    if args.performance:
        pytest_cmd.extend(["-m", "performance"])
    else:
        pytest_cmd.extend(["-m", "not performance"])
    
    # Determine which tests to run
    test_files = []
    
    if args.suite == "all":
        test_files = [
            "tests/test_advanced_security.py",
            "tests/test_enhanced_monitoring.py", 
            "tests/test_data_management.py",
            "tests/test_user_experience.py"
        ]
    elif args.suite == "security":
        test_files = ["tests/test_advanced_security.py"]
    elif args.suite == "monitoring":
        test_files = ["tests/test_enhanced_monitoring.py"]
    elif args.suite == "data":
        test_files = ["tests/test_data_management.py"]
    elif args.suite == "ux":
        test_files = ["tests/test_user_experience.py"]
    
    # Run tests
    success_count = 0
    total_count = len(test_files)
    
    for test_file in test_files:
        test_command = pytest_cmd + [test_file]
        suite_name = test_file.split("/")[-1].replace("test_", "").replace(".py", "").title()
        
        success = run_command(test_command, f"Running {suite_name} Test Suite")
        if success:
            success_count += 1
    
    # Run linting if all tests pass
    if success_count == total_count and args.suite == "all":
        print("\n🔍 Running Code Quality Checks")
        print("=" * 60)
        
        # Check if flake8 is available
        try:
            subprocess.run(["flake8", "--version"], capture_output=True, check=True)
            flake8_available = True
        except (subprocess.CalledProcessError, FileNotFoundError):
            flake8_available = False
        
        if flake8_available:
            run_command(
                ["flake8", "security/", "monitoring/", "data_management/", "user_experience/", "--max-line-length=120"],
                "Code Style Check (flake8)"
            )
        else:
            print("⚠️  flake8 not available, skipping style check")
        
        # Check if mypy is available
        try:
            subprocess.run(["mypy", "--version"], capture_output=True, check=True)
            mypy_available = True
        except (subprocess.CalledProcessError, FileNotFoundError):
            mypy_available = False
        
        if mypy_available:
            run_command(
                ["mypy", "security/", "monitoring/", "data_management/", "user_experience/", "--ignore-missing-imports"],
                "Type Check (mypy)"
            )
        else:
            print("⚠️  mypy not available, skipping type check")
    
    # Summary
    print("\n📊 Test Results Summary")
    print("=" * 60)
    print(f"Total Test Suites: {total_count}")
    print(f"Passed: {success_count}")
    print(f"Failed: {total_count - success_count}")
    
    if success_count == total_count:
        print("🎉 All tests passed!")
        return 0
    else:
        print("💥 Some tests failed!")
        return 1

if __name__ == "__main__":
    sys.exit(main())
