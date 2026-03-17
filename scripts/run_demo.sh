#!/bin/bash
# scripts/run_demo.sh
# Complete demo script for Civic Pulse

set -e

echo "🚀 Civic Pulse Demo Runner"
echo "=========================="

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Check if services are running
check_service() {
    local url=$1
    local name=$2
    if curl -s "$url/health" > /dev/null 2>&1; then
        echo -e "${GREEN}✓${NC} $name is running"
        return 0
    else
        echo -e "${YELLOW}○${NC} $name is not running"
        return 1
    fi
}

echo ""
echo -e "${BLUE}Checking services...${NC}"
check_service "http://localhost:8001" "Sentinel AI"
check_service "http://localhost:8002" "QR Service"
check_service "http://localhost:8003" "Driver Score"
check_service "http://localhost:8004" "Beacon Nudge"

# Start services if not running
start_services() {
    echo ""
    echo -e "${BLUE}Starting services...${NC}"
    
    # Sentinel
    cd backend/sentinel-service
    python main.py &
    SENTINEL_PID=$!
    echo "Started Sentinel (PID: $SENTINEL_PID)"
    cd ../..
    
    # QR Service
    cd backend/qr-service
    python main.py &
    QR_PID=$!
    echo "Started QR Service (PID: $QR_PID)"
    cd ../..
    
    # Driver Score
    cd backend/driver-score-service
    python main.py &
    SCORE_PID=$!
    echo "Started Driver Score (PID: $SCORE_PID)"
    cd ../..
    
    # Beacon
    cd backend/beacon-service
    python main.py &
    BEACON_PID=$!
    echo "Started Beacon (PID: $BEACON_PID)"
    cd ../..
    
    sleep 5
}

# Demo flow
run_demo() {
    echo ""
    echo -e "${BLUE}Running demo flow...${NC}"
    echo "===================="
    
    # 1. Generate QR
    echo ""
    echo -e "${YELLOW}1. Generating QR code...${NC}"
    QR_RESPONSE=$(curl -s -X POST "http://localhost:8002/admin/qr/generate" \
        -H "Content-Type: application/json" \
        -d '{"vehicle_id": "VEH-DEMO-001", "trip_id": "TRIP-DEMO-001", "driver_id": "DRV001"}')
    echo "$QR_RESPONSE" | python -m json.tool 2>/dev/null || echo "$QR_RESPONSE"
    
    QR_PAYLOAD=$(echo "$QR_RESPONSE" | python -c "import sys, json; print(json.load(sys.stdin)['qr_payload'])" 2>/dev/null || echo "demo_payload")
    
    # 2. Simulate QR scan
    echo ""
    echo -e "${YELLOW}2. Simulating QR scan...${NC}"
    SCAN_RESPONSE=$(curl -s -X POST "http://localhost:8002/qr/scan" \
        -H "Content-Type: application/json" \
        -d "{\"qr_payload\": \"$QR_PAYLOAD\", \"passenger_hash\": \"demo_passenger_123\", \"method\": \"app\"}")
    echo "$SCAN_RESPONSE" | python -m json.tool 2>/dev/null || echo "$SCAN_RESPONSE"
    
    # 3. Process QR validation in driver score
    echo ""
    echo -e "${YELLOW}3. Processing driver score update...${NC}"
    SCORE_RESPONSE=$(curl -s -X POST "http://localhost:8003/driver-score/DRV001/qr-validation" \
        -H "Content-Type: application/json" \
        -d '{"validation_id": "demo-val-001", "driver_id": "DRV001", "vehicle_id": "VEH-DEMO-001", "trip_id": "TRIP-DEMO-001", "passenger_hash": "demo", "verified": true, "timestamp": "2025-01-01T00:00:00Z"}')
    echo "$SCORE_RESPONSE" | python -m json.tool 2>/dev/null || echo "$SCORE_RESPONSE"
    
    # 4. Check updated score
    echo ""
    echo -e "${YELLOW}4. Fetching updated driver score...${NC}"
    curl -s "http://localhost:8003/driver-score/DRV001" | python -m json.tool 2>/dev/null
    
    # 5. Ingest sentiment message
    echo ""
    echo -e "${YELLOW}5. Ingesting sentiment message...${NC}"
    INGEST_RESPONSE=$(curl -s -X POST "http://localhost:8001/sentinel/ingest" \
        -H "Content-Type: application/json" \
        -d '{"text": "Driver bahut helpful tha, wheelchair ramp deploy kiya", "source": "demo", "vehicle_id": "VEH-DEMO-001"}')
    echo "$INGEST_RESPONSE" | python -m json.tool 2>/dev/null || echo "$INGEST_RESPONSE"
    
    # 6. Trigger beacon nudge
    echo ""
    echo -e "${YELLOW}6. Triggering beacon nudge...${NC}"
    NUDGE_RESPONSE=$(curl -s -X POST "http://localhost:8004/beacon/trigger" \
        -H "Content-Type: application/json" \
        -d '{"vehicle_id": "VEH-DEMO-001", "driver_id": "DRV001", "nudge_type": "positive", "payload": {"aspect": "positive_reinforcement"}}')
    echo "$NUDGE_RESPONSE" | python -m json.tool 2>/dev/null || echo "$NUDGE_RESPONSE"
    
    # 7. Check leaderboard
    echo ""
    echo -e "${YELLOW}7. Fetching leaderboard...${NC}"
    curl -s "http://localhost:8003/leaderboard?limit=5" | python -m json.tool 2>/dev/null
    
    # 8. Check heatmap
    echo ""
    echo -e "${YELLOW}8. Fetching sentiment heatmap...${NC}"
    curl -s "http://localhost:8001/sentinel/heatmap?min_lat=12.8&max_lat=13.1&min_lng=77.5&max_lng=77.7" | python -m json.tool 2>/dev/null
    
    echo ""
    echo -e "${GREEN}✓ Demo complete!${NC}"
}

