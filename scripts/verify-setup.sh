#!/bin/bash

# AI Code Analyzer - Setup Verification Script

set -e

echo "🔍 Verifying AI Code Analyzer Setup..."
echo ""

# Color codes
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check functions
check_command() {
    if command -v $1 &> /dev/null; then
        echo -e "${GREEN}✓${NC} $1 is installed"
        return 0
    else
        echo -e "${RED}✗${NC} $1 is not installed"
        return 1
    fi
}

check_file() {
    if [ -f "$1" ]; then
        echo -e "${GREEN}✓${NC} $1 exists"
        return 0
    else
        echo -e "${RED}✗${NC} $1 is missing"
        return 1
    fi
}

check_directory() {
    if [ -d "$1" ]; then
        echo -e "${GREEN}✓${NC} $1 exists"
        return 0
    else
        echo -e "${RED}✗${NC} $1 is missing"
        return 1
    fi
}

# Check system requirements
echo "📋 Checking System Requirements..."
check_command python3
check_command node
check_command npm
check_command docker
check_command docker-compose
echo ""

# Check Python version
echo "🐍 Checking Python Version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "Python version: $python_version"
if [ "$(printf '%s\n' "3.10" "$python_version" | sort -V | head -n1)" = "3.10" ]; then
    echo -e "${GREEN}✓${NC} Python version is 3.10 or higher"
else
    echo -e "${RED}✗${NC} Python 3.10+ is required"
fi
echo ""

# Check Node.js version
echo "📦 Checking Node.js Version..."
node_version=$(node --version 2>&1 | sed 's/v//')
echo "Node.js version: $node_version"
if [ "$(printf '%s\n' "18.0.0" "$node_version" | sort -V | head -n1)" = "18.0.0" ]; then
    echo -e "${GREEN}✓${NC} Node.js version is 18 or higher"
else
    echo -e "${RED}✗${NC} Node.js 18+ is required"
fi
echo ""

# Check project structure
echo "📁 Checking Project Structure..."
check_directory "backend"
check_directory "backend/src"
check_directory "backend/tests"
check_directory "frontend"
check_directory "frontend/src"
check_directory "docs"
check_directory "scripts"
echo ""

# Check configuration files
echo "⚙️  Checking Configuration Files..."
check_file "backend/requirements.txt"
check_file "backend/pyproject.toml"
check_file "backend/.pylintrc"
check_file "backend/main.py"
check_file "frontend/package.json"
check_file "frontend/tsconfig.json"
check_file "frontend/vite.config.ts"
check_file "docker-compose.yml"
check_file ".pre-commit-config.yaml"
check_file ".gitignore"
echo ""

# Check backend virtual environment
echo "🐍 Checking Backend Virtual Environment..."
if [ -d "backend/venv" ]; then
    echo -e "${GREEN}✓${NC} Virtual environment exists"
    if [ -f "backend/venv/bin/activate" ]; then
        echo -e "${GREEN}✓${NC} Virtual environment is properly configured"
    else
        echo -e "${YELLOW}⚠${NC} Virtual environment may not be properly configured"
    fi
else
    echo -e "${YELLOW}⚠${NC} Virtual environment not found. Run: cd backend && python3 -m venv venv"
fi
echo ""

# Check frontend node_modules
echo "📦 Checking Frontend Dependencies..."
if [ -d "frontend/node_modules" ]; then
    echo -e "${GREEN}✓${NC} Node modules installed"
else
    echo -e "${YELLOW}⚠${NC} Node modules not found. Run: cd frontend && npm install"
fi
echo ""

# Check Docker services
echo "🐳 Checking Docker Services..."
if docker-compose ps | grep -q "Up"; then
    echo -e "${GREEN}✓${NC} Docker services are running"
else
    echo -e "${YELLOW}⚠${NC} Docker services are not running. Run: docker-compose up -d"
fi
echo ""

# Summary
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📊 Setup Verification Complete!"
echo ""
echo "Next steps:"
echo "  1. If virtual environment is missing: cd backend && python3 -m venv venv"
echo "  2. If dependencies are missing: ./scripts/setup.sh"
echo "  3. Start backend: cd backend && source venv/bin/activate && python main.py"
echo "  4. Start frontend: cd frontend && npm run dev"
echo "  5. Visit http://localhost:3000"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
