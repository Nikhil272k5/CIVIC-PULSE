#!/bin/bash
# Seed Public Datasets for Sentinel AI
# This script downloads and prepares public datasets for training

set -e

echo "=========================================="
echo "SENTINEL AI - PUBLIC DATA SEEDING"
echo "=========================================="

DATA_DIR="./data"
PUBLIC_DIR="$DATA_DIR/public"
LABELED_DIR="$DATA_DIR/labeled"

mkdir -p "$PUBLIC_DIR"
mkdir -p "$LABELED_DIR"

# Function to check if kaggle is available
check_kaggle() {
    if command -v kaggle &> /dev/null; then
        echo "Kaggle CLI found"
        return 0
    else
        echo "Kaggle CLI not found. Install with: pip install kaggle"
        echo "Set KAGGLE_USERNAME and KAGGLE_KEY environment variables"
        return 1
    fi
}

# Function to download with curl fallback
download_file() {
    local url=$1
    local output=$2
    
    if command -v wget &> /dev/null; then
        wget -q -O "$output" "$url"
    elif command -v curl &> /dev/null; then
        curl -sL -o "$output" "$url"
    else
        echo "Neither wget nor curl found. Cannot download files."
        return 1
    fi
}

echo ""
echo "1. Checking BMTC GTFS Dataset..."
if [ -d "$DATA_DIR/bmtc-gtfs" ] && [ -f "$DATA_DIR/bmtc-gtfs/stops.csv" ]; then
    echo "   ✓ BMTC GTFS already present"
else
    echo "   BMTC GTFS not found. Download from:"
    echo "   https://www.kaggle.com/datasets/anikets95/bmtc-gtfs-dataset"
    echo "   Extract to: $DATA_DIR/bmtc-gtfs/"
fi

echo ""
echo "2. Checking Hindi News Dataset (archive 6)..."
if [ -d "$DATA_DIR/sentiment-dataset/Final" ]; then
    echo "   ✓ Hindi News dataset already present"
else
    echo "   Hindi News dataset not found. Download from:"
    echo "   https://www.kaggle.com/datasets/..."
    echo "   Extract to: $DATA_DIR/sentiment-dataset/"
fi

echo ""
echo "3. Downloading IndicNLP resources..."
# IndicNLP Catalog
INDIC_URL="https://raw.githubusercontent.com/AI4Bharat/IndicNLP-Datasets/master/README.md"
if [ ! -f "$PUBLIC_DIR/indicnlp_readme.md" ]; then
    echo "   Downloading IndicNLP catalog info..."
    download_file "$INDIC_URL" "$PUBLIC_DIR/indicnlp_readme.md" || echo "   Failed to download"
else
    echo "   ✓ IndicNLP readme present"
fi

echo ""
echo "4. Checking sample labeled data..."
if [ -f "$LABELED_DIR/sample_seed.jsonl" ]; then
    SAMPLE_COUNT=$(wc -l < "$LABELED_DIR/sample_seed.jsonl")
    echo "   ✓ Sample seed data present: $SAMPLE_COUNT examples"
else
    echo "   ✗ Sample seed not found. Run the Sentinel service setup first."
fi

echo ""
echo "5. Code-mixed datasets (manual download)..."
echo "   Download these datasets for better code-mixing support:"
echo ""
echo "   GLUECoS (Hindi-English NLI):"
echo "   https://github.com/microsoft/GLUECoS"
echo ""
echo "   Hinglish Sentiment (Kaggle):"
echo "   https://www.kaggle.com/datasets/... (search 'hinglish sentiment')"
echo ""
echo "   COMI-LINGUA corpus (if accessible):"
echo "   https://arxiv.org/abs/... (check paper for access)"

echo ""
echo "6. OSM/Geofabrik data (optional)..."
echo "   For enhanced geo-matching, download Karnataka extract:"
echo "   https://download.geofabrik.de/asia/india/karnataka-latest.osm.pbf"

echo ""
echo "7. Government grievance data (optional)..."
echo "   CPGRAMS data available at:"
echo "   https://data.gov.in/search?title=grievance"

echo ""
echo "=========================================="
echo "DATASET STATUS SUMMARY"
echo "=========================================="
echo ""

# Summary
DATASETS=0
PRESENT=0

check_dataset() {
    DATASETS=$((DATASETS + 1))
    if [ -e "$1" ]; then
        echo "✓ $2"
        PRESENT=$((PRESENT + 1))
    else
        echo "✗ $2 (not found)"
    fi
}

check_dataset "$DATA_DIR/bmtc-gtfs/stops.csv" "BMTC GTFS stops"
check_dataset "$DATA_DIR/sentiment-dataset/Final" "Hindi News corpus"
check_dataset "$LABELED_DIR/sample_seed.jsonl" "Labeled seed data"
check_dataset "$PUBLIC_DIR/indicnlp_readme.md" "IndicNLP catalog"

echo ""
echo "Datasets present: $PRESENT/$DATASETS"
echo ""

if [ $PRESENT -ge 2 ]; then
    echo "✓ Sufficient data for training. Run:"
    echo "  python train/train_pipeline.py --data ./data/labeled"
else
    echo "⚠ More datasets needed for optimal training."
    echo "  Follow the manual download instructions above."
fi

echo ""
echo "=========================================="
