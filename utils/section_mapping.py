"""
Section Mapping and Rule Engine
"""

from typing import Dict, List, Any, Tuple
import re
import logging

logger = logging.getLogger(__name__)

class SectionRuleEngine:
    """Rule engine for mapping crime types to BNS sections"""
    
    def __init__(self):
        # Section to crime type mapping (reverse mapping)
        self.section_to_crime_map = {
            "BNS 304": "snatching",
            "BNS 303": "theft", 
            "BNS 305": "theft",
            "BNS 306": "theft",
            "BNS 307": "theft",
            "BNS 308": "extortion",
            "BNS 309": "robbery",
            "BNS 310": "robbery",
            "BNS 311": "robbery",
            "BNS 103": "murder",
            "BNS 104": "murder",
            "BNS 105": "murder",
            "BNS 136": "kidnapping",
            "BNS 137": "kidnapping",
            "BNS 138": "kidnapping",
            "BNS 139": "kidnapping",
            "BNS 116": "assault",
            "BNS 117": "assault",
            "BNS 118": "assault",
            "BNS 345": "house_trespass",
            "BNS 346": "house_trespass",
            "BNS 347": "house_trespass",
            "BNS 348": "house_trespass",
            "BNS 318": "cheating",
            "BNS 316": "cheating",
            "BNS 317": "cheating",
            "BNS 319": "cheating",
            "BNS 335": "forgery",
            "BNS 336": "forgery",
            "BNS 338": "forgery",
            "BNS 331": "assault"
        }
        
        self.section_map = {
            # Snatching (Primary: BNS 304 - Official BNS 2023)
            "snatching": {
                "primary_section": "BNS 304",
                "secondary_sections": ["BNS 303"],
                "keywords": ["snatch", "grab", "pull", "chain snatching", "mobile snatching", "grabbed"]
            },
            
            # Murder (Primary: BNS 103 - Official BNS 2023)
            "murder": {
                "primary_section": "BNS 103",
                "secondary_sections": ["BNS 104", "BNS 105"],
                "keywords": ["kill", "murder", "death", "dead", "died", "fatal", "attempt murder", "culpable homicide"]
            },
            
            # Kidnapping (Primary: BNS 136 - Official BNS 2023)
            "kidnapping": {
                "primary_section": "BNS 136",
                "secondary_sections": ["BNS 137", "BNS 138", "BNS 139"],
                "keywords": ["kidnap", "abduct", "hostage", "captive", "seize", "kidnapping for murder", "kidnapping for hurt"]
            },
            
            # Assault (Primary: BNS 116 - Official BNS 2023)
            "assault": {
                "primary_section": "BNS 116",
                "secondary_sections": ["BNS 115", "BNS 117", "BNS 118"],
                "keywords": ["assault", "attack", "beat", "hit", "violence", "criminal force", "grievous hurt", "dangerous weapons"]
            },
            
            # House Trespass (Refined from generic 'burglary')
            "house_trespass": {
                "primary_section": "BNS 345",
                "secondary_sections": ["BNS 346", "BNS 347", "BNS 348"],
                "keywords": ["break", "enter", "house", "building", "trespass", "lurking", "dwelling house", "night trespass"]
            },
            
            # Cheating (Primary: BNS 318 - Official BNS 2023)
            "cheating": {
                "primary_section": "BNS 318",
                "secondary_sections": ["BNS 316", "BNS 317", "BNS 319"],
                "keywords": ["cheat", "fraud", "deceive", "trick", "false", "fake", "scam", "dishonest"]
            },
            
            # Forgery (Primary: BNS 335 - Official BNS 2023)
            "forgery": {
                "primary_section": "BNS 335",
                "secondary_sections": ["BNS 336", "BNS 338"],
                "keywords": ["forgery", "fake", "forged", "counterfeit", "false document", "fabricated", "forged document"]
            },
            
            # Theft (Primary: BNS 303 - Official BNS 2023)
            "theft": {
                "primary_section": "BNS 303",
                "secondary_sections": ["BNS 304", "BNS 305", "BNS 306", "BNS 307"],
                "keywords": ["steal", "stolen", "theft", "took", "took away", "picked", "misappropriate", "dishonest"]
            },
            
            # Robbery (Primary: BNS 308 - Official BNS 2023)
            "robbery": {
                "primary_section": "BNS 308",
                "secondary_sections": ["BNS 309", "BNS 310", "BNS 311"],
                "keywords": ["robbery", "rob", "force", "violence", "weapon", "threaten", "dangerous weapons"]
            },
            
            # Extortion (Primary: BNS 308 - Official BNS 2023)
            "extortion": {
                "primary_section": "BNS 308",
                "secondary_sections": ["BNS 309", "BNS 310"],
                "keywords": ["extort", "fear", "threaten", "coerce", "blackmail", "intimidate"]
            }
        }
        
        # Severity mapping
        self.severity_map = {
            "theft": "medium",
            "snatching": "medium", 
            "robbery": "high",
            "extortion": "high",
            "murder": "critical",
            "kidnapping": "critical",
            "cheating": "medium",
            "assault": "high",
            "house_trespass": "medium",
            "forgery": "medium"
        }
        
        # Category mapping
        self.category_map = {
            "theft": "Theft/Property Crime",
            "snatching": "Robbery/Snatching",
            "robbery": "Robbery/Extortion",
            "extortion": "Robbery/Extortion", 
            "murder": "Violent Crime",
            "kidnapping": "Violent Crime",
            "cheating": "Financial Crime",
            "assault": "Violent Crime",
            "house_trespass": "Property Crime",
            "forgery": "Financial Crime"
        }
        
        # Keywords with weights for enhanced detection
        self.crime_keywords = {
            "theft": {
                "keywords": ["steal", "stolen", "theft", "took", "took away", "picked"],
                "weights": [0.8, 0.8, 0.9, 0.7, 0.7, 0.6]
            },
            "snatching": {
                "keywords": ["snatch", "grab", "pull", "snatching", "grabbed"],
                "weights": [0.9, 0.8, 0.7, 0.9, 0.8]
            },
            "extortion": {
                "keywords": ["extort", "fear", "threaten", "coerce", "blackmail", "intimidate"],
                "weights": [0.9, 0.8, 0.8, 0.8, 0.9, 0.8]
            },
            "robbery": {
                "keywords": ["robbery", "rob", "force", "violence", "weapon", "threaten"],
                "weights": [0.9, 0.8, 0.7, 0.8, 0.8, 0.8]
            },
            "murder": {
                "keywords": ["kill", "murder", "death", "dead", "died", "fatal"],
                "weights": [0.9, 0.9, 0.7, 0.7, 0.7, 0.8]
            },
            "kidnapping": {
                "keywords": ["kidnap", "abduct", "hostage", "captive", "seize"],
                "weights": [0.9, 0.9, 0.8, 0.8, 0.8]
            },
            "cheating": {
                "keywords": ["cheat", "fraud", "deceive", "trick", "false", "fake"],
                "weights": [0.8, 0.8, 0.7, 0.7, 0.6, 0.6]
            },
            "assault": {
                "keywords": ["assault", "attack", "beat", "hit", "violence"],
                "weights": [0.9, 0.8, 0.8, 0.7, 0.7]
            },
            "house_trespass": {
                "keywords": ["trespass", "break", "enter", "house", "building", "lurking"],
                "weights": [0.9, 0.8, 0.8, 0.7, 0.7, 0.8]
            },
            "forgery": {
                "keywords": ["forgery", "fake", "forged", "counterfeit", "false document"],
                "weights": [0.9, 0.6, 0.8, 0.8, 0.8]
            }
        }
    
    def extract_crime_keywords(self, text: str) -> List[Dict[str, Any]]:
        """Extract crime keywords with weights using word boundaries"""
        text_lower = text.lower()
        found_keywords = []
        
        for crime_type, config in self.crime_keywords.items():
            keywords = config["keywords"]
            weights = config["weights"]
            
            for i, keyword in enumerate(keywords):
                if re.search(rf'\b{re.escape(keyword)}\b', text_lower):
                    found_keywords.append({
                        "crime_type": crime_type,
                        "keyword": keyword,
                        "weight": weights[i]
                    })
        
        return found_keywords
    
    def calculate_section_confidence(self, crime_type: str, details: str, section: str) -> Tuple[float, List[str]]:
        """Calculate confidence score for a section based on weighted keywords"""
        keywords_found = self.extract_crime_keywords(details)
        
        # Get crime-specific keywords and weights
        crime_config = self.section_map.get(crime_type.lower(), {})
        crime_keywords = self.crime_keywords.get(crime_type.lower(), {"keywords": [], "weights": []})
        
        # Calculate base confidence from primary section match
        base_confidence = 0.5
        
        # Add weights from matched keywords
        total_weight = 0.0
        matched_keywords = []
        
        for kw_info in keywords_found:
            if kw_info["crime_type"] == crime_type.lower():
                total_weight += kw_info["weight"]
                matched_keywords.append(kw_info["keyword"])
        
        # Calculate normalized confidence score
        crime_keywords = self.crime_keywords.get(crime_type.lower(), {"weights": []})
        max_possible = sum(crime_keywords["weights"])
        
        if max_possible > 0:
            confidence = min(0.5 + (total_weight / max_possible) * 0.45, 0.95)
        else:
            confidence = base_confidence
        
        return confidence, matched_keywords
    
    def get_candidate_sections(self, crime_type: str, details: str = "") -> List[Dict[str, Any]]:
        """Get candidate sections with confidence scores using weighted rule engine"""
        
        # Handle section strings like "U/S-304 BNS" directly
        if "u/s-" in crime_type or "ipc" in crime_type or "bns" in crime_type:
            logger.info(f"Detected section string: {crime_type}")
            return self.get_sections_from_string(crime_type, details)
        
        crime_config = self.section_map.get(crime_type.lower(), {})
        if not crime_config:
            return []
        
        # Build sections list with primary first, then secondary
        sections = []
        
        # Add primary section with confidence
        if "primary_section" in crime_config:
            section = crime_config["primary_section"]
            confidence, matched_keywords = self.calculate_section_confidence(crime_type, details, section)
            sections.append({
                "section": section,
                "title": self._get_section_title(section),
                "is_primary": True,
                "confidence": confidence,
                "source": "rule_engine",
                "matched_keywords": matched_keywords,
                "reason": f"Detected keywords: {', '.join(matched_keywords)}" if matched_keywords else "Primary section for crime type"
            })
        
        # Add secondary sections conditionally based on details
        if "secondary_sections" in crime_config:
            for section in crime_config["secondary_sections"]:
                # Only add secondary sections if relevant keywords are found
                if self._should_add_secondary_section(section, details):
                    confidence, matched_keywords = self.calculate_section_confidence(crime_type, details, section)
                    sections.append({
                        "section": section,
                        "title": self._get_section_title(section),
                        "is_primary": False,
                        "confidence": confidence,
                        "source": "rule_engine",
                        "matched_keywords": matched_keywords,
                        "reason": f"Detected keywords: {', '.join(matched_keywords)}" if matched_keywords else "Secondary section for crime type"
                    })
        
        # Detect additional sections from multi-crime analysis
        additional_sections = self.detect_additional_sections(details)
        for section in additional_sections:
            # Avoid duplicates
            if not any(s["section"] == section for s in sections):
                confidence, matched_keywords = self.calculate_section_confidence(crime_type, details, section)
                sections.append({
                    "section": section,
                    "title": self._get_section_title(section),
                    "is_primary": False,
                    "confidence": confidence,
                    "source": "multi_crime_analysis",
                    "matched_keywords": matched_keywords,
                    "reason": f"Detected keywords: {', '.join(matched_keywords)}" if matched_keywords else "Additional section from multi-crime analysis"
                })
        
        # Sort sections by confidence in descending order
        sections.sort(key=lambda x: x["confidence"], reverse=True)
        
        return sections
    
    def get_sections_from_string(self, section_string: str, details: str = "") -> List[Dict[str, Any]]:
        """Get candidate sections directly from section string"""
        try:
            logger.info(f"get_sections_from_string called with: {section_string}")
            
            # Parse section string
            parsed_sections = self.parse_section_string(section_string)
            logger.info(f"Parsed sections: {parsed_sections}")
            
            sections = []
            
            for section in parsed_sections:
                # Get crime type from section
                crime_type = self.section_to_crime_map.get(section, "other")
                
                # Get section title
                title = self._get_section_title(section)
                
                # Calculate confidence based on section match
                confidence = 85.0  # High confidence for direct section match
                
                sections.append({
                    "section": section,
                    "title": title,
                    "is_primary": True,
                    "confidence": confidence,
                    "source": "direct_section_match",
                    "matched_keywords": [],
                    "reason": f"Direct section match from '{section_string}'"
                })
            
            logger.info(f"Returning {len(sections)} sections from get_sections_from_string")
            return sections
            
        except Exception as e:
            logger.error(f"Error parsing section string '{section_string}': {e}")
            return []
    
    def _should_add_secondary_section(self, section: str, details: str) -> bool:
        """Determine if secondary section should be added based on details"""
        details_lower = details.lower()
        
        # Conditional logic for theft-related secondary sections with regex boundaries
        if section == "BNS 304":  # Snatching
            return any(re.search(rf'\b{re.escape(keyword)}\b', details_lower) for keyword in ["snatch", "grab", "pull"])
        elif section == "BNS 305":  # Criminal breach of trust
            return any(re.search(rf'\b{re.escape(keyword)}\b', details_lower) for keyword in ["trust", "breach", "fiduciary"])
        elif section == "BNS 306":  # Mischief by conversion
            return any(re.search(rf'\b{re.escape(keyword)}\b', details_lower) for keyword in ["convert", "change", "alter"])
        elif section == "BNS 307":  # Mischief by removal
            return any(re.search(rf'\b{re.escape(keyword)}\b', details_lower) for keyword in ["remove", "take away", "displace"])
        
        # Default to include for other sections
        return True
    
    def detect_additional_sections(self, details: str) -> List[str]:
        """Detect additional sections based on multi-crime analysis"""
        details_lower = details.lower()
        additional_sections = []
        
        # Weapon-related offenses
        if any(re.search(rf'\b{re.escape(keyword)}\b', details_lower) for keyword in ["weapon", "gun", "knife", "sword", "blade"]):
            additional_sections.append("BNS 118")  # Voluntarily causing hurt by dangerous weapons
        
        # Grievous hurt
        if any(re.search(rf'\b{re.escape(keyword)}\b', details_lower) for keyword in ["grievous", "serious", "severe", "critical"]):
            additional_sections.append("BNS 117")  # Voluntarily causing grievous hurt
        
        # Death-related with contextual logic
        if (
            (re.search(r'\b(attack|assault|stab|shoot|beat|strike)\b', details_lower) or
            re.search(r'\b(violent|force|weapon|knife|gun)\b', details_lower))
        ) and any(word in details_lower for word in ["dead", "death", "killed", "fatal"]):
            additional_sections.append("BNS 105")  # Culpable homicide not amounting to murder
        
        # REMOVED: Sexual offense mapping was legally incorrect
        # Rape/molestation do NOT automatically mean kidnapping (BNS 139)
        # These should be separate crime types with their own sections
        
        # REMOVED: Gang involvement mapping was legally dangerous
        # Gang involvement alone does NOT imply kidnapping (BNS 137)
        
        return additional_sections
    
    def _get_section_title(self, section: str) -> str:
        """Get official title for BNS section from external JSON"""
        try:
            import json
            import os
            
            # Load section titles from external JSON
            json_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'bns_sections.json')
            with open(json_path, 'r', encoding='utf-8') as f:
                bns_sections = json.load(f)
            
            return bns_sections.get(section, {}).get("title", "Unknown Section")
        except Exception as e:
            logger.warning(f"Could not load BNS sections from JSON: {e}")
            return "Unknown Section"
    
    def get_severity(self, crime_type: str) -> str:
        """Get severity level for crime type"""
        return self.severity_map.get(crime_type.lower(), "medium")
    
    def get_crime_category(self, crime_type: str) -> str:
        """Get crime category for crime type"""
        return self.category_map.get(crime_type.lower(), "Other")
    
    def analyze_crime_details(self, crime_report: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze crime details and provide rule-based insights"""
        crime_type = crime_report.get("crimeType", "").lower()
        details = crime_report.get("details", "")
        
        # Get candidate sections
        candidate_sections = self.get_candidate_sections(crime_type, details)
        
        # If no candidate sections found and crime_type looks like a section string, try direct parsing
        if not candidate_sections and ("u/s-" in crime_type or "ipc" in crime_type or "bns" in crime_type):
            candidate_sections = self.get_sections_from_string(crime_type, details)
        
        # Determine actual crime type for severity/category mapping
        if candidate_sections:
            primary_section = candidate_sections[0]["section"]
            actual_crime_type = self.section_to_crime_map.get(primary_section, crime_type)
        else:
            actual_crime_type = crime_type
        
        # Get severity and category
        severity = self.get_severity(actual_crime_type)
        category = self.get_crime_category(actual_crime_type)
        
        # Extract keywords
        keywords = self.extract_crime_keywords(details)
        
        # Analyze for aggravating factors
        aggravating_factors = []
        try:
            amount = int(str(crime_report.get("stolenAmt", "0")).replace(",", ""))
            if amount > 100000:
                aggravating_factors.append("High value theft")
        except:
            pass
        
        if "weapon" in details.lower() or "gun" in details.lower() or "knife" in details.lower():
            aggravating_factors.append("Weapon involved")
        
        if "night" in details.lower() or "midnight" in details.lower():
            aggravating_factors.append("Night time offense")
        
        return {
            "crime_type": actual_crime_type,
            "candidate_sections": candidate_sections,
            "severity": severity,
            "category": category,
            "keywords": keywords,
            "aggravating_factors": aggravating_factors,
            "overall_confidence": max([s["confidence"] for s in candidate_sections], default=0.0)
        }
    
    def validate_section_format(self, section: str) -> bool:
        """Validate if section format is correct"""
        # Check for BNS format
        pattern = r'^BNS\s+\d+[A-Z]*$'
        return bool(re.match(pattern, section.strip()))
    
    def clean_crime_text(self, text: str) -> str:
        """Clean and normalize crime text"""
        if not text:
            return ""
        
        # Remove special characters except spaces
        cleaned = re.sub(r'[^\w\s]', ' ', text)
        
        # Remove extra spaces
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()
        
        return cleaned
    
    def get_section_details(self, section_code: str) -> Dict[str, str]:
        """Get detailed information about a section"""
        for crime_type, config in self.section_map.items():
            if config.get("primary_section") == section_code:
                return {
                    "section": section_code,
                    "title": self._get_section_title(section_code),
                    "crime_type": crime_type,
                    "is_primary": True
                }
            
            for sec in config.get("secondary_sections", []):
                if sec == section_code:
                    return {
                        "section": section_code,
                        "title": self._get_section_title(section_code),
                        "crime_type": crime_type,
                        "is_primary": False
                    }
        
        return {
            "section": section_code,
            "title": "Unknown section"
        }
    
    def convert_ipc_to_bns(self, ipc_section: str) -> str:
        """Convert IPC section to BNS section"""
        # Remove any subsections and clean the section number
        ipc_clean = re.sub(r'[^0-9]', '', ipc_section)
        
        # IPC to BNS mapping table
        ipc_bns_mapping = {
            "392": "BNS 303",  # Punishment for theft -> Theft
            "379": "BNS 303",  # Theft -> Theft  
            "380": "BNS 305",  # Theft in dwelling house -> Theft in dwelling house
            "381": "BNS 306",  # Theft by clerk -> Theft by clerk
            "382": "BNS 307",  # Theft after preparation -> Theft after preparation
            "390": "BNS 308",  # Robbery -> Extortion
            "391": "BNS 309",  # Dacoity -> Robbery
            "393": "BNS 310",  # Extortion -> Extortion by putting in fear
            "323": "BNS 331",  # Punishment for voluntarily causing hurt -> Same
            "324": "BNS 332",  # Punishment for voluntarily causing grievous hurt -> BNS 332
            "325": "BNS 333",  # Punishment for voluntarily causing hurt by dangerous weapons -> BNS 333
        }
        
        result = ipc_bns_mapping.get(ipc_clean)
        if result:
            return result
        else:
            # For unmapped IPC sections, still return BNS format but log warning
            logger.warning(f"IPC section {ipc_clean} not found in mapping table")
            return f"BNS {ipc_clean}"
    
    def parse_section_string(self, section_str: str) -> List[str]:
        """Parse section string and return list of BNS sections"""
        sections = []
        
        # Handle different formats (case insensitive)
        section_str_upper = section_str.upper()
        
        if "U/S-" in section_str_upper:
            # Check if it's BNS or IPC format
            if "BNS" in section_str_upper:
                # Format: "U/S-331(4)/305 BNS"
                section_parts = section_str_upper.split("U/S-")[1].split(" BNS")[0]
                individual_sections = section_parts.split("/")
                
                for sec in individual_sections:
                    sec = sec.strip()
                    if sec:
                        # Handle subsections like "331(4)" -> "331"
                        clean_sec = re.sub(r'\([^)]*\)', '', sec)
                        sections.append(f"BNS {clean_sec}")
            
            elif "IPC" in section_str_upper:
                # Format: "U/S-392 IPC"
                ipc_section = section_str_upper.split("U/S-")[1].split(" IPC")[0]
                clean_ipc = re.sub(r'[^0-9]', '', ipc_section)
                bns_section = self.convert_ipc_to_bns(clean_ipc)
                sections.append(bns_section)
        
        elif "IPC" in section_str_upper and "U/S-" in section_str_upper:
            # Format: "U/S-392 IPC"
            ipc_section = section_str_upper.split("U/S-")[1].split(" IPC")[0]
            clean_ipc = re.sub(r'[^0-9]', '', ipc_section)
            bns_section = self.convert_ipc_to_bns(clean_ipc)
            sections.append(bns_section)
        
        elif "BNS" in section_str_upper and "U/S-" in section_str_upper:
            # Format: "U/S-304 BNS"
            bns_section = section_str_upper.split("U/S-")[1].split(" BNS")[0]
            clean_bns = re.sub(r'\([^)]*\)', '', bns_section)
            sections.append(f"BNS {clean_bns}")
        
        return sections

# Global rule engine instance
rule_engine = SectionRuleEngine()
