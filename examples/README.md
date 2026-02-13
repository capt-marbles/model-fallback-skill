# Model Fallback Configuration Examples

This directory contains example configuration files for different use cases.

## Available Examples

### config-minimax-openrouter.json
**Use case:** Using Minimax as primary with OpenRouter as backup

**Features:**
- Primary model: Minimax M2.5
- 3 fallback models from OpenRouter
- Balanced health check settings (5 min interval, 30s timeout)

**Best for:** Users with Minimax API access who want OpenRouter as backup

---

### config-openrouter-only.json
**Use case:** Using only OpenRouter models

**Features:**
- Primary model: Claude 3.5 Sonnet (via OpenRouter)
- 3 fallback models including free tier options
- Standard health check settings

**Best for:** Users who only use OpenRouter

---

### config-production.json
**Use case:** Production deployment with strict monitoring

**Features:**
- Primary model: Claude 3.5 Sonnet
- Multiple fallbacks including free tier
- **Stricter health checks:**
  - 3 minute check interval (more frequent)
  - 20 second max response time
  - 10% max timeout rate
  - 5% max error rate

**Best for:** Production environments requiring maximum uptime

---

## How to Use

1. **Copy an example config:**
   ```bash
   cp ~/.nanobot/workspace/skills/model-fallback/examples/config-minimax-openrouter.json ~/.nanobot/config.json
   ```

2. **Edit the config with your API keys:**
   ```bash
   nano ~/.nanobot/config.json
   ```

3. **Replace placeholder keys:**
   - `YOUR_MINIMAX_API_KEY` → Your Minimax API key
   - `YOUR_OPENROUTER_API_KEY` → Your OpenRouter API key
   - `YOUR_TELEGRAM_BOT_TOKEN` → Your Telegram bot token (if using Telegram)

4. **Restart nanobot to apply changes:**
   ```bash
   # If using wrapper script, it will auto-restart
   # Otherwise, restart manually
   ```

---

## Customizing Your Config

### Adjusting Health Check Sensitivity

**Less sensitive (fewer switches):**
```json
{
  "fallback": {
    "healthCheckInterval": 600,
    "maxResponseTime": 60,
    "maxTimeoutRate": 0.5,
    "maxErrorRate": 0.3
  }
}
```

**More sensitive (faster switches):**
```json
{
  "fallback": {
    "healthCheckInterval": 120,
    "maxResponseTime": 15,
    "maxTimeoutRate": 0.05,
    "maxErrorRate": 0.02
  }
}
```

### Adding More Fallback Models

Add additional models to the `fallbackModels` array:
```json
{
  "fallbackModels": [
    "openrouter/anthropic/claude-3.5-sonnet",
    "openrouter/google/gemini-2.0-flash-exp",
    "openrouter/glm-4.7",
    "openrouter/meta-llama/llama-3.2-90b-vision-instruct:free",
    "openrouter/microsoft/wizardlm-2-8x22b",
    "openrouter/qwen/qwen-2.5-72b-instruct"
  ]
}
```

### Using Different Providers

Add any provider to the `providers` section:
```json
{
  "providers": {
    "openrouter": {
      "apiKey": "YOUR_OPENROUTER_API_KEY"
    },
    "minimax": {
      "apiKey": "YOUR_MINIMAX_API_KEY"
    },
    "custom-provider": {
      "apiKey": "YOUR_CUSTOM_API_KEY",
      "baseUrl": "https://api.custom-provider.com/v1"
    }
  }
}
```

---

## Testing Your Config

After updating your config, test it:

```bash
# Check fallback status
python3 ~/.nanobot/workspace/skills/model-fallback/scripts/fallback-trigger.py status

# Manually trigger a fallback (for testing)
python3 ~/.nanobot/workspace/skills/model-fallback/scripts/fallback-trigger.py trigger --reason "Test fallback"

# View health check logs
tail -f ~/.nanobot/logs/model-health.log
```

---

## Tips

1. **Start with free tier models** for fallbacks to save costs
2. **Use production config** for critical deployments
3. **Monitor logs** to understand your model performance
4. **Adjust intervals** based on your usage patterns
5. **Keep at least 3 fallback models** for maximum reliability

---

## Getting API Keys

### Minimax
- Visit: https://www.minimaxi.com/
- Sign up and get your API key from the dashboard

### OpenRouter
- Visit: https://openrouter.ai/
- Sign up and get your API key from the dashboard
- OpenRouter provides access to many models in one place

### Telegram Bot Token
- Message @BotFather on Telegram
- Create a new bot and get the token
