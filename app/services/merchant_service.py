import re
from rapidfuzz import fuzz
from typing import List, Optional, Tuple
from .. import models

class MerchantService:
    def __init__(self, patterns: List[models.MerchantPattern]):
        self.patterns = patterns

    def clean_description(self, desc: str) -> str:
        desc = desc.upper()
        # Remove common noise words
        noise = r'UPI|IMPS|NEFT|PAYMENT|INDIA|PVT|LTD|BANGALORE|MUMBAI|TXN|TRF|TO|FROM|/|-'
        desc = re.sub(noise, ' ', desc)
        # Remove numbers and special characters
        desc = re.sub(r'[^A-Z ]', ' ', desc)
        return ' '.join(desc.split())

    def detect_merchant(self, raw_desc: str) -> Tuple[str, str]:
        cleaned = self.clean_description(raw_desc)
        
        # 1. Exact/Keyword matching
        for p in self.patterns:
            if p.pattern.upper() in cleaned:
                return p.merchant_name, p.category_name
        
        # 2. Fuzzy matching (if no exact match)
        best_match = None
        highest_score = 0
        
        for p in self.patterns:
            score = fuzz.partial_ratio(p.pattern.upper(), cleaned)
            if score > 85 and score > highest_score:
                highest_score = score
                best_match = (p.merchant_name, p.category_name)
        
        if best_match:
            return best_match
            
        return "Unknown", "Misc"
