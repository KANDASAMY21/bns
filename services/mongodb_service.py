"""
MongoDB Service for Database Operations
"""

import os
from typing import Dict, List, Any, Optional
from datetime import datetime
import logging
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, DuplicateKeyError
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

class MongoDBService:
    """MongoDB service for database operations"""
    
    def __init__(self):
        self.connection_string = os.getenv("MONGODB_CONNECTION_STRING", 
            "mongodb://localhost:27017")
        self.database_name = os.getenv("DATABASE_NAME", "bns_system")
        self.client = None
        self.db = None
        self.connect()
    
    def connect(self):
        """Connect to MongoDB"""
        try:
            self.client = MongoClient(self.connection_string)
            self.db = self.client[self.database_name]
            # Test connection
            self.client.admin.command('ping')
            logger.info("Successfully connected to MongoDB")
            
            # Create indexes for better performance
            self._create_indexes()
            
        except ConnectionFailure as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise
    
    def _create_indexes(self):
        """Create database indexes for better performance"""
        try:
            # Crime reports indexes
            crime_collection = self.db["crime_reports"]
            crime_collection.create_index("case_ref")
            crime_collection.create_index("officer")
            crime_collection.create_index("crime_type")
            crime_collection.create_index("timestamp")
            
            # Predictions indexes
            prediction_collection = self.db["predictions"]
            prediction_collection.create_index("case_ref")
            prediction_collection.create_index("officer")
            prediction_collection.create_index("crime_type")
            prediction_collection.create_index("timestamp")
            prediction_collection.create_index("crime_category")
            
            logger.info("Database indexes created successfully")
            
        except Exception as e:
            logger.warning(f"Failed to create indexes: {e}")
    
    def disconnect(self):
        """Disconnect from MongoDB"""
        if self.client:
            self.client.close()
            logger.info("Disconnected from MongoDB")
    
    def insert_crime_report(self, crime_data: Dict[str, Any]) -> str:
        """Insert a new crime report"""
        try:
            collection = self.db["crime_reports"]
            crime_data["timestamp"] = datetime.now()
            result = collection.insert_one(crime_data)
            logger.info(f"Crime report inserted with ID: {result.inserted_id}")
            return str(result.inserted_id)
        except Exception as e:
            logger.error(f"Error inserting crime report: {e}")
            raise
    
    def insert_prediction(self, prediction_data: Dict[str, Any]) -> str:
        """Insert a new prediction result"""
        try:
            collection = self.db["predictions"]
            prediction_data["timestamp"] = datetime.now()
            result = collection.insert_one(prediction_data)
            logger.info(f"Prediction inserted with ID: {result.inserted_id}")
            return str(result.inserted_id)
        except Exception as e:
            logger.error(f"Error inserting prediction: {e}")
            raise
    
    def get_all_predictions(self, limit: int = 100, skip: int = 0) -> List[Dict[str, Any]]:
        """Get all predictions with pagination"""
        try:
            collection = self.db["predictions"]
            predictions = list(collection.find({}).sort("timestamp", -1).skip(skip).limit(limit))
            # Convert ObjectId to string for JSON serialization
            for prediction in predictions:
                prediction["_id"] = str(prediction["_id"])
                if "timestamp" in prediction:
                    prediction["timestamp"] = prediction["timestamp"].isoformat()
            return predictions
        except Exception as e:
            logger.error(f"Error getting predictions: {e}")
            raise
    
    def get_prediction_by_id(self, prediction_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific prediction by ID"""
        try:
            collection = self.db["predictions"]
            from bson.objectid import ObjectId
            prediction = collection.find_one({"_id": ObjectId(prediction_id)})
            if prediction:
                prediction["_id"] = str(prediction["_id"])
                if "timestamp" in prediction:
                    prediction["timestamp"] = prediction["timestamp"].isoformat()
            return prediction
        except Exception as e:
            logger.error(f"Error getting prediction by ID: {e}")
            raise
    
    def search_predictions(self, query: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Search predictions by case reference, officer name, or crime type"""
        try:
            collection = self.db["predictions"]
            search_filter = {
                "$or": [
                    {"case_ref": {"$regex": query, "$options": "i"}},
                    {"officer": {"$regex": query, "$options": "i"}},
                    {"crime_type": {"$regex": query, "$options": "i"}},
                    {"crime_category": {"$regex": query, "$options": "i"}}
                ]
            }
            predictions = list(collection.find(search_filter).sort("timestamp", -1).limit(limit))
            # Convert ObjectId to string for JSON serialization
            for prediction in predictions:
                prediction["_id"] = str(prediction["_id"])
                if "timestamp" in prediction:
                    prediction["timestamp"] = prediction["timestamp"].isoformat()
            return predictions
        except Exception as e:
            logger.error(f"Error searching predictions: {e}")
            raise
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get system statistics"""
        try:
            crime_collection = self.db["crime_reports"]
            prediction_collection = self.db["predictions"]
            
            total_crimes = crime_collection.count_documents({})
            total_predictions = prediction_collection.count_documents({})
            
            # Get most common crime types
            pipeline = [
                {"$group": {"_id": "$crime_type", "count": {"$sum": 1}}},
                {"$sort": {"count": -1}},
                {"$limit": 10}
            ]
            common_crimes = list(prediction_collection.aggregate(pipeline))
            
            # Get most common sections
            pipeline = [
                {"$unwind": "$predicted_sections"},
                {"$group": {"_id": "$predicted_sections.section", "count": {"$sum": 1}}},
                {"$sort": {"count": -1}},
                {"$limit": 10}
            ]
            common_sections = list(prediction_collection.aggregate(pipeline))
            
            # Get predictions by severity
            pipeline = [
                {"$group": {"_id": "$severity", "count": {"$sum": 1}}},
                {"$sort": {"count": -1}}
            ]
            severity_stats = list(prediction_collection.aggregate(pipeline))
            
            # Get recent activity (last 7 days)
            from datetime import timedelta
            week_ago = datetime.now() - timedelta(days=7)
            recent_predictions = prediction_collection.count_documents({
                "timestamp": {"$gte": week_ago}
            })
            
            return {
                "total_crimes": total_crimes,
                "total_predictions": total_predictions,
                "recent_predictions": recent_predictions,
                "common_crime_types": common_crimes,
                "common_sections": common_sections,
                "severity_stats": severity_stats
            }
        except Exception as e:
            logger.error(f"Error getting statistics: {e}")
            raise
    
    def delete_prediction(self, prediction_id: str) -> bool:
        """Delete a prediction by ID"""
        try:
            collection = self.db["predictions"]
            from bson.objectid import ObjectId
            result = collection.delete_one({"_id": ObjectId(prediction_id)})
            return result.deleted_count > 0
        except Exception as e:
            logger.error(f"Error deleting prediction: {e}")
            raise
    
    def update_prediction(self, prediction_id: str, update_data: Dict[str, Any]) -> bool:
        """Update a prediction by ID"""
        try:
            collection = self.db["predictions"]
            from bson.objectid import ObjectId
            update_data["updated_at"] = datetime.now()
            result = collection.update_one(
                {"_id": ObjectId(prediction_id)},
                {"$set": update_data}
            )
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Error updating prediction: {e}")
            raise
    
    def get_predictions_by_officer(self, officer_name: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Get predictions by investigating officer"""
        try:
            collection = self.db["predictions"]
            predictions = list(collection.find(
                {"officer": {"$regex": officer_name, "$options": "i"}}
            ).sort("timestamp", -1).limit(limit))
            
            # Convert ObjectId to string for JSON serialization
            for prediction in predictions:
                prediction["_id"] = str(prediction["_id"])
                if "timestamp" in prediction:
                    prediction["timestamp"] = prediction["timestamp"].isoformat()
            return predictions
        except Exception as e:
            logger.error(f"Error getting predictions by officer: {e}")
            raise
    
    def get_predictions_by_date_range(self, start_date: datetime, end_date: datetime) -> List[Dict[str, Any]]:
        """Get predictions within a date range"""
        try:
            collection = self.db["predictions"]
            predictions = list(collection.find({
                "timestamp": {"$gte": start_date, "$lte": end_date}
            }).sort("timestamp", -1))
            
            # Convert ObjectId to string for JSON serialization
            for prediction in predictions:
                prediction["_id"] = str(prediction["_id"])
                if "timestamp" in prediction:
                    prediction["timestamp"] = prediction["timestamp"].isoformat()
            return predictions
        except Exception as e:
            logger.error(f"Error getting predictions by date range: {e}")
            raise

# Global database instance
mongodb_service = MongoDBService()
