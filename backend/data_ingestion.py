import requests
import random
from datetime import datetime, timedelta
from typing import Dict, List, Any
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataIngestionPipeline:
    """Handles data ingestion from multiple sources"""
    
    def __init__(self):
        self.fake_store_api = "https://fakestoreapi.com/products"
        self.coingecko_api = "https://api.coingecko.com/api/v3/coins/markets"
        self.timeout = 10  # seconds
    
    async def fetch_products(self) -> List[Dict[str, Any]]:
        """Fetch products from Fake Store API"""
        try:
            logger.info("Fetching products from Fake Store API...")
            response = requests.get(self.fake_store_api, timeout=self.timeout)
            response.raise_for_status()
            products = response.json()
            
            # Add metadata
            for product in products:
                product['fetched_at'] = datetime.utcnow().isoformat()
                product['data_source'] = 'fake_store_api'
            
            logger.info(f"Successfully fetched {len(products)} products")
            return products
        except Exception as e:
            logger.error(f"Error fetching products: {e}")
            return []
    
    async def fetch_crypto_prices(self) -> List[Dict[str, Any]]:
        """Fetch cryptocurrency prices from CoinGecko API"""
        try:
            logger.info("Fetching crypto prices from CoinGecko...")
            params = {
                'vs_currency': 'usd',
                'order': 'market_cap_desc',
                'per_page': 10,
                'page': 1
            }
            response = requests.get(self.coingecko_api, params=params, timeout=self.timeout)
            response.raise_for_status()
            crypto_data = response.json()
            
            # Add metadata
            for crypto in crypto_data:
                crypto['fetched_at'] = datetime.utcnow().isoformat()
                crypto['data_source'] = 'coingecko_api'
            
            logger.info(f"Successfully fetched {len(crypto_data)} crypto prices")
            return crypto_data
        except Exception as e:
            logger.error(f"Error fetching crypto prices: {e}")
            return []
    
    def generate_synthetic_transactions(self, products: List[Dict], count: int = 100) -> List[Dict[str, Any]]:
        """Generate synthetic transaction data"""
        if not products:
            logger.warning("No products available for transaction generation")
            return []
        
        logger.info(f"Generating {count} synthetic transactions...")
        transactions = []
        payment_methods = ['credit_card', 'debit_card', 'paypal', 'crypto']
        statuses = ['completed', 'pending', 'failed']
        
        for i in range(count):
            product = random.choice(products)
            quantity = random.randint(1, 5)
            unit_price = product['price']
            total_amount = round(unit_price * quantity, 2)
            
            # Random timestamp within last 24 hours
            hours_ago = random.randint(0, 24)
            timestamp = datetime.utcnow() - timedelta(hours=hours_ago)
            
            transaction = {
                'transaction_id': f"TXN-{int(timestamp.timestamp())}{i:03d}",
                'product_id': product['id'],
                'product_title': product['title'],
                'category': product.get('category', 'unknown'),
                'quantity': quantity,
                'unit_price': unit_price,
                'total_amount': total_amount,
                'customer_id': f"CUST-{random.randint(1000, 9999)}",
                'payment_method': random.choice(payment_methods),
                'status': random.choices(statuses, weights=[0.85, 0.10, 0.05])[0],
                'timestamp': timestamp.isoformat(),
                'data_source': 'generated'
            }
            transactions.append(transaction)
        
        logger.info(f"Successfully generated {len(transactions)} transactions")
        return transactions
    
    async def fetch_all_data(self) -> Dict[str, Any]:
        """Orchestrate all data fetching"""
        logger.info("Starting data ingestion pipeline...")
        
        # Fetch data from all sources
        products = await self.fetch_products()
        crypto_prices = await self.fetch_crypto_prices()
        transactions = self.generate_synthetic_transactions(products, count=100)
        
        result = {
            'products': products,
            'crypto_prices': crypto_prices,
            'transactions': transactions,
            'ingestion_timestamp': datetime.utcnow().isoformat()
        }
        
        logger.info("Data ingestion pipeline completed successfully!")
        logger.info(f"Summary: {len(products)} products, {len(crypto_prices)} cryptos, {len(transactions)} transactions")
        
        return result