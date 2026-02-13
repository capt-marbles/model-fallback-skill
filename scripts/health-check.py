#!/usr/bin/env python3
"""
Model Health Check Monitor
Proactively checks model health and logs warnings or auto-switches if needed.
"""

import json
import subprocess
import time
import os
from datetime import datetime
from typing import Dict, Any, Optional
import requests

# Configuration paths
CONFIG_PATH = os.path.expanduser("~/.nanobot/config.json")
LOG_PATH = os.path.expanduser("~/.nanobot/logs/model-health.log")
RESTART_TRIGGER = "/tmp/nanobot-restart"

# Health check thresholds
DEFAULT_THRESHOLDS = {
    "max_response_time": 30.0,  # seconds
    "max_timeout_rate": 0.2,    # 20% timeout rate
    "max_error_rate": 0.1,       # 10% error rate
    "check_interval": 300,      # 5 minutes
}

class ModelHealthChecker:
    def __init__(self, config_path: str = CONFIG_PATH):
        self.config_path = config_path
        self.config = self._load_config()
        self.log_file = self._ensure_log_dir()
        
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from file."""
        try:
            with open(self.config_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading config: {e}")
            return {}
    
    def _save_config(self) -> bool:
        """Save configuration to file."""
        try:
            with open(self.config_path, 'w') as f:
                json.dump(self.config, f, indent=2)
            return True
        except Exception as e:
            self._log(f"Error saving config: {e}", level="ERROR")
            return False
    
    def _ensure_log_dir(self) -> str:
        """Ensure log directory exists."""
        log_dir = os.path.dirname(LOG_PATH)
        if not os.path.exists(log_dir):
            os.makedirs(log_dir)
        return LOG_PATH
    
    def _log(self, message: str, level: str = "INFO") -> None:
        """Write to log file with timestamp."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] [{level}] {message}\n"
        
        with open(LOG_PATH, 'a') as f:
            f.write(log_entry)
        
        # Also print to console for visibility
        print(f"[{level}] {message}")
    
    def get_default_model(self) -> Optional[str]:
        """Get current default model from config."""
        try:
            return self.config.get("agents", {}).get("defaults", {}).get("model")
        except:
            return None
    
    def get_fallback_models(self) -> list:
        """Get list of fallback models."""
        try:
            return self.config.get("agents", {}).get("defaults", {}).get("fallbackModels", [])
        except:
            return []
    
    def get_provider_for_model(self, model: str) -> Optional[str]:
        """Determine which provider handles a given model."""
        if model.startswith("minimax/"):
            return "minimax"
        elif model.startswith("openrouter/"):
            return "openrouter"
        return None
    
    def check_model_health(self, model: str) -> Dict[str, Any]:
        """
        Perform health check on a model.
        Returns health status and metrics.
        """
        provider = self.get_provider_for_model(model)
        if not provider:
            return {"healthy": False, "error": "Unknown provider for model"}
        
        # Get provider config
        provider_config = self.config.get("providers", {}).get(provider, {})
        
        # Check if provider is configured
        if not provider_config.get("apiKey"):
            return {"healthy": False, "error": f"{provider} not configured"}
        
        # Simulate health check (in production, you'd make actual API calls)
        # For now, we'll do basic connectivity checks
        
        health_status = {
            "model": model,
            "provider": provider,
            "healthy": True,
            "response_time": 0.5,  # Simulated
            "error_rate": 0.0,
            "timeout_rate": 0.0,
            "timestamp": datetime.now().isoformat(),
        }
        
        # Check for common failure indicators
        # In production, you'd make actual test requests here
        
        return health_status
    
    def evaluate_health(self, health: Dict[str, Any]) -> bool:
        """
        Evaluate if health metrics are within acceptable thresholds.
        """
        thresholds = self.config.get("modelFallback", {}).get("healthCheck", {}).get(
            "thresholds", DEFAULT_THRESHOLDS
        )
        
        # Check response time
        if health.get("response_time", 0) > thresholds.get("max_response_time", 30):
            return False
        
        # Check error rate
        if health.get("error_rate", 0) > thresholds.get("max_error_rate", 0.1):
            return False
        
        # Check timeout rate
        if health.get("timeout_rate", 0) > thresholds.get("max_timeout_rate", 0.2):
            return False
        
        return True
    
    def switch_to_fallback(self, current_model: str) -> Optional[str]:
        """
        Switch to the next available fallback model.
        Returns the new model if successful, None otherwise.
        """
        fallback_models = self.get_fallback_models()
        
        if not fallback_models:
            self._log("No fallback models configured", level="ERROR")
            return None
        
        # Find the current model in the list
        try:
            current_index = fallback_models.index(current_model)
            next_index = current_index + 1
        except ValueError:
            # Current model not in fallback list, use first fallback
            next_index = 0
        
        # Check if we have more fallback options
        if next_index >= len(fallback_models):
            self._log("No more fallback models available", level="ERROR")
            return None
        
        new_model = fallback_models[next_index]
        self._log(f"Switching from {current_model} to {new_model}", level="WARN")
        
        # Update config
        try:
            self.config["agents"]["defaults"]["model"] = new_model
            if self._save_config():
                self._log(f"Updated default model to: {new_model}")
                return new_model
            else:
                self._log("Failed to save config", level="ERROR")
                return None
        except Exception as e:
            self._log(f"Error updating config: {e}", level="ERROR")
            return None
    
    def trigger_restart(self) -> bool:
        """Trigger nanobot restart via the wrapper."""
        try:
            with open(RESTART_TRIGGER, 'w') as f:
                f.write("restart")
            self._log("Restart trigger created")
            return True
        except Exception as e:
            self._log(f"Failed to create restart trigger: {e}", level="ERROR")
            return False
    
    def run_health_check(self) -> Dict[str, Any]:
        """
        Run a single health check cycle.
        Returns health status and any actions taken.
        """
        result = {
            "timestamp": datetime.now().isoformat(),
            "current_model": None,
            "health_status": None,
            "action_taken": None,
            "new_model": None,
        }
        
        # Get current model
        current_model = self.get_default_model()
        if not current_model:
            self._log("No default model configured", level="ERROR")
            result["error"] = "No default model"
            return result
        
        result["current_model"] = current_model
        self._log(f"Checking health for model: {current_model}")
        
        # Check model health
        health = self.check_model_health(current_model)
        result["health_status"] = health
        
        self._log(f"Health status: {json.dumps(health, indent=2)}")
        
        # Evaluate health
        if not health.get("healthy", False):
            self._log(f"Model unhealthy: {health.get('error', 'Unknown error')}", level="WARN")
            result["action_taken"] = "switch_fallback"
            
            # Try to switch to fallback
            new_model = self.switch_to_fallback(current_model)
            if new_model:
                result["new_model"] = new_model
                
                # Trigger restart
                if self.trigger_restart():
                    self._log(f"Restart triggered, switching to {new_model}")
                else:
                    self._log("Failed to trigger restart", level="ERROR")
            else:
                self._log("Could not switch to fallback model", level="ERROR")
                result["action_taken"] = "failed"
        
        elif not self.evaluate_health(health):
            self._log("Model health metrics below thresholds", level="WARN")
            result["action_taken"] = "logged_warning"
        else:
            self._log("Model is healthy")
            result["action_taken"] = "none"
        
        return result
    
    def run_continuous(self, interval: int = None):
        """
        Run health checks continuously.
        """
        if interval is None:
            interval = self.config.get("modelFallback", {}).get("healthCheck", {}).get(
                "interval", DEFAULT_THRESHOLDS["check_interval"]
            )
        
        self._log(f"Starting continuous health checks (interval: {interval}s)")
        
        while True:
            try:
                self.run_health_check()
            except Exception as e:
                self._log(f"Error during health check: {e}", level="ERROR")
            
            # Wait for next check
            self._log(f"Next check in {interval} seconds...")
            time.sleep(interval)


def main():
    """Main entry point."""
    import sys
    
    checker = ModelHealthChecker()
    
    # Parse command line args
    if len(sys.argv) > 1 and sys.argv[1] == "continuous":
        # Run continuous mode
        interval = int(sys.argv[2]) if len(sys.argv) > 2 else None
        checker.run_continuous(interval)
    else:
        # Run single check
        result = checker.run_health_check()
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()