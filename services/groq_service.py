"""
Groq LLM Service Integration
"""

import os
import json
import asyncio
import aiohttp
from typing import Dict, Any, List, Optional
import logging
from dotenv import load_dotenv
import time

load_dotenv()
logger = logging.getLogger(__name__)

class GroqService:
    """Service for interacting with Groq API"""
    
    def __init__(self):
        self.api_key = os.getenv("GROQ_API_KEY")
        self.base_url = "https://api.groq.com/openai/v1"
        self.model = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
        self.max_retries = int(os.getenv("MAX_RETRIES", "3"))
        self.timeout = int(os.getenv("TIMEOUT_SECONDS", "30"))
        
        if not self.api_key:
            raise ValueError("GROQ_API_KEY environment variable is required")
        
        # System prompt for legal analysis
        self.system_prompt = """You are an expert Indian legal assistant specialized in Bharatiya Nyaya Sanhita (BNS) law analysis.

Your task is to analyze structured crime reports and identify the most relevant BNS sections.

Rules:
1. Only return valid BNS sections.
2. Do not hallucinate fake legal sections.
3. Use the provided candidate sections carefully.
4. Return confidence score between 0-100.
5. Give a short legal reasoning.
6. Output MUST be valid JSON format only.
7. Consider the crime details and context carefully.
8. Prioritize sections based on severity and relevance.
9. Ensure confidence scores are realistic and justified.
10. Always respond with proper JSON structure."""
        
        # User prompt template
        self.user_prompt_template = """Crime Report:
{crime_json}

Possible Candidate BNS Sections:
{candidate_sections}

Analyze the crime carefully and return appropriate BNS sections:

{{
  "crime_category": "",
  "predicted_sections": [
    {{
      "section": "",
      "title": "",
      "confidence": 0,
      "reason": ""
    }}
  ],
  "severity": ""
}}"""
    
    async def _make_request(self, messages: List[Dict[str, str]], retry_count: int = 0) -> Dict[str, Any]:
        """Make API request with retry logic"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.1,  # Low temperature for consistent legal analysis
            "max_tokens": 1024,
            "response_format": {"type": "json_object"}
        }
        
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=self.timeout)) as session:
                async with session.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=payload
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data
                    elif response.status == 429:  # Rate limit
                        if retry_count < self.max_retries:
                            wait_time = 2 ** retry_count  # Exponential backoff
                            logger.warning(f"Rate limit hit, retrying in {wait_time}s...")
                            await asyncio.sleep(wait_time)
                            return await self._make_request(messages, retry_count + 1)
                        else:
                            raise Exception("Max retries exceeded for rate limit")
                    else:
                        error_text = await response.text()
                        raise Exception(f"API request failed with status {response.status}: {error_text}")
        
        except asyncio.TimeoutError:
            if retry_count < self.max_retries:
                logger.warning(f"Timeout, retrying... (attempt {retry_count + 1})")
                await asyncio.sleep(1)
                return await self._make_request(messages, retry_count + 1)
            else:
                raise Exception("Request timed out after max retries")
        
        except Exception as e:
            if retry_count < self.max_retries:
                logger.warning(f"Request failed, retrying... (attempt {retry_count + 1}): {str(e)}")
                await asyncio.sleep(1)
                return await self._make_request(messages, retry_count + 1)
            else:
                raise Exception(f"Request failed after max retries: {str(e)}")
    
    def _sanitize_input(self, text: str) -> str:
        """Sanitize input to prevent prompt injection"""
        if not text:
            return ""
        
        # Remove potentially dangerous characters
        dangerous_chars = ['<', '>', '{', '}', '[', ']', '"', "'", '\\', '`']
        for char in dangerous_chars:
            text = text.replace(char, '')
        
        # Limit length
        return text[:1000]
    
    def _validate_json_response(self, response_text: str) -> Dict[str, Any]:
        """Validate and parse JSON response"""
        try:
            data = json.loads(response_text)
            
            # Validate required fields
            required_fields = ["crime_category", "predicted_sections", "severity"]
            for field in required_fields:
                if field not in data:
                    raise ValueError(f"Missing required field: {field}")
            
            # Validate predicted sections
            if not isinstance(data["predicted_sections"], list) or len(data["predicted_sections"]) == 0:
                raise ValueError("predicted_sections must be a non-empty list")
            
            for section in data["predicted_sections"]:
                required_section_fields = ["section", "title", "confidence", "reason"]
                for field in required_section_fields:
                    if field not in section:
                        raise ValueError(f"Missing field in predicted section: {field}")
                
                # Validate confidence score
                if not isinstance(section["confidence"], (int, float)) or not (0 <= section["confidence"] <= 100):
                    raise ValueError(f"Invalid confidence score: {section['confidence']}")
            
            return data
        
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON response: {str(e)}")
        except Exception as e:
            raise ValueError(f"Response validation failed: {str(e)}")
    
    async def predict_sections(self, crime_report: Dict[str, Any], candidate_sections: List[Dict[str, str]]) -> Dict[str, Any]:
        """Predict BNS sections using Groq LLM"""
        start_time = time.time()
        
        try:
            # Sanitize inputs
            sanitized_crime_report = {}
            for key, value in crime_report.items():
                if isinstance(value, str):
                    sanitized_crime_report[key] = self._sanitize_input(value)
                else:
                    sanitized_crime_report[key] = value
            
            # Format candidate sections
            candidate_sections_text = "\n".join([
                f"- {section['section']}: {section['title']}" 
                for section in candidate_sections
            ])
            
            # Create messages
            user_prompt = self.user_prompt_template.format(
                crime_json=json.dumps(sanitized_crime_report, indent=2),
                candidate_sections=candidate_sections_text
            )
            
            messages = [
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": user_prompt}
            ]
            
            logger.info(f"Making prediction request for crime type: {crime_report.get('crimeType', 'unknown')}")
            
            # Make API request
            response = await self._make_request(messages)
            
            # Extract and validate response
            if "choices" not in response or len(response["choices"]) == 0:
                raise Exception("No choices in API response")
            
            response_text = response["choices"][0]["message"]["content"]
            
            # Validate JSON response
            prediction_data = self._validate_json_response(response_text)
            
            # Calculate processing time
            processing_time = int((time.time() - start_time) * 1000)
            
            logger.info(f"Prediction completed in {processing_time}ms")
            
            return {
                "prediction": prediction_data,
                "processing_time_ms": processing_time,
                "model_used": self.model,
                "tokens_used": response.get("usage", {}).get("total_tokens", 0)
            }
        
        except Exception as e:
            logger.error(f"Prediction failed: {str(e)}")
            raise Exception(f"LLM prediction failed: {str(e)}")
    
    async def health_check(self) -> Dict[str, Any]:
        """Check if the service is healthy"""
        try:
            # Make a simple test request
            test_messages = [
                {"role": "system", "content": "You are a helpful assistant. Always respond in JSON format."},
                {"role": "user", "content": "Respond with JSON: {\"status\": \"ok\"}"}
            ]
            
            response = await self._make_request(test_messages)
            
            return {
                "status": "healthy",
                "model": self.model,
                "api_accessible": True
            }
        
        except Exception as e:
            logger.error(f"Health check failed: {str(e)}")
            return {
                "status": "unhealthy",
                "error": str(e),
                "api_accessible": False
            }
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get model information"""
        return {
            "model": self.model,
            "provider": "Groq",
            "max_retries": self.max_retries,
            "timeout_seconds": self.timeout
        }

# Global Groq service instance
groq_service = GroqService()
