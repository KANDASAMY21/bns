"""
Pydantic Models for Data Validation
"""

from pydantic import BaseModel, Field, validator
from typing import List, Dict, Any, Optional
from datetime import datetime
from enum import Enum

class CrimeType(str, Enum):
    """Crime type enumeration"""
    THEFT = "theft"
    SNATCHING = "snatching"
    MURDER = "murder"
    KIDNAPPING = "kidnapping"
    CHEATING = "cheating"
    ASSAULT = "assault"
    ROBBERY = "robbery"
    BURGLARY = "burglary"
    FRAUD = "fraud"
    OTHER = "other"

class Severity(str, Enum):
    """Severity enumeration"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class CrimeReport(BaseModel):
    """Crime report input model"""
    crimeType: str = Field(..., description="Type of crime")
    caseRef: str = Field(..., description="Case reference number")
    caseStatus: str = Field(..., description="Current case status")
    officer: str = Field(..., description="Investigating officer name")
    stolenAmt: Optional[str] = Field(None, description="Amount stolen if applicable")
    timeofTheft: Optional[str] = Field(None, description="Time of theft")
    dateOfTheft: Optional[str] = Field(None, description="Date of theft")
    address: str = Field(..., description="Location of crime")
    details: str = Field(..., description="Detailed crime description")
    
    @validator('crimeType')
    def validate_crime_type(cls, v):
        """Validate crime type"""
        valid_types = ['theft', 'snatching', 'murder', 'kidnapping', 'cheating', 
                      'assault', 'robbery', 'burglary', 'fraud', 'other']
        if v.lower() not in valid_types:
            return 'other'
        return v.lower()

class SectionPrediction(BaseModel):
    """Individual section prediction model"""
    section: str = Field(..., description="BNS section number")
    title: str = Field(..., description="Section title")
    confidence: int = Field(..., ge=0, le=100, description="Confidence score (0-100)")
    reason: str = Field(..., description="Reason for prediction")

class PredictionResult(BaseModel):
    """Complete prediction result model"""
    crime_category: str = Field(..., description="Predicted crime category")
    predicted_sections: List[SectionPrediction] = Field(..., description="List of predicted sections")
    severity: Severity = Field(..., description="Crime severity")
    
    @validator('predicted_sections')
    def validate_sections(cls, v):
        """Ensure at least one section is predicted"""
        if len(v) == 0:
            raise ValueError("At least one section must be predicted")
        return v

class CrimeReportDB(BaseModel):
    """Crime report model for database storage"""
    crime_type: str
    case_ref: str
    case_status: str
    officer: str
    stolen_amt: Optional[str] = None
    time_of_theft: Optional[str] = None
    date_of_theft: Optional[str] = None
    address: str
    details: str
    timestamp: datetime
    raw_data: Dict[str, Any]

class PredictionDB(BaseModel):
    """Prediction model for database storage"""
    crime_report_id: str
    crime_type: str
    case_ref: str
    officer: str
    crime_category: str
    predicted_sections: List[Dict[str, Any]]
    severity: str
    confidence_score: float
    reasoning: str
    timestamp: datetime
    processing_time_ms: int

class PredictionRequest(BaseModel):
    """Request model for prediction API"""
    crime_report: CrimeReport

class PredictionResponse(BaseModel):
    """Response model for prediction API"""
    success: bool
    message: str
    prediction_id: Optional[str] = None
    result: Optional[PredictionResult] = None
    processing_time_ms: Optional[int] = None

class HistoryResponse(BaseModel):
    """Response model for history API"""
    success: bool
    message: str
    predictions: List[Dict[str, Any]]
    total_count: int

class StatisticsResponse(BaseModel):
    """Response model for statistics API"""
    success: bool
    message: str
    statistics: Dict[str, Any]

class ErrorResponse(BaseModel):
    """Error response model"""
    success: bool = False
    message: str
    error_code: Optional[str] = None
    details: Optional[Dict[str, Any]] = None

# System configuration models
class SystemConfig(BaseModel):
    """System configuration model"""
    groq_api_key: str
    groq_model: str = "llama-3.1-8b-instant"
    mongodb_connection_string: str
    database_name: str = "bns_system"
    max_retries: int = 3
    timeout_seconds: int = 30
    confidence_threshold: int = 50
