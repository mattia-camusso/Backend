#!/bin/bash

echo "📦 Installing dependencies for all microservices..."

# Function to install requirements
install_deps() {
    local dir=$1
    echo "⬇️ Installing dependencies for $dir..."
    cd "$dir" && pip install -r requirements.txt
    cd ..
}

BACKEND_DIR="/Users/matti/Documents/Progetti vari/Backend"
cd "$BACKEND_DIR"

install_deps "micro-access"
install_deps "micro-users"
install_deps "micro-products"
install_deps "micro-machines"
install_deps "micro-demand"

echo "✅ All dependencies installed!"
