import os
import random
import time
from typing import Optional, List
from dotenv import load_dotenv

load_dotenv()

class APIKeyManager:
    """Manages multiple API keys for different AI services with rotation and failover"""

    def __init__(self):
        self.gemini_keys = []
        self.zoo_keys = []
        self.failed_keys = set()  # Track temporarily failed keys
        self.key_usage_count = {}  # Track usage per key
        self.key_last_used = {}   # Track last usage time per key
        self.service_assignments = {}  # Dedicated key assignments per service
        self.load_keys()

    def load_keys(self):
        """Load all available API keys from environment"""
        self.gemini_keys = []
        self.zoo_keys = []
        key_num = 1

        # Load Gemini keys
        while True:
            key = os.getenv(f"GEMINI_API_KEY_{key_num}")
            if not key or key == f"your_{self._number_to_word(key_num)}_api_key_here":
                break

            if key and key.startswith("AIzaSy"):  # Basic validation for Gemini
                self.gemini_keys.append(key)
                self.key_usage_count[key] = 0
                self.key_last_used[key] = 0

            key_num += 1

        # Also check for the old single key format for backward compatibility
        legacy_key = os.getenv("GEMINI_API_KEY")
        if legacy_key and legacy_key.startswith("AIzaSy") and legacy_key not in self.gemini_keys:
            self.gemini_keys.append(legacy_key)
            self.key_usage_count[legacy_key] = 0
            self.key_last_used[legacy_key] = 0

        # Load Zoo AI keys
        zoo_key_num = 1
        while True:
            key = os.getenv(f"ZOO_API_KEY_{zoo_key_num}")
            if not key or key == f"your_{self._number_to_word(zoo_key_num)}_zoo_api_key_here":
                break

            if key and key.startswith("api-"):  # Basic validation for Zoo AI
                self.zoo_keys.append(key)
                self.key_usage_count[key] = 0
                self.key_last_used[key] = 0

            zoo_key_num += 1

        # Also check for single Zoo key format
        zoo_key = os.getenv("ZOO_API_KEY")
        if zoo_key and zoo_key.startswith("api-") and zoo_key not in self.zoo_keys:
            self.zoo_keys.append(zoo_key)
            self.key_usage_count[zoo_key] = 0
            self.key_last_used[zoo_key] = 0

        print(f"[API Key Manager] Loaded {len(self.gemini_keys)} Gemini keys and {len(self.zoo_keys)} Zoo AI keys")
        self.setup_service_assignments()

    def setup_service_assignments(self):
        """Set up dedicated key assignments for specific services"""
        # Assign Gemini key 2 specifically for CAD generation if available
        cad_key = os.getenv("GEMINI_API_KEY_2")
        if cad_key and cad_key.startswith("AIzaSy") and cad_key != "your_second_api_key_here":
            self.service_assignments["cad_agent"] = cad_key
            print(f"[API Key Manager] Assigned Gemini key 2 to CAD generation service")

        # Assign Zoo AI key for CAD generation if available
        zoo_cad_key = os.getenv("ZOO_API_KEY")
        if zoo_cad_key and zoo_cad_key.startswith("api-"):
            self.service_assignments["cad_agent_zoo"] = zoo_cad_key
            print(f"[API Key Manager] Assigned Zoo AI key to CAD generation service")

    def assign_key_to_service(self, key_number: int, service: str):
        """Manually assign a specific key number to a service"""
        key_name = f"GEMINI_API_KEY_{key_number}"
        key_value = os.getenv(key_name)
        if key_value and key_value.startswith("AIzaSy") and key_value != f"your_{self._number_to_word(key_number)}_api_key_here":
            self.service_assignments[service] = key_value
            print(f"[API Key Manager] Assigned key {key_number} to {service} service")
            return True
        return False

    def _number_to_word(self, num):
        """Convert number to word for placeholder text"""
        words = {
            1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth",
            6: "sixth", 7: "seventh", 8: "eighth", 9: "ninth", 10: "tenth"
        }
        return words.get(num, f"{num}th")

    def get_key(self, service: str = "default") -> Optional[str]:
        """Get an available API key, checking service assignments first, then rotating"""
        # Determine which key set to use based on service
        if "zoo" in service.lower():
            keys = self.zoo_keys
            key_type = "Zoo AI"
        else:
            keys = self.gemini_keys
            key_type = "Gemini"

        if not keys:
            print(f"[API Key Manager] No {key_type} keys available")
            return None

        # Check if this service has a dedicated key assignment
        if service in self.service_assignments:
            assigned_key = self.service_assignments[service]
            if assigned_key in keys:
                # Check if the assigned key is available (not failed or failed but ready for retry)
                if assigned_key not in self.failed_keys or (time.time() - self.key_last_used.get(assigned_key, 0)) > 60:
                    # Update tracking
                    self.key_usage_count[assigned_key] = self.key_usage_count.get(assigned_key, 0) + 1
                    self.key_last_used[assigned_key] = time.time()
                    print(f"[API Key Manager] Using assigned {key_type} key for {service}")
                    return assigned_key
                else:
                    print(f"[API Key Manager] Assigned {key_type} key for {service} is temporarily failed, falling back to rotation")

        # Fall back to rotation logic
        # Filter out temporarily failed keys (retry after 60 seconds)
        available_keys = [
            key for key in keys
            if key not in self.failed_keys or
            (time.time() - self.key_last_used.get(key, 0)) > 60
        ]

        if not available_keys:
            # If all keys are failed, retry the oldest failed one
            oldest_failed = min(
                self.failed_keys,
                key=lambda k: self.key_last_used.get(k, 0),
                default=None
            )
            if oldest_failed and (time.time() - self.key_last_used.get(oldest_failed, 0)) > 60:
                available_keys = [oldest_failed]
                self.failed_keys.discard(oldest_failed)

        if not available_keys:
            print(f"[API Key Manager] No available {key_type} keys for service: {service}")
            return None

        # Select key based on service and usage patterns
        if service == "web_agent":
            # For web agent (high quota usage), rotate more aggressively
            selected_key = min(available_keys, key=lambda k: self.key_usage_count.get(k, 0))
        elif "cad_agent" in service:
            # For CAD, prefer less used keys but allow some balancing
            selected_key = random.choice(available_keys[:min(3, len(available_keys))])
        else:
            # For general use, round-robin with some randomization
            selected_key = random.choice(available_keys)

        # Update tracking
        self.key_usage_count[selected_key] = self.key_usage_count.get(selected_key, 0) + 1
        self.key_last_used[selected_key] = time.time()

        return selected_key

    def mark_key_failed(self, key: str, error_code: int = None):
        """Mark a key as failed (temporarily)"""
        if key in self.keys:
            self.failed_keys.add(key)
            print(f"[API Key Manager] Marked key as failed: {key[:20]}... (error: {error_code})")

    def get_key_stats(self) -> dict:
        """Get statistics about key usage"""
        return {
            "total_keys": len(self.keys),
            "available_keys": len(self.keys) - len(self.failed_keys),
            "failed_keys": len(self.failed_keys),
            "usage_counts": self.key_usage_count.copy()
        }

    def reload_keys(self):
        """Reload keys from environment (useful if .env is updated)"""
        self.failed_keys.clear()
        self.load_keys()

# Global instance
key_manager = APIKeyManager()

def get_api_key(service: str = "default") -> Optional[str]:
    """Convenience function to get an API key"""
    return key_manager.get_key(service)

def mark_key_failed(key: str, error_code: int = None):
    """Convenience function to mark a key as failed"""
    key_manager.mark_key_failed(key, error_code)
