"""Quick test to verify Gemini 3 Flash is being used via OpenRouter."""

from openai import OpenAI
from src.config import config

print(f"Testing with model: {config.LLM_MODEL}")
print(f"Using OpenRouter key: {config.OPENROUTER_API_KEY[:20]}...")
print("-" * 60)

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=config.OPENROUTER_API_KEY
)

# Make a small test call
response = client.chat.completions.create(
    model=config.LLM_MODEL,
    messages=[
        {
            "role": "user",
            "content": "In one short sentence, what's the capital of France?"
        }
    ],
    max_tokens=50
)

print("\n[SUCCESS] API call successful!")
print(f"Model used: {response.model}")
print(f"Response: {response.choices[0].message.content}")
print(f"\nTokens used: {response.usage.total_tokens}")
print(f"Cost (estimated): ~${response.usage.total_tokens * 0.075 / 1000:.6f}")
print("\n[CHECK] Your OpenRouter dashboard now - you should see a Gemini 3 Flash Preview request!")
print("   Dashboard: https://openrouter.ai/activity")
