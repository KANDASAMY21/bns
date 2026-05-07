"""
API Routes for Prediction and History
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks, UploadFile, File, Request
from fastapi.responses import JSONResponse
from typing import Dict, Any, List, Optional
import logging
import asyncio
import json
from datetime import datetime

from models import (
    CrimeReport, PredictionRequest, PredictionResponse, 
    HistoryResponse, StatisticsResponse, ErrorResponse
)
from services.groq_service import groq_service
from services.mongodb_service import mongodb_service
from utils.section_mapping import rule_engine

logger = logging.getLogger(__name__)
router = APIRouter()

@router.post("/predict-section", response_model=PredictionResponse)
async def predict_sections(request: PredictionRequest):
    """Predict BNS sections for a crime report"""
    try:
        start_time = datetime.now()
        
        # Validate input
        crime_report = request.crime_report.dict()
        
        logger.info(f"Received prediction request for crime type: {crime_report.get('crimeType')}")
        
        # Step 1: Apply rule engine
        rule_analysis = rule_engine.analyze_crime_details(crime_report)
        candidate_sections = rule_analysis["candidate_sections"]
        
        if not candidate_sections:
            raise HTTPException(
                status_code=400, 
                detail="No candidate sections found for the given crime type"
            )
        
        logger.info(f"Rule engine found {len(candidate_sections)} candidate sections")
        
        # Step 2: Get LLM prediction
        try:
            llm_result = await groq_service.predict_sections(crime_report, candidate_sections)
            prediction_data = llm_result["prediction"]
            processing_time = llm_result["processing_time_ms"]
            
            logger.info(f"LLM prediction completed in {processing_time}ms")
            
        except Exception as e:
            logger.error(f"LLM prediction failed: {str(e)}")
            # Fallback to rule-based prediction
            logger.info("Using rule-based fallback prediction")
            prediction_data = {
                "crime_category": rule_analysis["category"],
                "predicted_sections": [
                    {
                        "section": section["section"],
                        "title": section["title"],
                        "confidence": 75,  # Default confidence for rule-based
                        "reason": f"Based on crime type '{crime_report.get('crimeType')}' and rule-based analysis"
                    }
                    for section in candidate_sections[:3]  # Top 3 sections
                ],
                "severity": rule_analysis["severity"]
            }
            processing_time = 100  # Minimal processing time for fallback
        
        # Step 3: Store in database
        try:
            # Store original crime report
            crime_report_db = {
                "crime_type": crime_report.get("crimeType"),
                "case_ref": crime_report.get("caseRef"),
                "case_status": crime_report.get("caseStatus"),
                "officer": crime_report.get("officer"),
                "stolen_amt": crime_report.get("stolenAmt"),
                "time_of_theft": crime_report.get("timeofTheft"),
                "date_of_theft": crime_report.get("dateOfTheft"),
                "address": crime_report.get("address"),
                "details": crime_report.get("details"),
                "raw_data": crime_report
            }
            crime_report_id = mongodb_service.insert_crime_report(crime_report_db)
            
            # Store prediction result
            prediction_db = {
                "crime_report_id": crime_report_id,
                "crime_type": crime_report.get("crimeType"),
                "case_ref": crime_report.get("caseRef"),
                "officer": crime_report.get("officer"),
                "crime_category": prediction_data["crime_category"],
                "predicted_sections": prediction_data["predicted_sections"],
                "severity": prediction_data["severity"],
                "confidence_score": max([s["confidence"] for s in prediction_data["predicted_sections"]]),
                "reasoning": prediction_data["predicted_sections"][0]["reason"] if prediction_data["predicted_sections"] else "",
                "processing_time_ms": processing_time,
                "rule_analysis": rule_analysis,
                "llm_used": "llm_result" in locals()
            }
            prediction_id = mongodb_service.insert_prediction(prediction_db)
            
            logger.info(f"Prediction stored with ID: {prediction_id}")
            
        except Exception as e:
            logger.error(f"Database storage failed: {str(e)}")
            # Continue without database storage
        
        # Step 4: Return response
        total_processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
        
        return PredictionResponse(
            success=True,
            message="Sections predicted successfully",
            prediction_id=prediction_id if 'prediction_id' in locals() else None,
            result=prediction_data,
            processing_time_ms=total_processing_time
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Prediction request failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")

@router.get("/history", response_model=HistoryResponse)
async def get_history(limit: int = 100, skip: int = 0, search: Optional[str] = None):
    """Get prediction history with optional search"""
    try:
        logger.info(f"History request: limit={limit}, skip={skip}, search={search}")
        
        if search:
            predictions = mongodb_service.search_predictions(search, limit)
        else:
            predictions = mongodb_service.get_all_predictions(limit, skip)
        
        total_count = len(predictions)
        
        return HistoryResponse(
            success=True,
            message="History retrieved successfully",
            predictions=predictions,
            total_count=total_count
        )
        
    except Exception as e:
        logger.error(f"History request failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve history: {str(e)}")

@router.get("/prediction/{prediction_id}")
async def get_prediction(prediction_id: str):
    """Get a specific prediction by ID"""
    try:
        prediction = mongodb_service.get_prediction_by_id(prediction_id)
        
        if not prediction:
            raise HTTPException(status_code=404, detail="Prediction not found")
        
        return {
            "success": True,
            "message": "Prediction retrieved successfully",
            "prediction": prediction
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get prediction failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve prediction: {str(e)}")

@router.get("/statistics", response_model=StatisticsResponse)
async def get_statistics():
    """Get system statistics"""
    try:
        logger.info("Statistics request received")
        
        stats = mongodb_service.get_statistics()
        
        # Add LLM service health
        llm_health = await groq_service.health_check()
        stats["llm_service"] = llm_health
        
        return StatisticsResponse(
            success=True,
            message="Statistics retrieved successfully",
            statistics=stats
        )
        
    except Exception as e:
        logger.error(f"Statistics request failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve statistics: {str(e)}")

@router.delete("/prediction/{prediction_id}")
async def delete_prediction(prediction_id: str):
    """Delete a prediction by ID"""
    try:
        success = mongodb_service.delete_prediction(prediction_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Prediction not found")
        
        return {
            "success": True,
            "message": "Prediction deleted successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Delete prediction failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to delete prediction: {str(e)}")

@router.get("/officer/{officer_name}")
async def get_predictions_by_officer(officer_name: str, limit: int = 50):
    """Get predictions by investigating officer"""
    try:
        predictions = mongodb_service.get_predictions_by_officer(officer_name, limit)
        
        return {
            "success": True,
            "message": f"Predictions for officer '{officer_name}' retrieved successfully",
            "predictions": predictions,
            "total_count": len(predictions)
        }
        
    except Exception as e:
        logger.error(f"Get predictions by officer failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve predictions: {str(e)}")

@router.post("/batch-predict")
async def batch_predict(requests: List[PredictionRequest]):
    """Batch predict sections for multiple crime reports"""
    try:
        logger.info(f"Batch prediction request for {len(requests)} crime reports")
        
        results = []
        errors = []
        
        for i, req in enumerate(requests):
            try:
                result = await predict_sections(req)
                results.append({
                    "index": i,
                    "success": True,
                    "result": result.dict()
                })
            except Exception as e:
                errors.append({
                    "index": i,
                    "error": str(e)
                })
        
        return {
            "success": True,
            "message": f"Batch prediction completed: {len(results)} successful, {len(errors)} failed",
            "results": results,
            "errors": errors
        }
        
    except Exception as e:
        logger.error(f"Batch prediction failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Batch prediction failed: {str(e)}")

@router.get("/health")
async def health_check():
    """Health check for the prediction service"""
    try:
        # Check database connection
        try:
            stats = mongodb_service.get_statistics()
            db_status = "healthy"
        except:
            db_status = "unhealthy"
        
        # Check LLM service
        llm_health = await groq_service.health_check()
        
        overall_status = "healthy" if db_status == "healthy" and llm_health["status"] == "healthy" else "unhealthy"
        
        return {
            "status": overall_status,
            "database": db_status,
            "llm_service": llm_health,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }

@router.get("/sections")
async def get_available_sections():
    """Get all available BNS sections"""
    try:
        all_sections = []
        
        for crime_type, sections in rule_engine.section_map.items():
            for section in sections:
                if section not in all_sections:
                    all_sections.append(section)
        
        return {
            "success": True,
            "message": "Available sections retrieved successfully",
            "sections": all_sections,
            "total_count": len(all_sections)
        }
        
    except Exception as e:
        logger.error(f"Get sections failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve sections: {str(e)}")

@router.get("/crime-types")
async def get_crime_types():
    """Get all supported crime types"""
    try:
        crime_types = list(rule_engine.section_map.keys())
        
        return {
            "success": True,
            "message": "Crime types retrieved successfully",
            "crime_types": crime_types,
            "total_count": len(crime_types)
        }
        
    except Exception as e:
        logger.error(f"Get crime types failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve crime types: {str(e)}")

@router.post("/test-upload")
async def test_upload(file: UploadFile = File(...)):
    """Test file upload endpoint"""
    try:
        logger.info(f"Test upload received file: {file.filename}")
        content = await file.read()
        logger.info(f"File content length: {len(content)}")
        logger.info(f"File content preview: {content[:200]}")
        
        return {
            "success": True,
            "message": "File upload test successful",
            "filename": file.filename,
            "content_type": file.content_type,
            "size": len(content)
        }
    except Exception as e:
        logger.error(f"Test upload failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/debug-batch")
async def debug_batch(request: Request):
    """Debug endpoint to see what we receive"""
    try:
        logger.info("=== DEBUG: Received debug batch request ===")
        logger.info(f"Content-Type: {request.headers.get('content-type')}")
        logger.info(f"Method: {request.method}")
        
        # Try to get form data
        try:
            form = await request.form()
            logger.info(f"Form fields: {list(form.keys())}")
            
            for key, value in form.items():
                logger.info(f"Form key: {key}, value type: {type(value)}")
                if hasattr(value, 'filename'):
                    logger.info(f"  - Filename: {value.filename}")
                    logger.info(f"  - Content type: {value.content_type}")
                    
        except Exception as e:
            logger.error(f"Error parsing form: {e}")
            
        return {"status": "debug_complete"}
        
    except Exception as e:
        logger.error(f"Debug endpoint error: {e}")
        return {"error": str(e)}

@router.post("/batch-predict-v2")
async def batch_predict_sections_v2(request: Request):
    """Upload JSON file and predict sections for multiple crime reports - NO VALIDATION"""
    try:
        logger.info("=== BATCH PREDICT V2: Received request ===")
        logger.info(f"Content-Type: {request.headers.get('content-type')}")
        logger.info(f"Method: {request.method}")
        
        # Get raw body first
        body = await request.body()
        logger.info(f"Raw body length: {len(body)}")
        logger.info(f"Raw body preview: {body[:200]}")
        
        # Parse multipart form data manually
        content_type = request.headers.get('content-type', '')
        if 'multipart/form-data' not in content_type:
            logger.error("Not multipart form data")
            return {"error": "Expected multipart form data"}
        
        form = await request.form()
        logger.info(f"Form fields: {list(form.keys())}")
        
        file = form.get("file")
        if not file:
            logger.error("No file found in form")
            return {"error": "No file provided"}
        
        logger.info(f"File found: {file.filename}, type: {file.content_type}")
        
        if not file.filename.endswith('.json'):
            return {"error": "Only JSON files are allowed"}
        
        # Read and parse JSON file
        contents = await file.read()
        logger.info(f"File content length: {len(contents)}")
        
        try:
            crime_data = json.loads(contents)
            logger.info(f"Successfully parsed JSON: {type(crime_data)}")
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error: {e}")
            return {"error": f"Invalid JSON file format: {e}"}
        
        # Handle both single object and array of objects
        if isinstance(crime_data, dict):
            crime_reports = [crime_data]
        elif isinstance(crime_data, list):
            crime_reports = crime_data
        else:
            return {"error": "JSON must contain an object or array of objects"}
        
        logger.info(f"Processing {len(crime_reports)} crime reports")
        
        results = []
        errors = []
        
        # Process each crime report
        for i, report in enumerate(crime_reports):
            try:
                logger.info(f"Processing report {i}: {report.get('crimeType', 'unknown')}")
                
                # Clean the report data
                cleaned_report = {k: v for k, v in report.items() 
                                if not k.startswith('_') and k not in ['companyId', 'loc', '__v']}
                
                # Convert Officer field name if needed
                if 'Officer' in cleaned_report:
                    cleaned_report['officer'] = cleaned_report.pop('Officer')
                
                # Apply rule engine
                rule_analysis = rule_engine.analyze_crime_details(cleaned_report)
                candidate_sections = rule_analysis["candidate_sections"]
                
                if not candidate_sections:
                    errors.append({
                        "index": i,
                        "caseRef": report.get('caseRef', f'Case_{i}'),
                        "error": "No candidate sections found for this crime type"
                    })
                    continue
                
                # Get LLM prediction
                llm_result = await groq_service.predict_sections(cleaned_report, candidate_sections)
                prediction_data = llm_result["prediction"]
                
                # Store in database
                prediction_record = {
                    "crime_report": cleaned_report,
                    "prediction": prediction_data,
                    "timestamp": datetime.now(),
                    "processing_time_ms": llm_result["processing_time_ms"]
                }
                mongodb_service.insert_prediction(prediction_record)
                
                # Add to results
                results.append({
                    "index": i,
                    "caseRef": report.get('caseRef', f'Case_{i}'),
                    "crimeType": report.get('crimeType'),
                    "prediction": prediction_data,
                    "processing_time_ms": llm_result["processing_time_ms"]
                })
                
            except Exception as e:
                logger.error(f"Failed to process report {i}: {str(e)}")
                errors.append({
                    "index": i,
                    "caseRef": report.get('caseRef', f'Case_{i}'),
                    "error": str(e)
                })
        
        return {
            "success": True,
            "message": f"Processed {len(crime_reports)} crime reports",
            "summary": {
                "total_processed": len(crime_reports),
                "successful": len(results),
                "failed": len(errors)
            },
            "results": results,
            "errors": errors
        }
        
    except Exception as e:
        logger.error(f"Batch prediction V2 failed: {str(e)}")
        logger.error(f"Exception type: {type(e).__name__}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        return {"error": f"Batch prediction failed: {str(e)}"}

@router.post("/parse-sections")
async def parse_section_strings(request: Dict[str, Any]):
    """Parse section strings and return BNS sections"""
    try:
        section_strings = request.get("section_strings", [])
        results = []
        
        for section_str in section_strings:
            try:
                parsed_sections = rule_engine.parse_section_string(section_str)
                results.append({
                    "original": section_str,
                    "parsed_sections": parsed_sections,
                    "success": True
                })
            except Exception as e:
                results.append({
                    "original": section_str,
                    "error": str(e),
                    "success": False
                })
        
        return {
            "success": True,
            "message": "Section strings parsed successfully",
            "results": results
        }
        
    except Exception as e:
        logger.error(f"Section parsing failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Section parsing failed: {str(e)}")

@router.post("/batch-predict")
async def batch_predict_sections(request: Request):
    """Original endpoint - kept for compatibility"""
