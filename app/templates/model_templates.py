"""Model templates for different AI providers."""
from typing import Dict, Any

# OpenAI Template
OPENAI_TEMPLATE = {
    "name": "OpenAI LLM",
    "type": "openai_llm",
    "category": "AI",
    "description": "OpenAI language model component",
    "inputs": [
        {
            "name": "prompt",
            "type": "string",
            "description": "Input prompt for the model",
            "required": True
        },
        {
            "name": "model",
            "type": "string",
            "description": "Model name to use",
            "default": "gpt-3.5-turbo",
            "required": False
        },
        {
            "name": "temperature",
            "type": "number",
            "description": "Sampling temperature",
            "default": 0.7,
            "required": False
        },
        {
            "name": "max_tokens",
            "type": "number",
            "description": "Maximum tokens in response",
            "default": 1000,
            "required": False
        }
    ],
    "outputs": [
        {
            "name": "response",
            "type": "string",
            "description": "Generated response from the model"
        }
    ],
    "code": '''
import openai
from app.core.config import settings

def process(input_data):
    prompt = input_data.get("prompt")
    model = input_data.get("model", "gpt-3.5-turbo")
    temperature = input_data.get("temperature", 0.7)
    max_tokens = input_data.get("max_tokens", 1000)
    
    try:
        client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens
        )
        return {"response": response.choices[0].message.content}
    except Exception as e:
        raise ValueError(f"Error calling OpenAI API: {str(e)}")
'''
}

# Ollama Template
OLLAMA_TEMPLATE = {
    "name": "Ollama LLM",
    "type": "ollama_llm",
    "category": "AI",
    "description": "Ollama language model component",
    "inputs": [
        {
            "name": "prompt",
            "type": "string",
            "description": "Input prompt for the model",
            "required": True
        },
        {
            "name": "model",
            "type": "string",
            "description": "Model name to use",
            "default": "llama2",
            "required": False
        },
        {
            "name": "temperature",
            "type": "number",
            "description": "Sampling temperature",
            "default": 0.7,
            "required": False
        }
    ],
    "outputs": [
        {
            "name": "response",
            "type": "string",
            "description": "Generated response from the model"
        }
    ],
    "code": '''
import requests

def process(input_data):
    prompt = input_data.get("prompt")
    model = input_data.get("model", "llama2")
    temperature = input_data.get("temperature", 0.7)
    
    try:
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": model,
                "prompt": prompt,
                "temperature": temperature,
                "stream": False
            }
        )
        response.raise_for_status()
        result = response.json()
        return {"response": result["response"]}
    except Exception as e:
        raise ValueError(f"Error calling Ollama API: {str(e)}")
'''
}

# Groq Template
GROQ_TEMPLATE = {
    "name": "Groq LLM",
    "type": "groq_llm",
    "category": "AI",
    "description": "Groq language model component",
    "inputs": [
        {
            "name": "prompt",
            "type": "string",
            "description": "Input prompt for the model",
            "required": True
        },
        {
            "name": "model",
            "type": "string",
            "description": "Model name to use",
            "default": "mixtral-8x7b-32768",
            "required": False
        },
        {
            "name": "temperature",
            "type": "number",
            "description": "Sampling temperature",
            "default": 0.7,
            "required": False
        },
        {
            "name": "max_tokens",
            "type": "number",
            "description": "Maximum tokens in response",
            "default": 1000,
            "required": False
        }
    ],
    "outputs": [
        {
            "name": "response",
            "type": "string",
            "description": "Generated response from the model"
        }
    ],
    "code": '''
from groq import Groq
from app.core.config import settings

def process(input_data):
    prompt = input_data.get("prompt")
    model = input_data.get("model", "mixtral-8x7b-32768")
    temperature = input_data.get("temperature", 0.7)
    max_tokens = input_data.get("max_tokens", 1000)
    
    try:
        client = Groq(api_key=settings.GROQ_API_KEY)
        completion = client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model=model,
            temperature=temperature,
            max_tokens=max_tokens
        )
        return {"response": completion.choices[0].message.content}
    except Exception as e:
        raise ValueError(f"Error calling Groq API: {str(e)}")
'''
}

# Mistral Template
MISTRAL_TEMPLATE = {
    "name": "Mistral LLM",
    "type": "mistral_llm",
    "category": "AI",
    "description": "Mistral language model component",
    "inputs": [
        {
            "name": "prompt",
            "type": "string",
            "description": "Input prompt for the model",
            "required": True
        },
        {
            "name": "model",
            "type": "string",
            "description": "Model name to use",
            "default": "mistral-tiny",
            "required": False
        },
        {
            "name": "temperature",
            "type": "number",
            "description": "Sampling temperature",
            "default": 0.7,
            "required": False
        },
        {
            "name": "max_tokens",
            "type": "number",
            "description": "Maximum tokens in response",
            "default": 1000,
            "required": False
        }
    ],
    "outputs": [
        {
            "name": "response",
            "type": "string",
            "description": "Generated response from the model"
        }
    ],
    "code": '''
from mistralai.client import MistralClient
from mistralai.models.chat_completion import ChatMessage
from app.core.config import settings

def process(input_data):
    prompt = input_data.get("prompt")
    model = input_data.get("model", "mistral-tiny")
    temperature = input_data.get("temperature", 0.7)
    max_tokens = input_data.get("max_tokens", 1000)
    
    try:
        client = MistralClient(api_key=settings.MISTRAL_API_KEY)
        messages = [ChatMessage(role="user", content=prompt)]
        
        chat_response = client.chat(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens
        )
        
        return {"response": chat_response.choices[0].message.content}
    except Exception as e:
        raise ValueError(f"Error calling Mistral API: {str(e)}")
'''
}

# Template Registry
MODEL_TEMPLATES = {
    "openai": OPENAI_TEMPLATE,
    "ollama": OLLAMA_TEMPLATE,
    "groq": GROQ_TEMPLATE,
    "mistral": MISTRAL_TEMPLATE
}

def get_model_template(provider: str) -> Dict[str, Any]:
    """Get template for a specific model provider."""
    template = MODEL_TEMPLATES.get(provider.lower())
    if not template:
        raise ValueError(f"Template not found for provider: {provider}")
    return template.copy() 