from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from contextlib import asynccontextmanager
import os
from dotenv import load_dotenv
import logging
from datetime import datetime
from typing import Dict, Any

from data_ingestion import DataIngestionPipeline
from data_processing import DataProcessor

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# MongoDB configuration
MONGO_URL = os.getenv("MONGO_URL")
DB_NAME = os.getenv("DB_NAME", "production_db")

# Global variables
db = None
scheduler = None
data_ingestion = DataIngestionPipeline()
data_processor = DataProcessor()


async def run_data_pipeline():
    """Main data pipeline that runs periodically"""
    try:
        logger.info("=" * 60)
        logger.info("Starting scheduled data pipeline execution...")
        logger.info("=" * 60)
        
        # Step 1: Fetch data from all sources
        raw_data = await data_ingestion.fetch_all_data()
        
        # Step 2: Process and validate data
        processed_data = data_processor.process_pipeline_data(raw_data)
        
        # Step 3: Store in MongoDB
        # Clear old products (we want fresh data each time)
        await db.products.delete_many({})
        
        # Insert clean data
        if processed_data['clean_data']['products']:
            await db.products.insert_many(processed_data['clean_data']['products'])
            logger.info(f"✓ Inserted {len(processed_data['clean_data']['products'])} products")
        
        if processed_data['clean_data']['transactions']:
            await db.transactions.insert_many(processed_data['clean_data']['transactions'])
            logger.info(f"✓ Inserted {len(processed_data['clean_data']['transactions'])} transactions")
        
        if processed_data['clean_data']['crypto_prices']:
            await db.crypto_prices.insert_many(processed_data['clean_data']['crypto_prices'])
            logger.info(f"✓ Inserted {len(processed_data['clean_data']['crypto_prices'])} crypto prices")
        
        # Store analytics
        await db.analytics.insert_one(processed_data['analytics'])
        logger.info(f"✓ Stored analytics")
        
        # Store quality report
        await db.quality_reports.insert_one(processed_data['quality_report'])
        logger.info(f"✓ Stored quality report")
        
        # Store anomaly report
        await db.anomaly_reports.insert_one(processed_data['anomaly_report'])
        logger.info(f"✓ Stored anomaly report")
        
        logger.info("=" * 60)
        logger.info("✅ Pipeline completed successfully!")
        logger.info(f"📊 Quality Score: {processed_data['quality_report']['overall_quality_score']:.2%}")
        logger.info(f"💰 Total Revenue: ${processed_data['analytics']['total_revenue']:,.2f}")
        logger.info("=" * 60)
        
    except Exception as e:
        logger.error(f"❌ Pipeline execution failed: {e}", exc_info=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan (startup and shutdown)"""
    global db, scheduler
    
    # Startup
    logger.info("🚀 Starting E-Commerce Analytics Backend...")
    
    # Connect to MongoDB
    try:
        client = AsyncIOMotorClient(MONGO_URL)
        db = client[DB_NAME]
        await db.command("ping")
        logger.info("✅ Connected to MongoDB successfully!")
    except Exception as e:
        logger.error(f"❌ Failed to connect to MongoDB: {e}")
        raise
    
    # Initialize scheduler
    scheduler = AsyncIOScheduler()
    
    # Run pipeline immediately on startup
    logger.info("🔄 Running initial data pipeline...")
    await run_data_pipeline()
    
    # Schedule pipeline to run every 5 minutes
    scheduler.add_job(
        run_data_pipeline,
        trigger=IntervalTrigger(minutes=5),
        id='data_ingestion_job',
        name='Data Ingestion Pipeline',
        replace_existing=True
    )
    
    scheduler.start()
    logger.info("⏰ Scheduler started - pipeline will run every 5 minutes")
    
    yield
    
    # Shutdown
    logger.info("🛑 Shutting down...")
    if scheduler:
        scheduler.shutdown()
    logger.info("👋 Goodbye!")


# Create FastAPI app
app = FastAPI(
    title="E-Commerce Analytics API",
    description="Real-time analytics platform for e-commerce data",
    version="1.0.0",
    lifespan=lifespan
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:3000").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# API Routes
@app.get("/api/")
async def root():
    """Health check endpoint"""
    return {
        "status": "running",
        "message": "E-Commerce Analytics API is running!",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.post("/api/ingest-data")
async def trigger_ingestion():
    """Manually trigger data ingestion pipeline"""
    try:
        await run_data_pipeline()
        return {
            "status": "success",
            "message": "Data pipeline executed successfully"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/analytics/overview")
async def get_analytics_overview():
    """Get business analytics overview"""
    try:
        latest_analytics = await db.analytics.find_one(
            sort=[("calculated_at", -1)]
        )
        
        if not latest_analytics:
            raise HTTPException(status_code=404, detail="No analytics data available")
        
        # Remove MongoDB _id field
        latest_analytics.pop('_id', None)
        
        return latest_analytics
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/analytics/quality")
async def get_quality_report():
    """Get data quality report"""
    try:
        latest_quality = await db.quality_reports.find_one(
            sort=[("processed_at", -1)]
        )
        
        if not latest_quality:
            raise HTTPException(status_code=404, detail="No quality data available")
        
        latest_quality.pop('_id', None)
        
        return latest_quality
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/analytics/anomalies")
async def get_anomalies():
    """Get anomaly detection results"""
    try:
        latest_anomalies = await db.anomaly_reports.find_one(
            sort=[("analyzed_at", -1)]
        )
        
        if not latest_anomalies:
            raise HTTPException(status_code=404, detail="No anomaly data available")
        
        latest_anomalies.pop('_id', None)
        
        return latest_anomalies
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/analytics/transactions")
async def get_recent_transactions():
    """Get recent transactions"""
    try:
        transactions = await db.transactions.find().sort("timestamp", -1).limit(20).to_list(20)
        
        # Remove MongoDB _id field
        for txn in transactions:
            txn.pop('_id', None)
        
        return {"transactions": transactions}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/analytics/products")
async def get_products():
    """Get product catalog"""
    try:
        products = await db.products.find().limit(10).to_list(10)
        
        for product in products:
            product.pop('_id', None)
        
        return {"products": products}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/analytics/crypto")
async def get_crypto_prices():
    """Get cryptocurrency prices"""
    try:
        crypto_prices = await db.crypto_prices.find().sort("fetched_at", -1).limit(10).to_list(10)
        
        for crypto in crypto_prices:
            crypto.pop('_id', None)
        
        return {"crypto_prices": crypto_prices}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/analytics/dashboard")
async def get_dashboard_data():
    """Get all dashboard data in one optimized call"""
    try:
        # Fetch all data in parallel
        latest_analytics = await db.analytics.find_one(sort=[("calculated_at", -1)])
        latest_quality = await db.quality_reports.find_one(sort=[("processed_at", -1)])
        latest_anomalies = await db.anomaly_reports.find_one(sort=[("analyzed_at", -1)])
        recent_transactions = await db.transactions.find().sort("timestamp", -1).limit(20).to_list(20)
        products = await db.products.find().limit(10).to_list(10)
        crypto_prices = await db.crypto_prices.find().sort("fetched_at", -1).limit(10).to_list(10)
        
        # Remove MongoDB _id fields
        for item in [latest_analytics, latest_quality, latest_anomalies]:
            if item:
                item.pop('_id', None)
        
        for item in recent_transactions + products + crypto_prices:
            item.pop('_id', None)
        
        return {
            "analytics": latest_analytics or {},
            "quality": latest_quality or {},
            "anomalies": latest_anomalies or {},
            "recent_transactions": recent_transactions,
            "products": products,
            "crypto_prices": crypto_prices,
            "last_updated": datetime.utcnow().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", 8001))
    )