# Smoke tests
run_smoke_tests() {
    echo ""
    echo -e "${BLUE}Running smoke tests...${NC}"
    echo "======================"
    
    PASSED=0
    FAILED=0
    
    # Test 1: Sentinel health
    if curl -s "http://localhost:8001/health" | grep -q "healthy"; then
        echo -e "${GREEN}✓${NC} Sentinel health check"
        ((PASSED++))
    else
        echo -e "${YELLOW}✗${NC} Sentinel health check"
        ((FAILED++))
    fi
    
    # Test 2: QR generation
    if curl -s -X POST "http://localhost:8002/admin/qr/generate" \
        -H "Content-Type: application/json" \
        -d '{"vehicle_id": "TEST", "trip_id": "TEST"}' | grep -q "qr_id"; then
        echo -e "${GREEN}✓${NC} QR generation"
        ((PASSED++))
    else
        echo -e "${YELLOW}✗${NC} QR generation"
        ((FAILED++))
    fi
    
    # Test 3: Driver score fetch
    if curl -s "http://localhost:8003/driver-score/DRV001" | grep -q "total_score"; then
        echo -e "${GREEN}✓${NC} Driver score fetch"
        ((PASSED++))
    else
        echo -e "${YELLOW}✗${NC} Driver score fetch"
        ((FAILED++))
    fi
    
    # Test 4: Leaderboard
    if curl -s "http://localhost:8003/leaderboard" | grep -q "leaderboard"; then
        echo -e "${GREEN}✓${NC} Leaderboard fetch"
        ((PASSED++))
    else
        echo -e "${YELLOW}✗${NC} Leaderboard fetch"
        ((FAILED++))
    fi
    
    # Test 5: Beacon nudge
    if curl -s -X POST "http://localhost:8004/beacon/trigger" \
        -H "Content-Type: application/json" \
        -d '{"vehicle_id": "TEST"}' | grep -q "nudge_id"; then
        echo -e "${GREEN}✓${NC} Beacon nudge trigger"
        ((PASSED++))
    else
        echo -e "${YELLOW}✗${NC} Beacon nudge trigger"
        ((FAILED++))
    fi
    
    echo ""
    echo -e "Results: ${GREEN}$PASSED passed${NC}, ${YELLOW}$FAILED failed${NC}"
}

# Main
case "${1:-demo}" in
    "start")
        start_services
        ;;
    "demo")
        run_demo
        ;;
    "test")
        run_smoke_tests
        ;;
    "all")
        start_services
        sleep 3
        run_demo
        run_smoke_tests
        ;;
    *)
        echo "Usage: $0 {start|demo|test|all}"
        exit 1
        ;;
esac
