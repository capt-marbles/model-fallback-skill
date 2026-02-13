#!/usr/bin/env python3
"""
Model Fallback Trigger
Reactive fallback script that switches models when failures occur.
"""

import json
import os
import sys
from datetime import datetime
from typing import Optional, Dict, Any

# Configuration paths
CONFIG_PATH = os.path.expanduser("~/.nanobot/config.json")
LOG_PATH = os.path.expanduser("~/.nanobot/logs/model-fallback.log")
RESTART_TRIGGER = "/tmp/nanobot-restart"


class ModelFallbackHandler:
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
        
        # Also print to console
        print(f"[{level}] {message}")
    
    def get_current_model(self) -> Optional[str]:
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
    
    def trigger_fallback(self, reason: str = "Model failure") -> Optional[str]:
        """
        Trigger fallback to next available model.
        Returns the new model if successful, None otherwise.
        """
        current_model = self.get_current_model()
        if not current_model:
            self._log("No current model configured", level="ERROR")
            return None
        
        self._log(f"Fallback triggered for {current_model}: {reason}", level="WARN")
        
        fallback_models = self.get_fallback_models()
        
        if not fallback_models:
            self._log("No fallback models configured", level="ERROR")
            return None
        
        # Find the next model to use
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
                self._save_fallback_event(current_model, new_model, reason)
                return new_model
            else:
                self._log("Failed to save config", level="ERROR")
                return None
        except Exception as e:
            self._log(f"Error updating config: {e}", level="ERROR")
            return None
    
    def _save_fallback_event(self, from_model: str, to_model: str, reason: str):
        """Save fallback event to a separate log file for analysis."""
        event_log = os.path.expanduser("~/.nanobot/logs/fallback-events.jsonl")
        
        event = {
            "timestamp": datetime.now().isoformat(),
            "from_model": from_model,
            "to_model": to_model,
            "reason": reason,
        }
        
        try:
            with open(event_log, 'a') as f:
                f.write(json.dumps(event) + "\n")
        except Exception as e:
            self._log(f"Error saving fallback event: {e}", level="ERROR")
    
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
    
    def handle_failure(self, reason: str = "Model failure", auto_restart: bool = True) -> Dict[str, Any]:
        """
        Handle a model failure by switching to fallback and optionally restarting.
        Returns result of the operation.
        """
        result = {
            "timestamp": datetime.now().isoformat(),
            "current_model": self.get_current_model(),
            "reason": reason,
            "new_model": None,
            "config_updated": False,
            "restart_triggered": False,
            "success": False,
        }
        
        # Try to switch to fallback
        new_model = self.trigger_fallback(reason)
        if new_model:
            result["new_model"] = new_model
            result["config_updated"] = True
            
            # Trigger restart if requested
            if auto_restart:
                if self.trigger_restart():
                    result["restart_triggered"] = True
                    result["success"] = True
                    self._log(f"Successfully switched to {new_model} and triggered restart")
                else:
                    self._log("Failed to trigger restart", level="ERROR")
            else:
                result["success"] = True
                self._log(f"Successfully switched to {new_model} (restart not triggered)")
        else:
            self._log("Failed to handle model failure", level="ERROR")
        
        return result
    
    def list_available_models(self) -> list:
        """List all configured models (current + fallbacks)."""
        current = self.get_current_model()
        fallbacks = self.get_fallback_models()
        
        models = []
        if current:
            models.append({"model": current, "status": "current"})
        
        for i, fb in enumerate(fallbacks):
            if fb == current:
                continue
            status = f"fallback_{i+1}"
            models.append({"model": fb, "status": status})
        
        return models
    
    def show_status(self):
        """Display current fallback configuration status."""
        print("\n=== Model Fallback Status ===\n")
        
        current = self.get_current_model()
        fallbacks = self.get_fallback_models()
        
        print(f"Current Model: {current or 'Not configured'}")
        print(f"\nFallback Chain:")
        
        if not fallbacks:
            print("  No fallback models configured")
        else:
            for i, model in enumerate(fallbacks, 1):
                marker = "  [CURRENT]" if model == current else f"  [{i}]"
                print(f"{marker} {model}")
        
        print()


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Model Fallback Handler")
    parser.add_argument(
        "action",
        choices=["trigger", "status", "list"],
        help="Action to perform"
    )
    parser.add_argument(
        "--reason",
        default="Manual trigger",
        help="Reason for fallback (for 'trigger' action)"
    )
    parser.add_argument(
        "--no-restart",
        action="store_true",
        help="Don't trigger restart (for 'trigger' action)"
    )
    
    args = parser.parse_args()
    
    handler = ModelFallbackHandler()
    
    if args.action == "trigger":
        result = handler.handle_failure(
            reason=args.reason,
            auto_restart=not args.no_restart
        )
        print(json.dumps(result, indent=2))
    
    elif args.action == "status":
        handler.show_status()
    
    elif args.action == "list":
        models = handler.list_available_models()
        print(json.dumps(models, indent=2))


if __name__ == "__main__":
    main()