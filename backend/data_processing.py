import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, List, Any, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataProcessor:
    """Handles data validation, quality checks, and analytics"""
    
    def __init__(self):
        self.quality_thresholds = {
            'min_price': 0,
            'max_price': 10000,
            'min_quantity': 1,
            'max_quantity': 1000
        }
    
    def validate_product_data(self, products: List[Dict]) -> Tuple[List[Dict], Dict[str, Any]]:
        """Validate product data and return clean data + quality report"""
        if not products:
            return [], {'total_records': 0, 'valid_records': 0, 'quality_score': 0}
        
        logger.info(f"Validating {len(products)} products...")
        df = pd.DataFrame(products)
        initial_count = len(df)
        
        issues = []
        
        # Check for required fields
        required_fields = ['id', 'title', 'price', 'category']
        for field in required_fields:
            if field not in df.columns:
                issues.append(f"Missing required field: {field}")
                return [], {'total_records': initial_count, 'valid_records': 0, 'quality_score': 0, 'issues': issues}
        
        # Remove records with missing values
        before_dropna = len(df)
        df = df.dropna(subset=required_fields)
        if len(df) < before_dropna:
            issues.append(f"Removed {before_dropna - len(df)} records with missing values")
        
        # Validate price range
        df = df[
            (df['price'] >= self.quality_thresholds['min_price']) & 
            (df['price'] <= self.quality_thresholds['max_price'])
        ]
        if len(df) < before_dropna:
            issues.append(f"Removed records with invalid prices")
        
        # Remove duplicates
        before_dedup = len(df)
        df = df.drop_duplicates(subset=['id'])
        if len(df) < before_dedup:
            issues.append(f"Removed {before_dedup - len(df)} duplicate records")
        
        valid_count = len(df)
        quality_score = valid_count / initial_count if initial_count > 0 else 0
        
        quality_report = {
            'total_records': initial_count,
            'valid_records': valid_count,
            'invalid_records': initial_count - valid_count,
            'quality_score': round(quality_score, 2),
            'issues': issues,
            'validated_at': datetime.utcnow().isoformat()
        }
        
        logger.info(f"Product validation complete: {valid_count}/{initial_count} valid (quality: {quality_score:.2%})")
        
        return df.to_dict('records'), quality_report
    
    def validate_transaction_data(self, transactions: List[Dict]) -> Tuple[List[Dict], Dict[str, Any]]:
        """Validate transaction data"""
        if not transactions:
            return [], {'total_records': 0, 'valid_records': 0, 'quality_score': 0}
        
        logger.info(f"Validating {len(transactions)} transactions...")
        df = pd.DataFrame(transactions)
        initial_count = len(df)
        
        issues = []
        
        # Check required fields
        required_fields = ['transaction_id', 'total_amount', 'quantity']
        for field in required_fields:
            if field not in df.columns:
                issues.append(f"Missing required field: {field}")
                return [], {'total_records': initial_count, 'valid_records': 0, 'quality_score': 0, 'issues': issues}
        
        # Remove records with missing values
        df = df.dropna(subset=required_fields)
        
        # Validate amount and quantity ranges
        df = df[
            (df['total_amount'] >= 0) & 
            (df['total_amount'] <= 100000) &
            (df['quantity'] >= self.quality_thresholds['min_quantity']) &
            (df['quantity'] <= self.quality_thresholds['max_quantity'])
        ]
        
        # Remove duplicates
        df = df.drop_duplicates(subset=['transaction_id'])
        
        valid_count = len(df)
        quality_score = valid_count / initial_count if initial_count > 0 else 0
        
        quality_report = {
            'total_records': initial_count,
            'valid_records': valid_count,
            'invalid_records': initial_count - valid_count,
            'quality_score': round(quality_score, 2),
            'issues': issues,
            'validated_at': datetime.utcnow().isoformat()
        }
        
        logger.info(f"Transaction validation complete: {valid_count}/{initial_count} valid (quality: {quality_score:.2%})")
        
        return df.to_dict('records'), quality_report
    
    def detect_anomalies(self, transactions: List[Dict]) -> Dict[str, Any]:
        """Detect anomalies in transaction data using IQR method"""
        if not transactions:
            return {'anomalies_detected': 0, 'anomaly_rate': 0, 'details': []}
        
        logger.info("Detecting anomalies in transactions...")
        df = pd.DataFrame(transactions)
        
        if 'total_amount' not in df.columns:
            return {'anomalies_detected': 0, 'anomaly_rate': 0, 'details': []}
        
        # IQR method for outlier detection
        Q1 = df['total_amount'].quantile(0.25)
        Q3 = df['total_amount'].quantile(0.75)
        IQR = Q3 - Q1
        
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR
        
        # Find anomalies
        anomalies = df[(df['total_amount'] < lower_bound) | (df['total_amount'] > upper_bound)]
        
        anomaly_details = []
        for _, row in anomalies.iterrows():
            anomaly_details.append({
                'transaction_id': row.get('transaction_id', 'unknown'),
                'total_amount': float(row['total_amount']),
                'reason': 'Amount outside normal range',
                'severity': 'medium'
            })
        
        anomaly_report = {
            'total_transactions': len(df),
            'anomalies_detected': len(anomalies),
            'anomaly_rate': round(len(anomalies) / len(df), 3) if len(df) > 0 else 0,
            'details': anomaly_details[:10],  # Limit to top 10
            'analyzed_at': datetime.utcnow().isoformat()
        }
        
        logger.info(f"Anomaly detection complete: {len(anomalies)} anomalies found ({anomaly_report['anomaly_rate']:.1%})")
        
        return anomaly_report
    
    def calculate_analytics(self, transactions: List[Dict], products: List[Dict]) -> Dict[str, Any]:
        """Calculate business analytics from transaction data"""
        if not transactions:
            return {}
        
        logger.info("Calculating analytics...")
        df = pd.DataFrame(transactions)
        
        # Basic metrics
        total_revenue = float(df['total_amount'].sum()) if 'total_amount' in df.columns else 0
        total_transactions = len(df)
        avg_transaction = float(df['total_amount'].mean()) if 'total_amount' in df.columns else 0
        total_items_sold = int(df['quantity'].sum()) if 'quantity' in df.columns else 0
        
        # Revenue by category
        revenue_by_category = {}
        if 'category' in df.columns and 'total_amount' in df.columns:
            revenue_by_category = df.groupby('category')['total_amount'].sum().to_dict()
            revenue_by_category = {k: float(v) for k, v in revenue_by_category.items()}
        
        # Payment method distribution
        payment_distribution = {}
        if 'payment_method' in df.columns:
            payment_distribution = df['payment_method'].value_counts().to_dict()
            payment_distribution = {k: int(v) for k, v in payment_distribution.items()}
        
        # Top products by quantity sold
        top_products = {}
        if 'product_title' in df.columns and 'quantity' in df.columns:
            top_products = df.groupby('product_title')['quantity'].sum().nlargest(5).to_dict()
            top_products = {k: int(v) for k, v in top_products.items()}
        
        analytics = {
            'total_revenue': round(total_revenue, 2),
            'total_transactions': total_transactions,
            'average_transaction_value': round(avg_transaction, 2),
            'total_items_sold': total_items_sold,
            'revenue_by_category': revenue_by_category,
            'payment_method_distribution': payment_distribution,
            'top_products': top_products,
            'calculated_at': datetime.utcnow().isoformat()
        }
        
        logger.info(f"Analytics calculated: ${total_revenue:,.2f} revenue from {total_transactions} transactions")
        
        return analytics
    
    def process_pipeline_data(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process all pipeline data and return comprehensive results"""
        logger.info("Starting data processing pipeline...")
        
        # Validate products
        clean_products, product_quality = self.validate_product_data(raw_data.get('products', []))
        
        # Validate transactions
        clean_transactions, transaction_quality = self.validate_transaction_data(raw_data.get('transactions', []))
        
        # Detect anomalies
        anomaly_report = self.detect_anomalies(clean_transactions)
        
        # Calculate analytics
        analytics = self.calculate_analytics(clean_transactions, clean_products)
        
        # Overall quality score (weighted average)
        overall_quality = (
            product_quality.get('quality_score', 0) * 0.4 + 
            transaction_quality.get('quality_score', 0) * 0.6
        )
        
        result = {
            'clean_data': {
                'products': clean_products,
                'transactions': clean_transactions,
                'crypto_prices': raw_data.get('crypto_prices', [])
            },
            'quality_report': {
                'products': product_quality,
                'transactions': transaction_quality,
                'overall_quality_score': round(overall_quality, 2),
                'processed_at': datetime.utcnow().isoformat()
            },
            'anomaly_report': anomaly_report,
            'analytics': analytics
        }
        
        logger.info(f"Data processing complete! Overall quality: {overall_quality:.2%}")
        
        return result